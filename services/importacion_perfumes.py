"""Importación de perfumes desde libros de Excel."""

from __future__ import annotations

from collections.abc import Iterator
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re
import unicodedata
from typing import TypedDict
from zipfile import BadZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException
from sqlalchemy.orm import Session

from comun.enums import TipoDatoAtributo
from comun.errores import ErrorValidacion
from consistencia.database import session
from consistencia.models import AtributoConfig, Categoria
from cruds.crud_producto import listar_productos
from cruds.crud_proveedor import listar_proveedores
from services.categoria_services import (
    editar_atributo_config,
    listar_atributos_config,
    listar_categorias,
    registrar_atributo_config,
    registrar_categoria,
)
from services.producto_services import crear_producto_servicio


class ErrorFilaImportacion(TypedDict):
    """Describe un perfume que no pudo importarse."""

    fila: int
    perfume: str
    motivo: str


class ResultadoImportacionPerfumes(TypedDict):
    """Resume las altas y filas rechazadas del libro."""

    categoria_id: int | None
    importados: int
    omitidos: int
    errores: list[ErrorFilaImportacion]


class _PerfumeExcel(TypedDict):
    """Fila de perfume normalizada desde el libro."""

    fila: int
    nombre: str
    familia: str
    nota_salida: str
    nota_corazon: str
    nota_fondo: str
    capacidad: str
    proveedor: str


_NOMBRE_CATEGORIA = "Perfumes"
_COLUMNAS: dict[str, str] = {
    "perfume": "nombre",
    "familia aromatica": "familia",
    "nota de salida": "nota_salida",
    "nota de corazon": "nota_corazon",
    "nota de fondo": "nota_fondo",
    "capacidad ml": "capacidad",
    "proveedor": "proveedor",
}
_ATRIBUTOS: tuple[tuple[str, str, str], ...] = (
    ("familia_aromatica", "Familia aromática", "familia"),
    ("nota_salida", "Nota de salida", "nota_salida"),
    ("nota_corazon", "Nota de corazón", "nota_corazon"),
    ("nota_fondo", "Nota de fondo", "nota_fondo"),
    ("capacidad_ml", "Capacidad (ml)", "capacidad"),
)
_ALIAS_ATRIBUTOS: dict[str, tuple[str, ...]] = {
    "familia_aromatica": (
        "familia aromatica",
        "familia",
        "familia olfativa",
        "familia de fragancia",
    ),
    "nota_salida": (
        "nota de salida",
        "nota salida",
        "notas de salida",
        "nota inicial",
        "nota de cabeza",
    ),
    "nota_corazon": (
        "nota de corazon",
        "nota corazon",
        "notas de corazon",
        "nota del corazon",
    ),
    "nota_fondo": (
        "nota de fondo",
        "nota fondo",
        "notas de fondo",
        "nota del fondo",
        "nota base",
        "notas de base",
    ),
    "capacidad_ml": (
        "capacidad ml",
        "capacidad",
        "volumen ml",
        "volumen",
        "contenido ml",
        "mililitros",
    ),
}


def _get_db(db_session: Session | None = None) -> Session:
    """Selecciona la sesión SQLAlchemy recibida o la sesión compartida."""
    return db_session if db_session is not None else session


def _normalizar_encabezado(valor: str) -> str:
    """Normaliza encabezados para compararlos sin acentos ni puntuación."""
    descompuesto = unicodedata.normalize("NFKD", valor.strip().casefold())
    sin_acentos = "".join(
        caracter
        for caracter in descompuesto
        if not unicodedata.combining(caracter)
    )
    return re.sub(r"[^a-z0-9]+", " ", sin_acentos).strip()


def _normalizar_nombre(valor: str) -> str:
    """Aplica la misma normalización de nombres que usa el servicio de productos."""
    return unicodedata.normalize("NFC", valor.strip()).casefold()


def _valor_atributo(perfume: _PerfumeExcel, campo: str) -> str:
    """Obtiene el valor asociado a una clave dinámica conocida."""
    valores = {
        "familia": perfume["familia"],
        "nota_salida": perfume["nota_salida"],
        "nota_corazon": perfume["nota_corazon"],
        "nota_fondo": perfume["nota_fondo"],
        "capacidad": perfume["capacidad"],
    }
    return valores[campo]


def _texto_celda(valor: object, campo: str) -> str:
    """Valida y recorta una celda textual requerida."""
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"El campo «{campo}» es obligatorio y debe ser texto.")
    return valor.strip()


def _normalizar_capacidad(valor: object) -> str:
    """Convierte capacidades numéricas o textos como «45ml» a una opción común."""
    if isinstance(valor, bool) or not isinstance(valor, (int, float, str, Decimal)):
        raise ValueError("La capacidad debe ser un número positivo en ml.")
    texto = str(valor).strip()
    coincidencia = re.fullmatch(
        r"([0-9]+(?:[.,][0-9]+)?)\s*(?:m\s*l)?",
        texto,
        flags=re.IGNORECASE,
    )
    if coincidencia is None:
        raise ValueError("La capacidad debe ser un número positivo en ml.")
    try:
        numero = Decimal(coincidencia.group(1).replace(",", "."))
    except InvalidOperation as exc:
        raise ValueError("La capacidad debe ser un número positivo en ml.") from exc
    if not numero.is_finite() or numero <= 0:
        raise ValueError("La capacidad debe ser un número positivo en ml.")
    capacidad = format(numero.normalize(), "f")
    return capacidad + " ml"


def _buscar_encabezados(filas: Iterator[tuple[object, ...]]) -> tuple[
    dict[str, int], int, list[tuple[object, ...]]
]:
    """Busca la fila de encabezados y conserva las filas de datos posteriores."""
    materializadas = list(filas)
    requeridas = set(_COLUMNAS)
    for indice, fila in enumerate(materializadas[:20]):
        encabezados = {
            _normalizar_encabezado(valor): columna
            for columna, valor in enumerate(fila)
            if isinstance(valor, str) and valor.strip()
        }
        if requeridas.issubset(encabezados):
            return encabezados, indice + 1, materializadas[indice + 1 :]
    columnas = ", ".join(_COLUMNAS)
    raise ErrorValidacion(
        f"No se encontraron los encabezados requeridos del catálogo de perfumes: {columnas}."
    )


def _leer_perfumes(ruta: Path) -> tuple[list[_PerfumeExcel], list[ErrorFilaImportacion]]:
    """Lee y valida filas sin modificar datos de la aplicación."""
    if ruta.suffix.casefold() != ".xlsx":
        raise ErrorValidacion("Selecciona un archivo de Excel con extensión .xlsx.")
    try:
        libro = load_workbook(ruta, read_only=True, data_only=True)
    except (OSError, BadZipFile, InvalidFileException) as exc:
        raise ErrorValidacion(
            "No se pudo abrir el archivo. Comprueba que sea un libro .xlsx válido."
        ) from exc

    perfumes: list[_PerfumeExcel] = []
    errores: list[ErrorFilaImportacion] = []
    try:
        hoja = next(
            (
                hoja
                for hoja in libro.worksheets
                if hoja.title == "Inventario Perfumes"
            ),
            libro.worksheets[0] if libro.worksheets else None,
        )
        if hoja is None:
            raise ErrorValidacion("El libro no contiene hojas de cálculo.")
        encabezados, primera_fila_datos, filas = _buscar_encabezados(
            iter(hoja.iter_rows(values_only=True))
        )
        for numero_fila, fila in enumerate(filas, start=primera_fila_datos + 1):
            if not any(valor is not None and str(valor).strip() for valor in fila):
                continue
            nombre = ""
            try:
                valores = {
                    clave: fila[indice] if indice < len(fila) else None
                    for encabezado, clave in _COLUMNAS.items()
                    for indice in (encabezados[encabezado],)
                }
                nombre = (
                    str(valores["nombre"]).strip()
                    if valores["nombre"] is not None
                    else ""
                )
                perfume: _PerfumeExcel = {
                    "fila": numero_fila,
                    "nombre": _texto_celda(valores["nombre"], "Perfume"),
                    "familia": _texto_celda(
                        valores["familia"], "Familia aromática"
                    ),
                    "nota_salida": _texto_celda(
                        valores["nota_salida"], "Nota de salida"
                    ),
                    "nota_corazon": _texto_celda(
                        valores["nota_corazon"], "Nota de corazón"
                    ),
                    "nota_fondo": _texto_celda(
                        valores["nota_fondo"], "Nota de fondo"
                    ),
                    "capacidad": _normalizar_capacidad(valores["capacidad"]),
                    "proveedor": _texto_celda(valores["proveedor"], "Proveedor"),
                }
            except ValueError as exc:
                errores.append(
                    {"fila": numero_fila, "perfume": nombre, "motivo": str(exc)}
                )
                continue
            perfumes.append(perfume)
    finally:
        libro.close()
    return perfumes, errores


def _asegurar_atributos_perfumes(
    categoria: Categoria,
    perfumes: list[_PerfumeExcel],
    db: Session,
) -> dict[str, str]:
    """Reutiliza atributos equivalentes y amplía opciones sin duplicarlos.

    Args:
        categoria: Categoría donde se resolverán los atributos.
        perfumes: Filas válidas cuyos valores se añadirán a las opciones.
        db: Sesión de base de datos activa.

    Returns:
        Mapa entre claves canónicas del Excel y claves dinámicas existentes.

    Raises:
        ErrorValidacion: Si hay coincidencias ambiguas o configuraciones inválidas.
    """
    existentes = listar_atributos_config(categoria.id, db_session=db)
    atributos_por_clave: dict[str, AtributoConfig | None] = {}
    ids_usados: set[int] = set()
    for clave, etiqueta, _campo in _ATRIBUTOS:
        alias = {
            _normalizar_encabezado(valor)
            for valor in (*_ALIAS_ATRIBUTOS[clave], clave, etiqueta)
        }
        candidatos = [
            atributo
            for atributo in existentes
            if _normalizar_encabezado(atributo.nombre_atributo) in alias
            or _normalizar_encabezado(atributo.etiqueta_amigable) in alias
        ]
        if len(candidatos) > 1:
            raise ErrorValidacion(
                f"Hay varios atributos que coinciden con «{etiqueta}» "
                f"en la categoría «{categoria.nombre}»."
            )
        atributo = candidatos[0] if candidatos else None
        if atributo is not None and atributo.id in ids_usados:
            raise ErrorValidacion(
                f"El atributo «{atributo.etiqueta_amigable}» coincide con más "
                "de un campo del catálogo de perfumes."
            )
        if atributo is not None:
            ids_usados.add(atributo.id)
        atributos_por_clave[clave] = atributo

    cambios: list[tuple[str, str, list[str], AtributoConfig | None]] = []
    for clave, etiqueta, campo in _ATRIBUTOS:
        valores_fila: list[str] = []
        vistos_fila: set[str] = set()
        for perfume in perfumes:
            valor = _valor_atributo(perfume, campo)
            normalizado = valor.casefold()
            if normalizado not in vistos_fila:
                vistos_fila.add(normalizado)
                valores_fila.append(valor)

        atributo = atributos_por_clave[clave]
        if atributo is not None:
            tipo = TipoDatoAtributo.desde_entrada(atributo.tipo_dato)
            if tipo is not TipoDatoAtributo.SELECCION:
                raise ErrorValidacion(
                    f"El atributo «{atributo.etiqueta_amigable}» de «{_NOMBRE_CATEGORIA}» "
                    "no es de tipo selección; revisa su configuración antes de importar."
                )
            opciones_actuales = atributo.opciones_json
            if not isinstance(opciones_actuales, list) or any(
                not isinstance(opcion, str) for opcion in opciones_actuales
            ):
                raise ErrorValidacion(
                    f"Las opciones del atributo «{atributo.etiqueta_amigable}» "
                    "no tienen un formato válido."
                )
            valores = []
            vistos: set[str] = set()
            for opcion in opciones_actuales:
                if opcion.casefold() not in vistos:
                    valores.append(opcion)
                    vistos.add(opcion.casefold())
            for valor in valores_fila:
                if valor.casefold() not in vistos:
                    valores.append(valor)
                    vistos.add(valor.casefold())
        else:
            valores = valores_fila
        cambios.append((clave, etiqueta, valores, atributo))

    for clave, etiqueta, valores, atributo in cambios:
        if atributo is None:
            registrar_atributo_config(
                categoria.id,
                clave,
                etiqueta,
                TipoDatoAtributo.SELECCION,
                opciones_json=valores,
                db_session=db,
            )
        elif atributo.opciones_json != valores:
            editar_atributo_config(
                atributo.id,
                etiqueta_amigable=atributo.etiqueta_amigable,
                tipo_dato=TipoDatoAtributo.SELECCION,
                opciones_json=valores,
                db_session=db,
            )

    claves_efectivas: dict[str, str] = {}
    for clave, _etiqueta, _campo in _ATRIBUTOS:
        atributo = atributos_por_clave[clave]
        claves_efectivas[clave] = (
            atributo.nombre_atributo if atributo is not None else clave
        )
    return claves_efectivas


def _obtener_categoria_perfumes(db: Session) -> Categoria:
    """Reutiliza la categoría Perfume(s) o crea una si no existe.

    Args:
        db: Sesión de base de datos activa.

    Returns:
        Categoría existente o recién creada.

    Raises:
        ErrorValidacion: Si existen varias categorías candidatas.
    """
    candidatas = [
        categoria
        for categoria in listar_categorias(db_session=db)
        if _normalizar_encabezado(categoria.nombre).rstrip("s") == "perfume"
    ]
    if len(candidatas) > 1:
        raise ErrorValidacion(
            "Hay varias categorías llamadas «Perfume» o «Perfumes»; "
            "deja solo una para importar el catálogo."
        )
    if candidatas:
        return candidatas[0]
    return registrar_categoria(
        _NOMBRE_CATEGORIA,
        "Perfumes con familia aromática, notas y capacidad.",
        db_session=db,
    )


def importar_perfumes_desde_excel(
    ruta_archivo: str | Path,
    db_session: Session | None = None,
) -> ResultadoImportacionPerfumes:
    """Importa perfumes desde Excel, omitiendo filas duplicadas o inválidas.

    Los productos se crean activos con precio y stock cero, y costo sin definir.
    La categoría «Perfumes» y sus atributos dinámicos se crean o actualizan para
    aceptar los valores encontrados en el catálogo.

    Args:
        ruta_archivo: Ruta del archivo Excel `.xlsx`.
        db_session: Sesión SQLAlchemy opcional.

    Returns:
        Conteo de productos importados y omitidos, con motivo por fila omitida.

    Raises:
        ErrorValidacion: Si el libro no se puede leer o no contiene filas válidas.
    """
    db = _get_db(db_session)
    perfumes, errores = _leer_perfumes(Path(ruta_archivo))
    if not perfumes:
        if errores:
            return {
                "categoria_id": None,
                "importados": 0,
                "omitidos": len(errores),
                "errores": errores,
            }
        raise ErrorValidacion("El libro no contiene perfumes para importar.")

    proveedores = {
        _normalizar_nombre(proveedor.nombre)
        for proveedor in listar_proveedores(db_session=db)
    }
    perfumes_validos: list[_PerfumeExcel] = []
    for perfume in perfumes:
        if _normalizar_nombre(perfume["proveedor"]) not in proveedores:
            errores.append(
                {
                    "fila": perfume["fila"],
                    "perfume": perfume["nombre"],
                    "motivo": f"El proveedor «{perfume['proveedor']}» no está registrado.",
                }
            )
        else:
            perfumes_validos.append(perfume)

    if not perfumes_validos:
        return {
            "categoria_id": None,
            "importados": 0,
            "omitidos": len(errores),
            "errores": errores,
        }

    categoria = _obtener_categoria_perfumes(db)

    existentes = {
        _normalizar_nombre(producto.nombre)
        for producto in listar_productos(
            db_session=db,
            categoria_id=categoria.id,
        )
    }
    no_duplicados: list[_PerfumeExcel] = []
    for perfume in perfumes_validos:
        nombre_clave = _normalizar_nombre(perfume["nombre"])
        if nombre_clave in existentes:
            errores.append(
                {
                    "fila": perfume["fila"],
                    "perfume": perfume["nombre"],
                    "motivo": "Ya existe un producto con ese nombre en «Perfumes».",
                }
            )
            continue
        existentes.add(nombre_clave)
        no_duplicados.append(perfume)

    if not no_duplicados:
        return {
            "categoria_id": categoria.id,
            "importados": 0,
            "omitidos": len(errores),
            "errores": errores,
        }

    claves_atributos = _asegurar_atributos_perfumes(categoria, no_duplicados, db)

    importados = 0
    for perfume in no_duplicados:
        atributos = {
            claves_atributos[clave]: _valor_atributo(perfume, campo)
            for clave, _etiqueta, campo in _ATRIBUTOS
        }
        try:
            crear_producto_servicio(
                nombre=perfume["nombre"],
                precio_venta=0,
                categoria_id=categoria.id,
                marca=perfume["proveedor"],
                costo_actual=None,
                stock_actual=0,
                atributos_json=atributos,
                db_session=db,
            )
        except ErrorValidacion as exc:
            errores.append(
                {
                    "fila": perfume["fila"],
                    "perfume": perfume["nombre"],
                    "motivo": str(exc),
                }
            )
            continue
        importados += 1

    return {
        "categoria_id": categoria.id,
        "importados": importados,
        "omitidos": len(errores),
        "errores": errores,
    }

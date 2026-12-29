"""Inferencia de categoría y búsqueda inteligente de productos."""

from typing import Any, cast

from sqlalchemy.orm import Session

from comun.errores import ErrorValidacion
from comun.normalizacion import normalizar_diccionario, normalizar_entero
from consistencia.database import session
from consistencia.models import Categoria, Producto
from cruds.crud_categoria import listar_categorias
from cruds.crud_producto import listar_productos

PALABRAS_CLAVE_CATEGORIA: dict[str, list[str]] = {
    "crema": ["crema", "corporal", "hidratante", "locion", "loción", "gel"],
    "perfume": [
        "perfume",
        "eau de",
        "parfum",
        "edt",
        "edp",
        "colonia",
        "fragancia",
        "splash",
    ],
    "set": ["set", "cofre", "kit", "estuche"],
    "accesorio": ["vela", "aceite", "difusor", "jabon", "jabón"],
}


def _get_db(db_session: Session | None = None) -> Session:
    """Selecciona la sesión ORM recibida o la sesión compartida.

    Args:
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La sesión recibida o la sesión SQLAlchemy compartida.
    """
    return db_session if db_session is not None else session


def inferir_categoria_por_nombre(
    nombre_producto: str,
    db_session: Session | None = None,
) -> Categoria | None:
    """Sugiere una categoría comparando el nombre del producto.

    Args:
        nombre_producto: Nombre del producto usado para inferir su categoría.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La categoría inferida si existe; ``None`` si no se encuentra.
    """
    db = _get_db(db_session)
    if not isinstance(nombre_producto, str) or not nombre_producto.strip():
        return None

    texto = nombre_producto.strip().lower()
    categorias = listar_categorias(db_session=db)
    if not categorias:
        return None

    for categoria in categorias:
        nombre_cat = (categoria.nombre or "").strip().lower()
        if nombre_cat and (nombre_cat in texto or nombre_cat.rstrip("s") in texto):
            return categoria

    for categoria in categorias:
        nombre_cat = (categoria.nombre or "").strip().lower()
        for clave, terminos in PALABRAS_CLAVE_CATEGORIA.items():
            if clave in nombre_cat and any(termino in texto for termino in terminos):
                return categoria

    return None


def _coincide_atributos(
    producto: Producto,
    filtros_atributos: dict[str, Any],
) -> bool:
    """Comprueba si los atributos del producto satisfacen los filtros indicados.

    Args:
        producto: Producto ORM al que se aplica la operación.
        filtros_atributos: Valores dinámicos usados como filtros de producto.

    Returns:
        ``True`` si todos los filtros no vacíos coinciden con los atributos.
    """
    atributos = normalizar_diccionario(producto.atributos_json, "atributos_json")
    for clave, valor_buscado in filtros_atributos.items():
        if valor_buscado is None or str(valor_buscado).strip() == "":
            continue
        if clave not in atributos:
            return False
        if (
            str(atributos[clave]).strip().lower()
            != str(valor_buscado).strip().lower()
        ):
            return False
    return True


def _serializar_resultado_busqueda(
    producto: Producto,
    es_parecido: bool = False,
) -> dict[str, Any]:
    """Convierte un producto en el diccionario de resultados de búsqueda.

    Args:
        producto: Producto ORM al que se aplica la operación.
        es_parecido: Indica si el resultado se presenta como producto parecido.

    Returns:
        Un diccionario plano con datos del producto y la marca de parecido.
    """
    return {
        "id": producto.id,
        "nombre": producto.nombre,
        "marca": producto.marca,
        "precio_venta": producto.precio_venta,
        "costo_actual": producto.costo_actual,
        "stock_actual": producto.stock_actual,
        "categoria_id": producto.categoria_id,
        "atributos_json": normalizar_diccionario(
            producto.atributos_json, "atributos_json"
        ),
        "es_parecido": es_parecido,
    }


def buscar_productos_inteligente(
    termino: str | None = None,
    categoria_id: int | None = None,
    filtros_atributos: dict[str, Any] | None = None,
    solo_con_stock: bool = False,
    limite: int = 20,
    db_session: Session | None = None,
) -> list[dict[str, Any]]:
    """Busca coincidencias directas y, si no hay, productos parecidos.

    Args:
        termino: Texto opcional usado para filtrar resultados.
        categoria_id: Identificador opcional de categoría.
        filtros_atributos: Valores dinámicos usados como filtros de producto.
        solo_con_stock: Si es verdadero, limita resultados a productos con existencias.
        limite: Número máximo de resultados a retornar.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Lista de resultados exactos o, si no hay, de productos parecidos.

    Raises:
        ErrorValidacion: Si ``categoria_id``, ``limite`` o ``filtros_atributos`` no son válidos.
    """
    db = _get_db(db_session)
    categoria_limpia = (
        normalizar_entero(categoria_id, "categoria_id", minimo=1)
        if categoria_id is not None
        else None
    )
    limite_limpio = normalizar_entero(limite, "limite", minimo=1)

    if filtros_atributos is not None and not isinstance(filtros_atributos, dict):
        raise ErrorValidacion("Los filtros de atributos deben ser un diccionario.")

    productos = listar_productos(db_session=db)
    texto = (termino or "").strip().casefold() if termino is not None else ""
    if texto == "todas":
        texto = ""

    filtros = (
        {
            clave: valor
            for clave, valor in filtros_atributos.items()
            if isinstance(clave, str)
            and valor is not None
            and str(valor).strip()
            and str(valor).strip().casefold() != "todas"
        }
        if isinstance(filtros_atributos, dict)
        else {}
    )

    candidatos = productos
    if categoria_limpia is not None:
        candidatos = [p for p in candidatos if p.categoria_id == categoria_limpia]
    if solo_con_stock:
        candidatos = [p for p in candidatos if (p.stock_actual or 0) > 0]

    exactos: list[Producto] = []
    for producto in candidatos:
        nombre_str = (producto.nombre or "").casefold()
        marca_str = (producto.marca or "").casefold()
        codigo_str = (producto.codigo_barras or "").casefold()
        id_str = str(producto.id)
        if texto and not (
            texto in nombre_str
            or texto in marca_str
            or texto in codigo_str
            or texto == id_str
        ):
            continue
        if filtros and not _coincide_atributos(producto, filtros):
            continue
        exactos.append(producto)

    if exactos:
        exactos.sort(key=lambda p: (-(p.stock_actual or 0), p.id))
        return [
            _serializar_resultado_busqueda(p, es_parecido=False)
            for p in exactos[:limite_limpio]
        ]

    parecidos: list[tuple[int, int, int, Producto]] = []
    for producto in candidatos:
        puntuacion = 0
        nombre_str = (producto.nombre or "").casefold()
        marca_str = (producto.marca or "").casefold()
        codigo_str = (producto.codigo_barras or "").casefold()
        atributos: dict[str, Any] = cast(dict[str, Any], producto.atributos_json) or {}

        if texto:
            palabras = [w for w in texto.split() if len(w) >= 2]
            if any(
                w in nombre_str or w in marca_str or w in codigo_str
                for w in palabras
            ):
                puntuacion += 2

        if isinstance(atributos, dict) and filtros:
            for clave, valor_buscado in filtros.items():
                if valor_buscado is None or str(valor_buscado).strip() == "":
                    continue
                if clave in atributos:
                    puntuacion += 1
                    if (
                        str(atributos[clave]).strip().lower()
                        == str(valor_buscado).strip().lower()
                    ):
                        puntuacion += 2

        if (
            categoria_limpia is not None
            or puntuacion > 0
            or (producto.stock_actual or 0) > 0
        ):
            parecidos.append(
                (puntuacion, int(producto.stock_actual or 0), -int(producto.id), producto)
            )

    parecidos.sort(key=lambda item: (item[0], item[1], item[2]), reverse=True)
    return [
        _serializar_resultado_busqueda(item[3], es_parecido=True)
        for item in parecidos[:limite_limpio]
    ]
"""Validación y adaptación de productos para la aplicación."""

from decimal import Decimal
from typing import Any
import unicodedata

from sqlalchemy.orm import Session

from comun.enums import TipoMovimientoInventario
from comun.errores import (
    EntidadNoEncontrada,
    ErrorValidacion,
    ReglaNegocioError,
)
from comun.esquemas.esquemas_producto import (
    ProductoActualizacionEntrada,
    ProductoCreacionEntrada,
)
from comun.normalizacion import (
    SIN_CAMBIO,
    TipoActualizable,
    normalizar_diccionario,
    normalizar_entero,
    normalizar_texto_obligatorio,
)
from comun.validacion import validar_entrada
from consistencia.database import session
from consistencia.models import Producto
from cruds.crud_categoria import (
    listar_atributos_config as crud_listar_atributos_config,
)
from cruds.crud_producto import (
    crear_producto as crud_crear_producto,
    editar_producto as crud_editar_producto,
    eliminar_producto as crud_eliminar_producto,
    listar_productos as crud_listar_productos,
    obtener_producto as crud_obtener_producto,
    tiene_historial_producto as crud_tiene_historial_producto,
)
from cruds.crud_proveedor import listar_proveedores as crud_listar_proveedores
from cruds.crud_stock import crear_movimiento

TipoMontoEntrada = Decimal | float | int | str


def _get_db(db_session: Session | None = None) -> Session:
    """Selecciona la sesión ORM recibida o la sesión compartida."""
    return db_session if db_session is not None else session


def _a_float_opcional(valor: Decimal | None) -> float | None:
    """Convierte un ``Decimal`` validado a ``float`` conservando ``None``."""
    return float(valor) if valor is not None else None


def adaptar_producto_para_vista(producto: Producto) -> dict[str, Any]:
    """Convierte un producto ORM en datos planos para la interfaz."""
    categoria_nombre = None
    if getattr(producto, "categoria", None) is not None:
        categoria_nombre = producto.categoria.nombre

    return {
        "id": producto.id,
        "nombre": producto.nombre,
        "marca": producto.marca,
        "codigo_barras": producto.codigo_barras,
        "precio_venta": producto.precio_venta,
        "costo_actual": producto.costo_actual,
        "stock_actual": producto.stock_actual,
        "stock_minimo": producto.stock_minimo,
        "categoria_id": producto.categoria_id,
        "categoria_nombre": categoria_nombre,
        "atributos_json": normalizar_diccionario(
            producto.atributos_json, "atributos_json"
        ),
        "activo": producto.activo,
    }


def _validar_atributos_requeridos(
    categoria_id: int,
    atributos: dict[str, Any],
    db_session: Session,
) -> None:
    """Rechaza atributos dinámicos configurados que no tengan valor."""
    faltantes: list[str] = []
    for atributo in crud_listar_atributos_config(
        categoria_id=categoria_id,
        db_session=db_session,
    ):
        valor = atributos.get(atributo.nombre_atributo)
        if valor is None or (isinstance(valor, str) and not valor.strip()):
            faltantes.append(atributo.etiqueta_amigable)
            continue
        opciones = atributo.opciones_json
        if not isinstance(opciones, list) or not opciones:
            raise ErrorValidacion(
                f"El atributo '{atributo.etiqueta_amigable}' no tiene opciones válidas."
            )
        if not isinstance(valor, str) or valor.strip().casefold() not in {
            str(opcion).strip().casefold()
            for opcion in opciones
            if str(opcion).strip()
        }:
            raise ErrorValidacion(
                f"El valor de '{atributo.etiqueta_amigable}' no pertenece a sus opciones."
            )
    if faltantes:
        nombres = ", ".join(faltantes)
        raise ErrorValidacion(
            f"Completa los atributos obligatorios de la categoría: {nombres}."
        )


def _nombre_producto_normalizado(nombre: str) -> str:
    """Normaliza nombres para comparar mayúsculas y formas Unicode equivalentes."""
    return unicodedata.normalize("NFC", nombre.strip()).casefold()


def _nombre_proveedor_producto(
    nombre: str | None,
    db_session: Session,
) -> str:
    """Valida que el proveedor exista y devuelve su nombre canónico."""
    if nombre is None:
        raise ErrorValidacion(
            "Selecciona un proveedor registrado para el producto."
        )
    nombre_normalizado = _nombre_producto_normalizado(nombre)
    for proveedor in crud_listar_proveedores(db_session=db_session):
        if _nombre_producto_normalizado(proveedor.nombre) == nombre_normalizado:
            return proveedor.nombre
    raise ErrorValidacion(
        "Selecciona un proveedor registrado para el producto."
    )


def _validar_nombre_unico(
    nombre: str,
    categoria_id: int | None,
    db_session: Session,
    producto_id_excluido: int | None = None,
) -> None:
    """Rechaza nombres repetidos dentro de la misma categoría."""
    nombre_normalizado = _nombre_producto_normalizado(nombre)
    existe = any(
        producto.id != producto_id_excluido
        and producto.categoria_id == categoria_id
        and _nombre_producto_normalizado(producto.nombre) == nombre_normalizado
        for producto in crud_listar_productos(db_session=db_session)
    )
    if existe:
        raise ErrorValidacion(
            f"Ya existe un producto llamado '{nombre}' en esta categoría."
        )


def crear_producto_servicio(
    nombre: str,
    precio_venta: TipoMontoEntrada,
    categoria_id: int,
    marca: str,
    codigo_barras: str | None = None,
    costo_actual: TipoMontoEntrada | None = None,
    stock_actual: int = 0,
    stock_minimo: int = 1,
    atributos_json: object = None,
    db_session: Session | None = None,
) -> Producto:
    """Valida y crea un producto con registro opcional del stock inicial."""
    db = _get_db(db_session)
    nombre_limpio = normalizar_texto_obligatorio(nombre, "nombre")
    marca_limpia = normalizar_texto_obligatorio(marca, "marca")
    datos = validar_entrada(
        ProductoCreacionEntrada,
        {
            "nombre": nombre_limpio,
            "precio_venta": precio_venta,
            "categoria_id": categoria_id,
            "marca": marca_limpia,
            "codigo_barras": codigo_barras,
            "costo_actual": costo_actual,
            "stock_actual": stock_actual,
            "stock_minimo": stock_minimo,
            "atributos_json": atributos_json,
        },
    )
    datos.marca = _nombre_proveedor_producto(datos.marca, db)
    _validar_nombre_unico(
        datos.nombre,
        datos.categoria_id,
        db,
    )
    _validar_atributos_requeridos(
        datos.categoria_id,
        datos.atributos_json,
        db,
    )

    stock_inicial = datos.stock_actual
    costo_mov = _a_float_opcional(datos.costo_actual)

    try:
        producto = crud_crear_producto(
            datos,
            db_session=db,
        )
        if stock_inicial > 0:
            crear_movimiento(
                producto_id=int(producto.id),
                tipo=TipoMovimientoInventario.AJUSTE_ENTRADA.value,
                cantidad=stock_inicial,
                stock_anterior=0,
                stock_nuevo=stock_inicial,
                costo_unitario=costo_mov if costo_mov is not None else 0.0,
                motivo="Stock inicial del producto",
                referencia_origen=f"INVENTARIO_INICIAL:PRODUCTO:{producto.id}",
                db_session=db,
            )
            producto.stock_actual = stock_inicial
        db.commit()
        db.refresh(producto)
        return producto
    except Exception:
        db.rollback()
        raise


def editar_producto_servicio(
    producto_id: int,
    nombre: str | None | TipoActualizable = SIN_CAMBIO,
    precio_venta: TipoMontoEntrada | None | TipoActualizable = SIN_CAMBIO,
    categoria_id: int | None | TipoActualizable = SIN_CAMBIO,
    marca: str | None | TipoActualizable = SIN_CAMBIO,
    codigo_barras: str | None | TipoActualizable = SIN_CAMBIO,
    stock_minimo: int | None | TipoActualizable = SIN_CAMBIO,
    nuevos_atributos_json: object | TipoActualizable = SIN_CAMBIO,
    reemplazar_atributos: bool = False,
    activo: bool | TipoActualizable = SIN_CAMBIO,
    db_session: Session | None = None,
) -> Producto:
    """Actualiza un producto mediante la capa CRUD."""
    pid = normalizar_entero(producto_id, "producto_id", minimo=1)
    valores: dict[str, Any] = {
        "nombre": nombre,
        "precio_venta": precio_venta,
        "categoria_id": categoria_id,
        "marca": marca,
        "codigo_barras": codigo_barras,
        "stock_minimo": stock_minimo,
        "nuevos_atributos_json": nuevos_atributos_json,
        "reemplazar_atributos": reemplazar_atributos,
        "activo": activo,
    }
    datos = validar_entrada(
        ProductoActualizacionEntrada,
        {
            campo: valor
            for campo, valor in valores.items()
            if valor is not SIN_CAMBIO
        },
    )
    campos_enviados = datos.campos_enviados
    db = _get_db(db_session)

    if "marca" in campos_enviados:
        datos.marca = _nombre_proveedor_producto(datos.marca, db)

    if {"nombre", "categoria_id", "nuevos_atributos_json"} & campos_enviados:
        producto_actual = crud_obtener_producto(pid, db_session=db)
        if producto_actual is not None:
            categoria_id_final = (
                datos.categoria_id
                if "categoria_id" in campos_enviados
                else producto_actual.categoria_id
            )
            if {"nombre", "categoria_id"} & campos_enviados:
                nombre_para_validar = (
                    datos.nombre
                    if "nombre" in campos_enviados and datos.nombre is not None
                    else producto_actual.nombre
                )
                _validar_nombre_unico(
                    nombre_para_validar,
                    categoria_id_final,
                    db,
                    producto_id_excluido=pid,
                )
            if {"categoria_id", "nuevos_atributos_json"} & campos_enviados:
                atributos_finales = normalizar_diccionario(
                    producto_actual.atributos_json,
                    "atributos_json",
                )
                if "nuevos_atributos_json" in campos_enviados:
                    nuevos_atributos = datos.nuevos_atributos_json or {}
                    if datos.reemplazar_atributos:
                        atributos_finales = nuevos_atributos
                    else:
                        atributos_finales.update(nuevos_atributos)
                if categoria_id_final is not None:
                    _validar_atributos_requeridos(
                        categoria_id_final,
                        atributos_finales,
                        db,
                    )

    return crud_editar_producto(
        producto_id=pid,
        cambios=datos,
        db_session=db,
    )


def listar_productos(
    solo_activos: bool = False,
    db_session: Session | None = None,
) -> list[Producto]:
    """Lista productos, con opción para limitar el resultado a activos."""
    return crud_listar_productos(
        solo_activos=solo_activos, db_session=_get_db(db_session)
    )


obtener_productos = listar_productos


def obtener_producto(
    producto_id: int,
    db_session: Session | None = None,
) -> Producto:
    """Obtiene un producto y falla explícitamente si no existe."""
    pid = normalizar_entero(producto_id, "producto_id", minimo=1)
    producto = crud_obtener_producto(pid, db_session=_get_db(db_session))
    if producto is None:
        raise EntidadNoEncontrada("producto", pid)
    return producto


def eliminar_producto_servicio(
    producto_id: int,
    db_session: Session | None = None,
) -> bool:
    """Elimina un producto si no tiene historial y existe."""
    pid = normalizar_entero(producto_id, "producto_id", minimo=1)
    db = _get_db(db_session)
    producto = crud_obtener_producto(pid, db_session=db)
    if producto is None:
        raise EntidadNoEncontrada("producto", pid)
    if crud_tiene_historial_producto(pid, db_session=db):
        raise ReglaNegocioError(
            "No se puede eliminar un producto con historial; desactívelo en su lugar."
        )
    eliminado = crud_eliminar_producto(pid, db_session=db)
    if not eliminado:
        raise EntidadNoEncontrada("producto", pid)
    return True


def buscar_productos(
    termino: str | None,
    db_session: Session | None = None,
) -> list[Producto]:
    """Filtra productos por identificador, nombre, marca o código de barras."""
    productos = listar_productos(db_session=_get_db(db_session))
    if not termino or not str(termino).strip():
        return productos

    texto = str(termino).strip().casefold()
    coincidencias: list[Producto] = []
    for producto in productos:
        id_str = str(getattr(producto, "id", "") or "").casefold()
        nombre_str = str(getattr(producto, "nombre", "") or "").casefold()
        marca_str = str(getattr(producto, "marca", "") or "").casefold()
        codigo_str = str(getattr(producto, "codigo_barras", "") or "").casefold()

        if (
            texto == id_str
            or texto in nombre_str
            or texto in marca_str
            or texto in codigo_str
        ):
            coincidencias.append(producto)

    return coincidencias
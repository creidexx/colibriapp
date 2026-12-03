from sqlalchemy.orm import Session

from consistencia.database import session
from consistencia.models import Producto
from cruds.crud_stock import crear_movimiento
from cruds.crud_producto import (
    crear_producto as crud_crear_producto,
    editar_producto as crud_editar_producto,
    eliminar_producto as crud_eliminar_producto,
    listar_productos as crud_listar_productos,
    obtener_producto as crud_obtener_producto,
)


def _get_db(db_session: Session | None = None) -> Session:
    return db_session if db_session is not None else session


def adaptar_producto_para_vista(producto: Producto) -> dict:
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
        "atributos_json": dict(producto.atributos_json or {}),
        "activo": producto.activo,
    }


def crear_producto_servicio(
    nombre: str,
    precio_venta: float,
    categoria_id: int | None = None,
    marca: str | None = None,
    codigo_barras: str | None = None,
    costo_actual: float | None = None,
    stock_actual: int = 0,
    stock_minimo: int = 1,
    atributos_json=None,
    db_session: Session | None = None,
) -> Producto:
    db = _get_db(db_session)
    if isinstance(stock_actual, bool):
        raise ValueError("El stock inicial debe ser un entero no negativo.")
    try:
        stock_inicial = int(stock_actual)
    except (TypeError, ValueError):
        raise ValueError("El stock inicial debe ser un entero no negativo.")
    if stock_inicial < 0 or (
        not isinstance(stock_actual, str) and stock_actual != stock_inicial
    ):
        raise ValueError("El stock inicial debe ser un entero no negativo.")

    try:
        producto = crud_crear_producto(
            nombre=nombre,
            precio_venta=precio_venta,
            categoria_id=categoria_id,
            marca=marca,
            codigo_barras=codigo_barras,
            costo_actual=costo_actual,
            stock_actual=0,
            stock_minimo=stock_minimo,
            atributos_json=atributos_json,
            db_session=db,
        )
        if stock_inicial:
            crear_movimiento(
                producto_id=int(producto.id),
                tipo="AJUSTE_ENTRADA",
                cantidad=stock_inicial,
                stock_anterior=0,
                stock_nuevo=stock_inicial,
                costo_unitario=costo_actual if costo_actual is not None else 0.0,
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
    nombre: str | None = None,
    precio_venta: float | None = None,
    categoria_id: int | None = None,
    marca: str | None = None,
    codigo_barras: str | None = None,
    stock_minimo: int | None = None,
    nuevos_atributos_json=None,
    reemplazar_atributos: bool = False,
    activo: bool | None = None,
    db_session: Session | None = None,
) -> Producto:
    return crud_editar_producto(
        producto_id=producto_id,
        nombre=nombre,
        precio_venta=precio_venta,
        categoria_id=categoria_id,
        marca=marca,
        codigo_barras=codigo_barras,
        stock_minimo=stock_minimo,
        nuevos_atributos_json=nuevos_atributos_json,
        reemplazar_atributos=reemplazar_atributos,
        activo=activo,
        db_session=_get_db(db_session),
    )


def listar_productos(
    solo_activos: bool = False,
    db_session: Session | None = None,
) -> list[Producto]:
    return crud_listar_productos(solo_activos=solo_activos, db_session=_get_db(db_session))


obtener_productos = listar_productos


def obtener_producto(producto_id: int, db_session: Session | None = None) -> Producto | None:
    return crud_obtener_producto(producto_id, db_session=_get_db(db_session))


def eliminar_producto_servicio(producto_id: int, db_session: Session | None = None) -> bool:
    return crud_eliminar_producto(producto_id, db_session=_get_db(db_session))


def buscar_productos(termino: str | None, db_session: Session | None = None) -> list[Producto]:
    productos = listar_productos(db_session=_get_db(db_session))
    if not termino or not str(termino).strip():
        return productos

    texto = str(termino).strip().lower()
    coincidencias = []
    for producto in productos:
        id_str = str(getattr(producto, "id", "") or "").lower()
        nombre_str = str(getattr(producto, "nombre", "") or "").lower()
        marca_str = str(getattr(producto, "marca", "") or "").lower()
        codigo_str = str(getattr(producto, "codigo_barras", "") or "").lower()

        if (
            texto == id_str
            or texto in nombre_str
            or texto in marca_str
            or texto in codigo_str
        ):
            coincidencias.append(producto)

    return coincidencias
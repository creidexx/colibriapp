from sqlalchemy import func

from consistencia.database import session
from consistencia.models import Entrada, Producto


def obtener_stock_producto(producto_id, db_session=None):
    db = db_session or session
    stock = (
        db.query(func.coalesce(func.sum(Entrada.cantidad_restante), 0))
        .filter(Entrada.producto_id == producto_id)
        .scalar()
    )
    return int(stock or 0)


def listar_inventario(db_session=None):
    db = db_session or session
    filas = (
        db.query(Producto, func.coalesce(func.sum(Entrada.cantidad_restante), 0))
        .outerjoin(Entrada, Entrada.producto_id == Producto.id)
        .group_by(Producto.id)
        .order_by(Producto.nombre.asc())
        .all()
    )
    return [
        {
            "producto_id": producto.id,
            "nombre": producto.nombre,
            "precio_venta": producto.precio_venta,
            "proveedor_id": producto.proveedor_id,
            "proveedor": producto.proveedor.nombre,
            "stock": int(stock or 0),
        }
        for producto, stock in filas
    ]


def listar_entradas(producto_id=None, db_session=None):
    db = db_session or session
    consulta = db.query(Entrada).order_by(Entrada.fecha.desc(), Entrada.id.desc())
    if producto_id is not None:
        consulta = consulta.filter(Entrada.producto_id == producto_id)
    return consulta.all()

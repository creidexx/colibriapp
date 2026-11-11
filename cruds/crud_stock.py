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


def listar_entradas_extra(db_session=None):
    db = db_session or session
    return (
        db.query(Entrada, Producto)
        .join(Producto, Entrada.producto_id == Producto.id)
        .filter(Entrada.tipo.in_(("inventario_inicial", "entrada_extra")))
        .order_by(Entrada.fecha.desc(), Entrada.id.desc())
        .all()
    )


def crear_entrada_extra(producto_id, cantidad, tipo, motivo=None, db_session=None):
    db = db_session or session
    try:
        producto = db.get(Producto, producto_id)
        if producto is None:
            raise ValueError(f"El producto {producto_id} no existe.")

        entrada = Entrada(
            producto_id=producto_id,
            cantidad_ingresada=cantidad,
            cantidad_restante=cantidad,
            tipo=tipo,
            motivo=motivo,
        )
        db.add(entrada)
        db.commit()
        return entrada
    except Exception:
        db.rollback()
        raise


def obtener_detalle_inventario(producto_id, db_session=None):
    db = db_session or session
    producto = db.get(Producto, producto_id)
    if producto is None:
        raise ValueError(f"El producto {producto_id} no existe.")

    entradas = listar_entradas(producto_id, db_session=db)
    return {
        "producto_id": producto.id,
        "nombre": producto.nombre,
        "precio_venta": producto.precio_venta,
        "proveedor_id": producto.proveedor_id,
        "proveedor": producto.proveedor.nombre,
        "stock": obtener_stock_producto(producto.id, db_session=db),
        "entradas": [
            {
                "entrada_id": entrada.id,
                "fecha": entrada.fecha,
                "cantidad_ingresada": entrada.cantidad_ingresada,
                "cantidad_restante": entrada.cantidad_restante,
                "tipo": entrada.tipo,
                "motivo": entrada.motivo,
            }
            for entrada in entradas
        ],
    }

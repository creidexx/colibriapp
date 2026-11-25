import datetime

from consistencia.database import session
from consistencia.models import (
    Cliente,
    MovimientoInventario,
    Producto,
    Venta,
    VentaDetalle,
)


def crear_venta(cliente_id, detalles, db_session=None):
    db = db_session or session
    try:
        if cliente_id is not None and db.get(Cliente, cliente_id) is None:
            raise ValueError("El cliente seleccionado no existe.")
        if not detalles:
            raise ValueError("La venta debe contener al menos un producto.")

        venta = Venta(cliente_id=cliente_id, total=0.0)
        db.add(venta)
        db.flush()
        total = 0.0

        for detalle in detalles:
            producto = db.get(Producto, detalle["producto_id"])
            if producto is None:
                raise ValueError(f"El producto {detalle['producto_id']} no existe.")

            cantidad = detalle["cantidad"]
            precio = detalle["precio_unitario"]
            disponible = int(producto.stock_actual or 0)
            if disponible < cantidad:
                raise ValueError(
                    f"Stock insuficiente para {producto.nombre}: "
                    f"disponible {disponible}, solicitado {cantidad}."
                )

            producto.stock_actual -= cantidad
            subtotal = round(cantidad * precio, 2)
            total += subtotal
            venta_detalle = VentaDetalle(
                venta_id=venta.id,
                producto_id=producto.id,
                cantidad_vendida=cantidad,
                precio_unitario=precio,
                subtotal=subtotal,
            )
            db.add(venta_detalle)
            db.flush()
            db.add(MovimientoInventario(
                producto_id=producto.id,
                tipo="VENTA",
                cantidad=-cantidad,
                costo_unitario=producto.costo_actual,
                stock_anterior=disponible,
                stock_nuevo=int(producto.stock_actual or 0),
                referencia_origen=(
                    f"VENTA:{venta.id}:DETALLE:{venta_detalle.id}"
                ),
                fecha=venta.fecha,
            ))

        venta.total = round(total, 2)
        db.flush()
        return venta
    except Exception:
        raise


def anular_venta(id_venta, db_session=None):
    db = db_session or session
    venta = db.get(Venta, id_venta)
    if venta is None:
        raise ValueError(f"La venta {id_venta} no existe.")
    if venta.anulada:
        raise ValueError(f"La venta {id_venta} ya fue anulada.")

    for detalle in venta.detalles:
        producto = db.get(Producto, detalle.producto_id)
        if producto is None:
            raise ValueError(
                f"El producto {detalle.producto_id} de la venta ya no existe."
            )
        stock_anterior = int(producto.stock_actual or 0)
        cantidad = int(detalle.cantidad_vendida)
        producto.stock_actual = stock_anterior + cantidad
        db.add(MovimientoInventario(
            producto_id=producto.id,
            tipo="ANULACION_VENTA",
            cantidad=cantidad,
            costo_unitario=producto.costo_actual,
            stock_anterior=stock_anterior,
            stock_nuevo=int(producto.stock_actual or 0),
            referencia_origen=(
                f"ANULACION_VENTA:{venta.id}:DETALLE:{detalle.id}"
            ),
            fecha=datetime.datetime.now(datetime.timezone.utc),
            motivo=f"Anulación de venta #{venta.id}",
        ))

    venta.anulada = True
    db.flush()
    return venta


def listar_ventas(db_session=None):
    db = db_session or session
    return db.query(Venta).order_by(Venta.fecha.desc(), Venta.id.desc()).all()


def obtener_venta_por_id(id_venta, db_session=None):
    db = db_session or session
    return db.get(Venta, id_venta)


def listar_ventas_por_producto(producto_id, db_session=None):
    db = db_session or session
    return (
        db.query(VentaDetalle, Venta)
        .join(Venta, VentaDetalle.venta_id == Venta.id)
        .filter(VentaDetalle.producto_id == producto_id)
        .order_by(Venta.fecha.desc(), Venta.id.desc(), VentaDetalle.id.desc())
        .all()
    )

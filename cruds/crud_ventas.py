from consistencia.database import session
from consistencia.models import Cliente, Entrada, Producto, Venta, VentaDetalle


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
            lotes = (
                db.query(Entrada)
                .filter(Entrada.producto_id == producto.id, Entrada.cantidad_restante > 0)
                .order_by(Entrada.fecha.asc(), Entrada.id.asc())
                .all()
            )
            disponible = sum(lote.cantidad_restante for lote in lotes)
            if disponible < cantidad:
                raise ValueError(
                    f"Stock insuficiente para {producto.nombre}: "
                    f"disponible {disponible}, solicitado {cantidad}."
                )

            por_descontar = cantidad
            for lote in lotes:
                descuento = min(lote.cantidad_restante, por_descontar)
                lote.cantidad_restante -= descuento
                por_descontar -= descuento
                if por_descontar == 0:
                    break

            subtotal = round(cantidad * precio, 2)
            total += subtotal
            db.add(VentaDetalle(
                venta_id=venta.id,
                producto_id=producto.id,
                cantidad_vendida=cantidad,
                precio_unitario=precio,
                subtotal=subtotal,
            ))

        venta.total = round(total, 2)
        db.commit()
        return venta
    except Exception:
        db.rollback()
        raise


def listar_ventas(db_session=None):
    db = db_session or session
    return db.query(Venta).order_by(Venta.fecha.desc(), Venta.id.desc()).all()


def obtener_venta_por_id(id_venta, db_session=None):
    db = db_session or session
    return db.get(Venta, id_venta)

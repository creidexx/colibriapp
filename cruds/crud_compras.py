from sqlalchemy import func, or_

from consistencia.database import session
from consistencia.models import Compra, CompraDetalle, Entrada, Producto, Proveedor


def crear_compra(
    proveedor_id,
    detalles,
    db_session=None,
    fecha=None,
    referencia=None,
    observaciones=None,
):
    db = db_session or session
    try:
        proveedor = db.get(Proveedor, proveedor_id)
        if proveedor is None:
            raise ValueError("El proveedor seleccionado no existe.")
        if not detalles:
            raise ValueError("La compra debe contener al menos un producto.")

        compra = Compra(
            proveedor_id=proveedor_id,
            fecha=fecha,
            referencia=referencia,
            observaciones=observaciones,
            total=0.0,
        )
        db.add(compra)
        db.flush()
        total = 0.0

        for detalle in detalles:
            producto = db.get(Producto, detalle["producto_id"])
            if producto is None:
                raise ValueError(f"El producto {detalle['producto_id']} no existe.")
            if producto.proveedor_id != proveedor_id:
                raise ValueError(
                    f"El producto {producto.nombre} no pertenece al proveedor seleccionado."
                )

            cantidad = detalle["cantidad"]
            costo = detalle["costo_unitario"]
            subtotal = round(cantidad * costo, 2)
            total += subtotal
            db.add(CompraDetalle(
                compra_id=compra.id,
                producto_id=producto.id,
                codigo_campana_proveedor=detalle.get("codigo_campana_proveedor"),
                cantidad=cantidad,
                costo_unitario=costo,
                subtotal=subtotal,
            ))
            db.add(Entrada(
                producto_id=producto.id,
                compra_id=compra.id,
                cantidad_ingresada=cantidad,
                cantidad_restante=0,
                costo_unitario=costo,
                fecha=compra.fecha,
                tipo="compra",
            ))
            producto.stock_actual += cantidad
            producto.precio_compra = costo

        compra.total = round(total, 2)
        db.commit()
        return compra
    except Exception:
        db.rollback()
        raise


def listar_compras(
    db_session=None,
    fecha_desde=None,
    fecha_hasta=None,
    proveedor_id=None,
    termino=None,
):
    db = db_session or session
    consulta = db.query(Compra).join(Proveedor)
    if fecha_desde is not None:
        consulta = consulta.filter(Compra.fecha >= fecha_desde)
    if fecha_hasta is not None:
        consulta = consulta.filter(Compra.fecha <= fecha_hasta)
    if proveedor_id is not None:
        consulta = consulta.filter(Compra.proveedor_id == proveedor_id)
    termino = str(termino or "").strip().casefold()
    if termino:
        patron = f"%{termino}%"
        consulta = (
            consulta.outerjoin(CompraDetalle)
            .outerjoin(Producto)
            .filter(
                or_(
                    func.lower(Proveedor.nombre).like(patron),
                    func.lower(func.coalesce(Compra.referencia, "")).like(patron),
                    func.lower(func.coalesce(Producto.nombre, "")).like(patron),
                    func.lower(
                        func.coalesce(CompraDetalle.codigo_campana_proveedor, "")
                    ).like(patron),
                )
            )
            .distinct()
        )
    return consulta.order_by(Compra.fecha.desc(), Compra.id.desc()).all()


def obtener_compra_por_id(id_compra, db_session=None):
    db = db_session or session
    return db.get(Compra, id_compra)


def listar_productos_para_compra(proveedor_id, db_session=None):
    db = db_session or session
    consulta = db.query(Producto)
    if proveedor_id is not None:
        consulta = consulta.filter(Producto.proveedor_id == proveedor_id)
    return consulta.order_by(Producto.nombre.asc(), Producto.id.asc()).all()


def listar_compras_por_producto(producto_id, db_session=None):
    db = db_session or session
    return (
        db.query(CompraDetalle, Compra)
        .join(Compra, CompraDetalle.compra_id == Compra.id)
        .filter(CompraDetalle.producto_id == producto_id)
        .order_by(Compra.fecha.desc(), Compra.id.desc(), CompraDetalle.id.desc())
        .all()
    )

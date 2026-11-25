from sqlalchemy import func, or_

from consistencia.database import session
from consistencia.models import (
    Compra,
    CompraDetalle,
    MovimientoInventario,
    Producto,
    Proveedor,
)


def crear_compra(
    proveedor_id,
    detalles,
    db_session=None,
    fecha=None,
    referencia_campana=None,
    observaciones=None,
    proveedor_nombre=None,
):
    db = db_session or session
    proveedor = db.get(Proveedor, proveedor_id) if proveedor_id is not None else None
    if proveedor_id is not None and proveedor is None:
        raise ValueError("El proveedor seleccionado no existe.")
    if not detalles:
        raise ValueError("La compra debe contener al menos un producto.")

    compra = Compra(
        proveedor_id=proveedor_id,
        proveedor_nombre=(
            (proveedor_nombre or "").strip()
            or (proveedor.nombre if proveedor else None)
        ),
        fecha=fecha,
        referencia_campana=referencia_campana,
        observaciones=observaciones,
        total_pagado=0.0,
    )
    db.add(compra)
    db.flush()
    total = 0.0

    for detalle in detalles:
        producto = db.get(Producto, detalle["producto_id"])
        if producto is None:
            raise ValueError(f"El producto {detalle['producto_id']} no existe.")
        if proveedor_id is not None and producto.proveedor_id != proveedor_id:
            raise ValueError(
                f"El producto {producto.nombre} no pertenece al proveedor seleccionado."
            )

        cantidad = detalle["cantidad"]
        costo = detalle["costo_unitario"]
        subtotal = round(cantidad * costo, 2)
        total += subtotal
        compra_detalle = CompraDetalle(
            compra_id=compra.id,
            producto_id=producto.id,
            codigo_campana_proveedor=detalle.get("codigo_campana_proveedor"),
            cantidad=cantidad,
            costo_unitario=costo,
            subtotal=subtotal,
        )
        db.add(compra_detalle)
        db.flush()

        stock_anterior = int(producto.stock_actual or 0)
        stock_nuevo = stock_anterior + cantidad
        unidades_previas = max(stock_anterior, 0)
        if unidades_previas and producto.costo_actual is not None:
            costo_actual = (
                (unidades_previas * producto.costo_actual + cantidad * costo)
                / (unidades_previas + cantidad)
            )
        else:
            costo_actual = costo
        producto.stock_actual = stock_nuevo
        producto.costo_actual = round(costo_actual, 2)
        db.add(MovimientoInventario(
            producto_id=producto.id,
            tipo="COMPRA",
            cantidad=cantidad,
            costo_unitario=costo,
            stock_anterior=stock_anterior,
            stock_nuevo=stock_nuevo,
            referencia_origen=(
                f"COMPRA:{compra.id}:DETALLE:{compra_detalle.id}"
            ),
            fecha=compra.fecha,
        ))

    compra.total_pagado = round(total, 2)
    db.flush()
    return compra

def listar_compras(
    db_session=None,
    fecha_desde=None,
    fecha_hasta=None,
    proveedor_id=None,
    termino=None,
):
    db = db_session or session
    consulta = db.query(Compra).outerjoin(Proveedor)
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
                    func.lower(
                        func.coalesce(Compra.referencia_campana, "")
                    ).like(patron),
                    func.lower(
                        func.coalesce(Compra.proveedor_nombre, "")
                    ).like(patron),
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

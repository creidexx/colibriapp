from consistencia.database import session
from consistencia.models import MovimientoInventario, Producto


def obtener_stock_producto(producto_id, db_session=None):
    db = db_session or session
    producto = db.get(Producto, producto_id)
    return int(producto.stock_actual or 0) if producto else 0


def listar_inventario(db_session=None):
    db = db_session or session
    productos = db.query(Producto).order_by(Producto.nombre.asc()).all()
    return [
        {
            "producto_id": producto.id,
            "nombre": producto.nombre,
            "precio_venta": producto.precio_venta,
            "proveedor": producto.proveedor.nombre,
            "stock": int(producto.stock_actual or 0),
        }
        for producto in productos
    ]


def listar_movimientos(db_session=None):
    db = db_session or session
    return [
        {
            "id": movimiento.id,
            "fecha": movimiento.fecha,
            "producto_id": producto.id,
            "producto": producto.nombre,
            "tipo": movimiento.tipo,
            "cantidad": movimiento.cantidad,
            "stock_anterior": movimiento.stock_anterior,
            "stock_nuevo": movimiento.stock_nuevo,
            "documento": movimiento.referencia_origen or "",
            "motivo": movimiento.motivo or "",
        }
        for movimiento, producto in (
            db.query(MovimientoInventario, Producto)
            .join(Producto, MovimientoInventario.producto_id == Producto.id)
            .order_by(
                MovimientoInventario.fecha.desc(),
                MovimientoInventario.id.desc(),
            )
            .all()
        )
    ]


def listar_ajustes_inventario(db_session=None):
    return [
        movimiento
        for movimiento in listar_movimientos(db_session=db_session)
        if movimiento["tipo"] in {"AJUSTE_ENTRADA", "AJUSTE_SALIDA"}
    ]


def crear_entrada_extra(producto_id, cantidad, tipo, motivo=None, db_session=None):
    db = db_session or session
    producto = db.get(Producto, producto_id)
    if producto is None:
        raise ValueError(f"El producto {producto_id} no existe.")

    stock_anterior = int(producto.stock_actual or 0)
    producto.stock_actual = stock_anterior + cantidad
    movimiento = MovimientoInventario(
        producto_id=producto_id,
        tipo="AJUSTE_ENTRADA",
        cantidad=cantidad,
        costo_unitario=producto.costo_actual,
        stock_anterior=stock_anterior,
        stock_nuevo=int(producto.stock_actual),
        motivo=motivo or tipo,
    )
    db.add(movimiento)
    db.flush()
    return movimiento


def crear_salida_extra(producto_id, cantidad, motivo, db_session=None):
    db = db_session or session
    producto = db.get(Producto, producto_id)
    if producto is None:
        raise ValueError(f"El producto {producto_id} no existe.")

    disponible = int(producto.stock_actual or 0)
    if disponible < cantidad:
        raise ValueError(
            f"Stock insuficiente para {producto.nombre}: "
            f"disponible {disponible}, solicitado {cantidad}."
        )

    producto.stock_actual = disponible - cantidad
    movimiento = MovimientoInventario(
        producto_id=producto_id,
        tipo="AJUSTE_SALIDA",
        cantidad=-cantidad,
        costo_unitario=producto.costo_actual,
        stock_anterior=disponible,
        stock_nuevo=int(producto.stock_actual),
        motivo=motivo,
    )
    db.add(movimiento)
    db.flush()
    return movimiento


def obtener_detalle_inventario(producto_id, db_session=None):
    db = db_session or session
    producto = db.get(Producto, producto_id)
    if producto is None:
        raise ValueError(f"El producto {producto_id} no existe.")

    movimientos = [
        movimiento
        for movimiento in listar_movimientos(db_session=db)
        if movimiento["producto_id"] == producto.id
    ]
    return {
        "producto_id": producto.id,
        "nombre": producto.nombre,
        "precio_venta": producto.precio_venta,
        "proveedor_id": producto.proveedor_id,
        "proveedor": producto.proveedor.nombre if producto.proveedor else "",
        "stock": obtener_stock_producto(producto.id, db_session=db),
        "movimientos": [
            {
                "id": movimiento["id"],
                "fecha": movimiento["fecha"],
                "tipo": movimiento["tipo"],
                "cantidad": movimiento["cantidad"],
                "documento": movimiento["documento"],
                "motivo": movimiento["motivo"],
            }
            for movimiento in movimientos
        ],
    }

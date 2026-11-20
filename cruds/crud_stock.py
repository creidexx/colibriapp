from datetime import timezone

from consistencia.database import session
from consistencia.models import Entrada, Producto, Venta, VentaDetalle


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


def listar_entradas(producto_id=None, db_session=None):
    db = db_session or session
    consulta = db.query(Entrada).order_by(Entrada.fecha.desc(), Entrada.id.desc())
    if producto_id is not None:
        consulta = consulta.filter(Entrada.producto_id == producto_id)
    return consulta.all()


def listar_movimientos(db_session=None):
    db = db_session or session
    movimientos = []

    entradas = (
        db.query(Entrada, Producto)
        .join(Producto, Entrada.producto_id == Producto.id)
        .all()
    )
    for entrada, producto in entradas:
        es_salida = entrada.tipo == "salida_extra"
        movimientos.append({
            "id": f"entrada-{entrada.id}",
            "fecha": entrada.fecha,
            "producto_id": producto.id,
            "producto": producto.nombre,
            "tipo": entrada.tipo,
            "cantidad": -entrada.cantidad_ingresada if es_salida else entrada.cantidad_ingresada,
            "documento": (
                f"Compra #{entrada.compra_id}"
                if entrada.compra_id is not None
                else f"Movimiento #{entrada.id}"
            ),
            "motivo": entrada.motivo or "",
        })

    ventas = (
        db.query(VentaDetalle, Venta, Producto)
        .join(Venta, VentaDetalle.venta_id == Venta.id)
        .join(Producto, VentaDetalle.producto_id == Producto.id)
        .all()
    )
    for detalle, venta, producto in ventas:
        movimientos.append({
            "id": f"venta-{detalle.id}",
            "fecha": venta.fecha,
            "producto_id": producto.id,
            "producto": producto.nombre,
            "tipo": "venta",
            "cantidad": -detalle.cantidad_vendida,
            "documento": f"Venta #{venta.id}",
            "motivo": "",
        })

    def clave_orden(movimiento):
        fecha = movimiento["fecha"]
        if fecha is None:
            instante = float("-inf")
        else:
            if fecha.tzinfo is None:
                fecha = fecha.replace(tzinfo=timezone.utc)
            instante = fecha.timestamp()
        return instante, movimiento["id"]

    movimientos.sort(key=clave_orden, reverse=True)
    return movimientos


def listar_entradas_extra(db_session=None):
    db = db_session or session
    return (
        db.query(Entrada, Producto)
        .join(Producto, Entrada.producto_id == Producto.id)
        .filter(
            Entrada.tipo.in_(
                ("inventario_inicial", "entrada_extra", "salida_extra")
            )
        )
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
            cantidad_restante=0,
            tipo=tipo,
            motivo=motivo,
        )
        producto.stock_actual += cantidad
        db.add(entrada)
        db.commit()
        return entrada
    except Exception:
        db.rollback()
        raise


def crear_salida_extra(producto_id, cantidad, motivo, db_session=None):
    db = db_session or session
    try:
        producto = db.get(Producto, producto_id)
        if producto is None:
            raise ValueError(f"El producto {producto_id} no existe.")

        disponible = int(producto.stock_actual or 0)
        if disponible < cantidad:
            raise ValueError(
                f"Stock insuficiente para {producto.nombre}: "
                f"disponible {disponible}, solicitado {cantidad}."
            )

        producto.stock_actual -= cantidad
        movimiento = Entrada(
            producto_id=producto_id,
            cantidad_ingresada=cantidad,
            cantidad_restante=0,
            tipo="salida_extra",
            motivo=motivo,
        )
        db.add(movimiento)
        db.commit()
        return movimiento
    except Exception:
        db.rollback()
        raise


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
        "proveedor": producto.proveedor.nombre,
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

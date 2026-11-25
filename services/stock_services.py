from cruds.crud_stock import (
    crear_entrada_extra,
    crear_salida_extra,
    listar_ajustes_inventario,
    listar_inventario,
    listar_movimientos,
    obtener_detalle_inventario,
    obtener_stock_producto,
)
from consistencia.database import session

TIPOS_ENTRADA_EXTRA = {"inventario_inicial", "entrada_extra"}


def _entero_positivo(valor, campo, mensaje_no_positivo):
    texto = str(valor).strip()
    try:
        numero = int(texto)
    except (TypeError, ValueError):
        raise ValueError(f"{campo} debe ser un entero válido.")
    if numero <= 0 or texto != str(numero):
        raise ValueError(mensaje_no_positivo)
    return numero


def obtener_inventario(db_session=None):
    return listar_inventario(db_session=db_session)


def obtener_stock(id_producto, db_session=None):
    try:
        producto_id = int(id_producto)
    except (TypeError, ValueError):
        raise ValueError("El ID de producto debe ser un entero v\u00e1lido.")
    if producto_id <= 0:
        raise ValueError("El ID de producto debe ser mayor que cero.")
    return obtener_stock_producto(producto_id, db_session=db_session)


def obtener_entradas(id_producto=None, db_session=None):
    movimientos = obtener_movimientos(db_session=db_session)
    if id_producto is None:
        return movimientos
    try:
        producto_id = int(id_producto)
    except (TypeError, ValueError):
        raise ValueError("El ID de producto debe ser un entero válido.")
    return [
        movimiento
        for movimiento in movimientos
        if movimiento["producto_id"] == producto_id
    ]


def obtener_movimientos(db_session=None):
    return listar_movimientos(db_session=db_session)


def obtener_detalle(id_producto, db_session=None):
    try:
        producto_id = int(id_producto)
    except (TypeError, ValueError):
        raise ValueError("El ID de producto debe ser un entero válido.")
    if producto_id <= 0:
        raise ValueError("El ID de producto debe ser mayor que cero.")
    return obtener_detalle_inventario(producto_id, db_session=db_session)


def obtener_entradas_extra(db_session=None):
    return listar_ajustes_inventario(db_session=db_session)


def registrar_entrada_extra(producto_id, cantidad, tipo, motivo="", db_session=None):
    producto_id_entero = _entero_positivo(
        producto_id,
        "El ID de producto",
        "El ID de producto debe ser mayor que cero.",
    )
    cantidad_entera = _entero_positivo(
        cantidad,
        "La cantidad",
        "La cantidad debe ser un entero mayor que cero.",
    )

    if tipo not in TIPOS_ENTRADA_EXTRA:
        raise ValueError("Selecciona un tipo de entrada válido.")

    motivo = (motivo or "").strip() or None
    db = db_session or session
    try:
        movimiento = crear_entrada_extra(
            producto_id_entero,
            cantidad_entera,
            tipo,
            motivo=motivo,
            db_session=db,
        )
        db.commit()
        return movimiento
    except Exception:
        db.rollback()
        raise


def registrar_salida_extra(producto_id, cantidad, motivo, db_session=None):
    producto_id_entero = _entero_positivo(
        producto_id,
        "El ID de producto",
        "El ID de producto debe ser mayor que cero.",
    )
    cantidad_entera = _entero_positivo(
        cantidad,
        "La cantidad",
        "La cantidad debe ser un entero mayor que cero.",
    )
    motivo = str(motivo or "").strip()
    if not motivo:
        raise ValueError("Indica el motivo de la salida de inventario.")
    db = db_session or session
    try:
        movimiento = crear_salida_extra(
            producto_id_entero,
            cantidad_entera,
            motivo,
            db_session=db,
        )
        db.commit()
        return movimiento
    except Exception:
        db.rollback()
        raise

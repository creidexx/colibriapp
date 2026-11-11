from cruds.crud_stock import (
    crear_entrada_extra,
    listar_entradas_extra,
    listar_entradas,
    listar_inventario,
    obtener_detalle_inventario,
    obtener_stock_producto,
)

TIPOS_ENTRADA_EXTRA = {"inventario_inicial", "entrada_extra"}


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
    return listar_entradas(id_producto, db_session=db_session)


def obtener_detalle(id_producto, db_session=None):
    try:
        producto_id = int(id_producto)
    except (TypeError, ValueError):
        raise ValueError("El ID de producto debe ser un entero válido.")
    if producto_id <= 0:
        raise ValueError("El ID de producto debe ser mayor que cero.")
    return obtener_detalle_inventario(producto_id, db_session=db_session)


def obtener_entradas_extra(db_session=None):
    return listar_entradas_extra(db_session=db_session)


def registrar_entrada_extra(producto_id, cantidad, tipo, motivo="", db_session=None):
    producto_id_texto = str(producto_id).strip()
    try:
        producto_id_entero = int(producto_id_texto)
    except (TypeError, ValueError):
        raise ValueError("El ID de producto debe ser un entero válido.")
    if producto_id_entero <= 0 or producto_id_texto != str(producto_id_entero):
        raise ValueError("El ID de producto debe ser mayor que cero.")

    cantidad_texto = str(cantidad).strip()
    try:
        cantidad_entera = int(cantidad_texto)
    except (TypeError, ValueError):
        raise ValueError("La cantidad debe ser un entero válido.")
    if cantidad_entera <= 0 or cantidad_texto != str(cantidad_entera):
        raise ValueError("La cantidad debe ser un entero mayor que cero.")

    if tipo not in TIPOS_ENTRADA_EXTRA:
        raise ValueError("Selecciona un tipo de entrada válido.")

    motivo = (motivo or "").strip() or None
    return crear_entrada_extra(
        producto_id_entero,
        cantidad_entera,
        tipo,
        motivo=motivo,
        db_session=db_session,
    )

from cruds.crud_stock import listar_entradas, listar_inventario, obtener_stock_producto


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

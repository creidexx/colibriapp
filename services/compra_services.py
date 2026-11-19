import math

from cruds.crud_compras import crear_compra, listar_compras, obtener_compra_por_id


def _entero_positivo(valor, campo):
    try:
        numero = int(valor)
    except (TypeError, ValueError):
        raise ValueError(f"{campo} debe ser un número entero válido.")
    if numero <= 0 or str(valor).strip() != str(numero):
        raise ValueError(f"{campo} debe ser un número entero mayor que cero.")
    return numero


def _dinero_no_negativo(valor, campo):
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        raise ValueError(f"{campo} debe ser un número válido.")
    if not math.isfinite(numero) or numero < 0:
        raise ValueError(f"{campo} debe ser un número no negativo.")
    return round(numero, 2)


def registrar_compra(proveedor_id, detalles, db_session=None):
    if proveedor_id in (None, ""):
        raise ValueError("Debe seleccionar un proveedor válido.")
    proveedor_id = _entero_positivo(proveedor_id, "El proveedor")
    if not detalles:
        raise ValueError("La compra debe contener al menos un producto.")

    detalles_validados = []
    for detalle in detalles:
        if not isinstance(detalle, dict):
            raise ValueError("Cada detalle de compra debe ser un diccionario.")
        detalles_validados.append({
            "producto_id": _entero_positivo(detalle.get("producto_id"), "El producto"),
            "cantidad": _entero_positivo(detalle.get("cantidad"), "La cantidad"),
            "costo_unitario": _dinero_no_negativo(
                detalle.get("costo_unitario"), "El costo unitario"
            ),
        })
    return crear_compra(proveedor_id, detalles_validados, db_session=db_session)


def obtener_compras(db_session=None):
    return listar_compras(db_session=db_session)


def obtener_compra(id_compra, db_session=None):
    return obtener_compra_por_id(
        _entero_positivo(id_compra, "El ID de compra"),
        db_session=db_session,
    )

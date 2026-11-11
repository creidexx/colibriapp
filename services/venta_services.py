import math

from cruds.crud_ventas import crear_venta, listar_ventas, obtener_venta_por_id


def _entero_positivo(valor, campo):
    try:
        numero = int(valor)
    except (TypeError, ValueError):
        raise ValueError(f"{campo} debe ser un número entero válido.")
    if numero <= 0 or str(valor).strip() != str(numero):
        raise ValueError(f"{campo} debe ser un número entero mayor que cero.")
    return numero


def _precio_valido(valor):
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        raise ValueError("El precio unitario debe ser un número válido.")
    if not math.isfinite(numero) or numero < 0:
        raise ValueError("El precio unitario debe ser un número no negativo.")
    return round(numero, 2)


def registrar_venta(cliente_id, detalles, db_session=None):
    if cliente_id in (None, ""):
        cliente_id = None
    else:
        cliente_id = _entero_positivo(cliente_id, "El cliente")
    if not detalles:
        raise ValueError("La venta debe contener al menos un producto.")

    detalles_validados = []
    for detalle in detalles:
        if not isinstance(detalle, dict):
            raise ValueError("Cada detalle de venta debe ser un diccionario.")
        detalles_validados.append({
            "producto_id": _entero_positivo(detalle.get("producto_id"), "El producto"),
            "cantidad": _entero_positivo(detalle.get("cantidad"), "La cantidad"),
            "precio_unitario": _precio_valido(detalle.get("precio_unitario")),
        })
    return crear_venta(cliente_id, detalles_validados, db_session=db_session)


def obtener_ventas():
    return listar_ventas()


def obtener_venta(id_venta):
    return obtener_venta_por_id(_entero_positivo(id_venta, "El ID de venta"))

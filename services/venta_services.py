import math

from consistencia.database import session
from consistencia.models import Producto
from cruds.crud_producto import listar_productos
from cruds.crud_ventas import (
    anular_venta as crud_anular_venta,
    crear_venta,
    listar_ventas,
    listar_ventas_por_producto,
    obtener_venta_por_id,
)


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
    db = db_session or session
    try:
        venta = crear_venta(cliente_id, detalles_validados, db_session=db)
        db.commit()
        return venta
    except Exception:
        db.rollback()
        raise


def anular_venta(id_venta, db_session=None):
    venta_id = _entero_positivo(id_venta, "El ID de venta")
    db = db_session or session
    try:
        venta = crud_anular_venta(venta_id, db_session=db)
        db.commit()
        return venta
    except Exception:
        db.rollback()
        raise


def obtener_ventas():
    return listar_ventas()


def obtener_venta(id_venta):
    return obtener_venta_por_id(_entero_positivo(id_venta, "El ID de venta"))


def buscar_productos_venta(termino="", db_session=None):
    texto = str(termino or "").strip().casefold()
    if " - " in texto:
        texto = texto.split(" - ", 1)[1]
    productos = listar_productos(db_session=db_session)
    resultados = []
    for producto in productos:
        atributos = producto.atributos_json
        valores = [
            producto.id,
            producto.nombre,
            producto.marca,
            producto.proveedor.nombre if producto.proveedor else "",
        ]
        if isinstance(atributos, dict):
            valores.extend(atributos.keys())
            valores.extend(atributos.values())
        if texto and not any(
            texto in str(valor or "").casefold() for valor in valores
        ):
            continue
        resultados.append({
            "id": producto.id,
            "nombre": producto.nombre,
            "marca": producto.marca or "",
        })
    return resultados


def obtener_historial_ventas_producto(producto_id, db_session=None):
    producto_id = _entero_positivo(producto_id, "El producto")
    db = db_session or session
    producto = db.get(Producto, producto_id)
    if producto is None:
        raise ValueError(f"El producto {producto_id} no existe.")

    historial = listar_ventas_por_producto(producto_id, db_session=db)
    return [
        {
            "venta_id": venta.id,
            "fecha": venta.fecha.isoformat() if venta.fecha else "",
            "cliente": venta.cliente.nombre if venta.cliente else "Venta mostrador",
            "producto_id": detalle.producto_id,
            "producto": detalle.producto.nombre,
            "cantidad": detalle.cantidad_vendida,
            "precio_unitario": float(detalle.precio_unitario),
            "subtotal": float(detalle.subtotal),
        }
        for detalle, venta in historial
    ]

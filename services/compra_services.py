import math
from datetime import date, datetime, time, timezone

from consistencia.database import session
from consistencia.models import Producto
from cruds.crud_compras import (
    crear_compra,
    listar_compras,
    listar_compras_por_producto,
    listar_productos_para_compra,
    obtener_compra_por_id,
)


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


def _fecha(valor, campo, fin_dia=False):
    if valor in (None, ""):
        return None
    if isinstance(valor, datetime):
        fecha = valor
    elif isinstance(valor, date):
        fecha = datetime.combine(
            valor,
            time.max if fin_dia else time.min,
            tzinfo=timezone.utc,
        )
    else:
        texto = str(valor).strip()
        if len(texto) == 10:
            try:
                fecha_dia = date.fromisoformat(texto)
            except ValueError:
                raise ValueError(f"{campo} debe tener formato AAAA-MM-DD.")
            fecha = datetime.combine(
                fecha_dia,
                time.max if fin_dia else time.min,
                tzinfo=timezone.utc,
            )
        else:
            try:
                fecha = datetime.fromisoformat(texto)
            except ValueError:
                raise ValueError(f"{campo} debe tener formato AAAA-MM-DD.")
    if fecha.tzinfo is None:
        fecha = fecha.replace(tzinfo=timezone.utc)
    return fecha


def _texto_opcional(valor):
    return str(valor or "").strip() or None


def _serializar_detalle(detalle):
    return {
        "id": detalle.id,
        "producto_id": detalle.producto_id,
        "producto": detalle.producto.nombre,
        "codigo_campana_proveedor": detalle.codigo_campana_proveedor or "",
        "cantidad": detalle.cantidad,
        "costo_unitario": float(detalle.costo_unitario),
        "subtotal": float(detalle.subtotal),
    }


def _serializar_compra(compra, incluir_detalles=False):
    detalles = [_serializar_detalle(detalle) for detalle in compra.detalles]
    resultado = {
        "id": compra.id,
        "fecha": compra.fecha.isoformat() if compra.fecha else "",
        "proveedor_id": compra.proveedor_id,
        "proveedor": (
            compra.proveedor.nombre
            if compra.proveedor
            else compra.proveedor_nombre or ""
        ),
        "proveedor_nombre": compra.proveedor_nombre or "",
        "referencia_campana": compra.referencia_campana or "",
        "observaciones": compra.observaciones or "",
        "total_pagado": float(compra.total_pagado or 0),
        "cantidad_items": len(detalles),
        "cantidad_unidades": sum(detalle["cantidad"] for detalle in detalles),
    }
    if incluir_detalles:
        resultado["detalles"] = detalles
    return resultado


def registrar_compra(
    proveedor_id,
    detalles,
    db_session=None,
    fecha=None,
    referencia_campana=None,
    observaciones=None,
    proveedor_nombre=None,
):
    proveedor_id = (
        _entero_positivo(proveedor_id, "El proveedor")
        if proveedor_id not in (None, "")
        else None
    )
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
            "codigo_campana_proveedor": _texto_opcional(
                detalle.get("codigo_campana_proveedor")
            ),
        })

    fecha_compra = _fecha(fecha, "La fecha de compra") or datetime.now(timezone.utc)
    db = db_session or session
    try:
        compra = crear_compra(
            proveedor_id,
            detalles_validados,
            fecha=fecha_compra,
            referencia_campana=_texto_opcional(referencia_campana),
            observaciones=_texto_opcional(observaciones),
            proveedor_nombre=_texto_opcional(proveedor_nombre),
            db_session=db,
        )
        db.commit()
        return compra
    except Exception:
        db.rollback()
        raise


def obtener_compras(
    db_session=None,
    fecha_desde=None,
    fecha_hasta=None,
    proveedor_id=None,
    termino=None,
):
    desde = _fecha(fecha_desde, "La fecha inicial")
    hasta = _fecha(fecha_hasta, "La fecha final", fin_dia=True)
    if desde and hasta and desde > hasta:
        raise ValueError("La fecha inicial no puede ser posterior a la fecha final.")
    proveedor_id = (
        _entero_positivo(proveedor_id, "El proveedor")
        if proveedor_id not in (None, "")
        else None
    )
    compras = listar_compras(
        db_session=db_session,
        fecha_desde=desde,
        fecha_hasta=hasta,
        proveedor_id=proveedor_id,
        termino=_texto_opcional(termino),
    )
    return [_serializar_compra(compra) for compra in compras]


def obtener_compra(id_compra, db_session=None):
    compra = obtener_compra_por_id(
        _entero_positivo(id_compra, "El ID de compra"),
        db_session=db_session,
    )
    return _serializar_compra(compra, incluir_detalles=True) if compra else None


def buscar_productos_compra(proveedor_id, termino="", db_session=None):
    proveedor_id = (
        _entero_positivo(proveedor_id, "El proveedor")
        if proveedor_id not in (None, "")
        else None
    )
    productos = listar_productos_para_compra(proveedor_id, db_session=db_session)
    texto = str(termino or "").strip().casefold()
    if " - " in texto:
        texto = texto.split(" - ", 1)[1]

    def valores_atributos(valor):
        if isinstance(valor, dict):
            for clave, elemento in valor.items():
                yield clave
                yield from valores_atributos(elemento)
        elif isinstance(valor, (list, tuple)):
            for elemento in valor:
                yield from valores_atributos(elemento)
        elif valor is not None:
            yield valor

    resultados = []
    for producto in productos:
        atributos = " ".join(
            str(valor)
            for valor in valores_atributos(producto.atributos_json or {})
        )
        campos = (producto.id, producto.nombre, producto.marca or "", atributos)
        if texto and not any(texto in str(campo).casefold() for campo in campos):
            continue
        resultados.append({
            "id": producto.id,
            "nombre": producto.nombre,
            "marca": producto.marca or "",
            "costo_actual": producto.costo_actual,
        })
    return resultados


def obtener_historial_producto(producto_id, db_session=None):
    producto_id = _entero_positivo(producto_id, "El producto")
    db = db_session or session
    if db.get(Producto, producto_id) is None:
        raise ValueError(f"El producto {producto_id} no existe.")
    historial = listar_compras_por_producto(producto_id, db_session=db)
    return [
        {
            "compra_id": compra.id,
            "fecha": compra.fecha.isoformat() if compra.fecha else "",
            "proveedor": (
                compra.proveedor.nombre
                if compra.proveedor
                else compra.proveedor_nombre or ""
            ),
            "referencia_campana": compra.referencia_campana or "",
            "codigo_campana_proveedor": detalle.codigo_campana_proveedor or "",
            "cantidad": detalle.cantidad,
            "costo_unitario": float(detalle.costo_unitario),
            "subtotal": float(detalle.subtotal),
        }
        for detalle, compra in historial
    ]

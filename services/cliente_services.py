from cruds.crud_cliente import (
    crear_cliente,
    editar_cliente,
    eliminar_cliente as crud_eliminar_cliente,
    listar_clientes,
    listar_ventas_cliente,
    obtener_cliente_por_id,
    obtener_cliente_por_nombre,
)


def _validar_texto(valor, nombre_campo):
    if valor is None:
        raise ValueError(f"El campo {nombre_campo} es obligatorio.")
    valor_limpio = str(valor).strip()
    if not valor_limpio:
        raise ValueError(f"El campo {nombre_campo} es obligatorio.")
    return valor_limpio


def _serializar_cliente(cliente):
    return {
        "id": cliente.id,
        "nombre": cliente.nombre,
        "telefono": cliente.telefono,
    }


def _serializar_venta(venta):
    detalles = [
        {
            "producto_id": detalle.producto_id,
            "producto": detalle.producto.nombre,
            "cantidad": detalle.cantidad_vendida,
            "precio_unitario": float(detalle.precio_unitario),
            "subtotal": float(detalle.subtotal),
        }
        for detalle in venta.detalles
    ]
    return {
        "venta_id": venta.id,
        "fecha": venta.fecha.isoformat() if venta.fecha else None,
        "productos": detalles,
        "total": float(venta.total or 0),
    }


def registrar_cliente(nombre, telefono):
    nombre = _validar_texto(nombre, "nombre")
    telefono = _validar_texto(telefono, "teléfono")
    return _serializar_cliente(crear_cliente(nombre, telefono))


def obtener_clientes():
    return [_serializar_cliente(cliente) for cliente in listar_clientes()]


def obtener_cliente(id_cliente):
    cliente = obtener_cliente_por_id(id_cliente)
    return _serializar_cliente(cliente) if cliente is not None else None


def buscar_cliente_por_nombre(nombre):
    cliente = obtener_cliente_por_nombre(nombre)
    return _serializar_cliente(cliente) if cliente is not None else None


def buscar_clientes(termino):
    termino = str(termino or "").strip().casefold()
    clientes = obtener_clientes()
    if not termino:
        return clientes

    return [
        cliente
        for cliente in clientes
        if any(
            termino in str(valor or "").casefold()
            for valor in (
                cliente["id"],
                cliente["nombre"],
                cliente["telefono"],
            )
        )
    ]


def actualizar_cliente(id_cliente, nombre=None, telefono=None):
    cliente = obtener_cliente_por_id(id_cliente)
    if cliente is None:
        return None

    nombre_nuevo = _validar_texto(nombre, "nombre") if nombre is not None else cliente.nombre
    telefono_nuevo = (
        _validar_texto(telefono, "teléfono")
        if telefono is not None
        else cliente.telefono
    )

    actualizado = editar_cliente(
        id_cliente,
        nuevo_nombre=nombre_nuevo,
        nuevo_telefono=telefono_nuevo,
    )
    return _serializar_cliente(actualizado) if actualizado is not None else None


def historial_compras_cliente(id_cliente):
    if obtener_cliente_por_id(id_cliente) is None:
        raise ValueError(f"El cliente {id_cliente} no existe.")
    return [
        _serializar_venta(venta)
        for venta in listar_ventas_cliente(id_cliente)
    ]


def eliminar_cliente(id_cliente):
    return crud_eliminar_cliente(id_cliente)

import math

from cruds.crud_proveedor import obtener_proveedor_por_id
from cruds.crud_producto import (
    crear_producto,
    editar_producto,
    eliminar_producto as crud_eliminar_producto,
    listar_productos,
    obtener_producto_por_id,
    obtener_producto_por_nombre,
    obtener_productos_por_proveedor,
)


def _validar_texto(valor, nombre_campo):
    if valor is None:
        raise ValueError(f"El campo {nombre_campo} es obligatorio.")
    valor_limpio = str(valor).strip()
    if not valor_limpio:
        raise ValueError(f"El campo {nombre_campo} es obligatorio.")
    return valor_limpio


def registrar_producto(
    nombre,
    precio_venta=None,
    proveedor_id=None,
    marca=None,
    categoria_id=None,
    atributos_json=None,
    costo_actual=None,
):
    nombre = _validar_texto(nombre, "nombre")
    if proveedor_id in (None, ""):
        raise ValueError("Debe seleccionar un proveedor válido.")

    try:
        proveedor_id = int(proveedor_id)
    except (TypeError, ValueError):
        raise ValueError("Debe seleccionar un proveedor v\u00e1lido.")
    if proveedor_id <= 0 or obtener_proveedor_por_id(proveedor_id) is None:
        raise ValueError("El proveedor seleccionado no existe.")

    try:
        precio = 0.0 if precio_venta in (None, "") else float(precio_venta)
    except (TypeError, ValueError):
        raise ValueError("El precio de venta debe ser un número válido.")

    if not math.isfinite(precio) or precio < 0:
        raise ValueError("El precio de venta debe ser v\u00e1lido y no puede ser negativo.")

    if categoria_id not in (None, ""):
        try:
            categoria_id = int(categoria_id)
        except (TypeError, ValueError):
            raise ValueError("La categoría seleccionada no es válida.")
        if categoria_id <= 0:
            raise ValueError("La categoría seleccionada no es válida.")

    if atributos_json is not None and not isinstance(atributos_json, dict):
        raise ValueError("Los atributos del producto deben ser un diccionario.")
    atributos_limpios = atributos_json or {}
    marca_limpia = str(marca or "").strip() or None
    costo_actual_num = None
    if costo_actual not in (None, ""):
        try:
            costo_actual_num = float(costo_actual)
        except (TypeError, ValueError):
            raise ValueError("El costo actual debe ser un número válido.")
        if not math.isfinite(costo_actual_num) or costo_actual_num < 0:
            raise ValueError("El costo actual no puede ser negativo.")

    return crear_producto(
        nombre,
        precio,
        proveedor_id,
        marca=marca_limpia,
        costo_actual=costo_actual_num,
        categoria_id=categoria_id,
        atributos_json=atributos_limpios,
    )


def obtener_productos():
    return listar_productos()


def obtener_producto(id_producto):
    return obtener_producto_por_id(id_producto)


def buscar_producto_por_nombre(nombre):
    return obtener_producto_por_nombre(nombre)


def buscar_productos(termino):
    termino = str(termino or "").strip().casefold()
    productos = obtener_productos()
    if not termino:
        return productos

    return [
        producto
        for producto in productos
        if any(
            termino in str(valor or "").casefold()
            for valor in (
                producto.id,
                producto.nombre,
                producto.proveedor.nombre if producto.proveedor else "",
            )
        )
    ]


def obtener_productos_del_proveedor(proveedor_id):
    return obtener_productos_por_proveedor(proveedor_id)


def actualizar_producto(
    id_producto,
    nombre=None,
    precio_venta=None,
    proveedor_id=None,
    marca=None,
    costo_actual=None,
    categoria_id=None,
    atributos_json=None,
):
    producto = obtener_producto_por_id(id_producto)
    if producto is None:
        return None

    nombre_nuevo = _validar_texto(nombre, "nombre") if nombre is not None else producto.nombre
    precio_nuevo = float(precio_venta) if precio_venta is not None else producto.precio_venta
    proveedor_nuevo = int(proveedor_id) if proveedor_id not in (None, "") else producto.proveedor_id
    if proveedor_nuevo <= 0 or obtener_proveedor_por_id(proveedor_nuevo) is None:
        raise ValueError("El proveedor seleccionado no existe.")

    if not math.isfinite(precio_nuevo) or precio_nuevo < 0:
        raise ValueError("El precio de venta no puede ser negativo.")

    marca_nueva = str(marca).strip() or None if marca is not None else producto.marca
    costo_actual_nuevo = producto.costo_actual
    if costo_actual not in (None, ""):
        try:
            costo_actual_nuevo = float(costo_actual)
        except (TypeError, ValueError):
            raise ValueError("El costo actual debe ser un número válido.")
    categoria_nueva = producto.categoria_id
    if categoria_id not in (None, ""):
        try:
            categoria_nueva = int(categoria_id)
        except (TypeError, ValueError):
            raise ValueError("La categoría seleccionada no es válida.")
    if atributos_json is not None and not isinstance(atributos_json, dict):
        raise ValueError("Los atributos del producto deben ser un diccionario.")
    atributos_nuevos = (
        atributos_json if atributos_json is not None else producto.atributos_json
    )
    if not math.isfinite(costo_actual_nuevo or 0) or (costo_actual_nuevo or 0) < 0:
        raise ValueError("El costo actual no puede ser negativo.")

    return editar_producto(
        id_producto,
        nuevo_nombre=nombre_nuevo,
        nuevo_precio_venta=precio_nuevo,
        nuevo_proveedor_id=proveedor_nuevo,
        nueva_marca=marca_nueva,
        nuevo_costo_actual=costo_actual_nuevo,
        nueva_categoria_id=categoria_nueva,
        nuevos_atributos_json=atributos_nuevos,
    )


def eliminar_producto(id_producto):
    return crud_eliminar_producto(id_producto)

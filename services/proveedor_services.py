from cruds.crud_proveedor import (
    crear_proveedor,
    editar_proveedor,
    eliminar_proveedor as crud_eliminar_proveedor,
    listar_proveedores,
    obtener_proveedor_por_correo,
    obtener_proveedor_por_id,
    obtener_proveedor_por_nombre,
)


def _validar_texto(valor, nombre_campo):
    if valor is None:
        raise ValueError(f"El campo {nombre_campo} es obligatorio.")
    valor_limpio = str(valor).strip()
    if not valor_limpio:
        raise ValueError(f"El campo {nombre_campo} es obligatorio.")
    return valor_limpio


def registrar_proveedor(nombre, correo):
    nombre = _validar_texto(nombre, "nombre")
    correo = _validar_texto(correo, "correo")
    return crear_proveedor(nombre, correo)


def obtener_proveedores():
    return listar_proveedores()


def obtener_proveedor(id_proveedor):
    return obtener_proveedor_por_id(id_proveedor)


def buscar_proveedor_por_nombre(nombre):
    return obtener_proveedor_por_nombre(nombre)


def buscar_proveedor_por_correo(correo):
    return obtener_proveedor_por_correo(correo)


def actualizar_proveedor(id_proveedor, nombre=None, correo=None):
    proveedor = obtener_proveedor_por_id(id_proveedor)
    if proveedor is None:
        return None

    nombre_nuevo = _validar_texto(nombre, "nombre") if nombre is not None else proveedor.nombre
    correo_nuevo = _validar_texto(correo, "correo") if correo is not None else proveedor.correo_electronico

    return editar_proveedor(id_proveedor, nuevo_nombre=nombre_nuevo, nuevo_correo=correo_nuevo)


def eliminar_proveedor(id_proveedor):
    return crud_eliminar_proveedor(id_proveedor)

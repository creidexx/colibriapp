from cruds.crud_cliente import (
    crear_cliente,
    editar_cliente,
    eliminar_cliente as crud_eliminar_cliente,
    listar_clientes,
    obtener_cliente_por_correo,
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


def registrar_cliente(nombre, correo):
    nombre = _validar_texto(nombre, "nombre")
    correo = _validar_texto(correo, "correo")
    return crear_cliente(nombre, correo)


def obtener_clientes():
    return listar_clientes()


def obtener_cliente(id_cliente):
    return obtener_cliente_por_id(id_cliente)


def buscar_cliente_por_nombre(nombre):
    return obtener_cliente_por_nombre(nombre)


def buscar_cliente_por_correo(correo):
    return obtener_cliente_por_correo(correo)


def actualizar_cliente(id_cliente, nombre=None, correo=None):
    cliente = obtener_cliente_por_id(id_cliente)
    if cliente is None:
        return None

    nombre_nuevo = _validar_texto(nombre, "nombre") if nombre is not None else cliente.nombre
    correo_nuevo = _validar_texto(correo, "correo") if correo is not None else cliente.correo_electronico

    return editar_cliente(id_cliente, nuevo_nombre=nombre_nuevo, nuevo_correo=correo_nuevo)


def eliminar_cliente(id_cliente):
    return crud_eliminar_cliente(id_cliente)

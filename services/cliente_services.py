from cruds.crud_cliente import (
    crear_cliente,
    editar_cliente,
    eliminar_cliente as crud_eliminar_cliente,
    listar_clientes,
    obtener_cliente_por_id,
    obtener_cliente_por_correo,
    obtener_cliente_por_nombre,
)


def _validar_texto(valor, nombre_campo):
    if valor is None:
        raise ValueError(f"El campo {nombre_campo} es obligatorio.")
    valor_limpio = str(valor).strip()
    if not valor_limpio:
        raise ValueError(f"El campo {nombre_campo} es obligatorio.")
    return valor_limpio


def registrar_cliente(nombre, telefono="", whatsapp="", correo_electronico=""):
    nombre = _validar_texto(nombre, "nombre")
    telefono = str(telefono or "").strip()
    whatsapp = str(whatsapp or "").strip()
    correo_electronico = str(correo_electronico or "").strip()
    return crear_cliente(nombre, telefono, whatsapp, correo_electronico)


def obtener_clientes():
    return listar_clientes()


def obtener_cliente(id_cliente):
    return obtener_cliente_por_id(id_cliente)


def buscar_cliente_por_nombre(nombre):
    return obtener_cliente_por_nombre(nombre)


def buscar_cliente_por_correo(correo):
    correo = str(correo or "").strip().casefold()
    if not correo:
        return None
    return obtener_cliente_por_correo(correo)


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
                cliente.id,
                cliente.nombre,
                cliente.telefono,
                cliente.whatsapp,
                cliente.correo_electronico,
            )
        )
    ]


def actualizar_cliente(
    id_cliente, nombre=None, telefono=None, whatsapp=None, correo_electronico=None
):
    cliente = obtener_cliente_por_id(id_cliente)
    if cliente is None:
        return None

    nombre_nuevo = _validar_texto(nombre, "nombre") if nombre is not None else cliente.nombre
    telefono_nuevo = str(telefono or "").strip() if telefono is not None else cliente.telefono
    whatsapp_nuevo = str(whatsapp or "").strip() if whatsapp is not None else cliente.whatsapp
    correo_nuevo = (
        str(correo_electronico or "").strip()
        if correo_electronico is not None
        else cliente.correo_electronico
    )

    return editar_cliente(
        id_cliente,
        nuevo_nombre=nombre_nuevo,
        nuevo_telefono=telefono_nuevo,
        nuevo_whatsapp=whatsapp_nuevo,
        nuevo_correo_electronico=correo_nuevo,
    )


def eliminar_cliente(id_cliente):
    return crud_eliminar_cliente(id_cliente)

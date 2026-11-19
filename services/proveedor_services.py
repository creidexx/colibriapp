from cruds.crud_proveedor import (
    crear_proveedor,
    editar_proveedor,
    eliminar_proveedor as crud_eliminar_proveedor,
    listar_proveedores,
    obtener_proveedor_por_id,
    obtener_proveedor_por_correo,
    obtener_proveedor_por_nombre,
)


def _validar_texto(valor, nombre_campo):
    if valor is None:
        raise ValueError(f"El campo {nombre_campo} es obligatorio.")
    valor_limpio = str(valor).strip()
    if not valor_limpio:
        raise ValueError(f"El campo {nombre_campo} es obligatorio.")
    return valor_limpio


def registrar_proveedor(
    nombre, asesor_nombre="", telefono="", whatsapp="", correo_electronico=""
):
    nombre = _validar_texto(nombre, "nombre")
    asesor_nombre = str(asesor_nombre or "").strip()
    telefono = str(telefono or "").strip()
    whatsapp = str(whatsapp or "").strip()
    correo_electronico = str(correo_electronico or "").strip()
    return crear_proveedor(
        nombre, asesor_nombre, telefono, whatsapp, correo_electronico
    )


def obtener_proveedores():
    return listar_proveedores()


def obtener_proveedor(id_proveedor):
    return obtener_proveedor_por_id(id_proveedor)


def buscar_proveedor_por_nombre(nombre):
    return obtener_proveedor_por_nombre(nombre)


def buscar_proveedor_por_correo(correo):
    correo = str(correo or "").strip().casefold()
    if not correo:
        return None
    return obtener_proveedor_por_correo(correo)


def buscar_proveedores(termino):
    termino = str(termino or "").strip().casefold()
    proveedores = obtener_proveedores()
    if not termino:
        return proveedores

    return [
        proveedor
        for proveedor in proveedores
        if any(
            termino in str(valor or "").casefold()
            for valor in (
                proveedor.id,
                proveedor.nombre,
                proveedor.asesor_nombre,
                proveedor.telefono,
                proveedor.whatsapp,
                proveedor.correo_electronico,
            )
        )
    ]


def actualizar_proveedor(
    id_proveedor,
    nombre=None,
    asesor_nombre=None,
    telefono=None,
    whatsapp=None,
    correo_electronico=None,
):
    proveedor = obtener_proveedor_por_id(id_proveedor)
    if proveedor is None:
        return None

    nombre_nuevo = _validar_texto(nombre, "nombre") if nombre is not None else proveedor.nombre
    asesor_nuevo = str(asesor_nombre or "").strip() if asesor_nombre is not None else proveedor.asesor_nombre
    telefono_nuevo = str(telefono or "").strip() if telefono is not None else proveedor.telefono
    whatsapp_nuevo = str(whatsapp or "").strip() if whatsapp is not None else proveedor.whatsapp
    correo_nuevo = (
        str(correo_electronico or "").strip()
        if correo_electronico is not None
        else proveedor.correo_electronico
    )

    return editar_proveedor(
        id_proveedor,
        nuevo_nombre=nombre_nuevo,
        nuevo_asesor_nombre=asesor_nuevo,
        nuevo_telefono=telefono_nuevo,
        nuevo_whatsapp=whatsapp_nuevo,
        nuevo_correo_electronico=correo_nuevo,
    )


def eliminar_proveedor(id_proveedor):
    return crud_eliminar_proveedor(id_proveedor)

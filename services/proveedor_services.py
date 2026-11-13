from cruds.crud_proveedor import (
    crear_proveedor,
    editar_proveedor,
    eliminar_proveedor as crud_eliminar_proveedor,
    listar_proveedores,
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


def registrar_proveedor(nombre, asesor_nombre, telefono, whatsapp):
    nombre = _validar_texto(nombre, "nombre")
    asesor_nombre = _validar_texto(asesor_nombre, "nombre del asesor")
    telefono = _validar_texto(telefono, "teléfono")
    whatsapp = _validar_texto(whatsapp, "WhatsApp")
    return crear_proveedor(nombre, asesor_nombre, telefono, whatsapp)


def obtener_proveedores():
    return listar_proveedores()


def obtener_proveedor(id_proveedor):
    return obtener_proveedor_por_id(id_proveedor)


def buscar_proveedor_por_nombre(nombre):
    return obtener_proveedor_por_nombre(nombre)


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
            )
        )
    ]


def actualizar_proveedor(
    id_proveedor, nombre=None, asesor_nombre=None, telefono=None, whatsapp=None
):
    proveedor = obtener_proveedor_por_id(id_proveedor)
    if proveedor is None:
        return None

    nombre_nuevo = _validar_texto(nombre, "nombre") if nombre is not None else proveedor.nombre
    asesor_nuevo = (
        _validar_texto(asesor_nombre, "nombre del asesor")
        if asesor_nombre is not None
        else proveedor.asesor_nombre
    )
    telefono_nuevo = (
        _validar_texto(telefono, "teléfono") if telefono is not None else proveedor.telefono
    )
    whatsapp_nuevo = (
        _validar_texto(whatsapp, "WhatsApp") if whatsapp is not None else proveedor.whatsapp
    )

    return editar_proveedor(
        id_proveedor,
        nuevo_nombre=nombre_nuevo,
        nuevo_asesor_nombre=asesor_nuevo,
        nuevo_telefono=telefono_nuevo,
        nuevo_whatsapp=whatsapp_nuevo,
    )


def eliminar_proveedor(id_proveedor):
    return crud_eliminar_proveedor(id_proveedor)

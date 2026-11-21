from cruds.crud_asesor import (
    crear_asesor,
    desactivar_asesor as crud_desactivar_asesor,
    editar_asesor,
    listar_asesores,
    obtener_asesor_por_id,
)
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


def _serializar_proveedor(proveedor):
    return {
        "id": proveedor.id,
        "nombre": proveedor.nombre,
        "detalle_empresa": proveedor.detalle_empresa or "",
    }


def _serializar_asesor(asesor):
    return {
        "id": asesor.id,
        "id_proveedor": asesor.id_proveedor,
        "nombre": asesor.nombre,
        "telefono": asesor.telefono,
        "cargo_o_zona": asesor.cargo_o_zona or "",
        "notas": asesor.notas or "",
        "activo": bool(asesor.activo),
    }


def _validar_id_proveedor(id_proveedor):
    try:
        id_proveedor = int(id_proveedor)
    except (TypeError, ValueError):
        raise ValueError("El proveedor seleccionado no es válido.")
    if id_proveedor <= 0:
        raise ValueError("El proveedor seleccionado no es válido.")
    return id_proveedor


def registrar_proveedor(nombre, detalle_empresa=""):
    nombre = _validar_texto(nombre, "nombre de la empresa")
    detalle_empresa = str(detalle_empresa or "").strip() or None
    return _serializar_proveedor(crear_proveedor(nombre, detalle_empresa))


def obtener_proveedores():
    return [_serializar_proveedor(item) for item in listar_proveedores()]


def obtener_proveedor(id_proveedor):
    proveedor = obtener_proveedor_por_id(id_proveedor)
    return _serializar_proveedor(proveedor) if proveedor is not None else None


def buscar_proveedor_por_nombre(nombre):
    proveedor = obtener_proveedor_por_nombre(nombre)
    return _serializar_proveedor(proveedor) if proveedor is not None else None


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
                proveedor["id"],
                proveedor["nombre"],
                proveedor["detalle_empresa"],
            )
        )
    ]


def actualizar_proveedor(
    id_proveedor,
    nombre=None,
    detalle_empresa=None,
):
    proveedor = obtener_proveedor_por_id(id_proveedor)
    if proveedor is None:
        return None

    nombre_nuevo = (
        _validar_texto(nombre, "nombre de la empresa")
        if nombre is not None
        else proveedor.nombre
    )
    detalle_nuevo = (
        str(detalle_empresa or "").strip() or None
        if detalle_empresa is not None
        else proveedor.detalle_empresa
    )
    actualizado = editar_proveedor(
        id_proveedor,
        nuevo_nombre=nombre_nuevo,
        nuevo_detalle_empresa=detalle_nuevo,
    )
    return _serializar_proveedor(actualizado) if actualizado is not None else None


def registrar_asesor(
    id_proveedor,
    nombre,
    telefono,
    cargo_o_zona="",
    notas="",
):
    id_proveedor = _validar_id_proveedor(id_proveedor)
    nombre = _validar_texto(nombre, "nombre del asesor")
    telefono = _validar_texto(telefono, "teléfono del asesor")
    asesor = crear_asesor(
        id_proveedor,
        nombre,
        telefono,
        str(cargo_o_zona or "").strip() or None,
        str(notas or "").strip() or None,
    )
    return _serializar_asesor(asesor)


def obtener_asesores(id_proveedor):
    id_proveedor = _validar_id_proveedor(id_proveedor)
    return [
        _serializar_asesor(asesor)
        for asesor in listar_asesores(id_proveedor)
    ]


def actualizar_asesor(
    id_asesor,
    nombre=None,
    telefono=None,
    cargo_o_zona=None,
    notas=None,
    activo=None,
):
    asesor = obtener_asesor_por_id(id_asesor)
    if asesor is None:
        return None

    nombre_nuevo = (
        _validar_texto(nombre, "nombre del asesor")
        if nombre is not None
        else asesor.nombre
    )
    telefono_nuevo = (
        _validar_texto(telefono, "teléfono del asesor")
        if telefono is not None
        else asesor.telefono
    )
    cargo_nuevo = (
        str(cargo_o_zona or "").strip() or None
        if cargo_o_zona is not None
        else asesor.cargo_o_zona
    )
    notas_nuevas = (
        str(notas or "").strip() or None
        if notas is not None
        else asesor.notas
    )

    actualizado = editar_asesor(
        id_asesor,
        nuevo_nombre=nombre_nuevo,
        nuevo_telefono=telefono_nuevo,
        nuevo_cargo_o_zona=cargo_nuevo,
        nuevas_notas=notas_nuevas,
        nuevo_activo=activo,
    )
    return _serializar_asesor(actualizado) if actualizado is not None else None


def desactivar_asesor(id_asesor):
    return crud_desactivar_asesor(id_asesor)


def eliminar_proveedor(id_proveedor):
    return crud_eliminar_proveedor(id_proveedor)

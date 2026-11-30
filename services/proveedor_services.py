from sqlalchemy.orm import Session

from consistencia.database import session
from cruds.crud_asesor import (
    crear_asesor as crud_crear_asesor,
    editar_asesor as crud_editar_asesor,
    eliminar_asesor as crud_eliminar_asesor,
    listar_asesores as crud_listar_asesores,
    obtener_asesor as crud_obtener_asesor,
)
from cruds.crud_proveedor import (
    crear_proveedor as crud_crear_proveedor,
    editar_proveedor as crud_editar_proveedor,
    eliminar_proveedor as crud_eliminar_proveedor,
    listar_proveedores as crud_listar_proveedores,
    obtener_proveedor as crud_obtener_proveedor,
)


def _get_db(db_session: Session | None = None) -> Session:
    return db_session if db_session is not None else session


def _validar_texto_obligatorio(valor: str | None, campo: str) -> str:
    if valor is None or not str(valor).strip():
        raise ValueError(f"El campo {campo} es obligatorio.")
    return str(valor).strip()


def serializar_asesor(asesor) -> dict:
    return {
        "id": asesor.id,
        "id_proveedor": asesor.id_proveedor,
        "nombre": asesor.nombre,
        "telefono": asesor.telefono,
        "cargo_o_zona": asesor.cargo_o_zona,
        "notas": asesor.notas,
        "activo": bool(asesor.activo),
    }


def serializar_proveedor(proveedor, incluir_asesores: bool = True) -> dict:
    data = {
        "id": proveedor.id,
        "nombre": proveedor.nombre,
        "detalle_empresa": proveedor.detalle_empresa,
    }
    if incluir_asesores:
        asesores = getattr(proveedor, "asesores", []) or []
        data["asesores"] = [serializar_asesor(a) for a in asesores]
    return data


def crear_proveedor(
    nombre: str,
    detalle_empresa: str | None = None,
    db_session: Session | None = None,
) -> dict:
    nombre_limpio = _validar_texto_obligatorio(nombre, "nombre")
    detalle_limpio = (
        str(detalle_empresa).strip()
        if detalle_empresa is not None and str(detalle_empresa).strip()
        else None
    )
    proveedor = crud_crear_proveedor(
        nombre=nombre_limpio,
        detalle_empresa=detalle_limpio,
        db_session=_get_db(db_session),
    )
    return serializar_proveedor(proveedor)


def obtener_proveedores(db_session: Session | None = None) -> list[dict]:
    proveedores = crud_listar_proveedores(db_session=_get_db(db_session))
    return [serializar_proveedor(p) for p in proveedores]


def obtener_proveedor(proveedor_id: int, db_session: Session | None = None) -> dict | None:
    proveedor = crud_obtener_proveedor(proveedor_id, db_session=_get_db(db_session))
    if proveedor is None:
        return None
    return serializar_proveedor(proveedor)


def editar_proveedor(
    proveedor_id: int,
    nombre: str | None = None,
    detalle_empresa: str | None = None,
    actualizar_detalle: bool = False,
    db_session: Session | None = None,
) -> dict:
    nombre_limpio = _validar_texto_obligatorio(nombre, "nombre") if nombre is not None else None
    detalle_limpio = None
    if detalle_empresa is not None:
        detalle_limpio = str(detalle_empresa).strip() if str(detalle_empresa).strip() else None
        actualizar_detalle = True

    proveedor = crud_editar_proveedor(
        proveedor_id=proveedor_id,
        nombre=nombre_limpio,
        detalle_empresa=detalle_limpio,
        actualizar_detalle=actualizar_detalle,
        db_session=_get_db(db_session),
    )
    if proveedor is None:
        raise ValueError(f"El proveedor con id {proveedor_id} no existe.")
    return serializar_proveedor(proveedor)


def eliminar_proveedor(proveedor_id: int, db_session: Session | None = None) -> bool:
    return crud_eliminar_proveedor(proveedor_id, db_session=_get_db(db_session))


def buscar_proveedores(termino: str | None, db_session: Session | None = None) -> list[dict]:
    proveedores = obtener_proveedores(db_session=_get_db(db_session))
    if not termino or not str(termino).strip():
        return proveedores

    texto = str(termino).strip().lower()
    encontrados = []
    for prov in proveedores:
        nombre_str = str(prov.get("nombre") or "").lower()
        detalle_str = str(prov.get("detalle_empresa") or "").lower()
        if texto in nombre_str or texto in detalle_str:
            encontrados.append(prov)
    return encontrados


def crear_asesor(
    id_proveedor: int,
    nombre: str,
    telefono: str,
    cargo_o_zona: str | None = None,
    notas: str | None = None,
    activo: bool = True,
    db_session: Session | None = None,
) -> dict:
    db = _get_db(db_session)
    proveedor = crud_obtener_proveedor(id_proveedor, db_session=db)
    if proveedor is None:
        raise ValueError(f"El proveedor con id {id_proveedor} no existe.")

    nombre_limpio = _validar_texto_obligatorio(nombre, "nombre")
    telefono_limpio = _validar_texto_obligatorio(telefono, "teléfono")

    asesor = crud_crear_asesor(
        id_proveedor=id_proveedor,
        nombre=nombre_limpio,
        telefono=telefono_limpio,
        cargo_o_zona=str(cargo_o_zona).strip() if cargo_o_zona and str(cargo_o_zona).strip() else None,
        notas=str(notas).strip() if notas and str(notas).strip() else None,
        activo=bool(activo),
        db_session=db,
    )
    return serializar_asesor(asesor)


def listar_asesores(
    id_proveedor: int,
    solo_activos: bool = False,
    db_session: Session | None = None,
) -> list[dict]:
    asesores = crud_listar_asesores(
        id_proveedor=id_proveedor,
        solo_activos=solo_activos,
        db_session=_get_db(db_session),
    )
    return [serializar_asesor(a) for a in asesores]


def obtener_asesor(asesor_id: int, db_session: Session | None = None) -> dict | None:
    asesor = crud_obtener_asesor(asesor_id, db_session=_get_db(db_session))
    if asesor is None:
        return None
    return serializar_asesor(asesor)


def editar_asesor(
    asesor_id: int,
    nombre: str | None = None,
    telefono: str | None = None,
    cargo_o_zona: str | None = None,
    notas: str | None = None,
    activo: bool | None = None,
    db_session: Session | None = None,
) -> dict:
    nombre_limpio = _validar_texto_obligatorio(nombre, "nombre") if nombre is not None else None
    telefono_limpio = _validar_texto_obligatorio(telefono, "teléfono") if telefono is not None else None

    asesor = crud_editar_asesor(
        asesor_id=asesor_id,
        nombre=nombre_limpio,
        telefono=telefono_limpio,
        cargo_o_zona=str(cargo_o_zona).strip() if cargo_o_zona is not None and str(cargo_o_zona).strip() else cargo_o_zona,
        notas=str(notas).strip() if notas is not None and str(notas).strip() else notas,
        activo=activo,
        db_session=_get_db(db_session),
    )
    if asesor is None:
        raise ValueError(f"El asesor con id {asesor_id} no existe.")
    return serializar_asesor(asesor)


def actualizar_asesor(
    asesor_id: int,
    nombre: str | None = None,
    telefono: str | None = None,
    cargo_o_zona: str | None = None,
    notas: str | None = None,
    activo: bool | None = None,
    db_session: Session | None = None,
) -> dict:
    return editar_asesor(
        asesor_id=asesor_id,
        nombre=nombre,
        telefono=telefono,
        cargo_o_zona=cargo_o_zona,
        notas=notas,
        activo=activo,
        db_session=db_session,
    )


def desactivar_asesor(asesor_id: int, db_session: Session | None = None) -> bool:
    asesor = crud_editar_asesor(
        asesor_id=asesor_id,
        activo=False,
        db_session=_get_db(db_session),
    )
    return asesor is not None


def eliminar_asesor(asesor_id: int, db_session: Session | None = None) -> bool:
    return crud_eliminar_asesor(asesor_id, db_session=_get_db(db_session))

    
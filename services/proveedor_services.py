from sqlalchemy.orm import Session

from consistencia.database import session
from cruds.crud_asesor import (
    crear_asesor as crud_crear_asesor,
    editar_asesor as crud_editar_asesor,
    eliminar_asesor as crud_eliminar_asesor,
    listar_asesores_por_proveedor as crud_listar_asesores,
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


def _validar_obligatorio(valor: str | None, campo: str) -> str:
    if valor is None or not str(valor).strip():
        raise ValueError(f"El campo {campo} es obligatorio.")
    return str(valor).strip()


def _limpiar_opcional(valor: str | None) -> str | None:
    if valor is None:
        return None
    limpio = str(valor).strip()
    return limpio if limpio else None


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


def serializar_proveedor(proveedor) -> dict:
    asesores_raw = getattr(proveedor, "asesores", []) or []
    return {
        "id": proveedor.id,
        "nombre": proveedor.nombre,
        "detalle_empresa": proveedor.detalle_empresa,
        "asesores": [serializar_asesor(a) for a in asesores_raw],
    }


def crear_proveedor(
    nombre: str | None,
    detalle_empresa: str | None = None,
    db_session: Session | None = None,
) -> dict:
    nombre_limpio = _validar_obligatorio(nombre, "nombre")
    detalle_limpio = _limpiar_opcional(detalle_empresa)
    proveedor = crud_crear_proveedor(
        nombre=nombre_limpio,
        detalle_empresa=detalle_limpio,
        db_session=_get_db(db_session),
    )
    return serializar_proveedor(proveedor)


def listar_proveedores(db_session: Session | None = None) -> list[dict]:
    proveedores = crud_listar_proveedores(db_session=_get_db(db_session))
    return [serializar_proveedor(p) for p in proveedores]


obtener_proveedores = listar_proveedores


def obtener_proveedor(
    proveedor_id: int,
    db_session: Session | None = None,
) -> dict | None:
    proveedor = crud_obtener_proveedor(proveedor_id, db_session=_get_db(db_session))
    if proveedor is None:
        return None
    return serializar_proveedor(proveedor)


def editar_proveedor(
    proveedor_id: int,
    nombre: str | None = None,
    detalle_empresa: str | None = None,
    db_session: Session | None = None,
) -> dict:
    nombre_limpio = (
        _validar_obligatorio(nombre, "nombre") if nombre is not None else None
    )
    detalle_limpio = (
        _limpiar_opcional(detalle_empresa) if detalle_empresa is not None else None
    )
    proveedor = crud_editar_proveedor(
        proveedor_id=proveedor_id,
        nombre=nombre_limpio,
        detalle_empresa=detalle_limpio,
        db_session=_get_db(db_session),
    )
    if proveedor is None:
        raise ValueError(f"El proveedor con id {proveedor_id} no existe.")
    return serializar_proveedor(proveedor)


def eliminar_proveedor(
    proveedor_id: int,
    db_session: Session | None = None,
) -> bool:
    return crud_eliminar_proveedor(proveedor_id, db_session=_get_db(db_session))


def buscar_proveedores(
    termino: str | None,
    db_session: Session | None = None,
) -> list[dict]:
    proveedores = listar_proveedores(db_session=_get_db(db_session))
    if not termino or not str(termino).strip():
        return proveedores

    texto = str(termino).strip().lower()
    return [
        p
        for p in proveedores
        if texto in str(p.get("nombre") or "").lower()
        or texto in str(p.get("detalle_empresa") or "").lower()
    ]


def crear_asesor(
    id_proveedor: int,
    nombre: str | None,
    telefono: str | None,
    cargo_o_zona: str | None = None,
    notas: str | None = None,
    activo: bool = True,
    db_session: Session | None = None,
) -> dict:
    db = _get_db(db_session)
    if crud_obtener_proveedor(id_proveedor, db_session=db) is None:
        raise ValueError(f"El proveedor con id {id_proveedor} no existe.")
    nombre_limpio = _validar_obligatorio(nombre, "nombre")
    telefono_limpio = _validar_obligatorio(telefono, "teléfono")
    asesor = crud_crear_asesor(
        id_proveedor=id_proveedor,
        nombre=nombre_limpio,
        telefono=telefono_limpio,
        cargo_o_zona=_limpiar_opcional(cargo_o_zona),
        notas=_limpiar_opcional(notas),
        activo=bool(activo),
        db_session=db,
    )
    return serializar_asesor(asesor)


def listar_asesores_por_proveedor(
    id_proveedor: int,
    db_session: Session | None = None,
) -> list[dict]:
    asesores = crud_listar_asesores(id_proveedor, db_session=_get_db(db_session))
    return [serializar_asesor(a) for a in asesores]


listar_asesores = listar_asesores_por_proveedor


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
    nombre_limpio = (
        _validar_obligatorio(nombre, "nombre") if nombre is not None else None
    )
    telefono_limpio = (
        _validar_obligatorio(telefono, "teléfono") if telefono is not None else None
    )
    asesor = crud_editar_asesor(
        asesor_id=asesor_id,
        nombre=nombre_limpio,
        telefono=telefono_limpio,
        cargo_o_zona=_limpiar_opcional(cargo_o_zona) if cargo_o_zona is not None else None,
        notas=_limpiar_opcional(notas) if notas is not None else None,
        activo=bool(activo) if activo is not None else None,
        db_session=_get_db(db_session),
    )
    if asesor is None:
        raise ValueError(f"El asesor con id {asesor_id} no existe.")
    return serializar_asesor(asesor)


actualizar_asesor = editar_asesor


def desactivar_asesor(
    asesor_id: int,
    db_session: Session | None = None,
) -> dict:
    return editar_asesor(
        asesor_id=asesor_id,
        activo=False,
        db_session=db_session,
    )


def eliminar_asesor(asesor_id: int, db_session: Session | None = None) -> bool:
    return crud_eliminar_asesor(asesor_id, db_session=_get_db(db_session))
from sqlalchemy.orm import Session

from consistencia.database import session
from consistencia.models import Asesor


def _get_db(db_session: Session | None = None) -> Session:
    return db_session if db_session is not None else session


def crear_asesor(
    id_proveedor: int,
    nombre: str,
    telefono: str,
    cargo_o_zona: str | None = None,
    notas: str | None = None,
    activo: bool = True,
    db_session: Session | None = None,
) -> Asesor:
    db = _get_db(db_session)
    asesor = Asesor(
        id_proveedor=id_proveedor,
        nombre=nombre,
        telefono=telefono,
        cargo_o_zona=cargo_o_zona,
        notas=notas,
        activo=bool(activo),
    )
    db.add(asesor)
    db.commit()
    db.refresh(asesor)
    return asesor


def listar_asesores(
    id_proveedor: int | None = None,
    solo_activos: bool = False,
    db_session: Session | None = None,
) -> list[Asesor]:
    db = _get_db(db_session)
    query = db.query(Asesor)
    if id_proveedor is not None:
        query = query.filter(Asesor.id_proveedor == id_proveedor)
    if solo_activos:
        query = query.filter(Asesor.activo.is_(True))
    return query.order_by(Asesor.id.asc()).all()


def obtener_asesor(
    asesor_id: int,
    db_session: Session | None = None,
) -> Asesor | None:
    db = _get_db(db_session)
    return db.get(Asesor, asesor_id)


def editar_asesor(
    asesor_id: int,
    nombre: str | None = None,
    telefono: str | None = None,
    cargo_o_zona: str | None = None,
    notas: str | None = None,
    activo: bool | None = None,
    db_session: Session | None = None,
) -> Asesor | None:
    db = _get_db(db_session)
    asesor = db.get(Asesor, asesor_id)
    if asesor is None:
        return None
    if nombre is not None:
        asesor.nombre = nombre
    if telefono is not None:
        asesor.telefono = telefono
    if cargo_o_zona is not None:
        asesor.cargo_o_zona = cargo_o_zona
    if notas is not None:
        asesor.notas = notas
    if activo is not None:
        asesor.activo = bool(activo)
    db.commit()
    db.refresh(asesor)
    return asesor


def eliminar_asesor(
    asesor_id: int,
    db_session: Session | None = None,
) -> bool:
    db = _get_db(db_session)
    asesor = db.get(Asesor, asesor_id)
    if asesor is None:
        return False
    db.delete(asesor)
    db.commit()
    return True
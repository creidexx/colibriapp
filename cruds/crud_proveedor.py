from sqlalchemy.orm import Session

from consistencia.database import session
from consistencia.models import Proveedor


def _get_db(db_session: Session | None = None) -> Session:
    return db_session if db_session is not None else session


def crear_proveedor(
    nombre: str,
    detalle_empresa: str | None = None,
    db_session: Session | None = None,
) -> Proveedor:
    db = _get_db(db_session)
    proveedor = Proveedor(
        nombre=nombre,
        detalle_empresa=detalle_empresa,
    )
    db.add(proveedor)
    db.commit()
    db.refresh(proveedor)
    return proveedor


def listar_proveedores(db_session: Session | None = None) -> list[Proveedor]:
    db = _get_db(db_session)
    return db.query(Proveedor).order_by(Proveedor.id.asc()).all()


def obtener_proveedor(
    proveedor_id: int,
    db_session: Session | None = None,
) -> Proveedor | None:
    db = _get_db(db_session)
    return db.get(Proveedor, proveedor_id)


def editar_proveedor(
    proveedor_id: int,
    nombre: str | None = None,
    detalle_empresa: str | None = None,
    actualizar_detalle: bool = False,
    db_session: Session | None = None,
) -> Proveedor | None:
    db = _get_db(db_session)
    proveedor = db.get(Proveedor, proveedor_id)
    if proveedor is None:
        return None
    if nombre is not None:
        proveedor.nombre = nombre
    if detalle_empresa is not None or actualizar_detalle:
        proveedor.detalle_empresa = detalle_empresa
    db.commit()
    db.refresh(proveedor)
    return proveedor


def eliminar_proveedor(
    proveedor_id: int,
    db_session: Session | None = None,
) -> bool:
    db = _get_db(db_session)
    proveedor = db.get(Proveedor, proveedor_id)
    if proveedor is None:
        return False
    db.delete(proveedor)
    db.commit()
    return True
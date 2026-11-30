from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from consistencia.database import session
from consistencia.models import Cliente


def _get_db(db_session: Session | None = None) -> Session:
    return db_session if db_session is not None else session


def crear_cliente(
    nombre: str | None,
    telefono: str | None,
    db_session: Session | None = None,
) -> Cliente:
    db = _get_db(db_session)
    try:
        cliente = Cliente(nombre=nombre, telefono=telefono)  # type: ignore[arg-type]
        db.add(cliente)
        db.commit()
        db.refresh(cliente)
        return cliente
    except IntegrityError:
        db.rollback()
        raise


def listar_clientes(db_session: Session | None = None) -> list[Cliente]:
    db = _get_db(db_session)
    return db.query(Cliente).order_by(Cliente.id.asc()).all()


def obtener_cliente(
    cliente_id: int,
    db_session: Session | None = None,
) -> Cliente | None:
    db = _get_db(db_session)
    return db.get(Cliente, cliente_id)


def editar_cliente(
    cliente_id: int,
    nombre: str | None = None,
    telefono: str | None = None,
    db_session: Session | None = None,
) -> Cliente | None:
    db = _get_db(db_session)
    cliente = db.get(Cliente, cliente_id)
    if cliente is None:
        return None
    try:
        if nombre is not None:
            cliente.nombre = nombre  # type: ignore[assignment]
        if telefono is not None:
            cliente.telefono = telefono  # type: ignore[assignment]
        db.commit()
        db.refresh(cliente)
        return cliente
    except IntegrityError:
        db.rollback()
        raise


def eliminar_cliente(
    cliente_id: int,
    db_session: Session | None = None,
) -> bool:
    db = _get_db(db_session)
    cliente = db.get(Cliente, cliente_id)
    if cliente is None:
        return False
    db.delete(cliente)
    db.commit()
    return True
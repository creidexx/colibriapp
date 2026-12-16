"""Consultas y escrituras ORM para clientes."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from consistencia.database import session
from consistencia.models import Cliente


def _get_db(db_session: Session | None = None) -> Session:
    """Selecciona la sesión ORM recibida o la sesión compartida.

    Args:
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La sesión recibida o la sesión SQLAlchemy compartida.
    """
    return db_session if db_session is not None else session


def crear_cliente(
    nombre: str | None,
    telefono: str | None,
    db_session: Session | None = None,
) -> Cliente:
    """Crea un cliente y confirma la transacción.

    Args:
        nombre: Nombre que se crea, valida o asigna.
        telefono: Teléfono de contacto.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La instancia de Cliente creada y refrescada desde la sesión.

    Raises:
        IntegrityError: Si la escritura incumple una restricción de integridad; se revierte la sesión y se relanza el error.
    """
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
    """Obtiene y serializa todos los clientes.

    Args:
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La lista de registros que satisface la consulta.
    """
    db = _get_db(db_session)
    return db.query(Cliente).order_by(Cliente.id.asc()).all()


def obtener_cliente(
    cliente_id: int,
    db_session: Session | None = None,
) -> Cliente | None:
    """Obtiene un cliente por identificador y lo serializa si existe.

    Args:
        cliente_id: Identificador del cliente asociado o consultado.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        El registro solicitado si existe; None si no se encuentra.
    """
    db = _get_db(db_session)
    return db.get(Cliente, cliente_id)


def editar_cliente(
    cliente_id: int,
    nombre: str | None = None,
    telefono: str | None = None,
    db_session: Session | None = None,
) -> Cliente | None:
    """Actualiza los campos indicados de un cliente y confirma la transacción.

    Args:
        cliente_id: Identificador del cliente asociado o consultado.
        nombre: Nombre que se crea, valida o asigna.
        telefono: Teléfono de contacto.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        El registro solicitado si existe; None si no se encuentra.

    Raises:
        IntegrityError: Si la escritura incumple una restricción de integridad; se revierte la sesión y se relanza el error.
    """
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
    """Elimina un cliente mediante la capa CRUD.

    Args:
        cliente_id: Identificador del cliente asociado o consultado.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        True si la operación se realizó; False si el registro no existe.
    """
    db = _get_db(db_session)
    cliente = db.get(Cliente, cliente_id)
    if cliente is None:
        return False
    db.delete(cliente)
    db.commit()
    return True

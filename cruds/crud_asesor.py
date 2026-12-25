"""CRUD asesores: commits unitarios con rollback ante IntegrityError."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from consistencia.database import session
from consistencia.models import Asesor


def _get_db(db_session: Session | None = None) -> Session:
    """Selecciona la sesión ORM recibida o la sesión compartida.

    Args:
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La sesión recibida o la sesión SQLAlchemy compartida.
    """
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
    """Crea un asesor y confirma la operación unitaria.

    Args:
        id_proveedor: Identificador del proveedor asociado.
        nombre: Nombre que se crea, valida o asigna.
        telefono: Teléfono de contacto.
        cargo_o_zona: Cargo o zona de atención opcional del asesor.
        notas: Notas opcionales del asesor.
        activo: Indica si el registro queda activo.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La instancia de Asesor creada y refrescada desde la sesión.

    Raises:
        IntegrityError: Si la escritura incumple una restricción de integridad; se revierte la sesión y se relanza el error.
    """
    db = _get_db(db_session)
    try:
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
    except IntegrityError:
        db.rollback()
        raise


def listar_asesores_por_proveedor(
    id_proveedor: int,
    solo_activos: bool = False,
    db_session: Session | None = None,
) -> list[Asesor]:
    """Lista los asesores de un proveedor como objetos ORM.

    Args:
        id_proveedor: Identificador del proveedor asociado.
        solo_activos: Si es verdadero, excluye los asesores inactivos.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La lista de registros que satisface la consulta.
    """
    db = _get_db(db_session)
    consulta = db.query(Asesor).filter(Asesor.id_proveedor == id_proveedor)
    if solo_activos:
        consulta = consulta.filter(Asesor.activo.is_(True))
    return consulta.order_by(Asesor.id.asc()).all()


def listar_todos_los_asesores(db_session: Session | None = None) -> list[Asesor]:
    """Lista todos los asesores para su administración.

    Args:
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Asesores ordenados por proveedor e identificador.
    """
    db = _get_db(db_session)
    return db.query(Asesor).order_by(Asesor.id_proveedor.asc(), Asesor.id.asc()).all()


def obtener_asesor(
    asesor_id: int,
    db_session: Session | None = None,
) -> Asesor | None:
    """Obtiene un asesor por identificador si existe.

    Args:
        asesor_id: Identificador del asesor.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        El registro solicitado si existe; None si no se encuentra.
    """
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
    *,
    actualizar_cargo_o_zona: bool = False,
    actualizar_notas: bool = False,
) -> Asesor | None:
    """Actualiza los campos indicados de un asesor, incluidos opcionales vacíos.

    Args:
        asesor_id: Identificador del asesor.
        nombre: Nombre que se crea, valida o asigna.
        telefono: Teléfono de contacto.
        cargo_o_zona: Cargo o zona de atención opcional del asesor.
        notas: Notas opcionales del asesor.
        activo: Indica si el registro queda activo.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.
        actualizar_cargo_o_zona: Permite borrar explícitamente el cargo o zona.
        actualizar_notas: Permite borrar explícitamente las notas.

    Returns:
        El registro solicitado si existe; None si no se encuentra.

    Raises:
        IntegrityError: Si la escritura incumple una restricción de integridad; se revierte la sesión y se relanza el error.
    """
    db = _get_db(db_session)
    asesor = db.get(Asesor, asesor_id)
    if asesor is None:
        return None
    try:
        if nombre is not None:
            asesor.nombre = nombre
        if telefono is not None:
            asesor.telefono = telefono
        if cargo_o_zona is not None or actualizar_cargo_o_zona:
            asesor.cargo_o_zona = cargo_o_zona
        if notas is not None or actualizar_notas:
            asesor.notas = notas
        if activo is not None:
            asesor.activo = bool(activo)
        db.commit()
        db.refresh(asesor)
        return asesor
    except IntegrityError:
        db.rollback()
        raise


def eliminar_asesor(
    asesor_id: int,
    db_session: Session | None = None,
) -> bool:
    """Elimina un asesor y confirma la operación unitaria.

    Args:
        asesor_id: Identificador del asesor.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        True si la operación se realizó; False si el registro no existe.
    """
    db = _get_db(db_session)
    asesor = db.get(Asesor, asesor_id)
    if asesor is None:
        return False
    try:
        db.delete(asesor)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise
    return True

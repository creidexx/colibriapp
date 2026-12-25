"""CRUD proveedores: commits unitarios con rollback ante IntegrityError."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from consistencia.database import session
from consistencia.models import Asesor, Proveedor


def _get_db(db_session: Session | None = None) -> Session:
    """Selecciona la sesión ORM recibida o la sesión compartida.

    Args:
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La sesión recibida o la sesión SQLAlchemy compartida.
    """
    return db_session if db_session is not None else session


def crear_proveedor(
    nombre: str,
    detalle_empresa: str | None = None,
    *,
    nombre_asesor: str,
    telefono_asesor: str,
    cargo_o_zona_asesor: str | None = None,
    notas_asesor: str | None = None,
    db_session: Session | None = None,
) -> Proveedor:
    """Crea un proveedor y su primer asesor en una sola transacción.

    Args:
        nombre: Nombre de la empresa proveedora.
        detalle_empresa: Descripción opcional de la empresa.
        nombre_asesor: Nombre del asesor inicial.
        telefono_asesor: Teléfono del asesor inicial.
        cargo_o_zona_asesor: Cargo o zona opcional del asesor inicial.
        notas_asesor: Notas opcionales del asesor inicial.
        db_session: Sesión SQLAlchemy opcional.

    Returns:
        El proveedor creado con su asesor inicial.

    Raises:
        Exception: Si falla la escritura; se revierte la transacción y se relanza.
    """
    db = _get_db(db_session)
    proveedor = Proveedor(nombre=nombre, detalle_empresa=detalle_empresa)
    proveedor.asesores.append(
        Asesor(
            nombre=nombre_asesor,
            telefono=telefono_asesor,
            cargo_o_zona=cargo_o_zona_asesor,
            notas=notas_asesor,
            activo=True,
        )
    )
    try:
        db.add(proveedor)
        db.commit()
        db.refresh(proveedor)
        return proveedor
    except Exception:
        db.rollback()
        raise


def listar_proveedores(db_session: Session | None = None) -> list[Proveedor]:
    """Lista los proveedores como objetos ORM.

    Args:
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La lista de registros que satisface la consulta.
    """
    db = _get_db(db_session)
    return db.query(Proveedor).order_by(Proveedor.id.asc()).all()


def obtener_proveedor(
    proveedor_id: int,
    db_session: Session | None = None,
) -> Proveedor | None:
    """Obtiene un proveedor por identificador si existe.

    Args:
        proveedor_id: Identificador opcional del proveedor.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        El registro solicitado si existe; None si no se encuentra.
    """
    db = _get_db(db_session)
    return db.get(Proveedor, proveedor_id)


def editar_proveedor(
    proveedor_id: int,
    nombre: str | None = None,
    detalle_empresa: str | None = None,
    actualizar_detalle: bool = False,
    db_session: Session | None = None,
) -> Proveedor | None:
    """Actualiza un proveedor y confirma la operación unitaria.

    Args:
        proveedor_id: Identificador opcional del proveedor.
        nombre: Nombre que se crea, valida o asigna.
        detalle_empresa: Valor de entrada utilizado por la operación.
        actualizar_detalle: Permite establecer o borrar el detalle de empresa.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        El registro solicitado si existe; None si no se encuentra.

    Raises:
        IntegrityError: Si una restricción impide guardar; revierte la sesión.
    """
    db = _get_db(db_session)
    proveedor = db.get(Proveedor, proveedor_id)
    if proveedor is None:
        return None
    try:
        if nombre is not None:
            proveedor.nombre = nombre
        if detalle_empresa is not None or actualizar_detalle:
            proveedor.detalle_empresa = detalle_empresa
        db.commit()
        db.refresh(proveedor)
    except IntegrityError:
        db.rollback()
        raise
    return proveedor


def eliminar_proveedor(
    proveedor_id: int,
    db_session: Session | None = None,
) -> bool:
    """Elimina un proveedor y confirma la operación unitaria.

    Args:
        proveedor_id: Identificador opcional del proveedor.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        True si la operación se realizó; False si el registro no existe.

    Raises:
        IntegrityError: Si una restricción impide eliminarlo; revierte la sesión.
    """
    db = _get_db(db_session)
    proveedor = db.get(Proveedor, proveedor_id)
    if proveedor is None:
        return False
    try:
        db.delete(proveedor)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise
    return True

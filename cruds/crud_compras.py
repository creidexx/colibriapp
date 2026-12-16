"""Creación ORM de cabeceras y detalles de compra."""

from datetime import datetime
from sqlalchemy.orm import Session

from consistencia.database import session as db_session_default
from consistencia.models import Compra, DetalleCompra


def _get_db(db_session: Session | None = None) -> Session:
    """Selecciona la sesión ORM recibida o la sesión compartida.

    Args:
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La sesión recibida o la sesión SQLAlchemy compartida.
    """
    return db_session if db_session is not None else db_session_default


def crear_compra(
    proveedor_nombre: str,
    total_pagado: float,
    proveedor_id: int | None = None,
    fecha: datetime | None = None,
    referencia_campana: str | None = None,
    observaciones: str | None = None,
    db_session: Session | None = None,
) -> Compra:
    """Crea una cabecera de compra y sincroniza los cambios pendientes.

    Args:
        proveedor_nombre: Nombre del proveedor o de la revista/campaña.
        total_pagado: Importe total registrado para la compra.
        proveedor_id: Identificador opcional del proveedor.
        fecha: Fecha de la operación; puede omitirse para usar la fecha actual.
        referencia_campana: Referencia opcional de revista o campaña.
        observaciones: Observaciones opcionales de la operación.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La instancia de Compra creada.
    """
    db = _get_db(db_session)
    compra = Compra(
        fecha=fecha or datetime.now(),
        id_proveedor=proveedor_id,
        proveedor_nombre=proveedor_nombre,
        referencia_campana=referencia_campana,
        total_pagado=float(total_pagado),
        observaciones=observaciones,
    )
    db.add(compra)
    db.flush()
    return compra


def crear_detalle_compra(
    compra_id: int,
    producto_id: int,
    cantidad_comprada: int,
    costo_unitario: float,
    subtotal: float,
    codigo_campana_proveedor: str | None = None,
    db_session: Session | None = None,
) -> DetalleCompra:
    """Crea un detalle de compra y sincroniza los cambios pendientes.

    Args:
        compra_id: Identificador de la compra.
        producto_id: Identificador del producto.
        cantidad_comprada: Unidades recibidas en el detalle de compra.
        costo_unitario: Costo unitario aplicado al detalle o movimiento.
        subtotal: Importe subtotal del detalle.
        codigo_campana_proveedor: Código temporal del proveedor para la línea comprada.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La instancia de DetalleCompra creada.
    """
    db = _get_db(db_session)
    detalle = DetalleCompra(
        id_compra=compra_id,
        id_producto=producto_id,
        codigo_campana_proveedor=codigo_campana_proveedor,
        cantidad_comprada=int(cantidad_comprada),
        costo_unitario=float(costo_unitario),
        subtotal=float(subtotal),
    )
    db.add(detalle)
    db.flush()
    return detalle

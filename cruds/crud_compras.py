"""CRUD de compras; las escrituras hacen flush para transacciones del servicio."""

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
    proveedor_id: int,
    fecha: datetime | None = None,
    referencia_campana: str | None = None,
    observaciones: str | None = None,
    db_session: Session | None = None,
) -> Compra:
    """Crea una cabecera y ejecuta ``flush``; el servicio confirma la operación.

    Args:
        proveedor_nombre: Nombre del proveedor registrado.
        total_pagado: Importe total registrado para la compra.
        proveedor_id: Identificador del proveedor registrado.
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
    """Crea un detalle y ejecuta ``flush``; el servicio confirma la operación.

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


def listar_compras(
    id_proveedor: int | None = None,
    producto_id: int | None = None,
    db_session: Session | None = None,
) -> list[Compra]:
    """Lista compras filtradas opcionalmente por proveedor o producto.

    Args:
        id_proveedor: Identificador opcional del proveedor.
        producto_id: Identificador opcional de un producto en sus detalles.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Compras ordenadas de la más reciente a la más antigua.
    """
    db = _get_db(db_session)
    query = db.query(Compra)
    if id_proveedor is not None:
        query = query.filter(Compra.id_proveedor == id_proveedor)
    if producto_id is not None:
        query = query.filter(
            Compra.detalles.any(DetalleCompra.id_producto == producto_id)
        )
    return query.order_by(Compra.fecha.desc(), Compra.id.desc()).all()

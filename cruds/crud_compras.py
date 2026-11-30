from datetime import datetime

from sqlalchemy.orm import Session

from consistencia.database import session
from consistencia.models import Compra, DetalleCompra


def _get_db(db_session: Session | None = None) -> Session:
    return db_session if db_session is not None else session


def crear_compra(
    proveedor_nombre: str,
    total_pagado: float,
    proveedor_id: int | None = None,
    fecha: datetime | None = None,
    referencia_campana: str | None = None,
    observaciones: str | None = None,
    db_session: Session | None = None,
) -> Compra:
    db = _get_db(db_session)
    compra = Compra(
        fecha=fecha or datetime.now(),
        proveedor_id=proveedor_id,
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
    db = _get_db(db_session)
    detalle = DetalleCompra(
        compra_id=compra_id,
        producto_id=producto_id,
        codigo_campana_proveedor=codigo_campana_proveedor,
        cantidad_comprada=int(cantidad_comprada),
        costo_unitario=float(costo_unitario),
        subtotal=float(subtotal),
    )
    db.add(detalle)
    db.flush()
    return detalle


def listar_compras(db_session: Session | None = None) -> list[Compra]:
    db = _get_db(db_session)
    return db.query(Compra).order_by(Compra.fecha.desc(), Compra.id.desc()).all()


def obtener_compra(
    compra_id: int,
    db_session: Session | None = None,
) -> Compra | None:
    db = _get_db(db_session)
    return db.get(Compra, compra_id)


def editar_compra(
    compra_id: int,
    referencia_campana: str | None = None,
    observaciones: str | None = None,
    db_session: Session | None = None,
) -> Compra | None:
    db = _get_db(db_session)
    compra = db.get(Compra, compra_id)
    if compra is None:
        return None
    if referencia_campana is not None:
        compra.referencia_campana = referencia_campana
    if observaciones is not None:
        compra.observaciones = observaciones
    db.flush()
    return compra


def eliminar_compra(
    compra_id: int,
    db_session: Session | None = None,
) -> bool:
    db = _get_db(db_session)
    compra = db.get(Compra, compra_id)
    if compra is None:
        return False
    db.delete(compra)
    db.flush()
    return True
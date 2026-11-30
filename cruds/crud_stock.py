from datetime import datetime

from sqlalchemy.orm import Session

from consistencia.database import session
from consistencia.models import MovimientoInventario


def _get_db(db_session: Session | None = None) -> Session:
    return db_session if db_session is not None else session


def crear_movimiento(
    producto_id: int,
    tipo: str,
    cantidad: int,
    stock_anterior: int,
    stock_nuevo: int,
    costo_unitario: float | None = None,
    motivo: str | None = None,
    referencia_origen: str | None = None,
    detalle_compra_id: int | None = None,
    detalle_venta_id: int | None = None,
    fecha: datetime | None = None,
    db_session: Session | None = None,
) -> MovimientoInventario:
    db = _get_db(db_session)
    movimiento = MovimientoInventario(
        producto_id=producto_id,
        tipo=tipo,
        cantidad=int(cantidad),
        costo_unitario=float(costo_unitario) if costo_unitario is not None else None,
        motivo=motivo,
        stock_anterior=int(stock_anterior),
        stock_nuevo=int(stock_nuevo),
        referencia_origen=referencia_origen,
        detalle_compra_id=detalle_compra_id,
        detalle_venta_id=detalle_venta_id,
        fecha=fecha or datetime.now(),
    )
    db.add(movimiento)
    db.flush()
    return movimiento


def listar_movimientos(
    producto_id: int | None = None,
    tipo: str | None = None,
    db_session: Session | None = None,
) -> list[MovimientoInventario]:
    db = _get_db(db_session)
    query = db.query(MovimientoInventario)
    if producto_id is not None:
        query = query.filter(MovimientoInventario.producto_id == producto_id)
    if tipo is not None:
        query = query.filter(MovimientoInventario.tipo == tipo)
    return query.order_by(MovimientoInventario.fecha.desc(), MovimientoInventario.id.desc()).all()


def obtener_movimiento(
    movimiento_id: int,
    db_session: Session | None = None,
) -> MovimientoInventario | None:
    db = _get_db(db_session)
    return db.get(MovimientoInventario, movimiento_id)
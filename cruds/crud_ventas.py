from datetime import datetime

from sqlalchemy.orm import Session

from consistencia.database import session
from consistencia.models import DetalleVenta, Venta


def _get_db(db_session: Session | None = None) -> Session:
    return db_session if db_session is not None else session


def crear_venta(
    total: float,
    cliente_id: int | None = None,
    fecha: datetime | None = None,
    metodo_pago: str = "Efectivo",
    estado: str | None = None,
    db_session: Session | None = None,
) -> Venta:
    db = _get_db(db_session)
    datos_venta = {
        "fecha": fecha or datetime.now(),
        "cliente_id": cliente_id,
        "metodo_pago": metodo_pago,
        "total": float(total),
    }

    if hasattr(Venta, "anulada"):
        datos_venta["anulada"] = False

    if hasattr(Venta, "estado"):
        if estado is not None:
            datos_venta["estado"] = estado
        else:
            datos_venta["estado"] = "COMPLETADA"

    venta = Venta(**datos_venta)
    db.add(venta)
    db.flush()
    return venta


def crear_detalle_venta(
    venta_id: int,
    producto_id: int,
    cantidad_vendida: int,
    precio_unitario: float,
    subtotal: float,
    costo_unitario_referencia: float = 0.0,
    db_session: Session | None = None,
) -> DetalleVenta:
    db = _get_db(db_session)
    detalle = DetalleVenta(
        venta_id=venta_id,
        producto_id=producto_id,
        cantidad_vendida=int(cantidad_vendida),
        precio_unitario=float(precio_unitario),
        costo_unitario_referencia=float(costo_unitario_referencia),
        subtotal=float(subtotal),
    )
    db.add(detalle)
    db.flush()
    return detalle


def listar_ventas(db_session: Session | None = None) -> list[Venta]:
    db = _get_db(db_session)
    return db.query(Venta).order_by(Venta.fecha.desc(), Venta.id.desc()).all()


def obtener_venta(
    venta_id: int,
    db_session: Session | None = None,
) -> Venta | None:
    db = _get_db(db_session)
    return db.get(Venta, venta_id)


def editar_venta(
    venta_id: int,
    metodo_pago: str | None = None,
    anulada: bool | None = None,
    estado: str | None = None,
    db_session: Session | None = None,
) -> Venta | None:
    db = _get_db(db_session)
    venta = db.get(Venta, venta_id)
    if venta is None:
        return None
    if metodo_pago is not None and hasattr(venta, "metodo_pago"):
        venta.metodo_pago = metodo_pago
    if anulada is not None and hasattr(venta, "anulada"):
        venta.anulada = bool(anulada)
    if estado is not None and hasattr(venta, "estado"):
        venta.estado = estado
    db.flush()
    return venta


def eliminar_venta(
    venta_id: int,
    db_session: Session | None = None,
) -> bool:
    db = _get_db(db_session)
    venta = db.get(Venta, venta_id)
    if venta is None:
        return False
    db.delete(venta)
    db.flush()
    return True
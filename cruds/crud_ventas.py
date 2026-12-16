"""Consultas y escrituras ORM para ventas y sus detalles."""

from datetime import datetime

from sqlalchemy.orm import Session

from consistencia.database import session
from consistencia.models import DetalleVenta, Venta


def _get_db(db_session: Session | None = None) -> Session:
    """Selecciona la sesión ORM recibida o la sesión compartida.

    Args:
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La sesión recibida o la sesión SQLAlchemy compartida.
    """
    return db_session if db_session is not None else session


def crear_venta(
    total: float,
    cliente_id: int | None = None,
    fecha: datetime | None = None,
    metodo_pago: str = "Efectivo",
    estado: str | None = None,
    db_session: Session | None = None,
) -> Venta:
    """Crea una cabecera de venta y sincroniza los cambios pendientes.

    Args:
        total: Importe total de la venta.
        cliente_id: Identificador del cliente asociado o consultado.
        fecha: Fecha de la operación; puede omitirse para usar la fecha actual.
        metodo_pago: Método de pago registrado para la venta.
        estado: Estado que se asigna a la venta, si el modelo dispone del campo.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La instancia de Venta devuelta por la operación.
    """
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
    """Crea un detalle de venta y sincroniza los cambios pendientes.

    Args:
        venta_id: Identificador de la venta.
        producto_id: Identificador del producto.
        cantidad_vendida: Unidades vendidas en el detalle.
        precio_unitario: Precio unitario de la línea.
        subtotal: Importe subtotal del detalle.
        costo_unitario_referencia: Costo unitario de referencia guardado en la venta.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La instancia de DetalleVenta creada por la operación.
    """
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
    """Lista ventas filtradas por fechas, cliente o texto.

    Args:
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Lista de diccionarios de ventas que satisfacen los filtros.
    """
    db = _get_db(db_session)
    return db.query(Venta).order_by(Venta.fecha.desc(), Venta.id.desc()).all()


def obtener_venta(
    venta_id: int,
    db_session: Session | None = None,
) -> Venta | None:
    """Devuelve la cabecera y el detalle completo de una venta específica.

    Args:
        venta_id: Identificador de la venta.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Datos de cabecera y detalles de venta, o None si no existe.
    """
    db = _get_db(db_session)
    return db.get(Venta, venta_id)


def editar_venta(
    venta_id: int,
    metodo_pago: str | None = None,
    anulada: bool | None = None,
    estado: str | None = None,
    db_session: Session | None = None,
) -> Venta | None:
    """Actualiza los campos disponibles de una venta y sincroniza los cambios pendientes.

    Args:
        venta_id: Identificador de la venta.
        metodo_pago: Método de pago registrado para la venta.
        anulada: Valor de anulación que se asigna si el modelo dispone del campo.
        estado: Estado que se asigna a la venta, si el modelo dispone del campo.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        El registro solicitado si existe; None si no se encuentra.
    """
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
    """Elimina una venta y sincroniza los cambios pendientes.

    Args:
        venta_id: Identificador de la venta.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        True si la operación se realizó; False si el registro no existe.
    """
    db = _get_db(db_session)
    venta = db.get(Venta, venta_id)
    if venta is None:
        return False
    db.delete(venta)
    db.flush()
    return True

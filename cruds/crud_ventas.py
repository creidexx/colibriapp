"""CRUD de ventas; las escrituras hacen flush para transacciones del servicio."""

from datetime import datetime

from sqlalchemy.orm import Session, joinedload, selectinload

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
    """Crea una cabecera y ejecuta ``flush``; el servicio confirma la operación.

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
    venta = Venta(
        fecha=fecha if fecha is not None else datetime.now(),
        cliente_id=cliente_id,
        metodo_pago=metodo_pago,
        total=float(total),
        anulada=False,
        estado=estado if estado is not None else "COMPLETADA",
    )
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
    """Crea un detalle y ejecuta ``flush``; el servicio confirma la operación.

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


def listar_ventas(
    db_session: Session | None = None,
    *,
    cliente_id: int | None = None,
    fecha_desde: datetime | None = None,
    fecha_hasta: datetime | None = None,
) -> list[Venta]:
    """Lista ventas y sus relaciones usadas por historiales.

    Args:
        cliente_id: Identificador opcional del cliente.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.
        fecha_desde: Límite inferior opcional de fecha.
        fecha_hasta: Límite superior opcional de fecha.

    Returns:
        Ventas ordenadas con cliente y líneas/productos relacionados precargados.
    """
    db = _get_db(db_session)
    query = db.query(Venta).options(
        joinedload(Venta.cliente),
        selectinload(Venta.detalles).joinedload(DetalleVenta.producto),
    )
    if cliente_id is not None:
        query = query.filter(Venta.cliente_id == cliente_id)
    if fecha_desde is not None:
        query = query.filter(Venta.fecha >= fecha_desde)
    if fecha_hasta is not None:
        query = query.filter(Venta.fecha <= fecha_hasta)
    return query.order_by(Venta.fecha.desc(), Venta.id.desc()).all()


def obtener_venta(
    venta_id: int,
    db_session: Session | None = None,
) -> Venta | None:
    """Obtiene una venta con cliente, líneas y productos relacionados precargados.

    Args:
        venta_id: Identificador de la venta.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Venta encontrada o None.
    """
    db = _get_db(db_session)
    return (
        db.query(Venta)
        .options(
            joinedload(Venta.cliente),
            selectinload(Venta.detalles).joinedload(DetalleVenta.producto),
        )
        .filter(Venta.id == venta_id)
        .one_or_none()
    )


def editar_venta(
    venta_id: int,
    metodo_pago: str | None = None,
    anulada: bool | None = None,
    estado: str | None = None,
    db_session: Session | None = None,
) -> Venta | None:
    """Actualiza campos de una venta y ejecuta ``flush`` sin confirmar.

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
    if metodo_pago is not None:
        venta.metodo_pago = metodo_pago
    if anulada is not None:
        venta.anulada = bool(anulada)
    if estado is not None:
        venta.estado = estado
    db.flush()
    return venta


def eliminar_venta(
    venta_id: int,
    db_session: Session | None = None,
) -> bool:
    """Elimina una venta y ejecuta ``flush`` sin confirmar.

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

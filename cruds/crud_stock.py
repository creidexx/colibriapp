"""Consultas y escrituras ORM para movimientos de inventario."""

from datetime import datetime

from sqlalchemy.orm import Session

from consistencia.database import session
from consistencia.models import MovimientoInventario


def _get_db(db_session: Session | None = None) -> Session:
    """Selecciona la sesión ORM recibida o la sesión compartida.

    Args:
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La sesión recibida o la sesión SQLAlchemy compartida.
    """
    return db_session if db_session is not None else session


def _normalizar_tipo(tipo: str) -> str:
    """Limpia y convierte a mayúsculas el tipo de movimiento.

    Args:
        tipo: Tipo de movimiento, registro o dato que se consulta.

    Returns:
        El tipo de movimiento sin espacios y en mayúsculas.

    Raises:
        ValueError: Cuando los datos no cumplen las validaciones del flujo.
    """
    tipo_limpio = str(tipo or "").strip().upper()
    if not tipo_limpio:
        raise ValueError("El tipo de movimiento de inventario es obligatorio.")
    return tipo_limpio


def _construir_movimiento_orm(datos: dict) -> MovimientoInventario:
    """Construye un movimiento ORM con los campos admitidos por el modelo.

    Args:
        datos: Valores candidatos a asignarse al modelo ORM.

    Returns:
        Una instancia de MovimientoInventario con los atributos reconocidos.
    """
    atributos_validos = {
        clave: valor
        for clave, valor in datos.items()
        if hasattr(MovimientoInventario, clave)
    }
    return MovimientoInventario(**atributos_validos)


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
    """Registra un movimiento de inventario y deja los cambios pendientes en la sesión.

    Args:
        producto_id: Identificador del producto.
        tipo: Tipo de movimiento, registro o dato que se consulta.
        cantidad: Unidades que se registran, consultan o validan.
        stock_anterior: Existencias antes del movimiento.
        stock_nuevo: Existencias después del movimiento.
        costo_unitario: Costo unitario aplicado al detalle o movimiento.
        motivo: Motivo opcional del movimiento o ajuste.
        referencia_origen: Referencia opcional del documento o de la operación de origen.
        detalle_compra_id: Identificador del detalle de compra relacionado.
        detalle_venta_id: Identificador del detalle de venta relacionado.
        fecha: Fecha de la operación; puede omitirse para usar la fecha actual.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La instancia de MovimientoInventario agregada a la sesión.

    Raises:
        ValueError: Cuando los datos no cumplen las validaciones del flujo.
    """
    db = _get_db(db_session)

    if producto_id is None or int(producto_id) <= 0:
        raise ValueError("El producto_id debe ser un entero positivo válido.")

    tipo_normalizado = _normalizar_tipo(tipo)
    cant_int = int(cantidad)
    if cant_int == 0:
        raise ValueError("La cantidad de un movimiento de inventario no puede ser cero.")

    stock_ant_int = int(stock_anterior)
    stock_nvo_int = int(stock_nuevo)
    costo_float = float(costo_unitario) if costo_unitario is not None else None
    motivo_limpio = motivo.strip() if isinstance(motivo, str) and motivo.strip() else None
    ref_limpia = (
        referencia_origen.strip()
        if isinstance(referencia_origen, str) and referencia_origen.strip()
        else None
    )

    payload = {
        "producto_id": int(producto_id),
        "id_producto": int(producto_id),
        "tipo": tipo_normalizado,
        "tipo_movimiento": tipo_normalizado,
        "cantidad": cant_int,
        "costo_unitario": costo_float,
        "motivo": motivo_limpio,
        "stock_anterior": stock_ant_int,
        "stock_nuevo": stock_nvo_int,
        "referencia_origen": ref_limpia,
        "detalle_compra_id": detalle_compra_id,
        "id_detalle_compra": detalle_compra_id,
        "detalle_venta_id": detalle_venta_id,
        "id_detalle_venta": detalle_venta_id,
        "fecha": fecha or datetime.now(),
    }

    movimiento = _construir_movimiento_orm(payload)
    db.add(movimiento)
    db.flush()
    return movimiento


def listar_movimientos(
    producto_id: int | None = None,
    tipo: str | None = None,
    referencia_origen: str | None = None,
    limite: int | None = None,
    db_session: Session | None = None,
) -> list[MovimientoInventario]:
    """Lista movimientos de inventario con filtros opcionales.

    Args:
        producto_id: Identificador del producto.
        tipo: Tipo de movimiento, registro o dato que se consulta.
        referencia_origen: Referencia opcional del documento o de la operación de origen.
        limite: Número máximo de resultados cuando se aplica.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La lista de registros que satisface la consulta.
    """
    db = _get_db(db_session)
    query = db.query(MovimientoInventario)

    if producto_id is not None:
        if hasattr(MovimientoInventario, "producto_id"):
            query = query.filter(MovimientoInventario.producto_id == int(producto_id))
        elif hasattr(MovimientoInventario, "id_producto"):
            query = query.filter(MovimientoInventario.id_producto == int(producto_id))

    if tipo is not None and str(tipo).strip():
        tipo_norm = _normalizar_tipo(tipo)
        if hasattr(MovimientoInventario, "tipo"):
            query = query.filter(MovimientoInventario.tipo == tipo_norm)
        elif hasattr(MovimientoInventario, "tipo_movimiento"):
            query = query.filter(MovimientoInventario.tipo_movimiento == tipo_norm)

    if referencia_origen is not None and str(referencia_origen).strip():
        if hasattr(MovimientoInventario, "referencia_origen"):
            query = query.filter(
                MovimientoInventario.referencia_origen == str(referencia_origen).strip()
            )

    query = query.order_by(
        MovimientoInventario.fecha.desc(),
        MovimientoInventario.id.desc(),
    )

    if limite is not None and int(limite) > 0:
        query = query.limit(int(limite))

    return query.all()


def listar_movimientos_por_producto(
    producto_id: int,
    tipo: str | None = None,
    db_session: Session | None = None,
) -> list[MovimientoInventario]:
    """Lista movimientos asociados a un producto.

    Args:
        producto_id: Identificador del producto.
        tipo: Tipo de movimiento, registro o dato que se consulta.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La lista de registros que satisface la consulta.
    """
    return listar_movimientos(
        producto_id=producto_id,
        tipo=tipo,
        db_session=db_session,
    )


def obtener_movimiento(
    movimiento_id: int,
    db_session: Session | None = None,
) -> MovimientoInventario | None:
    """Busca un movimiento de inventario por identificador.

    Args:
        movimiento_id: Identificador del movimiento de inventario.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        El registro solicitado si existe; None si no se encuentra.
    """
    db = _get_db(db_session)
    return db.get(MovimientoInventario, int(movimiento_id))


def obtener_ultimo_movimiento(
    producto_id: int,
    db_session: Session | None = None,
) -> MovimientoInventario | None:
    """Obtiene el movimiento más reciente de un producto.

    Args:
        producto_id: Identificador del producto.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        El registro solicitado si existe; None si no se encuentra.
    """
    movimientos = listar_movimientos(
        producto_id=producto_id,
        limite=1,
        db_session=db_session,
    )
    return movimientos[0] if movimientos else None

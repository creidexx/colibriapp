"""Registro de ventas, devoluciones y anulaciones."""

from datetime import datetime
from decimal import Decimal
from typing import TypedDict

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from comun.enums import EstadoVenta, TipoMovimientoInventario
from comun.errores import (
    EntidadNoEncontrada,
    ErrorValidacion,
    ReglaNegocioError,
    StockInsuficienteError,
)
from comun.normalizacion import normalizar_entero, normalizar_monto
from consistencia.database import session
from consistencia.models import (
    Cliente,
    DetalleDevolucionVenta,
    DetalleVenta,
    DevolucionVenta,
    Producto,
    Venta,
)
from cruds.crud_stock import crear_movimiento
from cruds.crud_ventas import (
    crear_detalle_venta,
    crear_venta,
    listar_ventas as crud_listar_ventas,
    obtener_venta as crud_obtener_venta,
)


class _ItemDevolucionVentaPreparado(TypedDict):
    """Datos validados de una línea de devolución de venta.

    Keys:
        detalle: Detalle original de venta.
        producto: Producto al que se repone stock.
        cantidad: Unidades que se devuelven.
        precio_unitario: Precio original de venta.
        subtotal: Importe que se reembolsa por la línea.
    """

    detalle: DetalleVenta
    producto: Producto
    cantidad: int
    precio_unitario: float
    subtotal: float


def _get_db(db_session: Session | None = None) -> Session:
    """Selecciona la sesión ORM recibida o la sesión compartida.

    Args:
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La sesión recibida o la sesión SQLAlchemy compartida.
    """
    return db_session if db_session is not None else session


def _parsear_fecha(fecha) -> datetime:
    """Convierte la fecha recibida a datetime o usa la fecha actual.

    Args:
        fecha: Fecha de la operación; puede omitirse para usar la fecha actual.

    Returns:
        La fecha convertida a datetime.

    Raises:
        ErrorValidacion: Cuando el formato de fecha no es válido.
    """
    if fecha is None:
        return datetime.now()
    if isinstance(fecha, datetime):
        return fecha
    if isinstance(fecha, str):
        texto = fecha.strip()
        if not texto:
            return datetime.now()
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
            try:
                return datetime.strptime(texto, fmt)
            except ValueError:
                continue
        try:
            return datetime.fromisoformat(texto)
        except ValueError as exc:
            raise ErrorValidacion(
                "Formato de fecha inválido para la venta."
            ) from exc
    raise ErrorValidacion("Formato de fecha inválido para la venta.")


def _limpiar_texto_opcional(valor) -> str | None:
    """Recorta un texto opcional y convierte los vacíos en None.

    Args:
        valor: Valor que se valida o normaliza.

    Returns:
        El texto recortado o None si está vacío.
    """
    if valor is None:
        return None
    texto = str(valor).strip()
    return texto if texto else None


def _es_venta_anulada(venta: Venta) -> bool:
    """Indica si una venta se encuentra en estado ANULADA."""
    return (
        bool(venta.anulada)
        or str(venta.estado or "").upper() == EstadoVenta.ANULADA.value
    )


def _cantidades_devueltas_venta(db: Session, venta_id: int) -> dict[int, int]:
    """Suma las unidades ya devueltas por detalle de venta.

    Args:
        db: Sesión SQLAlchemy que participa en la operación.
        venta_id: Identificador de la venta.

    Returns:
        Mapa de identificador de detalle a unidades devueltas.
    """
    filas = (
        db.query(
            DetalleDevolucionVenta.detalle_venta_id,
            func.sum(DetalleDevolucionVenta.cantidad),
        )
        .join(
            DevolucionVenta,
            DetalleDevolucionVenta.devolucion_venta_id == DevolucionVenta.id,
        )
        .filter(DevolucionVenta.venta_id == venta_id)
        .group_by(DetalleDevolucionVenta.detalle_venta_id)
        .all()
    )
    return {int(detalle_id): int(cantidad or 0) for detalle_id, cantidad in filas}


def registrar_venta(
    items: list[dict],
    cliente_id: int | None = None,
    metodo_pago: str = "Efectivo",
    fecha=None,
    db_session: Session | None = None,
) -> Venta:
    """Registra venta, detalles, descuento de stock y Kardex de forma atómica.

    Args:
        items: Líneas de productos incluidas en la operación.
        cliente_id: Identificador opcional del cliente asociado.
        metodo_pago: Método de pago registrado para la venta.
        fecha: Fecha de la operación; puede omitirse para usar la fecha actual.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La venta confirmada con sus detalles asociados.

    Raises:
        ErrorValidacion: Si los datos de entrada o montos no son válidos.
        EntidadNoEncontrada: Si el cliente o algún producto no existe.
        StockInsuficienteError: Si el stock disponible no cubre la cantidad solicitada.
    """
    db = _get_db(db_session)

    if not items or not isinstance(items, list):
        raise ErrorValidacion("La venta debe incluir al menos un producto.")

    metodo_limpio = _limpiar_texto_opcional(metodo_pago) or "Efectivo"
    fecha_venta = _parsear_fecha(fecha)

    try:
        if cliente_id is not None:
            cliente_id = normalizar_entero(
                cliente_id,
                "cliente_id",
                minimo=1,
            )
            cliente = db.get(Cliente, cliente_id)
            if cliente is None:
                raise EntidadNoEncontrada(f"El cliente con id {cliente_id} no existe.")

        items_preparados: list[dict] = []
        cantidades_por_producto: dict[int, int] = {}
        total_venta = Decimal("0.00")

        for item in items:
            if not isinstance(item, dict) or "producto_id" not in item:
                raise ErrorValidacion("Cada ítem de venta debe incluir 'producto_id'.")

            producto_id_raw = item["producto_id"]
            producto_id = normalizar_entero(
                producto_id_raw,
                "producto_id",
                minimo=1,
            )
            producto = db.get(Producto, producto_id)
            if producto is None:
                raise EntidadNoEncontrada(
                    f"El producto con id {producto_id_raw} no existe."
                )

            cantidad_raw = item.get("cantidad", item.get("cantidad_vendida", 0))
            cantidad = normalizar_entero(
                cantidad_raw,
                f"cantidad vendida para '{producto.nombre}'",
                minimo=1,
            )

            stock_disponible = int(producto.stock_actual or 0)  # type: ignore[arg-type]
            producto_id = int(producto.id)  # type: ignore[arg-type]
            cantidad_acumulada = cantidades_por_producto.get(producto_id, 0) + cantidad
            if stock_disponible < cantidad_acumulada:
                raise StockInsuficienteError(
                    f"Stock insuficiente para '{producto.nombre}': "
                    f"disponible {stock_disponible}, solicitado {cantidad_acumulada}."
                )
            cantidades_por_producto[producto_id] = cantidad_acumulada

            precio_raw = item.get("precio_unitario", producto.precio_venta)
            if precio_raw is None or isinstance(precio_raw, bool):
                raise ErrorValidacion(
                    f"El precio unitario para '{producto.nombre}' no es válido."
                )
            precio_decimal = normalizar_monto(
                precio_raw,
                f"precio unitario para '{producto.nombre}'",
            )

            subtotal_decimal = normalizar_monto(
                Decimal(cantidad) * precio_decimal,
                f"subtotal de '{producto.nombre}'",
            )
            total_venta += subtotal_decimal
            costo_ref_decimal = normalizar_monto(
                producto.costo_actual or 0.0,
                f"costo actual de '{producto.nombre}'",
            )

            items_preparados.append(
                {
                    "producto": producto,
                    "cantidad": cantidad,
                    "precio_unitario": float(precio_decimal),
                    "costo_unitario_referencia": float(costo_ref_decimal),
                    "subtotal": float(subtotal_decimal),
                }
            )

        venta = crear_venta(
            cliente_id=int(cliente_id) if cliente_id is not None else None,
            metodo_pago=metodo_limpio,
            total=float(total_venta),
            fecha=fecha_venta,
            estado=EstadoVenta.COMPLETADA.value,
            db_session=db,
        )

        for prep in items_preparados:
            producto = prep["producto"]
            if producto is None:
                raise EntidadNoEncontrada(
                    "El producto asociado al ítem no existe."
                )

            cantidad = int(prep["cantidad"])
            precio_unit = float(prep["precio_unitario"])
            costo_unit_float = float(prep["costo_unitario_referencia"])
            subtotal_float = float(prep["subtotal"])

            stock_anterior = int(producto.stock_actual or 0)  # type: ignore[arg-type]
            stock_nuevo = stock_anterior - cantidad
            producto.stock_actual = int(stock_nuevo)  # type: ignore[assignment]

            detalle = crear_detalle_venta(
                venta_id=int(venta.id),  # type: ignore[arg-type]
                producto_id=int(producto.id),  # type: ignore[arg-type]
                cantidad_vendida=cantidad,
                precio_unitario=precio_unit,
                costo_unitario_referencia=costo_unit_float,
                subtotal=subtotal_float,
                db_session=db,
            )

            crear_movimiento(
                producto_id=int(producto.id),  # type: ignore[arg-type]
                tipo=TipoMovimientoInventario.VENTA.value,
                cantidad=-cantidad,
                stock_anterior=stock_anterior,
                stock_nuevo=stock_nuevo,
                costo_unitario=costo_unit_float,
                motivo=f"Venta POS #{venta.id}",
                referencia_origen=(
                    f"{TipoMovimientoInventario.VENTA.value}:{venta.id}:DETALLE:{detalle.id}"
                ),
                detalle_venta_id=int(detalle.id),  # type: ignore[arg-type]
                fecha=fecha_venta,
                db_session=db,
            )

        db.commit()
        db.refresh(venta)
        return venta
    except Exception:
        db.rollback()
        raise


def listar_ventas(
    fecha_desde: str | None = None,
    fecha_hasta: str | None = None,
    cliente_id: int | None = None,
    termino: str | None = None,
    db_session: Session | None = None,
) -> list[dict]:
    """Lista ventas filtradas por fechas, cliente o texto.

    Args:
        fecha_desde: Límite inicial opcional del rango de fechas.
        fecha_hasta: Límite final opcional del rango de fechas.
        cliente_id: Identificador opcional del cliente.
        termino: Texto opcional usado para filtrar resultados.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Lista de diccionarios de ventas que satisfacen los filtros.

    Raises:
        ErrorValidacion: Si las fechas no son válidas o el rango está invertido.
    """
    db = _get_db(db_session)
    f_desde = _parsear_fecha(fecha_desde) if _limpiar_texto_opcional(fecha_desde) else None
    f_hasta = None
    if _limpiar_texto_opcional(fecha_hasta):
        parsed_hasta = _parsear_fecha(fecha_hasta)
        f_hasta = parsed_hasta.replace(
            hour=23, minute=59, second=59, microsecond=999999
        )
    if f_desde is not None and f_hasta is not None and f_desde > f_hasta:
        raise ErrorValidacion("La fecha desde no puede ser posterior a la fecha hasta.")

    ventas = crud_listar_ventas(
        db_session=db,
        cliente_id=cliente_id,
        fecha_desde=f_desde,
        fecha_hasta=f_hasta,
    )
    termino_limpio = (termino or "").strip().lower()
    resultado: list[dict] = []

    for venta in ventas:
        if cliente_id is not None and venta.cliente_id != cliente_id:
            continue
        if f_desde and venta.fecha < f_desde:  # type: ignore[operator]
            continue
        if f_hasta and venta.fecha > f_hasta:  # type: ignore[operator]
            continue

        cliente_obj = getattr(venta, "cliente", None)
        cliente_nombre = (
            str(cliente_obj.nombre)
            if cliente_obj is not None
            else (
                "Mostrador / Sin cliente"
                if venta.cliente_id is None
                else f"Cliente #{venta.cliente_id}"
            )
        )

        detalles_list = getattr(venta, "detalles", []) or []
        if termino_limpio:
            coincide_cabecera = (
                termino_limpio in cliente_nombre.lower()
                or termino_limpio in str(venta.metodo_pago or "").lower()
                or termino_limpio in str(venta.estado or "").lower()
            )
            coincide_detalle = any(
                termino_limpio
                in str(
                    d.producto.nombre if getattr(d, "producto", None) is not None else ""
                ).lower()
                for d in detalles_list
            )
            if not (coincide_cabecera or coincide_detalle):
                continue

        cantidad_unidades = sum(int(d.cantidad_vendida or 0) for d in detalles_list)
        resultado.append(
            {
                "id": venta.id,
                "fecha": venta.fecha,
                "cliente_id": venta.cliente_id,
                "cliente_nombre": cliente_nombre,
                "metodo_pago": venta.metodo_pago,
                "total": float(venta.total or 0.0),  # type: ignore[arg-type]
                "estado": venta.estado,
                "anulada": bool(venta.anulada),
                "cantidad_unidades": cantidad_unidades,
                "cantidad_items": len(detalles_list),
            }
        )

    return resultado


def obtener_venta(venta_id: int, db_session: Session | None = None) -> dict:
    """Devuelve una venta y falla explícitamente si no existe.

    Args:
        venta_id: Identificador de la venta.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Datos de cabecera y detalles de venta.

    Raises:
        EntidadNoEncontrada: Si no existe la venta solicitada.
    """
    db = _get_db(db_session)
    venta = crud_obtener_venta(venta_id, db_session=db)
    if venta is None:
        raise EntidadNoEncontrada(f"La venta con id {venta_id} no existe.")

    cliente_obj = getattr(venta, "cliente", None)
    cliente_nombre = (
        str(cliente_obj.nombre)
        if cliente_obj is not None
        else (
            "Mostrador / Sin cliente"
            if venta.cliente_id is None
            else f"Cliente #{venta.cliente_id}"
        )
    )

    detalles: list[dict] = []
    cantidades_devueltas = _cantidades_devueltas_venta(db, venta_id)
    for det in getattr(venta, "detalles", []) or []:
        prod_obj = getattr(det, "producto", None)
        prod_nombre = (
            prod_obj.nombre if prod_obj is not None else f"Producto #{det.producto_id}"
        )
        cantidad_vendida = int(det.cantidad_vendida or 0)  # type: ignore[arg-type]
        cantidad_devuelta = cantidades_devueltas.get(int(det.id), 0)  # type: ignore[arg-type]
        detalles.append(
            {
                "id": det.id,
                "producto_id": det.producto_id,
                "producto": prod_nombre,
                "cantidad_vendida": cantidad_vendida,
                "cantidad_devuelta": cantidad_devuelta,
                "cantidad_disponible_devolucion": max(
                    cantidad_vendida - cantidad_devuelta, 0
                ),
                "precio_unitario": float(det.precio_unitario or 0.0),  # type: ignore[arg-type]
                "costo_unitario_referencia": float(
                    det.costo_unitario_referencia or 0.0  # type: ignore[arg-type]
                ),
                "subtotal": float(det.subtotal or 0.0),  # type: ignore[arg-type]
            }
        )

    return {
        "id": venta.id,
        "fecha": venta.fecha,
        "cliente_id": venta.cliente_id,
        "cliente_nombre": cliente_nombre,
        "metodo_pago": venta.metodo_pago,
        "total": float(venta.total or 0.0),  # type: ignore[arg-type]
        "estado": venta.estado,
        "anulada": bool(venta.anulada),
        "detalles": detalles,
    }


def registrar_devolucion_venta(
    venta_id: int,
    items: list[dict],
    metodo_reembolso: str,
    observaciones: str | None = None,
    fecha=None,
    db_session: Session | None = None,
) -> dict:
    """Registra la devolución y reposición de stock de forma atómica.

    Args:
        venta_id: Identificador de la venta.
        items: Líneas de productos incluidas en la operación.
        metodo_reembolso: Método con el que se registra el reembolso.
        observaciones: Observaciones opcionales de la operación.
        fecha: Fecha de la operación; puede omitirse para usar la fecha actual.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Diccionario con el identificador, reembolso y total de la devolución.

    Raises:
        ErrorValidacion: Si los datos de la devolución o el método no son válidos.
        EntidadNoEncontrada: Si la venta o algún producto asociado no existe.
        ReglaNegocioError: Si la venta está anulada o excede unidades disponibles.
    """
    db = _get_db(db_session)
    if not isinstance(items, list) or not items:
        raise ErrorValidacion(
            "La devolución debe incluir al menos una línea de venta."
        )

    metodos = {"EFECTIVO": "Efectivo", "TRANSFERENCIA": "Transferencia"}
    metodo = _limpiar_texto_opcional(metodo_reembolso)
    metodo_normalizado = metodos.get(metodo.upper()) if metodo else None
    if metodo_normalizado is None:
        raise ErrorValidacion(
            "El reembolso debe registrarse como Efectivo o Transferencia."
        )

    cantidades_solicitadas: dict[int, int] = {}
    for item in items:
        if not isinstance(item, dict):
            raise ErrorValidacion("Cada línea de devolución debe ser un objeto válido.")
        detalle_id_raw = item.get("detalle_venta_id", item.get("detalle_id"))
        cantidad_raw = item.get("cantidad")
        if detalle_id_raw is None or isinstance(detalle_id_raw, bool):
            raise ErrorValidacion("Cada línea debe incluir un detalle de venta válido.")
        detalle_id = normalizar_entero(
            detalle_id_raw,
            "detalle_venta_id",
            minimo=1,
        )
        cantidad = normalizar_entero(
            cantidad_raw,
            "cantidad devuelta",
            minimo=1,
        )
        cantidades_solicitadas[detalle_id] = (
            cantidades_solicitadas.get(detalle_id, 0) + cantidad
        )

    try:
        venta = db.get(Venta, venta_id)
        if venta is None:
            raise EntidadNoEncontrada(f"La venta con id {venta_id} no existe.")
        if _es_venta_anulada(venta):
            raise ReglaNegocioError("No se puede devolver una venta anulada.")

        devoluciones_existentes = _cantidades_devueltas_venta(db, venta_id)
        detalles_preparados: list[_ItemDevolucionVentaPreparado] = []
        total_reembolsado = Decimal("0.00")
        for detalle_id, cantidad in cantidades_solicitadas.items():
            detalle = db.get(DetalleVenta, detalle_id)
            if detalle is None or detalle.venta_id != venta_id:
                raise ReglaNegocioError(
                    f"El detalle de venta #{detalle_id} no pertenece a la venta #{venta_id}."
                )
            cantidad_vendida = int(detalle.cantidad_vendida or 0)  # type: ignore[arg-type]
            cantidad_devuelta = devoluciones_existentes.get(detalle_id, 0)
            disponible = cantidad_vendida - cantidad_devuelta
            if cantidad > disponible:
                raise ReglaNegocioError(
                    f"Solo quedan {disponible} unidad(es) disponibles para devolver "
                    f"del detalle #{detalle_id}."
                )
            producto = db.get(Producto, int(detalle.producto_id))  # type: ignore[arg-type]
            if producto is None:
                raise EntidadNoEncontrada(
                    f"El producto del detalle de venta #{detalle_id} ya no existe."
                )
            precio = normalizar_monto(detalle.precio_unitario, "precio unitario")
            subtotal = normalizar_monto(
                precio * cantidad,
                "subtotal reembolsado",
            )
            total_reembolsado += subtotal
            detalles_preparados.append(
                {
                    "detalle": detalle,
                    "producto": producto,
                    "cantidad": cantidad,
                    "precio_unitario": float(precio),
                    "subtotal": float(subtotal),
                }
            )

        devolucion = DevolucionVenta(
            venta_id=venta_id,
            fecha=_parsear_fecha(fecha),
            metodo_reembolso=metodo_normalizado,
            total_reembolsado=float(total_reembolsado),
            observaciones=_limpiar_texto_opcional(observaciones),
        )
        db.add(devolucion)
        db.flush()

        for prep in detalles_preparados:
            detalle_original = prep["detalle"]
            producto = prep["producto"]
            detalle_devolucion = DetalleDevolucionVenta(
                devolucion_venta_id=int(devolucion.id),  # type: ignore[arg-type]
                detalle_venta_id=int(detalle_original.id),  # type: ignore[arg-type]
                cantidad=prep["cantidad"],
                precio_unitario=prep["precio_unitario"],
                subtotal=prep["subtotal"],
            )
            db.add(detalle_devolucion)
            db.flush()

            cantidad = prep["cantidad"]
            stock_anterior = int(producto.stock_actual or 0)
            stock_nuevo = stock_anterior + cantidad
            producto.stock_actual = stock_nuevo
            crear_movimiento(
                producto_id=int(producto.id),
                tipo="DEVOLUCION_VENTA",
                cantidad=cantidad,
                stock_anterior=stock_anterior,
                stock_nuevo=stock_nuevo,
                costo_unitario=float(detalle_original.costo_unitario_referencia or 0.0),  # type: ignore[arg-type]
                motivo=f"Devolución de venta #{venta_id}",
                referencia_origen=(
                    f"DEVOLUCION_VENTA:{devolucion.id}:"
                    f"DETALLE:{detalle_devolucion.id}:VENTA:{venta_id}"
                ),
                detalle_venta_id=int(detalle_original.id),  # type: ignore[arg-type]
                fecha=devolucion.fecha,
                db_session=db,
            )

        unidades_vendidas = sum(
            int(detalle.cantidad_vendida or 0)  # type: ignore[arg-type]
            for detalle in venta.detalles
        )
        unidades_devueltas = sum(devoluciones_existentes.values()) + sum(
            cantidades_solicitadas.values()
        )
        venta.estado = (
            "DEVUELTA"
            if unidades_devueltas == unidades_vendidas
            else "DEVOLUCION_PARCIAL"
        )  # type: ignore[assignment]

        db.commit()
        db.refresh(devolucion)
        return {
            "id": devolucion.id,
            "venta_id": venta_id,
            "fecha": devolucion.fecha,
            "metodo_reembolso": devolucion.metodo_reembolso,
            "total_reembolsado": float(devolucion.total_reembolsado),
            "observaciones": devolucion.observaciones,
        }
    except Exception:
        db.rollback()
        raise


def obtener_historial_ventas_producto(
    producto_id: int,
    db_session: Session | None = None,
) -> list[dict]:
    """Devuelve las ventas históricas de un producto.

    Args:
        producto_id: Identificador del producto.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Lista de ventas históricas del producto.
    """
    db = _get_db(db_session)
    filas = (
        db.query(DetalleVenta, Venta)
        .join(Venta, DetalleVenta.venta_id == Venta.id)
        .filter(DetalleVenta.producto_id == producto_id)
        .options(joinedload(Venta.cliente))
        .order_by(Venta.fecha.desc(), Venta.id.desc(), DetalleVenta.id.desc())
        .all()
    )

    historial: list[dict] = []
    for det, venta in filas:
        cliente_obj = getattr(venta, "cliente", None)
        cliente_nombre = (
            str(cliente_obj.nombre)
            if cliente_obj is not None
            else (
                "Mostrador / Sin cliente"
                if venta.cliente_id is None
                else f"Cliente #{venta.cliente_id}"
            )
        )
        historial.append(
            {
                "venta_id": venta.id,
                "detalle_id": det.id,
                "fecha": venta.fecha,
                "cliente_id": venta.cliente_id,
                "cliente_nombre": cliente_nombre,
                "metodo_pago": venta.metodo_pago,
                "cantidad_vendida": int(det.cantidad_vendida or 0),  # type: ignore[arg-type]
                "precio_unitario": float(det.precio_unitario or 0.0),  # type: ignore[arg-type]
                "subtotal": float(det.subtotal or 0.0),  # type: ignore[arg-type]
                "estado": venta.estado,
                "anulada": bool(venta.anulada),
            }
        )
    return historial


def anular_venta(venta_id: int, db_session: Session | None = None) -> dict:
    """Anula una venta sin devoluciones y repone el stock en una transacción.

    Args:
        venta_id: Identificador de la venta.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Diccionario con identificador, estado, marca de anulación y total.

    Raises:
        EntidadNoEncontrada: Si la venta o algún producto asociado no existe.
        ReglaNegocioError: Si la venta ya está anulada o tiene devoluciones.
    """
    db = _get_db(db_session)
    try:
        venta = db.get(Venta, venta_id)
        if venta is None:
            raise EntidadNoEncontrada(f"La venta con id {venta_id} no existe.")

        if _es_venta_anulada(venta):
            raise ReglaNegocioError(
                f"La venta #{venta_id} ya se encuentra anulada."
            )
        if (
            db.query(DevolucionVenta.id)
            .filter(DevolucionVenta.venta_id == venta_id)
            .first()
            is not None
        ):
            raise ReglaNegocioError(
                "No se puede anular una venta que ya tiene devoluciones registradas."
            )

        fecha_anulacion = datetime.now()
        for det in getattr(venta, "detalles", []) or []:
            producto = db.get(Producto, int(det.producto_id))  # type: ignore[arg-type]
            if producto is None:
                raise EntidadNoEncontrada(
                    f"El producto del detalle de venta #{det.id} ya no existe."
                )

            cantidad = int(det.cantidad_vendida or 0)  # type: ignore[arg-type]
            stock_anterior = int(producto.stock_actual or 0)  # type: ignore[arg-type]
            stock_nuevo = stock_anterior + cantidad
            producto.stock_actual = int(stock_nuevo)  # type: ignore[assignment]

            crear_movimiento(
                producto_id=int(producto.id),  # type: ignore[arg-type]
                tipo=TipoMovimientoInventario.ANULACION_VENTA.value,
                cantidad=cantidad,
                stock_anterior=stock_anterior,
                stock_nuevo=stock_nuevo,
                costo_unitario=float(det.costo_unitario_referencia or 0.0),  # type: ignore[arg-type]
                motivo=f"Anulación de venta #{venta.id}",
                referencia_origen=(
                    f"{TipoMovimientoInventario.ANULACION_VENTA.value}:{venta.id}:DETALLE:{det.id}"
                ),
                detalle_venta_id=int(det.id),  # type: ignore[arg-type]
                fecha=fecha_anulacion,
                db_session=db,
            )

        venta.anulada = True  # type: ignore[assignment]
        venta.estado = EstadoVenta.ANULADA.value  # type: ignore[assignment]

        db.commit()
        db.refresh(venta)
        return {
            "id": venta.id,
            "estado": venta.estado,
            "anulada": bool(venta.anulada),
            "total": float(venta.total or 0.0),  # type: ignore[arg-type]
        }
    except Exception:
        db.rollback()
        raise

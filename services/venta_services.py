"""Registro de ventas, devoluciones y anulaciones."""

from datetime import datetime
from typing import TypedDict

from sqlalchemy import func
from sqlalchemy.orm import Session

from comun.errores import EntidadNoEncontrada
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
from cruds.crud_ventas import crear_detalle_venta, crear_venta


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
        ValueError: Cuando los datos no cumplen las validaciones del flujo.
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
        return datetime.fromisoformat(texto)
    raise ValueError("Formato de fecha inválido para la venta.")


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
        cliente_id: Identificador del cliente asociado o consultado.
        metodo_pago: Método de pago registrado para la venta.
        fecha: Fecha de la operación; puede omitirse para usar la fecha actual.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La venta confirmada con sus detalles asociados.

    Raises:
        ValueError: Cuando los datos no cumplen las validaciones del flujo.
    """
    db = _get_db(db_session)

    if not items or not isinstance(items, list):
        raise ValueError("La venta debe incluir al menos un producto.")

    metodo_limpio = _limpiar_texto_opcional(metodo_pago) or "Efectivo"
    fecha_venta = _parsear_fecha(fecha)

    try:
        if cliente_id is not None:
            if isinstance(cliente_id, bool):
                raise ValueError("El 'cliente_id' debe ser un entero válido.")
            cliente = db.get(Cliente, int(cliente_id))
            if cliente is None:
                raise EntidadNoEncontrada(f"El cliente con id {cliente_id} no existe.")

        items_preparados: list[dict] = []
        cantidades_por_producto: dict[int, int] = {}
        total_venta = 0.0

        for item in items:
            if not isinstance(item, dict) or "producto_id" not in item:
                raise ValueError("Cada ítem de venta debe incluir 'producto_id'.")

            producto_id_raw = item["producto_id"]
            if producto_id_raw is None or isinstance(producto_id_raw, bool):
                raise ValueError("El 'producto_id' de cada ítem debe ser un entero válido.")

            producto = db.get(Producto, int(producto_id_raw))
            if producto is None:
                raise EntidadNoEncontrada(
                    f"El producto con id {producto_id_raw} no existe."
                )

            cantidad_raw = item.get("cantidad", item.get("cantidad_vendida", 0))
            if isinstance(cantidad_raw, bool):
                raise ValueError("La cantidad vendida debe ser un número entero.")
            try:
                cantidad = int(cantidad_raw)
            except (TypeError, ValueError, OverflowError):
                raise ValueError("La cantidad vendida debe ser un número entero.")
            if not isinstance(cantidad_raw, str) and cantidad_raw != cantidad:
                raise ValueError("La cantidad vendida debe ser un número entero.")
            if cantidad <= 0:
                raise ValueError(
                    f"La cantidad vendida para '{producto.nombre}' debe ser mayor que cero."
                )

            stock_disponible = int(producto.stock_actual or 0)  # type: ignore[arg-type]
            producto_id = int(producto.id)  # type: ignore[arg-type]
            cantidad_acumulada = cantidades_por_producto.get(producto_id, 0) + cantidad
            if stock_disponible < cantidad_acumulada:
                raise ValueError(
                    f"Stock insuficiente para '{producto.nombre}': "
                    f"disponible {stock_disponible}, solicitado {cantidad_acumulada}."
                )
            cantidades_por_producto[producto_id] = cantidad_acumulada

            precio_raw = item.get("precio_unitario", producto.precio_venta)
            if precio_raw is None or isinstance(precio_raw, bool):
                raise ValueError(
                    f"El precio unitario para '{producto.nombre}' no es válido."
                )
            precio_unit = round(float(precio_raw), 2)
            if precio_unit < 0:
                raise ValueError(
                    f"El precio unitario para '{producto.nombre}' no puede ser negativo."
                )

            subtotal = round(cantidad * precio_unit, 2)
            total_venta = round(total_venta + subtotal, 2)
            costo_ref = round(float(producto.costo_actual or 0.0), 2)  # type: ignore[arg-type]

            items_preparados.append(
                {
                    "producto": producto,
                    "cantidad": cantidad,
                    "precio_unitario": precio_unit,
                    "costo_unitario_referencia": costo_ref,
                    "subtotal": subtotal,
                }
            )

        venta = crear_venta(
            cliente_id=int(cliente_id) if cliente_id is not None else None,
            metodo_pago=metodo_limpio,
            total=total_venta,
            fecha=fecha_venta,
            estado="COMPLETADA",
            db_session=db,
        )

        for prep in items_preparados:
            producto = prep["producto"]
            if producto is None:
                raise EntidadNoEncontrada(
                    "El producto asociado al ítem no existe."
                )

            cantidad = prep["cantidad"]
            precio_unit = prep["precio_unitario"]
            costo_ref = prep["costo_unitario_referencia"]
            subtotal = prep["subtotal"]

            stock_anterior = int(producto.stock_actual or 0)  # type: ignore[arg-type]
            stock_nuevo = stock_anterior - cantidad
            producto.stock_actual = int(stock_nuevo)  # type: ignore[assignment]

            detalle = crear_detalle_venta(
                venta_id=int(venta.id),  # type: ignore[arg-type]
                producto_id=int(producto.id),  # type: ignore[arg-type]
                cantidad_vendida=cantidad,
                precio_unitario=precio_unit,
                costo_unitario_referencia=costo_ref,
                subtotal=subtotal,
                db_session=db,
            )

            crear_movimiento(
                producto_id=int(producto.id),  # type: ignore[arg-type]
                tipo="VENTA",
                cantidad=-cantidad,
                stock_anterior=stock_anterior,
                stock_nuevo=stock_nuevo,
                costo_unitario=costo_ref,
                motivo=f"Venta POS #{venta.id}",
                referencia_origen=f"VENTA:{venta.id}:DETALLE:{detalle.id}",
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
        cliente_id: Identificador del cliente asociado o consultado.
        termino: Texto opcional usado para filtrar resultados.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Lista de diccionarios de ventas que satisfacen los filtros.
    """
    db = _get_db(db_session)
    ventas = db.query(Venta).order_by(Venta.fecha.desc(), Venta.id.desc()).all()

    f_desde = _parsear_fecha(fecha_desde) if _limpiar_texto_opcional(fecha_desde) else None
    f_hasta = None
    if _limpiar_texto_opcional(fecha_hasta):
        parsed_hasta = _parsear_fecha(fecha_hasta)
        f_hasta = parsed_hasta.replace(hour=23, minute=59, second=59)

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


def obtener_venta(venta_id: int, db_session: Session | None = None) -> dict | None:
    """Devuelve la cabecera y el detalle completo de una venta específica.

    Args:
        venta_id: Identificador de la venta.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Datos de cabecera y detalles de venta, o None si no existe.
    """
    db = _get_db(db_session)
    venta = db.get(Venta, venta_id)
    if venta is None:
        return None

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
        ValueError: Cuando los datos no cumplen las validaciones del flujo.
    """
    db = _get_db(db_session)
    if not isinstance(items, list) or not items:
        raise ValueError("La devolución debe incluir al menos una línea de venta.")

    metodos = {"EFECTIVO": "Efectivo", "TRANSFERENCIA": "Transferencia"}
    metodo = _limpiar_texto_opcional(metodo_reembolso)
    metodo_normalizado = metodos.get(metodo.upper()) if metodo else None
    if metodo_normalizado is None:
        raise ValueError("El reembolso debe registrarse como Efectivo o Transferencia.")

    cantidades_solicitadas: dict[int, int] = {}
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Cada línea de devolución debe ser un objeto válido.")
        detalle_id_raw = item.get("detalle_venta_id", item.get("detalle_id"))
        cantidad_raw = item.get("cantidad")
        if detalle_id_raw is None or isinstance(detalle_id_raw, bool):
            raise ValueError("Cada línea debe incluir un detalle de venta válido.")
        if cantidad_raw is None or isinstance(cantidad_raw, bool):
            raise ValueError("La cantidad devuelta debe ser un número entero.")
        try:
            detalle_id = int(detalle_id_raw)
            cantidad = int(cantidad_raw)
        except (TypeError, ValueError, OverflowError):
            raise ValueError("El detalle y la cantidad deben ser números enteros válidos.")
        if detalle_id <= 0 or cantidad <= 0 or (
            not isinstance(cantidad_raw, str) and cantidad_raw != cantidad
        ):
            raise ValueError("El detalle y la cantidad deben ser enteros positivos.")
        cantidades_solicitadas[detalle_id] = (
            cantidades_solicitadas.get(detalle_id, 0) + cantidad
        )

    try:
        venta = db.get(Venta, venta_id)
        if venta is None:
            raise EntidadNoEncontrada(f"La venta con id {venta_id} no existe.")
        if bool(venta.anulada) or str(venta.estado).upper() == "ANULADA":
            raise ValueError("No se puede devolver una venta anulada.")

        devoluciones_existentes = _cantidades_devueltas_venta(db, venta_id)
        detalles_preparados: list[_ItemDevolucionVentaPreparado] = []
        total_reembolsado = 0.0
        for detalle_id, cantidad in cantidades_solicitadas.items():
            detalle = db.get(DetalleVenta, detalle_id)
            if detalle is None or detalle.venta_id != venta_id:
                raise ValueError(
                    f"El detalle de venta #{detalle_id} no pertenece a la venta #{venta_id}."
                )
            cantidad_vendida = int(detalle.cantidad_vendida or 0)  # type: ignore[arg-type]
            cantidad_devuelta = devoluciones_existentes.get(detalle_id, 0)
            disponible = cantidad_vendida - cantidad_devuelta
            if cantidad > disponible:
                raise ValueError(
                    f"Solo quedan {disponible} unidad(es) disponibles para devolver "
                    f"del detalle #{detalle_id}."
                )
            producto = db.get(Producto, int(detalle.producto_id))  # type: ignore[arg-type]
            if producto is None:
                raise ValueError(
                    f"El producto del detalle de venta #{detalle_id} ya no existe."
                )
            precio = round(float(detalle.precio_unitario), 2)
            subtotal = round(precio * cantidad, 2)
            total_reembolsado = round(total_reembolsado + subtotal, 2)
            detalles_preparados.append(
                {
                    "detalle": detalle,
                    "producto": producto,
                    "cantidad": cantidad,
                    "precio_unitario": precio,
                    "subtotal": subtotal,
                }
            )

        devolucion = DevolucionVenta(
            venta_id=venta_id,
            fecha=_parsear_fecha(fecha),
            metodo_reembolso=metodo_normalizado,
            total_reembolsado=total_reembolsado,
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
            "DEVUELTA" if unidades_devueltas == unidades_vendidas else "DEVOLUCION_PARCIAL"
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
        ValueError: Cuando los datos no cumplen las validaciones del flujo.
    """
    db = _get_db(db_session)
    try:
        venta = db.get(Venta, venta_id)
        if venta is None:
            raise EntidadNoEncontrada(f"La venta con id {venta_id} no existe.")

        if bool(venta.anulada) or str(venta.estado).upper() == "ANULADA":
            raise ValueError(f"La venta #{venta_id} ya se encuentra anulada.")
        if (
            db.query(DevolucionVenta.id)
            .filter(DevolucionVenta.venta_id == venta_id)
            .first()
            is not None
        ):
            raise ValueError(
                "No se puede anular una venta que ya tiene devoluciones registradas."
            )

        fecha_anulacion = datetime.now()
        for det in getattr(venta, "detalles", []) or []:
            producto = db.get(Producto, int(det.producto_id))  # type: ignore[arg-type]
            if producto is None:
                raise ValueError(
                    f"El producto del detalle de venta #{det.id} ya no existe."
                )

            cantidad = int(det.cantidad_vendida or 0)  # type: ignore[arg-type]
            stock_anterior = int(producto.stock_actual or 0)  # type: ignore[arg-type]
            stock_nuevo = stock_anterior + cantidad
            producto.stock_actual = int(stock_nuevo)  # type: ignore[assignment]

            crear_movimiento(
                producto_id=int(producto.id),  # type: ignore[arg-type]
                tipo="ANULACION_VENTA",
                cantidad=cantidad,
                stock_anterior=stock_anterior,
                stock_nuevo=stock_nuevo,
                costo_unitario=float(det.costo_unitario_referencia or 0.0),  # type: ignore[arg-type]
                motivo=f"Anulación de venta #{venta.id}",
                referencia_origen=f"ANULACION_VENTA:{venta.id}:DETALLE:{det.id}",
                detalle_venta_id=int(det.id),  # type: ignore[arg-type]
                fecha=fecha_anulacion,
                db_session=db,
            )

        venta.anulada = True  # type: ignore[assignment]
        venta.estado = "ANULADA"  # type: ignore[assignment]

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

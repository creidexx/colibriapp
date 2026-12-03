from datetime import datetime
from sqlalchemy.orm import Session

from consistencia.database import session
from consistencia.models import Cliente, DetalleVenta, Producto, Venta
from cruds.crud_stock import crear_movimiento
from cruds.crud_ventas import crear_detalle_venta, crear_venta


def _get_db(db_session: Session | None = None) -> Session:
    return db_session if db_session is not None else session


def _parsear_fecha(fecha) -> datetime:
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
    if valor is None:
        return None
    texto = str(valor).strip()
    return texto if texto else None


def registrar_venta(
    items: list[dict],
    cliente_id: int | None = None,
    metodo_pago: str = "Efectivo",
    fecha=None,
    db_session: Session | None = None,
) -> Venta:
    """
    Registra una venta POS de forma atómica:
    1. Valida ítems, cantidades positivas, precios y existencia de cliente (si se indica).
    2. Verifica que cada producto tenga stock_actual suficiente antes de descontar.
    3. Crea la Venta y cada DetalleVenta, descuenta stock_actual y registra el movimiento
       de salida en el Kardex (movimientos_inventario).
    4. Confirma solo si todo es válido; hace rollback ante cualquier error.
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
                raise ValueError(f"El cliente con id {cliente_id} no existe.")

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
                raise ValueError(f"El producto con id {producto_id_raw} no existe.")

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
                raise ValueError("El producto asociado al ítem no existe.")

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
    """
    Lista ventas filtradas por rango de fechas, cliente_id y término de búsqueda
    (coincide en nombre del cliente, método de pago o nombre de producto vendido).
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
    """Devuelve la cabecera y el detalle completo de una venta específica."""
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
    for det in getattr(venta, "detalles", []) or []:
        prod_obj = getattr(det, "producto", None)
        prod_nombre = (
            prod_obj.nombre if prod_obj is not None else f"Producto #{det.producto_id}"
        )
        detalles.append(
            {
                "id": det.id,
                "producto_id": det.producto_id,
                "producto": prod_nombre,
                "cantidad_vendida": int(det.cantidad_vendida or 0),  # type: ignore[arg-type]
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


def obtener_historial_ventas_producto(
    producto_id: int,
    db_session: Session | None = None,
) -> list[dict]:
    """
    Devuelve la línea de tiempo de ventas de un producto maestro
    (fecha, venta_id, detalle_id, cliente, método de pago, cantidad_vendida,
    precio_unitario, subtotal y estado).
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
    """
    Anula una venta completada de forma atómica, devolviendo las unidades al
    stock_actual y registrando un movimiento ANULACION_VENTA en el Kardex.
    """
    db = _get_db(db_session)
    try:
        venta = db.get(Venta, venta_id)
        if venta is None:
            raise ValueError(f"La venta con id {venta_id} no existe.")

        if bool(venta.anulada) or str(venta.estado).upper() == "ANULADA":
            raise ValueError(f"La venta #{venta_id} ya se encuentra anulada.")

        fecha_anulacion = datetime.now()
        for det in getattr(venta, "detalles", []) or []:
            producto = db.get(Producto, int(det.producto_id))  # type: ignore[arg-type]
            if producto is None:
                continue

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
from datetime import datetime
from sqlalchemy.orm import Session

from consistencia.database import session
from consistencia.models import Compra, DetalleCompra, Producto, Proveedor
from cruds.crud_compras import crear_compra, crear_detalle_compra
from cruds.crud_stock import crear_movimiento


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
    raise ValueError("Formato de fecha inválido para la compra.")


def _limpiar_texto_opcional(valor) -> str | None:
    if valor is None:
        return None
    texto = str(valor).strip()
    return texto if texto else None


def _calcular_nuevo_costo(
    stock_anterior: int,
    costo_anterior: float | None,
    cantidad_comprada: int,
    costo_unitario: float,
    stock_nuevo: int,
    modo_costo: str = "ponderado",
) -> float:
    """Calcula el nuevo costo unitario del producto maestro al ingresar una compra."""
    if modo_costo == "ultimo" or stock_anterior <= 0 or costo_anterior is None:
        return round(float(costo_unitario), 2)

    promedio = (
        (stock_anterior * float(costo_anterior)) + (cantidad_comprada * float(costo_unitario))
    ) / stock_nuevo
    return round(promedio, 2)


def registrar_compra(
    proveedor_id: int | None,
    items: list[dict],
    proveedor_nombre: str | None = None,
    fecha=None,
    referencia_campana: str | None = None,
    observaciones: str | None = None,
    modo_costo: str = "ponderado",
    db_session: Session | None = None,
) -> Compra:
    """
    Registra una compra directa de forma atómica (sin lotes físicos ni FIFO):
    1. Valida proveedor/revista, ítems, cantidades y costos.
    2. Crea la cabecera Compra y cada DetalleCompra (con codigo_campana_proveedor opcional).
    3. Suma cantidad_comprada al stock_actual unificado del Producto maestro.
    4. Actualiza el costo_actual del Producto y registra el movimiento en el Kardex.
    5. Hace commit solo si todo es válido; hace rollback ante cualquier excepción.
    """
    db = _get_db(db_session)

    if not items or not isinstance(items, list):
        raise ValueError("La compra debe incluir al menos un producto.")

    if modo_costo not in ("ponderado", "ultimo"):
        raise ValueError("Modo de actualización de costo inválido. Use 'ponderado' o 'ultimo'.")

    try:
        proveedor_obj = None
        if proveedor_id is not None:
            proveedor_obj = db.get(Proveedor, proveedor_id)
            if proveedor_obj is None:
                raise ValueError(f"El proveedor con id {proveedor_id} no existe.")

        nombre_prov_final = (
            _limpiar_texto_opcional(proveedor_nombre)
            or (str(proveedor_obj.nombre).strip() if proveedor_obj is not None else "")
        )
        if not nombre_prov_final:
            raise ValueError("Debe indicar un proveedor o nombre de revista/campaña.")

        items_preparados: list[dict] = []
        total_compra = 0.0

        for item in items:
            if not isinstance(item, dict) or "producto_id" not in item:
                raise ValueError("Cada ítem de compra debe incluir 'producto_id'.")

            producto_id_raw = item["producto_id"]
            if producto_id_raw is None or isinstance(producto_id_raw, bool):
                raise ValueError("El 'producto_id' de cada ítem debe ser un entero válido.")

            producto = db.get(Producto, int(producto_id_raw))
            if producto is None:
                raise ValueError(f"El producto con id {producto_id_raw} no existe.")

            cantidad_raw = item.get("cantidad", item.get("cantidad_comprada", 0))
            if isinstance(cantidad_raw, bool):
                raise ValueError("La cantidad comprada debe ser un número entero.")
            try:
                cantidad = int(cantidad_raw)
            except (TypeError, ValueError, OverflowError):
                raise ValueError("La cantidad comprada debe ser un número entero.")
            if not isinstance(cantidad_raw, str) and cantidad_raw != cantidad:
                raise ValueError("La cantidad comprada debe ser un número entero.")
            if cantidad <= 0:
                raise ValueError(
                    f"La cantidad comprada para '{producto.nombre}' debe ser mayor que cero."
                )

            costo_raw = item.get("costo_unitario", 0.0)
            if isinstance(costo_raw, bool):
                raise ValueError("El costo unitario debe ser un número válido.")
            costo_unit = float(costo_raw)
            if costo_unit < 0:
                raise ValueError(
                    f"El costo unitario para '{producto.nombre}' no puede ser negativo."
                )

            codigo_campana = _limpiar_texto_opcional(
                item.get("codigo_campana_proveedor", item.get("codigo_campana"))
            )

            subtotal = round(cantidad * costo_unit, 2)
            total_compra = round(total_compra + subtotal, 2)

            items_preparados.append(
                {
                    "producto": producto,
                    "cantidad": cantidad,
                    "costo_unitario": round(costo_unit, 2),
                    "subtotal": subtotal,
                    "codigo_campana_proveedor": codigo_campana,
                }
            )

        ref_campana_limpia = _limpiar_texto_opcional(referencia_campana)
        obs_limpias = _limpiar_texto_opcional(observaciones)
        fecha_compra = _parsear_fecha(fecha)

        compra = crear_compra(
            proveedor_nombre=nombre_prov_final,
            total_pagado=total_compra,
            proveedor_id=proveedor_id,
            fecha=fecha_compra,
            referencia_campana=ref_campana_limpia,
            observaciones=obs_limpias,
            db_session=db,
        )

        for prep in items_preparados:
            producto = prep["producto"]
            cantidad = prep["cantidad"]
            costo_unit = prep["costo_unitario"]
            subtotal = prep["subtotal"]
            codigo_campana = prep["codigo_campana_proveedor"]

            stock_anterior = int(producto.stock_actual or 0)  # type: ignore[arg-type]
            stock_nuevo = stock_anterior + cantidad

            costo_anterior: float | None = (
                float(producto.costo_actual)  # type: ignore[arg-type]
                if producto.costo_actual is not None
                else None
            )
            nuevo_costo = _calcular_nuevo_costo(
                stock_anterior=stock_anterior,
                costo_anterior=costo_anterior,
                cantidad_comprada=cantidad,
                costo_unitario=costo_unit,
                stock_nuevo=stock_nuevo,
                modo_costo=modo_costo,
            )

            producto.stock_actual = int(stock_nuevo)  # type: ignore[assignment]
            producto.costo_actual = float(nuevo_costo)  # type: ignore[assignment]

            detalle = crear_detalle_compra(
                compra_id=int(compra.id),  # type: ignore[arg-type]
                producto_id=int(producto.id),  # type: ignore[arg-type]
                cantidad_comprada=cantidad,
                costo_unitario=costo_unit,
                subtotal=subtotal,
                codigo_campana_proveedor=codigo_campana,
                db_session=db,
            )

            partes_ref = [f"Compra #{compra.id}"]
            if ref_campana_limpia:
                partes_ref.append(ref_campana_limpia)
            if codigo_campana:
                partes_ref.append(f"Cód:{codigo_campana}")

            crear_movimiento(
                producto_id=int(producto.id),  # type: ignore[arg-type]
                tipo="COMPRA",
                cantidad=cantidad,
                stock_anterior=stock_anterior,
                stock_nuevo=stock_nuevo,
                costo_unitario=costo_unit,
                motivo=ref_campana_limpia or f"Compra directa #{compra.id}",
                referencia_origen=" | ".join(partes_ref),
                detalle_compra_id=int(detalle.id),  # type: ignore[arg-type]
                fecha=fecha_compra,
                db_session=db,
            )

        db.commit()
        db.refresh(compra)
        return compra
    except Exception:
        db.rollback()
        raise


def listar_compras(
    fecha_desde: str | None = None,
    fecha_hasta: str | None = None,
    termino: str | None = None,
    proveedor_id: int | None = None,
    db_session: Session | None = None,
) -> list[dict]:
    """
    Lista compras filtradas por rango de fechas, proveedor_id y término de búsqueda
    (coincide en proveedor_nombre, referencia_campana, nombre de producto o
    codigo_campana_proveedor para facilitar el cotejo revista vs. factura).
    """
    db = _get_db(db_session)
    compras = db.query(Compra).order_by(Compra.fecha.desc(), Compra.id.desc()).all()

    f_desde = _parsear_fecha(fecha_desde) if _limpiar_texto_opcional(fecha_desde) else None
    f_hasta = None
    if _limpiar_texto_opcional(fecha_hasta):
        parsed_hasta = _parsear_fecha(fecha_hasta)
        f_hasta = parsed_hasta.replace(hour=23, minute=59, second=59)

    termino_limpio = (termino or "").strip().lower()
    resultado: list[dict] = []

    for compra in compras:
        if proveedor_id is not None and compra.id_proveedor != proveedor_id:
            continue
        if f_desde and compra.fecha < f_desde:  # type: ignore[operator]
            continue
        if f_hasta and compra.fecha > f_hasta:  # type: ignore[operator]
            continue

        detalles_list = getattr(compra, "detalles", []) or []
        if termino_limpio:
            coincide_cabecera = (
                termino_limpio in str(compra.proveedor_nombre or "").lower()
                or termino_limpio in str(compra.referencia_campana or "").lower()
                or termino_limpio in str(compra.observaciones or "").lower()
            )
            coincide_detalle = any(
                termino_limpio in str(d.codigo_campana_proveedor or "").lower()
                or termino_limpio
                in str(
                    d.producto.nombre if getattr(d, "producto", None) is not None else ""
                ).lower()
                for d in detalles_list
            )
            if not (coincide_cabecera or coincide_detalle):
                continue

        cantidad_unidades = sum(int(d.cantidad_comprada or 0) for d in detalles_list)
        resultado.append(
            {
                "id": compra.id,
                "fecha": compra.fecha,
                "proveedor_id": compra.id_proveedor,
                "proveedor_nombre": compra.proveedor_nombre,
                "referencia_campana": compra.referencia_campana,
                "total_pagado": float(compra.total_pagado or 0.0),  # type: ignore[arg-type]
                "observaciones": compra.observaciones,
                "cantidad_unidades": cantidad_unidades,
                "cantidad_items": len(detalles_list),
            }
        )

    return resultado


def obtener_compra(compra_id: int, db_session: Session | None = None) -> dict | None:
    """Devuelve la cabecera y el detalle completo de una compra específica."""
    db = _get_db(db_session)
    compra = db.get(Compra, compra_id)
    if compra is None:
        return None

    detalles: list[dict] = []
    for det in getattr(compra, "detalles", []) or []:
        prod_obj = getattr(det, "producto", None)
        prod_nombre = (
            prod_obj.nombre if prod_obj is not None else f"Producto #{det.id_producto}"
        )
        prod_marca = prod_obj.marca if prod_obj is not None else None
        detalles.append(
            {
                "id": det.id,
                "producto_id": det.id_producto,
                "producto": prod_nombre,
                "marca": prod_marca,
                "codigo_campana_proveedor": det.codigo_campana_proveedor,
                "cantidad_comprada": int(det.cantidad_comprada or 0),  # type: ignore[arg-type]
                "costo_unitario": float(det.costo_unitario or 0.0),  # type: ignore[arg-type]
                "subtotal": float(det.subtotal or 0.0),  # type: ignore[arg-type]
            }
        )

    return {
        "id": compra.id,
        "fecha": compra.fecha,
        "proveedor_id": compra.id_proveedor,
        "proveedor_nombre": compra.proveedor_nombre,
        "referencia_campana": compra.referencia_campana,
        "total_pagado": float(compra.total_pagado or 0.0),  # type: ignore[arg-type]
        "observaciones": compra.observaciones,
        "detalles": detalles,
    }


def obtener_historial_compras_producto(
    producto_id: int,
    db_session: Session | None = None,
) -> list[dict]:
    """
    Devuelve la línea de tiempo de compras y costos de un producto maestro
    (fecha, proveedor/revista, referencia_campana, codigo_campana_proveedor,
    cantidad_comprada, costo_unitario y subtotal).
    """
    db = _get_db(db_session)
    filas = (
        db.query(DetalleCompra, Compra)
        .join(Compra, DetalleCompra.id_compra == Compra.id)
        .filter(DetalleCompra.id_producto == producto_id)
        .order_by(Compra.fecha.desc(), Compra.id.desc(), DetalleCompra.id.desc())
        .all()
    )

    historial: list[dict] = []
    for det, compra in filas:
        historial.append(
            {
                "compra_id": compra.id,
                "detalle_id": det.id,
                "fecha": compra.fecha,
                "proveedor_id": compra.id_proveedor,
                "proveedor_nombre": compra.proveedor_nombre,
                "referencia_campana": compra.referencia_campana,
                "codigo_campana_proveedor": det.codigo_campana_proveedor,
                "cantidad_comprada": int(det.cantidad_comprada or 0),  # type: ignore[arg-type]
                "costo_unitario": float(det.costo_unitario or 0.0),  # type: ignore[arg-type]
                "subtotal": float(det.subtotal or 0.0),  # type: ignore[arg-type]
            }
        )
    return historial
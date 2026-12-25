"""Registro de compras, devoluciones a proveedor e historial."""

from datetime import datetime
from typing import TypedDict
import unicodedata

from sqlalchemy import func
from sqlalchemy.orm import Session

from comun.errores import EntidadNoEncontrada
from consistencia.database import session
from consistencia.models import (
    Compra,
    DetalleCompra,
    DetalleDevolucionCompra,
    DevolucionCompra,
    Producto,
    Proveedor,
)
from cruds.crud_compras import crear_compra, crear_detalle_compra
from cruds.crud_producto import listar_productos as crud_listar_productos
from cruds.crud_proveedor import obtener_proveedor as crud_obtener_proveedor
from cruds.crud_stock import crear_movimiento


class _ItemCompraPreparado(TypedDict):
    """Datos validados de una línea de compra antes de persistirla.

    Keys:
        producto: Producto ORM al que corresponde la línea.
        cantidad: Unidades compradas.
        costo_unitario: Costo unitario redondeado.
        subtotal: Importe de la línea.
        codigo_campana_proveedor: Código temporal opcional del proveedor.
    """
    producto: Producto
    cantidad: int
    costo_unitario: float
    subtotal: float
    codigo_campana_proveedor: str | None


class _ItemDevolucionCompraPreparado(TypedDict):
    """Datos validados de una línea de devolución de compra.

    Keys:
        detalle: Detalle original de compra.
        producto: Producto cuyo stock se ajusta.
        cantidad: Unidades que se devuelven.
        costo_unitario: Costo unitario original.
        subtotal: Importe de la línea devuelta.
    """
    detalle: DetalleCompra
    producto: Producto
    cantidad: int
    costo_unitario: float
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
    raise ValueError("Formato de fecha inválido para la compra.")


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


def _normalizar_nombre_proveedor(nombre: str) -> str:
    """Normaliza nombres de proveedores para comparaciones sin mayúsculas.

    Args:
        nombre: Nombre del proveedor o su representación en el producto.

    Returns:
        El texto normalizado en NFC y con ``casefold``.
    """
    return unicodedata.normalize("NFC", nombre.strip()).casefold()


def buscar_productos_proveedor(
    proveedor_id: int | None,
    termino: str = "",
    db_session: Session | None = None,
) -> list[dict]:
    """Lista productos activos asociados al proveedor seleccionado.

    La asociación usa el nombre del proveedor guardado en ``Producto.marca``.

    Args:
        proveedor_id: Identificador del proveedor; si se omite no hay resultados.
        termino: Texto opcional para filtrar nombre, proveedor o código de barras.
        db_session: Sesión SQLAlchemy opcional.

    Returns:
        Productos activos asociados al proveedor y coincidentes con el término.

    Raises:
        ValueError: Si el identificador no corresponde a un proveedor registrado.
    """
    if proveedor_id is None:
        return []
    if isinstance(proveedor_id, bool) or not isinstance(proveedor_id, int):
        raise ValueError("El proveedor debe ser un identificador válido.")
    if proveedor_id <= 0:
        raise ValueError("El proveedor debe ser un identificador válido.")

    db = _get_db(db_session)
    proveedor = crud_obtener_proveedor(proveedor_id, db_session=db)
    if proveedor is None:
        raise EntidadNoEncontrada(f"El proveedor con id {proveedor_id} no existe.")

    termino_limpio = (termino or "").strip().casefold()
    nombre_proveedor = _normalizar_nombre_proveedor(proveedor.nombre)
    productos = sorted(
        crud_listar_productos(solo_activos=True, db_session=db),
        key=lambda producto: (producto.nombre.casefold(), producto.id),
    )
    resultados = []
    for producto in productos:
        if not producto.marca or (
            _normalizar_nombre_proveedor(producto.marca) != nombre_proveedor
        ):
            continue
        campos_busqueda = (
            str(producto.id),
            producto.nombre,
            producto.marca,
            producto.codigo_barras or "",
        )
        if termino_limpio and not any(
            termino_limpio in campo.casefold() for campo in campos_busqueda
        ):
            continue
        resultados.append(
            {
                "id": producto.id,
                "nombre": producto.nombre,
                "marca": producto.marca,
                "codigo_barras": producto.codigo_barras,
                "costo_actual": float(producto.costo_actual or 0.0),
                "precio_venta": float(producto.precio_venta or 0.0),
                "stock_actual": int(producto.stock_actual or 0),
            }
        )
    return resultados


def _cantidades_devueltas_compra(db: Session, compra_id: int) -> dict[int, int]:
    """Suma las unidades ya devueltas por detalle de compra.

    Args:
        db: Sesión SQLAlchemy que participa en la operación.
        compra_id: Identificador de la compra.

    Returns:
        Mapa de identificador de detalle a unidades devueltas.
    """
    filas = (
        db.query(
            DetalleDevolucionCompra.detalle_compra_id,
            func.sum(DetalleDevolucionCompra.cantidad),
        )
        .join(
            DevolucionCompra,
            DetalleDevolucionCompra.devolucion_compra_id == DevolucionCompra.id,
        )
        .filter(DevolucionCompra.compra_id == compra_id)
        .group_by(DetalleDevolucionCompra.detalle_compra_id)
        .all()
    )
    return {int(detalle_id): int(cantidad or 0) for detalle_id, cantidad in filas}


def _calcular_nuevo_costo(
    stock_anterior: int,
    costo_anterior: float | None,
    cantidad_comprada: int,
    costo_unitario: float,
    stock_nuevo: int,
    modo_costo: str = "ponderado",
) -> float:
    """Calcula el costo unitario tras una compra según el modo indicado.

    Args:
        stock_anterior: Existencias antes del movimiento.
        costo_anterior: Costo del producto antes de la compra.
        cantidad_comprada: Unidades recibidas en el detalle de compra.
        costo_unitario: Costo unitario aplicado al detalle o movimiento.
        stock_nuevo: Existencias después del movimiento.
        modo_costo: Regla para actualizar el costo: promedio ponderado o último costo.

    Returns:
        El costo unitario nuevo, redondeado a dos decimales.
    """
    if modo_costo == "ultimo" or stock_anterior <= 0 or costo_anterior is None:
        return round(float(costo_unitario), 2)

    promedio = (
        (stock_anterior * float(costo_anterior)) + (cantidad_comprada * float(costo_unitario))
    ) / stock_nuevo
    return round(promedio, 2)


def registrar_compra(
    proveedor_id: int | None,
    items: list[dict],
    fecha=None,
    referencia_campana: str | None = None,
    observaciones: str | None = None,
    modo_costo: str = "ponderado",
    db_session: Session | None = None,
) -> Compra:
    """Registra compra, detalles, stock, costos y Kardex de forma atómica.

    Args:
        proveedor_id: Identificador del proveedor registrado.
        items: Líneas de productos incluidas en la operación.
        fecha: Fecha de la operación; puede omitirse para usar la fecha actual.
        referencia_campana: Referencia opcional de revista o campaña.
        observaciones: Observaciones opcionales de la operación.
        modo_costo: Regla para actualizar el costo: promedio ponderado o último costo.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La compra confirmada con sus detalles asociados.

    Raises:
        ValueError: Cuando los datos no cumplen las validaciones del flujo.
    """
    db = _get_db(db_session)

    if (
        isinstance(proveedor_id, bool)
        or not isinstance(proveedor_id, int)
        or proveedor_id <= 0
    ):
        raise ValueError("Debe seleccionar un proveedor registrado para la compra.")
    if not items or not isinstance(items, list):
        raise ValueError("La compra debe incluir al menos un producto.")

    if modo_costo not in ("ponderado", "ultimo"):
        raise ValueError("Modo de actualización de costo inválido. Use 'ponderado' o 'ultimo'.")

    try:
        proveedor_obj = db.get(Proveedor, proveedor_id)
        if proveedor_obj is None:
            raise EntidadNoEncontrada(f"El proveedor con id {proveedor_id} no existe.")
        nombre_prov_final = str(proveedor_obj.nombre).strip()
        nombre_proveedor_normalizado = _normalizar_nombre_proveedor(
            nombre_prov_final
        )

        items_preparados: list[_ItemCompraPreparado] = []
        total_compra = 0.0

        for item in items:
            if not isinstance(item, dict) or "producto_id" not in item:
                raise ValueError("Cada ítem de compra debe incluir 'producto_id'.")

            producto_id_raw = item["producto_id"]
            if producto_id_raw is None or isinstance(producto_id_raw, bool):
                raise ValueError("El 'producto_id' de cada ítem debe ser un entero válido.")

            producto = db.get(Producto, int(producto_id_raw))
            if producto is None:
                raise EntidadNoEncontrada(
                    f"El producto con id {producto_id_raw} no existe."
                )
            if (
                not producto.marca
                or _normalizar_nombre_proveedor(producto.marca)
                != nombre_proveedor_normalizado
            ):
                raise ValueError(
                    f"El producto '{producto.nombre}' no pertenece al proveedor "
                    f"'{nombre_prov_final}'."
                )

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
    """Lista compras filtradas por fechas, proveedor o texto.

    Args:
        fecha_desde: Límite inicial opcional del rango de fechas.
        fecha_hasta: Límite final opcional del rango de fechas.
        termino: Texto opcional usado para filtrar resultados.
        proveedor_id: Identificador opcional del proveedor.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Lista de diccionarios de compras que satisfacen los filtros.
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
    """Devuelve la cabecera y el detalle completo de una compra específica.

    Args:
        compra_id: Identificador de la compra.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Datos de cabecera y detalles de compra, o None si no existe.
    """
    db = _get_db(db_session)
    compra = db.get(Compra, compra_id)
    if compra is None:
        return None

    detalles: list[dict] = []
    cantidades_devueltas = _cantidades_devueltas_compra(db, compra_id)
    for det in getattr(compra, "detalles", []) or []:
        prod_obj = getattr(det, "producto", None)
        prod_nombre = (
            prod_obj.nombre if prod_obj is not None else f"Producto #{det.id_producto}"
        )
        prod_marca = prod_obj.marca if prod_obj is not None else None
        cantidad_comprada = int(det.cantidad_comprada or 0)  # type: ignore[arg-type]
        cantidad_devuelta = cantidades_devueltas.get(int(det.id), 0)  # type: ignore[arg-type]
        detalles.append(
            {
                "id": det.id,
                "producto_id": det.id_producto,
                "producto": prod_nombre,
                "marca": prod_marca,
                "codigo_campana_proveedor": det.codigo_campana_proveedor,
                "cantidad_comprada": cantidad_comprada,
                "cantidad_devuelta": cantidad_devuelta,
                "cantidad_disponible_devolucion": max(
                    cantidad_comprada - cantidad_devuelta, 0
                ),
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


def registrar_devolucion_compra(
    compra_id: int,
    items: list[dict],
    tipo_compensacion: str,
    referencia_compensacion: str | None = None,
    observaciones: str | None = None,
    fecha=None,
    db_session: Session | None = None,
) -> dict:
    """Registra la devolución al proveedor y ajusta stock y costo.

    Args:
        compra_id: Identificador de la compra.
        items: Líneas de productos incluidas en la operación.
        tipo_compensacion: Forma de compensación de la devolución al proveedor.
        referencia_compensacion: Referencia opcional del reembolso o nota de crédito.
        observaciones: Observaciones opcionales de la operación.
        fecha: Fecha de la operación; puede omitirse para usar la fecha actual.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Diccionario con el identificador, compensación y total de la devolución.

    Raises:
        ValueError: Cuando los datos no cumplen las validaciones del flujo.
    """
    db = _get_db(db_session)
    if not isinstance(items, list) or not items:
        raise ValueError("La devolución debe incluir al menos una línea de compra.")

    tipos = {
        "REEMBOLSO": "REEMBOLSO",
        "NOTA DE CREDITO": "NOTA_CREDITO",
        "NOTA DE CRÉDITO": "NOTA_CREDITO",
        "NOTA_CREDITO": "NOTA_CREDITO",
    }
    tipo_limpio = _limpiar_texto_opcional(tipo_compensacion)
    tipo_normalizado = tipos.get(tipo_limpio.upper()) if tipo_limpio else None
    if tipo_normalizado is None:
        raise ValueError("La compensación debe ser Reembolso o Nota de crédito.")

    cantidades_solicitadas: dict[int, int] = {}
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Cada línea de devolución debe ser un objeto válido.")
        detalle_id_raw = item.get("detalle_compra_id", item.get("detalle_id"))
        cantidad_raw = item.get("cantidad")
        if detalle_id_raw is None or isinstance(detalle_id_raw, bool):
            raise ValueError("Cada línea debe incluir un detalle de compra válido.")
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
        compra = db.get(Compra, compra_id)
        if compra is None:
            raise EntidadNoEncontrada(f"La compra con id {compra_id} no existe.")

        devoluciones_existentes = _cantidades_devueltas_compra(db, compra_id)
        detalles_preparados: list[_ItemDevolucionCompraPreparado] = []
        cantidad_por_producto: dict[int, int] = {}
        costo_por_producto: dict[int, float] = {}
        monto_compensado = 0.0
        for detalle_id, cantidad in cantidades_solicitadas.items():
            detalle = db.get(DetalleCompra, detalle_id)
            if detalle is None or detalle.id_compra != compra_id:
                raise ValueError(
                    f"El detalle de compra #{detalle_id} no pertenece a la compra #{compra_id}."
                )
            cantidad_comprada = int(detalle.cantidad_comprada or 0)  # type: ignore[arg-type]
            disponible = cantidad_comprada - devoluciones_existentes.get(detalle_id, 0)
            if cantidad > disponible:
                raise ValueError(
                    f"Solo quedan {disponible} unidad(es) disponibles para devolver "
                    f"del detalle #{detalle_id}."
                )

            producto = db.get(Producto, int(detalle.id_producto))  # type: ignore[arg-type]
            if producto is None:
                raise ValueError(
                    f"El producto del detalle de compra #{detalle_id} ya no existe."
                )
            costo = round(float(detalle.costo_unitario), 2)
            subtotal = round(costo * cantidad, 2)
            producto_id = int(producto.id)  # type: ignore[arg-type]
            cantidad_por_producto[producto_id] = (
                cantidad_por_producto.get(producto_id, 0) + cantidad
            )
            costo_por_producto[producto_id] = round(
                costo_por_producto.get(producto_id, 0.0) + subtotal, 2
            )
            monto_compensado = round(monto_compensado + subtotal, 2)
            detalles_preparados.append(
                {
                    "detalle": detalle,
                    "producto": producto,
                    "cantidad": cantidad,
                    "costo_unitario": costo,
                    "subtotal": subtotal,
                }
            )

        costos_nuevos: dict[int, float | None] = {}
        productos_por_id: dict[int, Producto] = {
            int(prep["producto"].id): prep["producto"] for prep in detalles_preparados
        }
        for producto_id, cantidad_a_devolver in cantidad_por_producto.items():
            producto = productos_por_id[producto_id]
            stock_anterior = int(producto.stock_actual or 0)  # type: ignore[arg-type]
            if stock_anterior < cantidad_a_devolver:
                raise ValueError(
                    f"Stock insuficiente para devolver '{producto.nombre}': "
                    f"disponible {stock_anterior}, solicitado {cantidad_a_devolver}."
                )
            stock_nuevo = stock_anterior - cantidad_a_devolver
            if stock_nuevo == 0:
                costos_nuevos[producto_id] = None
                continue

            valor_unitario_actual = (
                float(producto.costo_actual)
                if producto.costo_actual is not None
                else costo_por_producto[producto_id] / cantidad_a_devolver
            )
            valor_restante = (
                stock_anterior * valor_unitario_actual - costo_por_producto[producto_id]
            )
            if valor_restante < -0.01:
                raise ValueError(
                    f"La devolución de '{producto.nombre}' excede el valor del inventario "
                    "según su costo promedio actual."
                )
            costos_nuevos[producto_id] = round(
                max(valor_restante, 0.0) / stock_nuevo, 2
            )

        devolucion = DevolucionCompra(
            compra_id=compra_id,
            fecha=_parsear_fecha(fecha),
            tipo_compensacion=tipo_normalizado,
            referencia_compensacion=_limpiar_texto_opcional(referencia_compensacion),
            monto_compensado=monto_compensado,
            observaciones=_limpiar_texto_opcional(observaciones),
        )
        db.add(devolucion)
        db.flush()

        for prep in detalles_preparados:
            detalle_original = prep["detalle"]
            producto = prep["producto"]
            detalle_devolucion = DetalleDevolucionCompra(
                devolucion_compra_id=int(devolucion.id),  # type: ignore[arg-type]
                detalle_compra_id=int(detalle_original.id),  # type: ignore[arg-type]
                cantidad=prep["cantidad"],
                costo_unitario=prep["costo_unitario"],
                subtotal=prep["subtotal"],
            )
            db.add(detalle_devolucion)
            db.flush()

            cantidad = prep["cantidad"]
            stock_anterior = int(producto.stock_actual or 0)  # type: ignore[arg-type]
            stock_nuevo = stock_anterior - cantidad
            producto.stock_actual = stock_nuevo  # type: ignore[assignment]
            producto.costo_actual = costos_nuevos[int(producto.id)]  # type: ignore[index,assignment]
            crear_movimiento(
                producto_id=int(producto.id),  # type: ignore[arg-type]
                tipo="DEVOLUCION_COMPRA",
                cantidad=-cantidad,
                stock_anterior=stock_anterior,
                stock_nuevo=stock_nuevo,
                costo_unitario=prep["costo_unitario"],
                motivo=f"Devolución de compra #{compra_id}",
                referencia_origen=(
                    f"DEVOLUCION_COMPRA:{devolucion.id}:"
                    f"DETALLE:{detalle_devolucion.id}:COMPRA:{compra_id}"
                ),
                detalle_compra_id=int(detalle_original.id),  # type: ignore[arg-type]
                fecha=devolucion.fecha,
                db_session=db,
            )

        db.commit()
        db.refresh(devolucion)
        return {
            "id": devolucion.id,
            "compra_id": compra_id,
            "fecha": devolucion.fecha,
            "tipo_compensacion": devolucion.tipo_compensacion,
            "referencia_compensacion": devolucion.referencia_compensacion,
            "monto_compensado": float(devolucion.monto_compensado),
            "observaciones": devolucion.observaciones,
        }
    except Exception:
        db.rollback()
        raise


def obtener_historial_compras_producto(
    producto_id: int,
    db_session: Session | None = None,
) -> list[dict]:
    """Devuelve las compras y costos históricos de un producto.

    Args:
        producto_id: Identificador del producto.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Lista de compras históricas del producto.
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

from datetime import datetime
from decimal import Decimal
from typing import TypedDict
import unicodedata

from sqlalchemy import func
from sqlalchemy.orm import Session

from comun.enums import (
    ModoCalculoCosto,
    TipoCompensacionCompra,
    TipoMovimientoInventario,
)
from comun.errores import EntidadNoEncontrada, ErrorValidacion, ReglaNegocioError
from comun.normalizacion import normalizar_entero, normalizar_monto
from consistencia.database import session
from consistencia.models import (
    Compra,
    DetalleCompra,
    DetalleDevolucionCompra,
    DevolucionCompra,
    Producto,
    Proveedor,
)
from cruds.crud_compras import (
    crear_compra,
    crear_detalle_compra,
    listar_compras as crud_listar_compras,
    obtener_compra as crud_obtener_compra,
)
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
        try:
            return datetime.fromisoformat(texto)
        except ValueError as exc:
            raise ErrorValidacion(
                "Formato de fecha inválido para la compra."
            ) from exc
    raise ErrorValidacion("Formato de fecha inválido para la compra.")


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
        raise ErrorValidacion("El proveedor debe ser un identificador válido.")
    if proveedor_id <= 0:
        raise ErrorValidacion("El proveedor debe ser un identificador válido.")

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
    modo_costo: str | ModoCalculoCosto = ModoCalculoCosto.PONDERADO,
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
    modo_enum = (
        modo_costo
        if isinstance(modo_costo, ModoCalculoCosto)
        else (ModoCalculoCosto.desde_entrada(modo_costo) or ModoCalculoCosto.PONDERADO)
    )
    if (
        modo_enum == ModoCalculoCosto.ULTIMO
        or stock_anterior <= 0
        or costo_anterior is None
    ):
        return float(normalizar_monto(costo_unitario, "costo unitario"))

    costo_previo = normalizar_monto(costo_anterior, "costo actual")
    costo_nuevo = normalizar_monto(costo_unitario, "costo unitario")
    promedio = (
        Decimal(stock_anterior) * costo_previo
        + Decimal(cantidad_comprada) * costo_nuevo
    ) / Decimal(stock_nuevo)
    return float(normalizar_monto(promedio, "costo promedio"))


def registrar_compra(
    proveedor_id: int | None,
    items: list[dict],
    fecha=None,
    referencia_campana: str | None = None,
    observaciones: str | None = None,
    modo_costo: str | ModoCalculoCosto = ModoCalculoCosto.PONDERADO,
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

    if proveedor_id is None or isinstance(proveedor_id, bool):
        raise ErrorValidacion("Debe seleccionar un proveedor registrado para la compra.")
    proveedor_id = normalizar_entero(
        proveedor_id,
        "proveedor_id",
        minimo=1,
    )
    if not items or not isinstance(items, list):
        raise ErrorValidacion("La compra debe incluir al menos un producto.")

    modo_enum = (
        modo_costo
        if isinstance(modo_costo, ModoCalculoCosto)
        else ModoCalculoCosto.desde_entrada(modo_costo)
    )
    if modo_enum is None:
        raise ErrorValidacion(
            f"Modo de actualización de costo inválido. Use '{ModoCalculoCosto.PONDERADO.value}' "
            f"o '{ModoCalculoCosto.ULTIMO.value}'."
        )

    try:
        proveedor_obj = db.get(Proveedor, proveedor_id)
        if proveedor_obj is None:
            raise EntidadNoEncontrada(f"El proveedor con id {proveedor_id} no existe.")
        nombre_prov_final = str(proveedor_obj.nombre).strip()
        nombre_proveedor_normalizado = _normalizar_nombre_proveedor(
            nombre_prov_final
        )

        items_preparados: list[_ItemCompraPreparado] = []
        total_compra = Decimal("0.00")

        for item in items:
            if not isinstance(item, dict) or "producto_id" not in item:
                raise ErrorValidacion("Cada ítem de compra debe incluir 'producto_id'.")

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
            if (
                not producto.marca
                or _normalizar_nombre_proveedor(producto.marca)
                != nombre_proveedor_normalizado
            ):
                raise ReglaNegocioError(
                    f"El producto '{producto.nombre}' no pertenece al proveedor "
                    f"'{nombre_prov_final}'."
                )

            cantidad_raw = item.get("cantidad", item.get("cantidad_comprada", 0))
            cantidad = normalizar_entero(
                cantidad_raw,
                f"cantidad comprada para '{producto.nombre}'",
                minimo=1,
            )

            costo_unit = normalizar_monto(
                item.get("costo_unitario", 0.0),
                f"costo unitario para '{producto.nombre}'",
            )

            codigo_campana = _limpiar_texto_opcional(
                item.get("codigo_campana_proveedor", item.get("codigo_campana"))
            )

            subtotal = normalizar_monto(
                Decimal(cantidad) * costo_unit,
                f"subtotal de '{producto.nombre}'",
            )
            total_compra += subtotal

            items_preparados.append(
                {
                    "producto": producto,
                    "cantidad": cantidad,
                    "costo_unitario": float(costo_unit),
                    "subtotal": float(subtotal),
                    "codigo_campana_proveedor": codigo_campana,
                }
            )

        ref_campana_limpia = _limpiar_texto_opcional(referencia_campana)
        obs_limpias = _limpiar_texto_opcional(observaciones)
        fecha_compra = _parsear_fecha(fecha)

        compra = crear_compra(
            proveedor_nombre=nombre_prov_final,
            total_pagado=float(total_compra),
            proveedor_id=proveedor_id,
            fecha=fecha_compra,
            referencia_campana=ref_campana_limpia,
            observaciones=obs_limpias,
            db_session=db,
        )

        for prep in items_preparados:
            producto = prep["producto"]
            cantidad = prep["cantidad"]
            costo_unitario_float = prep["costo_unitario"]
            subtotal_float = prep["subtotal"]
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
                costo_unitario=costo_unitario_float,
                stock_nuevo=stock_nuevo,
                modo_costo=modo_enum,
            )

            producto.stock_actual = int(stock_nuevo)  # type: ignore[assignment]
            producto.costo_actual = float(nuevo_costo)  # type: ignore[assignment]

            detalle = crear_detalle_compra(
                compra_id=int(compra.id),  # type: ignore[arg-type]
                producto_id=int(producto.id),  # type: ignore[arg-type]
                cantidad_comprada=cantidad,
                costo_unitario=costo_unitario_float,
                subtotal=subtotal_float,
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
                tipo=TipoMovimientoInventario.COMPRA.value,
                cantidad=cantidad,
                stock_anterior=stock_anterior,
                stock_nuevo=stock_nuevo,
                costo_unitario=costo_unitario_float,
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

    compras = crud_listar_compras(
        id_proveedor=proveedor_id,
        db_session=db,
        fecha_desde=f_desde,
        fecha_hasta=f_hasta,
    )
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


def obtener_compra(compra_id: int, db_session: Session | None = None) -> dict:
    """Devuelve una compra y falla explícitamente si no existe.

    Args:
        compra_id: Identificador de la compra.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Datos de cabecera y detalles de compra.

    Raises:
        EntidadNoEncontrada: Si no existe la compra solicitada.
    """
    db = _get_db(db_session)
    compra = crud_obtener_compra(compra_id, db_session=db)
    if compra is None:
        raise EntidadNoEncontrada(f"La compra con id {compra_id} no existe.")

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
    tipo_compensacion: str | TipoCompensacionCompra,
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
        raise ErrorValidacion(
            "La devolución debe incluir al menos una línea de compra."
        )

    compensacion_enum = (
        tipo_compensacion
        if isinstance(tipo_compensacion, TipoCompensacionCompra)
        else TipoCompensacionCompra.desde_entrada(tipo_compensacion)
    )
    if compensacion_enum is None:
        raise ErrorValidacion("La compensación debe ser Reembolso o Nota de crédito.")

    cantidades_solicitadas: dict[int, int] = {}
    for item in items:
        if not isinstance(item, dict):
            raise ErrorValidacion("Cada línea de devolución debe ser un objeto válido.")
        detalle_id_raw = item.get("detalle_compra_id", item.get("detalle_id"))
        cantidad_raw = item.get("cantidad")
        if detalle_id_raw is None or isinstance(detalle_id_raw, bool):
            raise ErrorValidacion(
                "Cada línea debe incluir un detalle de compra válido."
            )
        detalle_id = normalizar_entero(
            detalle_id_raw,
            "detalle_compra_id",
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
        compra = db.get(Compra, compra_id)
        if compra is None:
            raise EntidadNoEncontrada(f"La compra con id {compra_id} no existe.")

        devoluciones_existentes = _cantidades_devueltas_compra(db, compra_id)
        detalles_preparados: list[_ItemDevolucionCompraPreparado] = []
        cantidad_por_producto: dict[int, int] = {}
        costo_por_producto: dict[int, Decimal] = {}
        monto_compensado = Decimal("0.00")
        for detalle_id, cantidad in cantidades_solicitadas.items():
            detalle = db.get(DetalleCompra, detalle_id)
            if detalle is None or detalle.id_compra != compra_id:
                raise ReglaNegocioError(
                    f"El detalle de compra #{detalle_id} no pertenece a la compra #{compra_id}."
                )
            cantidad_comprada = int(detalle.cantidad_comprada or 0)  # type: ignore[arg-type]
            disponible = cantidad_comprada - devoluciones_existentes.get(detalle_id, 0)
            if cantidad > disponible:
                raise ReglaNegocioError(
                    f"Solo quedan {disponible} unidad(es) disponibles para devolver "
                    f"del detalle #{detalle_id}."
                )

            producto = db.get(Producto, int(detalle.id_producto))  # type: ignore[arg-type]
            if producto is None:
                raise EntidadNoEncontrada(
                    f"El producto del detalle de compra #{detalle_id} ya no existe."
                )
            costo = normalizar_monto(detalle.costo_unitario, "costo unitario")
            subtotal = normalizar_monto(costo * cantidad, "subtotal devuelto")
            producto_id = int(producto.id)  # type: ignore[arg-type]
            cantidad_por_producto[producto_id] = (
                cantidad_por_producto.get(producto_id, 0) + cantidad
            )
            costo_por_producto[producto_id] = (
                costo_por_producto.get(producto_id, Decimal("0.00")) + subtotal
            )
            monto_compensado += subtotal
            detalles_preparados.append(
                {
                    "detalle": detalle,
                    "producto": producto,
                    "cantidad": cantidad,
                    "costo_unitario": float(costo),
                    "subtotal": float(subtotal),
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
                raise ReglaNegocioError(
                    f"Stock insuficiente para devolver '{producto.nombre}': "
                    f"disponible {stock_anterior}, solicitado {cantidad_a_devolver}."
                )
            stock_nuevo = stock_anterior - cantidad_a_devolver
            if stock_nuevo == 0:
                costos_nuevos[producto_id] = None
                continue

            valor_unitario_actual = (
                normalizar_monto(producto.costo_actual, "costo actual")
                if producto.costo_actual is not None
                else costo_por_producto[producto_id] / Decimal(cantidad_a_devolver)
            )
            valor_restante = (
                Decimal(stock_anterior) * valor_unitario_actual
                - costo_por_producto[producto_id]
            )
            if valor_restante < Decimal("-0.01"):
                raise ReglaNegocioError(
                    f"La devolución de '{producto.nombre}' excede el valor del inventario "
                    "según su costo promedio actual."
                )
            costos_nuevos[producto_id] = float(
                normalizar_monto(
                    max(valor_restante, Decimal("0.00")) / Decimal(stock_nuevo),
                    "nuevo costo actual",
                )
            )

        devolucion = DevolucionCompra(
            compra_id=compra_id,
            fecha=_parsear_fecha(fecha),
            tipo_compensacion=compensacion_enum.value,
            referencia_compensacion=_limpiar_texto_opcional(referencia_compensacion),
            monto_compensado=float(monto_compensado),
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
                tipo=TipoMovimientoInventario.DEVOLUCION_COMPRA.value,
                cantidad=-cantidad,
                stock_anterior=stock_anterior,
                stock_nuevo=stock_nuevo,
                costo_unitario=prep["costo_unitario"],
                motivo=f"Devolución de compra #{compra_id}",
                referencia_origen=(
                    f"{TipoMovimientoInventario.DEVOLUCION_COMPRA.value}:{devolucion.id}:"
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
"""Consultas de inventario y registro de ajustes de stock."""
from sqlalchemy.orm import Session

from comun.enums import TipoMovimientoInventario
from comun.errores import (
    EntidadNoEncontrada,
    ErrorValidacion,
    StockInsuficienteError,
)
from comun.normalizacion import normalizar_entero, normalizar_texto_obligatorio
from consistencia.database import session
from consistencia.models import MovimientoInventario, Producto
from cruds.crud_producto import listar_productos as crud_listar_productos
from cruds.crud_stock import crear_movimiento, listar_movimientos


def _get_db(db_session: Session | None = None) -> Session:
    """Selecciona la sesión ORM recibida o la sesión compartida.

    Args:
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La sesión recibida o la sesión SQLAlchemy compartida.
    """
    return db_session if db_session is not None else session


def _parsear_entero_positivo(valor, campo: str = "cantidad") -> int:
    """Valida y convierte una cantidad a entero positivo.

    Args:
        valor: Valor que se valida o normaliza.
        campo: Nombre del campo usado al construir el mensaje de validación.

    Returns:
        La cantidad validada como entero positivo.

    Raises:
        ErrorValidacion: Cuando el valor no es un entero positivo válido.
    """
    if isinstance(valor, bool):
        raise ErrorValidacion(f"La {campo} debe ser un número entero.")
    if isinstance(valor, int):
        entero = valor
    elif isinstance(valor, str):
        texto = valor.strip()
        try:
            entero = int(texto)
        except ValueError as exc:
            raise ErrorValidacion(
                f"La {campo} debe ser un número entero válido."
            ) from exc
    else:
        raise ErrorValidacion(f"La {campo} debe ser un número entero válido.")

    if entero <= 0:
        raise ErrorValidacion(f"La {campo} debe ser mayor que cero.")
    return entero


def obtener_stock(producto_id: int, db_session: Session | None = None) -> int:
    """Obtiene el stock actual de un producto.

    Args:
        producto_id: Identificador del producto.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        El stock actual como entero.

    Raises:
        EntidadNoEncontrada: Si el producto no existe.
    """
    db = _get_db(db_session)
    producto = db.get(Producto, producto_id)
    if producto is None:
        raise EntidadNoEncontrada(f"El producto con id {producto_id} no existe.")
    return int(producto.stock_actual or 0)


def obtener_inventario(db_session: Session | None = None) -> list[dict]:
    """Devuelve los datos de inventario de todos los productos.

    Args:
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Lista de diccionarios con existencias, costos y datos del producto.
    """
    db = _get_db(db_session)
    productos = crud_listar_productos(db_session=db)
    resultado = []
    for prod in productos:
        categoria_nombre = (
            prod.categoria.nombre
            if getattr(prod, "categoria", None) is not None
            else None
        )
        resultado.append(
            {
                "id": prod.id,
                "nombre": prod.nombre,
                "marca": prod.marca,
                "categoria_id": prod.categoria_id,
                "categoria": categoria_nombre,
                "stock": int(prod.stock_actual or 0),
                "stock_minimo": int(prod.stock_minimo or 0),
                "costo_actual": prod.costo_actual,
                "precio_venta": prod.precio_venta,
                "atributos_json": dict(prod.atributos_json or {}),
            }
        )
    return resultado


def obtener_movimientos(
    producto_id: int | None = None,
    tipo: str | None = None,
    db_session: Session | None = None,
) -> list[dict]:
    """Devuelve movimientos de inventario como diccionarios.

    Args:
        producto_id: Identificador opcional del producto.
        tipo: Tipo de movimiento opcional para filtrar.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Lista de diccionarios con los datos de cada movimiento.
    """
    db = _get_db(db_session)
    tipo_filtro = (
        tipo.value if isinstance(tipo, TipoMovimientoInventario) else tipo
    )
    movs = listar_movimientos(
        producto_id=producto_id, tipo=tipo_filtro, db_session=db
    )
    resultado = []
    for mov in movs:
        prod_nombre = (
            mov.producto.nombre
            if getattr(mov, "producto", None) is not None
            else f"Producto #{mov.producto_id}"
        )
        resultado.append(
            {
                "id": mov.id,
                "producto_id": mov.producto_id,
                "producto": prod_nombre,
                "tipo": mov.tipo,
                "cantidad": mov.cantidad,
                "costo_unitario": mov.costo_unitario,
                "motivo": mov.motivo,
                "stock_anterior": mov.stock_anterior,
                "stock_nuevo": mov.stock_nuevo,
                "documento": mov.referencia_origen or "",
                "referencia_origen": mov.referencia_origen,
                "fecha": mov.fecha,
            }
        )
    return resultado


def obtener_detalle(producto_id: int, db_session: Session | None = None) -> dict:
    """Devuelve los datos del producto y sus movimientos.

    Args:
        producto_id: Identificador del producto.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Diccionario con datos del producto y sus movimientos.

    Raises:
        EntidadNoEncontrada: Si el producto no existe.
    """
    db = _get_db(db_session)
    producto = db.get(Producto, producto_id)
    if producto is None:
        raise EntidadNoEncontrada(f"El producto con id {producto_id} no existe.")

    movimientos = obtener_movimientos(producto_id=producto_id, db_session=db)
    return {
        "id": producto.id,
        "nombre": producto.nombre,
        "marca": producto.marca,
        "stock": int(producto.stock_actual or 0),
        "costo_actual": producto.costo_actual,
        "precio_venta": producto.precio_venta,
        "atributos_json": dict(producto.atributos_json or {}),
        "movimientos": movimientos,
    }


def obtener_entradas_extra(db_session: Session | None = None) -> list[dict]:
    """Lista los movimientos de ajuste de entrada y salida.

    Args:
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Lista de diccionarios para movimientos de ajuste.
    """
    db = _get_db(db_session)
    movs = listar_movimientos(
        tipos=(
            TipoMovimientoInventario.AJUSTE_ENTRADA.value,
            TipoMovimientoInventario.AJUSTE_SALIDA.value,
        ),
        db_session=db,
    )
    return [
        {
            "id": mov.id,
            "producto_id": mov.producto_id,
            "producto": (
                mov.producto.nombre
                if mov.producto is not None
                else f"Producto #{mov.producto_id}"
            ),
            "tipo": mov.tipo,
            "cantidad": mov.cantidad,
            "motivo": mov.motivo,
            "stock_anterior": mov.stock_anterior,
            "stock_nuevo": mov.stock_nuevo,
            "fecha": mov.fecha,
        }
        for mov in movs
    ]


def registrar_entrada_extra(
    producto_id: int,
    cantidad: int,
    tipo_ajuste: str = "entrada_extra",
    motivo: str | None = None,
    db_session: Session | None = None,
) -> MovimientoInventario:
    """Suma unidades al stock y registra el ajuste en una transacción.

    Args:
        producto_id: Identificador del producto.
        cantidad: Unidades que se registran en el ajuste.
        tipo_ajuste: Tipo admitido: inventario_inicial, entrada_extra o ajuste_entrada.
        motivo: Motivo obligatorio para mantener la trazabilidad del ajuste.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La instancia de MovimientoInventario creada por el ajuste.

    Raises:
        ErrorValidacion: Si el tipo de ajuste, motivo o cantidad no son válidos.
        EntidadNoEncontrada: Si el producto no existe.
    """
    db = _get_db(db_session)
    producto_id = normalizar_entero(producto_id, "producto_id", minimo=1)
    tipo_limpio = normalizar_texto_obligatorio(tipo_ajuste, "tipo de ajuste").casefold()
    if tipo_limpio not in {
        "inventario_inicial",
        "entrada_extra",
        "ajuste_entrada",
    }:
        raise ErrorValidacion("El tipo de ajuste de entrada no es válido.")
    motivo_limpio = normalizar_texto_obligatorio(motivo, "motivo")
    cant_entera = _parsear_entero_positivo(cantidad, "cantidad")
    try:
        producto = db.get(Producto, producto_id)
        if producto is None:
            raise EntidadNoEncontrada(f"El producto con id {producto_id} no existe.")

        stock_anterior = int(producto.stock_actual or 0)
        stock_nuevo = stock_anterior + cant_entera
        producto.stock_actual = int(stock_nuevo)  # type: ignore[assignment]
        costo_mov = (
            float(producto.costo_actual) if producto.costo_actual is not None else 0.0
        )

        movimiento = crear_movimiento(
            producto_id=int(producto.id),  # type: ignore[arg-type]
            tipo=TipoMovimientoInventario.AJUSTE_ENTRADA.value,
            cantidad=int(cant_entera),
            stock_anterior=int(stock_anterior),
            stock_nuevo=int(stock_nuevo),
            costo_unitario=costo_mov,
            motivo=motivo_limpio,
            referencia_origen=tipo_limpio.upper(),
            db_session=db,
        )
        db.commit()
        db.refresh(movimiento)
        return movimiento
    except Exception:
        db.rollback()
        raise


def registrar_salida_extra(
    producto_id: int,
    cantidad: int,
    motivo: str | None = None,
    db_session: Session | None = None,
) -> MovimientoInventario:
    """Resta unidades disponibles y registra el ajuste en una transacción.

    Args:
        producto_id: Identificador del producto.
        cantidad: Unidades que se descuentan en el ajuste.
        motivo: Motivo obligatorio del movimiento o ajuste.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La instancia de MovimientoInventario creada por el ajuste.

    Raises:
        ErrorValidacion: Si el motivo o cantidad no son válidos.
        EntidadNoEncontrada: Si el producto no existe.
        StockInsuficienteError: Si el stock disponible es menor a la cantidad solicitada.
    """
    db = _get_db(db_session)
    motivo_limpio = normalizar_texto_obligatorio(motivo, "motivo")
    producto_id = normalizar_entero(producto_id, "producto_id", minimo=1)

    cant_entera = _parsear_entero_positivo(cantidad, "cantidad")
    try:
        producto = db.get(Producto, producto_id)
        if producto is None:
            raise EntidadNoEncontrada(f"El producto con id {producto_id} no existe.")

        stock_anterior = int(producto.stock_actual or 0)
        if stock_anterior < cant_entera:
            raise StockInsuficienteError(
                f"Stock insuficiente para '{producto.nombre}': "
                f"disponible {stock_anterior}, solicitado {cant_entera}."
            )

        stock_nuevo = stock_anterior - cant_entera
        producto.stock_actual = int(stock_nuevo)  # type: ignore[assignment]
        costo_mov = (
            float(producto.costo_actual) if producto.costo_actual is not None else 0.0
        )

        movimiento = crear_movimiento(
            producto_id=int(producto.id),  # type: ignore[arg-type]
            tipo=TipoMovimientoInventario.AJUSTE_SALIDA.value,
            cantidad=-int(cant_entera),
            stock_anterior=int(stock_anterior),
            stock_nuevo=int(stock_nuevo),
            costo_unitario=costo_mov,
            motivo=motivo_limpio,
            referencia_origen=TipoMovimientoInventario.AJUSTE_SALIDA.value,
            db_session=db,
        )
        db.commit()
        db.refresh(movimiento)
        return movimiento
    except Exception:
        db.rollback()
        raise
from sqlalchemy.orm import Session

from consistencia.database import session
from consistencia.models import MovimientoInventario, Producto
from cruds.crud_stock import crear_movimiento, listar_movimientos


def _get_db(db_session: Session | None = None) -> Session:
    return db_session if db_session is not None else session


def _parsear_entero_positivo(valor, campo: str = "cantidad") -> int:
    if isinstance(valor, bool):
        raise ValueError(f"La {campo} debe ser un número entero.")
    if isinstance(valor, int):
        entero = valor
    elif isinstance(valor, str):
        texto = valor.strip()
        try:
            entero = int(texto)
        except ValueError:
            raise ValueError(f"La {campo} debe ser un número entero válido.")
    else:
        raise ValueError(f"La {campo} debe ser un número entero válido.")

    if entero <= 0:
        raise ValueError(f"La {campo} debe ser mayor que cero.")
    return entero


def obtener_stock(producto_id: int, db_session: Session | None = None) -> int:
    db = _get_db(db_session)
    producto = db.get(Producto, producto_id)
    if producto is None:
        raise ValueError(f"El producto con id {producto_id} no existe.")
    return int(producto.stock_actual or 0)


def obtener_inventario(db_session: Session | None = None) -> list[dict]:
    db = _get_db(db_session)
    productos = db.query(Producto).order_by(Producto.id.asc()).all()
    resultado = []
    for prod in productos:
        proveedor_nombre = (
            prod.proveedor.nombre
            if getattr(prod, "proveedor", None) is not None
            else None
        )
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
                "proveedor_id": prod.proveedor_id,
                "proveedor": proveedor_nombre,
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
    db = _get_db(db_session)
    movs = listar_movimientos(producto_id=producto_id, tipo=tipo, db_session=db)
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
    db = _get_db(db_session)
    producto = db.get(Producto, producto_id)
    if producto is None:
        raise ValueError(f"El producto con id {producto_id} no existe.")

    proveedor_nombre = (
        producto.proveedor.nombre
        if getattr(producto, "proveedor", None) is not None
        else None
    )
    movimientos = obtener_movimientos(producto_id=producto_id, db_session=db)
    return {
        "id": producto.id,
        "nombre": producto.nombre,
        "marca": producto.marca,
        "proveedor_id": producto.proveedor_id,
        "proveedor": proveedor_nombre,
        "stock": int(producto.stock_actual or 0),
        "costo_actual": producto.costo_actual,
        "precio_venta": producto.precio_venta,
        "atributos_json": dict(producto.atributos_json or {}),
        "movimientos": movimientos,
    }


def obtener_entradas_extra(db_session: Session | None = None) -> list[dict]:
    db = _get_db(db_session)
    movs = (
        db.query(MovimientoInventario)
        .filter(MovimientoInventario.tipo.in_(["AJUSTE_ENTRADA", "AJUSTE_SALIDA"]))
        .order_by(MovimientoInventario.fecha.desc(), MovimientoInventario.id.desc())
        .all()
    )
    return [
        {
            "id": mov.id,
            "producto_id": mov.producto_id,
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
    cantidad,
    tipo_ajuste: str = "AJUSTE_ENTRADA",
    motivo: str | None = None,
    db_session: Session | None = None,
) -> MovimientoInventario:
    db = _get_db(db_session)
    cant_entera = _parsear_entero_positivo(cantidad, "cantidad")
    try:
        producto = db.get(Producto, producto_id)
        if producto is None:
            raise ValueError(f"El producto con id {producto_id} no existe.")

        stock_anterior = int(producto.stock_actual or 0)
        stock_nuevo = stock_anterior + cant_entera
        producto.stock_actual = int(stock_nuevo)  # type: ignore[assignment]


        motivo_limpio = (
            str(motivo).strip()
            if motivo is not None and str(motivo).strip()
            else (str(tipo_ajuste).strip() if tipo_ajuste else "Ajuste de entrada")
        )

        movimiento = crear_movimiento(
            producto_id=int(producto.id),
            tipo="AJUSTE_ENTRADA",
            cantidad=int(cant_entera),
            stock_anterior=int(stock_anterior),
            stock_nuevo=int(stock_nuevo),
            costo_unitario=float(producto.costo_actual),
            motivo=motivo_limpio,
            referencia_origen="AJUSTE_ENTRADA",
            db_session=db
        )
        db.commit()
        db.refresh(movimiento)
        return movimiento
    except Exception:
        db.rollback()
        raise


def registrar_salida_extra(
    producto_id: int,
    cantidad,
    motivo: str | None = None,
    db_session: Session | None = None,
) -> MovimientoInventario:
    db = _get_db(db_session)
    if motivo is None or not str(motivo).strip():
        raise ValueError("El motivo es obligatorio para registrar una salida extra.")

    cant_entera = _parsear_entero_positivo(cantidad, "cantidad")
    try:
        producto = db.get(Producto, producto_id)
        if producto is None:
            raise ValueError(f"El producto con id {producto_id} no existe.")

        stock_anterior = int(producto.stock_actual or 0)
        if stock_anterior < cant_entera:
            raise ValueError(
                f"Stock insuficiente para '{producto.nombre}': disponible {stock_anterior}, solicitado {cant_entera}."
            )

        stock_nuevo = stock_anterior - cant_entera
        producto.stock_actual = int(stock_nuevo)# type: ignore[assignment]

        movimiento = crear_movimiento(
            producto_id=int(producto.id),
            tipo="AJUSTE_SALIDA",
            cantidad=-int(cant_entera),
            stock_anterior=int(stock_anterior),
            stock_nuevo=int(stock_nuevo),
            costo_unitario=float(producto.costo_actual),
            motivo=str(motivo).strip(),
            referencia_origen="AJUSTE_SALIDA",
            db_session=db,
        )
        db.commit()
        db.refresh(movimiento)
        return movimiento
    except Exception:
        db.rollback()
        raise

    
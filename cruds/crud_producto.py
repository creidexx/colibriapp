from sqlalchemy.orm import Session

from consistencia.database import session
from consistencia.models import (
    Categoria,
    DetalleCompra,
    DetalleVenta,
    MovimientoInventario,
    Producto,
)


def _get_db(db_session: Session | None = None) -> Session:
    return db_session if db_session is not None else session


def _normalizar_atributos(atributos_json) -> dict:
    if atributos_json is None:
        return {}
    if not isinstance(atributos_json, dict):
        raise ValueError("atributos_json debe ser un diccionario.")
    return dict(atributos_json)


def crear_producto(
    nombre: str,
    precio_venta: float,
    categoria_id: int | None = None,
    marca: str | None = None,
    codigo_barras: str | None = None,
    costo_actual: float | None = None,
    stock_actual: int = 0,
    stock_minimo: int = 1,
    atributos_json=None,
    activo: bool = True,
    db_session: Session | None = None,
) -> Producto:
    db = _get_db(db_session)
    if not nombre or not str(nombre).strip():
        raise ValueError("El nombre del producto es obligatorio.")
    if isinstance(stock_actual, bool):
        raise ValueError(
            "El stock inicial debe registrarse mediante el servicio de inventario."
        )
    try:
        stock_inicial = int(stock_actual or 0)
    except (TypeError, ValueError):
        raise ValueError(
            "El stock inicial debe registrarse mediante el servicio de inventario."
        )
    if stock_inicial != 0 or (
        not isinstance(stock_actual, str) and stock_actual != 0
    ):
        raise ValueError(
            "El stock inicial debe registrarse mediante el servicio de inventario."
        )

    if categoria_id is not None:
        categoria = db.get(Categoria, categoria_id)
        if categoria is None:
            raise ValueError(f"La categoría con id {categoria_id} no existe.")

    atributos_limpios = _normalizar_atributos(atributos_json)

    producto = Producto(
        nombre=str(nombre).strip(),
        marca=str(marca).strip() if marca and str(marca).strip() else None,
        codigo_barras=(
            str(codigo_barras).strip()
            if codigo_barras and str(codigo_barras).strip()
            else None
        ),
        precio_venta=float(precio_venta),
        costo_actual=float(costo_actual) if costo_actual is not None else None,
        categoria_id=categoria_id,
        stock_actual=0,
        stock_minimo=int(stock_minimo if stock_minimo is not None else 1),
        atributos_json=atributos_limpios,
        activo=bool(activo),
    )
    db.add(producto)
    db.flush()
    return producto


def listar_productos(
    solo_activos: bool = False,
    db_session: Session | None = None,
) -> list[Producto]:
    db = _get_db(db_session)
    query = db.query(Producto)
    if solo_activos:
        query = query.filter(Producto.activo.is_(True))
    return query.order_by(Producto.id.asc()).all()


def obtener_producto(
    producto_id: int,
    db_session: Session | None = None,
) -> Producto | None:
    db = _get_db(db_session)
    return db.get(Producto, producto_id)


def editar_producto(
    producto_id: int,
    nombre: str | None = None,
    precio_venta: float | None = None,
    categoria_id: int | None = None,
    marca: str | None = None,
    codigo_barras: str | None = None,
    costo_actual: float | None = None,
    stock_actual: int | None = None,
    stock_minimo: int | None = None,
    nuevos_atributos_json=None,
    atributos_json=None,
    reemplazar_atributos: bool = False,
    activo: bool | None = None,
    db_session: Session | None = None,
) -> Producto:
    db = _get_db(db_session)
    producto = db.get(Producto, producto_id)
    if producto is None:
        raise ValueError(f"El producto con id {producto_id} no existe.")
    if stock_actual is not None:
        raise ValueError(
            "El stock solo se puede modificar mediante los servicios de inventario."
        )
    if costo_actual is not None:
        raise ValueError(
            "El costo actual solo se actualiza al registrar una compra."
        )

    if nombre is not None:
        if not str(nombre).strip():
            raise ValueError("El nombre del producto no puede estar vacío.")
        producto.nombre = str(nombre).strip()

    if categoria_id is not None:
        categoria = db.get(Categoria, categoria_id)
        if categoria is None:
            raise ValueError(f"La categoría con id {categoria_id} no existe.")
        producto.categoria_id = categoria_id

    if precio_venta is not None:
        producto.precio_venta = float(precio_venta)

    if marca is not None:
        producto.marca = str(marca).strip() if str(marca).strip() else None

    if codigo_barras is not None:
        producto.codigo_barras = (
            str(codigo_barras).strip() if str(codigo_barras).strip() else None
        )

    if stock_minimo is not None:
        producto.stock_minimo = int(stock_minimo)

    if activo is not None:
        producto.activo = bool(activo)

    payload_atributos = (
        nuevos_atributos_json if nuevos_atributos_json is not None else atributos_json
    )
    if payload_atributos is not None:
        normalizados = _normalizar_atributos(payload_atributos)
        if reemplazar_atributos:
            producto.atributos_json = normalizados
        else:
            actuales = dict(producto.atributos_json or {})
            actuales.update(normalizados)
            producto.atributos_json = actuales

    db.commit()
    db.refresh(producto)
    return producto


def eliminar_producto(
    producto_id: int,
    db_session: Session | None = None,
) -> bool:
    db = _get_db(db_session)
    producto = db.get(Producto, producto_id)
    if producto is None:
        return False
    tiene_historial = any(
        db.query(modelo.id)
        .filter(columna == producto_id)
        .first()
        is not None
        for modelo, columna in (
            (DetalleCompra, DetalleCompra.id_producto),
            (DetalleVenta, DetalleVenta.producto_id),
            (MovimientoInventario, MovimientoInventario.producto_id),
        )
    )
    if tiene_historial:
        raise ValueError(
            "No se puede eliminar un producto con historial; desactívelo en su lugar."
        )
    db.delete(producto)
    db.commit()
    return True
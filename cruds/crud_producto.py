"""Consultas y escrituras ORM para el catálogo de productos."""

from sqlalchemy.orm import Session

from comun.errores import EntidadNoEncontrada, ReglaNegocioError
from comun.esquemas_producto import (
    ProductoActualizacionEntrada,
    ProductoCreacionEntrada,
)
from comun.normalizacion import SIN_CAMBIO, normalizar_diccionario
from consistencia.database import session
from consistencia.models import (
    Categoria,
    DetalleCompra,
    DetalleVenta,
    MovimientoInventario,
    Producto,
)


def _get_db(db_session: Session | None = None) -> Session:
    """Selecciona la sesión ORM recibida o la sesión compartida.

    Args:
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La sesión recibida o la sesión SQLAlchemy compartida.
    """
    return db_session if db_session is not None else session


def _normalizar_atributos(atributos_json: object) -> dict[str, object]:
    """Valida y copia el diccionario de atributos del producto.

    Args:
        atributos_json: Diccionario de atributos específicos del producto.

    Returns:
        Una copia del diccionario validado; para None devuelve un diccionario vacío.

    Raises:
        ErrorValidacion: Si los atributos almacenados no tienen formato de mapa.
    """
    return normalizar_diccionario(atributos_json, "atributos_json")


def crear_producto(
    datos: ProductoCreacionEntrada,
    db_session: Session | None = None,
) -> Producto:
    """Persiste un producto validado, dejando los cambios pendientes en la sesión.

    Args:
        datos: DTO de creación validado en la capa de servicio.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La instancia de Producto creada con stock cero; el servicio registra
        cualquier stock inicial mediante el Kardex.

    Raises:
        EntidadNoEncontrada: Si la categoría indicada no existe.
    """
    db = _get_db(db_session)
    if datos.categoria_id is not None:
        categoria = db.get(Categoria, datos.categoria_id)
        if categoria is None:
            raise EntidadNoEncontrada(
                f"La categoría con id {datos.categoria_id} no existe."
            )

    producto = Producto(
        nombre=datos.nombre,
        marca=datos.marca,
        codigo_barras=datos.codigo_barras,
        precio_venta=datos.precio_venta,
        costo_actual=datos.costo_actual,
        categoria_id=datos.categoria_id,
        stock_actual=0,
        stock_minimo=datos.stock_minimo,
        atributos_json=datos.atributos_json,
        activo=datos.activo,
    )
    db.add(producto)
    db.flush()
    return producto


def listar_productos(
    solo_activos: bool = False,
    db_session: Session | None = None,
) -> list[Producto]:
    """Lista productos, con opción para limitar el resultado a activos.

    Args:
        solo_activos: Si es verdadero, limita la consulta a registros activos.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La lista de registros que satisface la consulta.
    """
    db = _get_db(db_session)
    query = db.query(Producto)
    if solo_activos:
        query = query.filter(Producto.activo.is_(True))
    return query.order_by(Producto.id.asc()).all()


def obtener_producto(
    producto_id: int,
    db_session: Session | None = None,
) -> Producto | None:
    """Busca un producto por su identificador.

    Args:
        producto_id: Identificador del producto.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        El registro solicitado si existe; None si no se encuentra.
    """
    db = _get_db(db_session)
    return db.get(Producto, producto_id)


def editar_producto(
    producto_id: int,
    cambios: ProductoActualizacionEntrada | None = None,
    db_session: Session | None = None,
    *,
    stock_actual: object = SIN_CAMBIO,
    costo_actual: object = SIN_CAMBIO,
) -> Producto:
    """Actualiza los campos permitidos de un producto y confirma la transacción.

    Args:
        producto_id: Identificador del producto.
        cambios: DTO validado que incluye solo los campos enviados.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.
        stock_actual: Parámetro obsoleto; el stock solo se modifica por inventario.
        costo_actual: Parámetro obsoleto; el costo solo se modifica por compras.

    Returns:
        La instancia de Producto actualizada y refrescada desde la sesión.

    Raises:
        EntidadNoEncontrada: Si no existe el producto o la categoría indicada.
        ReglaNegocioError: Si se intenta cambiar directamente stock o costo.
    """
    if stock_actual is not SIN_CAMBIO:
        raise ReglaNegocioError(
            "El stock solo se puede modificar mediante los servicios de inventario."
        )
    if costo_actual is not SIN_CAMBIO:
        raise ReglaNegocioError(
            "El costo actual solo se actualiza al registrar una compra."
        )

    db = _get_db(db_session)
    producto = db.get(Producto, producto_id)
    if producto is None:
        raise EntidadNoEncontrada(f"El producto con id {producto_id} no existe.")

    if cambios is None:
        cambios = ProductoActualizacionEntrada()
    campos = cambios.campos_enviados
    actualizaciones = {}
    for campo in (
        "nombre",
        "precio_venta",
        "categoria_id",
        "marca",
        "codigo_barras",
        "stock_minimo",
        "activo",
    ):
        if campo in campos:
            actualizaciones[campo] = getattr(cambios, campo)

    if "categoria_id" in actualizaciones and cambios.categoria_id is not None:
        categoria = db.get(Categoria, cambios.categoria_id)
        if categoria is None:
            raise EntidadNoEncontrada(
                f"La categoría con id {cambios.categoria_id} no existe."
            )

    atributos_finales = None
    if "nuevos_atributos_json" in campos:
        nuevos_atributos = cambios.nuevos_atributos_json or {}
        if cambios.reemplazar_atributos:
            atributos_finales = nuevos_atributos
        else:
            actuales = _normalizar_atributos(producto.atributos_json)
            actuales.update(nuevos_atributos)
            atributos_finales = actuales

    for campo, valor in actualizaciones.items():
        setattr(producto, campo, valor)
    if atributos_finales is not None:
        producto.atributos_json = atributos_finales

    db.commit()
    db.refresh(producto)
    return producto


def eliminar_producto(
    producto_id: int,
    db_session: Session | None = None,
) -> bool:
    """Elimina un producto sin historial de inventario y confirma la transacción.

    Args:
        producto_id: Identificador del producto.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        True si la operación se realizó; False si el registro no existe.

    Raises:
        ReglaNegocioError: Si el producto tiene historial asociado.
    """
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
        raise ReglaNegocioError(
            "No se puede eliminar un producto con historial; desactívelo en su lugar."
        )
    db.delete(producto)
    db.commit()
    return True

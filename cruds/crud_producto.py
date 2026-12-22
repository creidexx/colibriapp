"""Consultas y escrituras ORM para el catálogo de productos."""

from sqlalchemy.orm import Session

from comun.normalizacion import (
    SIN_CAMBIO,
    TipoActualizable,
    normalizar_booleano,
    normalizar_diccionario,
    normalizar_entero,
    normalizar_numero_finito,
    normalizar_texto_obligatorio,
    normalizar_texto_opcional,
)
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
        ValueError: Cuando los datos no cumplen las validaciones del flujo.
    """
    return normalizar_diccionario(atributos_json, "atributos_json")


def crear_producto(
    nombre: str,
    precio_venta: float,
    categoria_id: int | None = None,
    marca: str | None = None,
    codigo_barras: str | None = None,
    costo_actual: float | None = None,
    stock_actual: int = 0,
    stock_minimo: int = 1,
    atributos_json: object = None,
    activo: bool = True,
    db_session: Session | None = None,
) -> Producto:
    """Valida y crea un producto con stock inicial cero, dejando los cambios pendientes en la sesión.

    Args:
        nombre: Texto obligatorio del producto.
        precio_venta: Precio de venta finito y no negativo; admite cero.
        categoria_id: Categoría opcional; debe existir si se indica.
        marca: Marca opcional; ``None`` o texto vacío se guarda como ``None``.
        codigo_barras: Código opcional; ``None`` o texto vacío se guarda como ``None``.
        costo_actual: Costo finito no negativo, cuando corresponde.
        stock_actual: Stock inicial; solo se admite cero en esta capa.
        stock_minimo: Nivel mínimo entero no negativo.
        atributos_json: Mapa de atributos; ``None`` se normaliza a ``{}``.
        activo: Indica si el registro queda activo.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La instancia de Producto creada con stock inicial cero.

    Raises:
        ValueError: Cuando los datos no cumplen las validaciones del flujo.
    """
    db = _get_db(db_session)
    nombre_limpio = normalizar_texto_obligatorio(nombre, "nombre")
    stock_inicial = normalizar_entero(stock_actual, "stock inicial", minimo=0)
    if stock_inicial != 0:
        raise ValueError(
            "El stock inicial debe registrarse mediante el servicio de inventario."
        )

    if categoria_id is not None:
        categoria_id = normalizar_entero(categoria_id, "categoria_id", minimo=1)
        categoria = db.get(Categoria, categoria_id)
        if categoria is None:
            raise ValueError(f"La categoría con id {categoria_id} no existe.")

    atributos_limpios = _normalizar_atributos(atributos_json)
    marca_limpia = normalizar_texto_opcional(marca, "marca")
    codigo_limpio = normalizar_texto_opcional(codigo_barras, "codigo_barras")
    precio = normalizar_numero_finito(precio_venta, "precio_venta", minimo=0)
    costo = (
        normalizar_numero_finito(costo_actual, "costo_actual", minimo=0)
        if costo_actual is not None
        else None
    )
    minimo = normalizar_entero(stock_minimo, "stock_minimo", minimo=0)
    activo_limpio = normalizar_booleano(activo, "activo")

    producto = Producto(
        nombre=nombre_limpio,
        marca=marca_limpia,
        codigo_barras=codigo_limpio,
        precio_venta=precio,
        costo_actual=costo,
        categoria_id=categoria_id,
        stock_actual=0,
        stock_minimo=minimo,
        atributos_json=atributos_limpios,
        activo=activo_limpio,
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
    nombre: str | None | TipoActualizable = SIN_CAMBIO,
    precio_venta: float | None | TipoActualizable = SIN_CAMBIO,
    categoria_id: int | None | TipoActualizable = SIN_CAMBIO,
    marca: str | None | TipoActualizable = SIN_CAMBIO,
    codigo_barras: str | None | TipoActualizable = SIN_CAMBIO,
    costo_actual: float | None | TipoActualizable = SIN_CAMBIO,
    stock_actual: int | None | TipoActualizable = SIN_CAMBIO,
    stock_minimo: int | None | TipoActualizable = SIN_CAMBIO,
    nuevos_atributos_json: object | TipoActualizable = SIN_CAMBIO,
    atributos_json: object | TipoActualizable = SIN_CAMBIO,
    reemplazar_atributos: bool = False,
    activo: bool | TipoActualizable = SIN_CAMBIO,
    db_session: Session | None = None,
) -> Producto:
    """Actualiza los campos permitidos de un producto y confirma la transacción.

    Args:
        producto_id: Identificador del producto.
        nombre: Texto nuevo obligatorio; omitirlo conserva el valor actual.
        precio_venta: Precio nuevo finito no negativo; omitirlo conserva el actual.
        categoria_id: Categoría nueva; ``None`` elimina la asociación.
        marca: Marca nueva; ``None`` o texto vacío limpia el valor.
        codigo_barras: Código nuevo; ``None`` o texto vacío limpia el valor.
        costo_actual: No se puede editar directamente; omitirlo conserva el valor.
        stock_actual: No se puede editar directamente; omitirlo conserva el saldo.
        stock_minimo: Nivel mínimo entero nuevo; omitirlo conserva el actual.
        nuevos_atributos_json: Mapa que se agrega o aplica; omitirlo no lo modifica.
        atributos_json: Alias alternativo para los atributos nuevos.
        reemplazar_atributos: Si es verdadero, sustituye los atributos existentes.
        activo: Estado booleano; omitirlo conserva el valor actual.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La instancia de Producto actualizada y refrescada desde la sesión.

    Raises:
        ValueError: Cuando los datos no cumplen las validaciones del flujo.
    """
    db = _get_db(db_session)
    producto = db.get(Producto, producto_id)
    if producto is None:
        raise ValueError(f"El producto con id {producto_id} no existe.")
    if stock_actual is not SIN_CAMBIO:
        raise ValueError(
            "El stock solo se puede modificar mediante los servicios de inventario."
        )
    if costo_actual is not SIN_CAMBIO:
        raise ValueError(
            "El costo actual solo se actualiza al registrar una compra."
        )

    nombre_limpio = (
        normalizar_texto_obligatorio(nombre, "nombre")
        if nombre is not SIN_CAMBIO
        else SIN_CAMBIO
    )
    if categoria_id is not SIN_CAMBIO:
        if categoria_id is None:
            categoria_limpia = None
        else:
            categoria_limpia = normalizar_entero(
                categoria_id, "categoria_id", minimo=1
            )
            categoria = db.get(Categoria, categoria_limpia)
            if categoria is None:
                raise ValueError(f"La categoría con id {categoria_limpia} no existe.")
    else:
        categoria_limpia = SIN_CAMBIO

    precio_limpio = (
        normalizar_numero_finito(
            precio_venta, "precio_venta", minimo=0
        )
        if precio_venta is not SIN_CAMBIO
        else SIN_CAMBIO
    )
    marca_limpia = (
        normalizar_texto_opcional(marca, "marca")
        if marca is not SIN_CAMBIO
        else SIN_CAMBIO
    )
    codigo_limpio = (
        normalizar_texto_opcional(codigo_barras, "codigo_barras")
        if codigo_barras is not SIN_CAMBIO
        else SIN_CAMBIO
    )
    minimo_limpio = (
        normalizar_entero(stock_minimo, "stock_minimo", minimo=0)
        if stock_minimo is not SIN_CAMBIO
        else SIN_CAMBIO
    )
    activo_limpio = (
        normalizar_booleano(activo, "activo")
        if activo is not SIN_CAMBIO
        else SIN_CAMBIO
    )
    reemplazar_limpio = normalizar_booleano(
        reemplazar_atributos, "reemplazar_atributos"
    )

    if nuevos_atributos_json is not SIN_CAMBIO:
        payload_atributos = nuevos_atributos_json
    else:
        payload_atributos = atributos_json
    atributos_limpios = (
        _normalizar_atributos(payload_atributos)
        if payload_atributos is not SIN_CAMBIO
        else SIN_CAMBIO
    )
    atributos_finales = SIN_CAMBIO
    if atributos_limpios is not SIN_CAMBIO:
        if reemplazar_limpio:
            atributos_finales = atributos_limpios
        else:
            actuales = _normalizar_atributos(producto.atributos_json)
            actuales.update(atributos_limpios)
            atributos_finales = actuales

    if nombre_limpio is not SIN_CAMBIO:
        producto.nombre = nombre_limpio
    if categoria_limpia is not SIN_CAMBIO:
        producto.categoria_id = categoria_limpia
    if precio_limpio is not SIN_CAMBIO:
        producto.precio_venta = precio_limpio
    if marca_limpia is not SIN_CAMBIO:
        producto.marca = marca_limpia
    if codigo_limpio is not SIN_CAMBIO:
        producto.codigo_barras = codigo_limpio
    if minimo_limpio is not SIN_CAMBIO:
        producto.stock_minimo = minimo_limpio
    if activo_limpio is not SIN_CAMBIO:
        producto.activo = activo_limpio
    if atributos_finales is not SIN_CAMBIO:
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
        ValueError: Cuando los datos no cumplen las validaciones del flujo.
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
        raise ValueError(
            "No se puede eliminar un producto con historial; desactívelo en su lugar."
        )
    db.delete(producto)
    db.commit()
    return True

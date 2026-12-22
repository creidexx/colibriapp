"""Validación y adaptación de productos para la aplicación."""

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
from consistencia.models import Producto
from cruds.crud_stock import crear_movimiento
from cruds.crud_producto import (
    crear_producto as crud_crear_producto,
    editar_producto as crud_editar_producto,
    eliminar_producto as crud_eliminar_producto,
    listar_productos as crud_listar_productos,
    obtener_producto as crud_obtener_producto,
)


def _get_db(db_session: Session | None = None) -> Session:
    """Selecciona la sesión ORM recibida o la sesión compartida.

    Args:
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La sesión recibida o la sesión SQLAlchemy compartida.
    """
    return db_session if db_session is not None else session


def adaptar_producto_para_vista(producto: Producto) -> dict:
    """Convierte un producto ORM en datos planos para la interfaz.

    Args:
        producto: Producto ORM al que se aplica la operación.

    Returns:
        Un diccionario plano con los campos del producto para la vista.
    """
    categoria_nombre = None
    if getattr(producto, "categoria", None) is not None:
        categoria_nombre = producto.categoria.nombre

    return {
        "id": producto.id,
        "nombre": producto.nombre,
        "marca": producto.marca,
        "codigo_barras": producto.codigo_barras,
        "precio_venta": producto.precio_venta,
        "costo_actual": producto.costo_actual,
        "stock_actual": producto.stock_actual,
        "stock_minimo": producto.stock_minimo,
        "categoria_id": producto.categoria_id,
        "categoria_nombre": categoria_nombre,
        "atributos_json": normalizar_diccionario(
            producto.atributos_json, "atributos_json"
        ),
        "activo": producto.activo,
    }


def crear_producto_servicio(
    nombre: str,
    precio_venta: float,
    categoria_id: int | None = None,
    marca: str | None = None,
    codigo_barras: str | None = None,
    costo_actual: float | None = None,
    stock_actual: int = 0,
    stock_minimo: int = 1,
    atributos_json: object = None,
    db_session: Session | None = None,
) -> Producto:
    """Valida y crea un producto con registro opcional del stock inicial.

    Args:
        nombre: Texto obligatorio del producto.
        precio_venta: Precio de venta finito y no negativo; admite cero.
        categoria_id: Categoría opcional; debe existir si se indica.
        marca: Marca opcional; ``None`` o texto vacío se normaliza a ``None``.
        codigo_barras: Código opcional; ``None`` o texto vacío se normaliza a ``None``.
        costo_actual: Costo finito no negativo, cuando corresponde.
        stock_actual: Stock inicial entero; se registra en Kardex si es mayor que cero.
        stock_minimo: Nivel mínimo entero no negativo.
        atributos_json: Mapa de atributos; ``None`` se normaliza a ``{}``.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        El producto creado y confirmado, incluido el stock inicial si se indicó.

    Raises:
        ValueError: Cuando los datos no cumplen las validaciones del flujo.
    """
    db = _get_db(db_session)
    nombre_limpio = normalizar_texto_obligatorio(nombre, "nombre")
    precio = normalizar_numero_finito(precio_venta, "precio_venta", minimo=0)
    stock_inicial = normalizar_entero(stock_actual, "stock inicial", minimo=0)
    minimo = normalizar_entero(stock_minimo, "stock_minimo", minimo=0)
    categoria = (
        normalizar_entero(categoria_id, "categoria_id", minimo=1)
        if categoria_id is not None
        else None
    )
    marca_limpia = normalizar_texto_opcional(marca, "marca")
    codigo_limpio = normalizar_texto_opcional(codigo_barras, "codigo_barras")
    costo = (
        normalizar_numero_finito(costo_actual, "costo_actual", minimo=0)
        if costo_actual is not None
        else None
    )
    atributos_limpios = normalizar_diccionario(atributos_json, "atributos_json")

    try:
        producto = crud_crear_producto(
            nombre=nombre_limpio,
            precio_venta=precio,
            categoria_id=categoria,
            marca=marca_limpia,
            codigo_barras=codigo_limpio,
            costo_actual=costo,
            stock_actual=0,
            stock_minimo=minimo,
            atributos_json=atributos_limpios,
            db_session=db,
        )
        if stock_inicial:
            crear_movimiento(
                producto_id=int(producto.id),
                tipo="AJUSTE_ENTRADA",
                cantidad=stock_inicial,
                stock_anterior=0,
                stock_nuevo=stock_inicial,
                costo_unitario=costo if costo is not None else 0.0,
                motivo="Stock inicial del producto",
                referencia_origen=f"INVENTARIO_INICIAL:PRODUCTO:{producto.id}",
                db_session=db,
            )
            producto.stock_actual = stock_inicial
        db.commit()
        db.refresh(producto)
        return producto
    except Exception:
        db.rollback()
        raise


def editar_producto_servicio(
    producto_id: int,
    nombre: str | None | TipoActualizable = SIN_CAMBIO,
    precio_venta: float | None | TipoActualizable = SIN_CAMBIO,
    categoria_id: int | None | TipoActualizable = SIN_CAMBIO,
    marca: str | None | TipoActualizable = SIN_CAMBIO,
    codigo_barras: str | None | TipoActualizable = SIN_CAMBIO,
    stock_minimo: int | None | TipoActualizable = SIN_CAMBIO,
    nuevos_atributos_json: object | TipoActualizable = SIN_CAMBIO,
    reemplazar_atributos: bool = False,
    activo: bool | TipoActualizable = SIN_CAMBIO,
    db_session: Session | None = None,
) -> Producto:
    """Actualiza un producto mediante la capa CRUD.

    Args:
        producto_id: Identificador del producto.
        nombre: Texto nuevo obligatorio; omitirlo conserva el valor actual.
        precio_venta: Precio nuevo finito no negativo; omitirlo conserva el actual.
        categoria_id: Categoría nueva; ``None`` elimina la asociación.
        marca: Marca nueva; ``None`` o texto vacío limpia el valor.
        codigo_barras: Código nuevo; ``None`` o texto vacío limpia el valor.
        stock_minimo: Nivel mínimo entero nuevo; omitirlo conserva el actual.
        nuevos_atributos_json: Mapa que se agrega o aplica; omitirlo no lo modifica.
        reemplazar_atributos: Si es verdadero, sustituye los atributos existentes.
        activo: Estado booleano; omitirlo conserva el valor actual.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La instancia de Producto actualizada y devuelta por la capa CRUD.
    """
    if nombre is not SIN_CAMBIO:
        nombre = normalizar_texto_obligatorio(nombre, "nombre")
    if precio_venta is not SIN_CAMBIO:
        precio_venta = normalizar_numero_finito(
            precio_venta, "precio_venta", minimo=0
        )
    if categoria_id is not SIN_CAMBIO and categoria_id is not None:
        categoria_id = normalizar_entero(categoria_id, "categoria_id", minimo=1)
    if marca is not SIN_CAMBIO:
        marca = normalizar_texto_opcional(marca, "marca")
    if codigo_barras is not SIN_CAMBIO:
        codigo_barras = normalizar_texto_opcional(codigo_barras, "codigo_barras")
    if stock_minimo is not SIN_CAMBIO:
        stock_minimo = normalizar_entero(stock_minimo, "stock_minimo", minimo=0)
    if nuevos_atributos_json is not SIN_CAMBIO:
        nuevos_atributos_json = normalizar_diccionario(
            nuevos_atributos_json, "atributos_json"
        )
    reemplazar_atributos = normalizar_booleano(
        reemplazar_atributos, "reemplazar_atributos"
    )
    activo = (
        normalizar_booleano(activo, "activo")
        if activo is not SIN_CAMBIO
        else SIN_CAMBIO
    )

    return crud_editar_producto(
        producto_id=producto_id,
        nombre=nombre,
        precio_venta=precio_venta,
        categoria_id=categoria_id,
        marca=marca,
        codigo_barras=codigo_barras,
        stock_minimo=stock_minimo,
        nuevos_atributos_json=nuevos_atributos_json,
        reemplazar_atributos=reemplazar_atributos,
        activo=activo,
        db_session=_get_db(db_session),
    )


def listar_productos(
    solo_activos: bool = False,
    db_session: Session | None = None,
) -> list[Producto]:
    """Lista productos, con opción para limitar el resultado a activos.

    Args:
        solo_activos: Si es verdadero, limita la consulta a registros activos.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Lista de objetos Producto, opcionalmente limitada a los activos.
    """
    return crud_listar_productos(solo_activos=solo_activos, db_session=_get_db(db_session))


obtener_productos = listar_productos


def obtener_producto(producto_id: int, db_session: Session | None = None) -> Producto | None:
    """Busca un producto por su identificador.

    Args:
        producto_id: Identificador del producto.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        El registro solicitado si existe; None si no se encuentra.
    """
    return crud_obtener_producto(producto_id, db_session=_get_db(db_session))


def eliminar_producto_servicio(producto_id: int, db_session: Session | None = None) -> bool:
    """Elimina un producto mediante la capa CRUD.

    Args:
        producto_id: Identificador del producto.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        True si la operación se realizó; False si el registro no existe.
    """
    return crud_eliminar_producto(producto_id, db_session=_get_db(db_session))


def buscar_productos(termino: str | None, db_session: Session | None = None) -> list[Producto]:
    """Filtra productos por identificador, nombre, marca o código de barras.

    Args:
        termino: Texto opcional usado para filtrar resultados.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Lista de objetos Producto que coinciden con el término de búsqueda.
    """
    productos = listar_productos(db_session=_get_db(db_session))
    if not termino or not str(termino).strip():
        return productos

    texto = str(termino).strip().lower()
    coincidencias = []
    for producto in productos:
        id_str = str(getattr(producto, "id", "") or "").lower()
        nombre_str = str(getattr(producto, "nombre", "") or "").lower()
        marca_str = str(getattr(producto, "marca", "") or "").lower()
        codigo_str = str(getattr(producto, "codigo_barras", "") or "").lower()

        if (
            texto == id_str
            or texto in nombre_str
            or texto in marca_str
            or texto in codigo_str
        ):
            coincidencias.append(producto)

    return coincidencias

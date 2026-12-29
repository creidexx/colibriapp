"""Inferencia de categoría y búsqueda inteligente de productos."""

from typing import Any, cast

from sqlalchemy.orm import Session

from consistencia.database import session
from consistencia.models import Categoria, Producto
from cruds.crud_categoria import listar_categorias
from cruds.crud_producto import listar_productos


PALABRAS_CLAVE_CATEGORIA = {
    "crema": ["crema", "corporal", "hidratante", "locion", "loción", "gel"],
    "perfume": [
        "perfume",
        "eau de",
        "parfum",
        "edt",
        "edp",
        "colonia",
        "fragancia",
        "splash",
    ],
    "set": ["set", "cofre", "kit", "estuche"],
    "accesorio": ["vela", "aceite", "difusor", "jabon", "jabón"],
}


def _get_db(db_session: Session | None = None) -> Session:
    """Selecciona la sesión ORM recibida o la sesión compartida.

    Args:
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La sesión recibida o la sesión SQLAlchemy compartida.
    """
    return db_session if db_session is not None else session


def inferir_categoria_por_nombre(
    nombre_producto: str,
    db_session: Session | None = None,
) -> Categoria | None:
    """Sugiere una categoría comparando el nombre del producto.

    Args:
        nombre_producto: Nombre del producto usado para inferir su categoría.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        El registro solicitado si existe; None si no se encuentra.
    """
    db = _get_db(db_session)
    if not nombre_producto or not str(nombre_producto).strip():
        return None

    texto = str(nombre_producto).strip().lower()
    categorias = listar_categorias(db_session=db)
    if not categorias:
        return None

    # 1. Coincidencia directa con el nombre de la categoría registrada
    for categoria in categorias:
        nombre_cat = (categoria.nombre or "").strip().lower()
        if nombre_cat and (nombre_cat in texto or nombre_cat.rstrip("s") in texto):
            return categoria

    # 2. Coincidencia por palabras clave de dominio
    for categoria in categorias:
        nombre_cat = (categoria.nombre or "").strip().lower()
        for clave, terminos in PALABRAS_CLAVE_CATEGORIA.items():
            if clave in nombre_cat and any(termino in texto for termino in terminos):
                return categoria

    return None


def _coincide_atributos(producto: Producto, filtros_atributos: dict) -> bool:
    """Comprueba si los atributos del producto satisfacen los filtros indicados.

    Args:
        producto: Producto ORM al que se aplica la operación.
        filtros_atributos: Valores dinámicos usados como filtros de producto.

    Returns:
        True si todos los filtros no vacíos coinciden con los atributos.
    """
    atributos: dict[str, Any] = cast(dict[str, Any], producto.atributos_json) or {}
    if not isinstance(atributos, dict):
        return False

    for clave, valor_buscado in filtros_atributos.items():
        if valor_buscado is None or str(valor_buscado).strip() == "":
            continue
        if clave not in atributos:
            return False
        if (
            str(atributos[clave]).strip().lower()
            != str(valor_buscado).strip().lower()
        ):
            return False
    return True


def _serializar_resultado_busqueda(
    producto: Producto,
    es_parecido: bool = False,
) -> dict:
    """Convierte un producto en el diccionario de resultados de búsqueda.

    Args:
        producto: Producto ORM al que se aplica la operación.
        es_parecido: Indica si el resultado se presenta como producto parecido.

    Returns:
        Un diccionario plano con datos del producto y la marca de parecido.
    """
    return {
        "id": producto.id,
        "nombre": producto.nombre,
        "marca": producto.marca,
        "precio_venta": producto.precio_venta,
        "costo_actual": producto.costo_actual,
        "stock_actual": producto.stock_actual,
        "categoria_id": producto.categoria_id,
        "atributos_json": dict(producto.atributos_json or {}),
        "es_parecido": es_parecido,
    }


def buscar_productos_inteligente(
    termino: str | None = None,
    categoria_id: int | None = None,
    filtros_atributos: dict | None = None,
    solo_con_stock: bool = False,
    limite: int = 20,
    db_session: Session | None = None,
) -> list[dict]:
    """Busca coincidencias directas y, si no hay, productos parecidos.

    Args:
        termino: Texto opcional usado para filtrar resultados.
        categoria_id: Identificador de la categoría usada como filtro o asociación.
        filtros_atributos: Valores dinámicos usados como filtros de producto.
        solo_con_stock: Si es verdadero, limita resultados a productos con existencias.
        limite: Número máximo de resultados cuando se aplica.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Lista de resultados exactos o, si no hay, de productos parecidos.
    """
    db = _get_db(db_session)
    productos = listar_productos(db_session=db)
    texto = (termino or "").strip().casefold()
    if texto == "todas":
        texto = ""
    filtros = (
        {
            clave: valor
            for clave, valor in filtros_atributos.items()
            if isinstance(clave, str)
            and valor is not None
            and str(valor).strip()
            and str(valor).strip().casefold() != "todas"
        }
        if isinstance(filtros_atributos, dict)
        else {}
    )

    candidatos = productos
    if categoria_id is not None:
        candidatos = [p for p in candidatos if p.categoria_id == categoria_id]
    if solo_con_stock:
        candidatos = [p for p in candidatos if (p.stock_actual or 0) > 0]

    # 1. Coincidencias exactas/directas según término y atributos dinámicos
    exactos = []
    for producto in candidatos:
        nombre_str = (producto.nombre or "").casefold()
        marca_str = (producto.marca or "").casefold()
        codigo_str = (producto.codigo_barras or "").casefold()
        id_str = str(producto.id)
        if texto and not (
            texto in nombre_str
            or texto in marca_str
            or texto in codigo_str
            or texto == id_str
        ):
            continue
        if filtros and not _coincide_atributos(producto, filtros):
            continue
        exactos.append(producto)

    if exactos:
        exactos.sort(key=lambda p: (-(p.stock_actual or 0), p.id))
        return [
            _serializar_resultado_busqueda(p, es_parecido=False)
            for p in exactos[:limite]
        ]

    # 2. Fallback de "parecidos" dentro de la categoría (priorizando coincidencias parciales y stock)
    parecidos = []
    for producto in candidatos:
        puntuacion = 0
        nombre_str = (producto.nombre or "").casefold()
        marca_str = (producto.marca or "").casefold()
        codigo_str = (producto.codigo_barras or "").casefold()
        atributos: dict[str, Any] = cast(dict[str, Any], producto.atributos_json) or {}

        if texto:
            palabras = [w for w in texto.split() if len(w) >= 2]
            if any(
                w in nombre_str or w in marca_str or w in codigo_str
                for w in palabras
            ):
                puntuacion += 2

        if isinstance(atributos, dict) and filtros:
            for clave, valor_buscado in filtros.items():
                if valor_buscado is None or str(valor_buscado).strip() == "":
                    continue
                if clave in atributos:
                    puntuacion += 1
                    if (
                        str(atributos[clave]).strip().lower()
                        == str(valor_buscado).strip().lower()
                    ):
                        puntuacion += 2

        if (
            categoria_id is not None
            or puntuacion > 0
            or (producto.stock_actual or 0) > 0
        ):
            parecidos.append(
                (puntuacion, producto.stock_actual or 0, -producto.id, producto)
            )

    parecidos.sort(key=lambda item: (item[0], item[1], item[2]), reverse=True)
    return [
        _serializar_resultado_busqueda(item[3], es_parecido=True)
        for item in parecidos[:limite]
    ]
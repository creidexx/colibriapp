import re

from cruds.crud_producto import listar_productos
from consistencia.database import session
from consistencia.models import Categoria
from services.categoria_services import obtener_atributos_categoria
from services.stock_services import obtener_stock


PALABRAS_CATEGORIA = (
    ("perfume", ("perfume", "eau de parfum", "eau de toilette", "edt", "edp")),
    ("crema", ("crema", "corporal", "hidratante")),
    ("loción", ("locion", "loción")),
    ("gel", ("gel",)),
    ("set", ("set", "kit", "regalo")),
    ("vela", ("vela",)),
    ("aceite", ("aceite",)),
)


def inferir_categoria_por_nombre(nombre, db_session=None):
    db = db_session or session
    texto = str(nombre or "").strip().casefold()
    texto = texto.replace("ó", "o").replace("é", "e").replace("í", "i")
    categorias = {categoria.nombre.casefold(): categoria for categoria in db.query(Categoria).all()}
    for categoria_nombre, palabras in PALABRAS_CATEGORIA:
        if any(palabra in texto for palabra in palabras):
            coincidencia = next(
                (categoria for clave, categoria in categorias.items()
                 if categoria_nombre in clave or clave in categoria_nombre),
                None,
            )
            if coincidencia:
                return coincidencia
    return None


def serializar_producto(producto):
    atributos = producto.atributos_json if isinstance(producto.atributos_json, dict) else {}
    return {
        "id": producto.id,
        "nombre": producto.nombre,
        "marca": producto.marca,
        "precio_venta": producto.precio_venta,
        "precio_compra": producto.precio_compra,
        "stock_actual": producto.stock_actual,
        "proveedor_id": producto.proveedor_id,
        "proveedor": producto.proveedor.nombre if producto.proveedor else None,
        "categoria_id": producto.categoria_id,
        "categoria": producto.categoria.nombre if producto.categoria else None,
        "atributos_json": dict(atributos),
    }


def buscar_productos_inteligente(
    termino="",
    categoria_id=None,
    filtros=None,
    db_session=None,
):
    db = db_session or session
    filtros = filtros if isinstance(filtros, dict) else {}
    termino = str(termino or "").strip().casefold()
    productos = listar_productos(db_session=db)

    if categoria_id not in (None, ""):
        try:
            categoria_id = int(categoria_id)
        except (TypeError, ValueError):
            categoria_id = None

    exactos = []
    parecidos = []
    for producto in productos:
        if categoria_id is not None and producto.categoria_id != categoria_id:
            continue
        atributos = producto.atributos_json if isinstance(producto.atributos_json, dict) else {}

        coincide_nombre = not termino or any(
            termino in str(valor or "").casefold()
            for valor in (producto.nombre, producto.marca)
        )
        coincide_atributos = True
        coincidencias_atributo = 0
        for clave, valor in filtros.items():
            if valor in (None, ""):
                continue
            valor_producto = atributos.get(clave)
            coincide = str(valor_producto or "").casefold() == str(valor).strip().casefold()
            coincide_atributos = coincide_atributos and coincide
            if coincide:
                coincidencias_atributo += 1

        if coincide_nombre and coincide_atributos:
            exactos.append(producto)
        elif categoria_id is not None and (
            coincide_nombre or coincidencias_atributo > 0
        ):
            parecidos.append(producto)

    def ordenar_parecidos(producto):
        stock = obtener_stock(producto.id, db_session=db)
        coincidencias = sum(
            1 for clave, valor in filtros.items()
            if valor not in (None, "")
            and str((producto.atributos_json or {}).get(clave, "")).casefold()
            == str(valor).strip().casefold()
        )
        return (-(1 if stock > 0 else 0), -coincidencias, producto.nombre.casefold())

    if exactos:
        return [serializar_producto(producto) for producto in exactos]
    parecidos.sort(key=ordenar_parecidos)
    return [serializar_producto(producto) for producto in parecidos]

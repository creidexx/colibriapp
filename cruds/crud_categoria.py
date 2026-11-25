from consistencia.database import session
from consistencia.models import AtributoConfig, Categoria


def crear_categoria(nombre, db_session=None):
    db = db_session or session
    nombre = str(nombre or "").strip()
    if not nombre:
        raise ValueError("El nombre de la categoría es obligatorio.")
    if db.query(Categoria).filter(Categoria.nombre == nombre).first():
        raise ValueError("Ya existe una categoría con ese nombre.")
    categoria = Categoria(nombre=nombre)
    db.add(categoria)
    db.commit()
    return categoria


def listar_categorias(db_session=None):
    db = db_session or session
    return db.query(Categoria).order_by(Categoria.nombre).all()


def obtener_categoria_por_id(categoria_id, db_session=None):
    db = db_session or session
    return db.get(Categoria, categoria_id)


def editar_categoria(categoria_id, nombre, db_session=None):
    db = db_session or session
    categoria = db.get(Categoria, categoria_id)
    if categoria is None:
        return None
    nombre = str(nombre or "").strip()
    if not nombre:
        raise ValueError("El nombre de la categoría es obligatorio.")
    existente = db.query(Categoria).filter(
        Categoria.nombre == nombre,
        Categoria.id != categoria_id,
    ).first()
    if existente:
        raise ValueError("Ya existe una categoría con ese nombre.")
    categoria.nombre = nombre
    db.commit()
    return categoria


def eliminar_categoria(categoria_id, db_session=None):
    db = db_session or session
    categoria = db.get(Categoria, categoria_id)
    if categoria is None:
        return False
    if categoria.productos:
        raise ValueError("No se puede eliminar una categoría con productos asociados.")
    db.delete(categoria)
    db.commit()
    return True


def crear_atributo_config(
    categoria_id,
    nombre_atributo,
    etiqueta_amigable,
    tipo_dato,
    opciones_json=None,
    db_session=None,
):
    db = db_session or session
    if db.get(Categoria, categoria_id) is None:
        raise ValueError("La categoría seleccionada no existe.")
    nombre_atributo = str(nombre_atributo or "").strip()
    etiqueta_amigable = str(etiqueta_amigable or "").strip()
    tipo_dato = str(tipo_dato or "texto").strip().lower()
    if not nombre_atributo or not etiqueta_amigable:
        raise ValueError("La clave técnica y la etiqueta son obligatorias.")
    if tipo_dato not in {"texto", "numero", "seleccion", "opciones"}:
        raise ValueError("El tipo de dato seleccionado no es válido.")
    existente = db.query(AtributoConfig).filter_by(
        categoria_id=categoria_id,
        nombre_atributo=nombre_atributo,
    ).first()
    if existente:
        raise ValueError("Ya existe un atributo con esa clave en la categoría.")
    atributo = AtributoConfig(
        categoria_id=categoria_id,
        nombre_atributo=nombre_atributo,
        etiqueta_amigable=etiqueta_amigable,
        tipo_dato=tipo_dato,
        opciones_json=opciones_json,
    )
    db.add(atributo)
    db.commit()
    return atributo


def listar_atributos_config(categoria_id, db_session=None):
    db = db_session or session
    return db.query(AtributoConfig).filter_by(categoria_id=categoria_id).order_by(
        AtributoConfig.id
    ).all()


def editar_atributo_config(
    atributo_id,
    nombre_atributo,
    etiqueta_amigable,
    tipo_dato,
    opciones_json=None,
    db_session=None,
):
    db = db_session or session
    atributo = db.get(AtributoConfig, atributo_id)
    if atributo is None:
        return None

    nombre_atributo = str(nombre_atributo or "").strip()
    etiqueta_amigable = str(etiqueta_amigable or "").strip()
    tipo_dato = str(tipo_dato or "texto").strip().lower()
    if not nombre_atributo or not etiqueta_amigable:
        raise ValueError("La clave técnica y la etiqueta son obligatorias.")
    if tipo_dato not in {"texto", "numero", "seleccion", "opciones"}:
        raise ValueError("El tipo de dato seleccionado no es válido.")

    existente = db.query(AtributoConfig).filter(
        AtributoConfig.categoria_id == atributo.categoria_id,
        AtributoConfig.nombre_atributo == nombre_atributo,
        AtributoConfig.id != atributo_id,
    ).first()
    if existente:
        raise ValueError("Ya existe un atributo con esa clave en la categoría.")

    try:
        atributo.nombre_atributo = nombre_atributo
        atributo.etiqueta_amigable = etiqueta_amigable
        atributo.tipo_dato = tipo_dato
        atributo.opciones_json = opciones_json
        db.commit()
        return atributo
    except Exception:
        db.rollback()
        raise


def eliminar_atributo_config(atributo_id, db_session=None):
    db = db_session or session
    atributo = db.get(AtributoConfig, atributo_id)
    if atributo is None:
        return False
    try:
        db.delete(atributo)
        db.commit()
        return True
    except Exception:
        db.rollback()
        raise

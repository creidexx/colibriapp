from sqlalchemy.orm import Session

from consistencia.database import session
from consistencia.models import AtributoConfig, Categoria


def _get_db(db_session: Session | None = None) -> Session:
    return db_session if db_session is not None else session


def crear_categoria(
    nombre: str,
    descripcion: str | None = None,
    db_session: Session | None = None,
) -> Categoria:
    db = _get_db(db_session)
    categoria = Categoria(
        nombre=nombre.strip(),
        descripcion=descripcion.strip() if isinstance(descripcion, str) and descripcion.strip() else None,
    )
    db.add(categoria)
    db.flush()
    return categoria


def listar_categorias(db_session: Session | None = None) -> list[Categoria]:
    db = _get_db(db_session)
    return db.query(Categoria).order_by(Categoria.nombre.asc(), Categoria.id.asc()).all()


def obtener_categoria(
    categoria_id: int,
    db_session: Session | None = None,
) -> Categoria | None:
    db = _get_db(db_session)
    return db.get(Categoria, categoria_id)


def obtener_categoria_por_nombre(
    nombre: str,
    db_session: Session | None = None,
) -> Categoria | None:
    db = _get_db(db_session)
    return (
        db.query(Categoria)
        .filter(Categoria.nombre.ilike(nombre.strip()))
        .first()
    )


def editar_categoria(
    categoria_id: int,
    nombre: str | None = None,
    descripcion: str | None = None,
    db_session: Session | None = None,
) -> Categoria | None:
    db = _get_db(db_session)
    categoria = db.get(Categoria, categoria_id)
    if categoria is None:
        return None
    if nombre is not None:
        categoria.nombre = nombre.strip()
    if descripcion is not None:
        categoria.descripcion = descripcion.strip() if descripcion.strip() else None
    db.flush()
    return categoria


def eliminar_categoria(
    categoria_id: int,
    db_session: Session | None = None,
) -> bool:
    db = _get_db(db_session)
    categoria = db.get(Categoria, categoria_id)
    if categoria is None:
        return False
    db.delete(categoria)
    db.flush()
    return True


def crear_atributo_config(
    categoria_id: int,
    nombre_atributo: str,
    etiqueta_amigable: str,
    tipo_dato: str = "texto",
    opciones_json=None,
    db_session: Session | None = None,
) -> AtributoConfig:
    db = _get_db(db_session)
    atributo = AtributoConfig(
        categoria_id=categoria_id,
        nombre_atributo=nombre_atributo.strip(),
        etiqueta_amigable=etiqueta_amigable.strip(),
        tipo_dato=(tipo_dato or "texto").strip().lower(),
        opciones_json=opciones_json,
    )
    db.add(atributo)
    db.flush()
    return atributo


def listar_atributos_config(
    categoria_id: int | None = None,
    db_session: Session | None = None,
) -> list[AtributoConfig]:
    db = _get_db(db_session)
    query = db.query(AtributoConfig)
    if categoria_id is not None:
        query = query.filter(AtributoConfig.categoria_id == categoria_id)
    return query.order_by(AtributoConfig.id.asc()).all()


def obtener_atributo_config(
    atributo_id: int,
    db_session: Session | None = None,
) -> AtributoConfig | None:
    db = _get_db(db_session)
    return db.get(AtributoConfig, atributo_id)


def editar_atributo_config(
    atributo_id: int,
    nombre_atributo: str | None = None,
    etiqueta_amigable: str | None = None,
    tipo_dato: str | None = None,
    opciones_json=None,
    actualizar_opciones: bool = False,
    db_session: Session | None = None,
) -> AtributoConfig | None:
    db = _get_db(db_session)
    atributo = db.get(AtributoConfig, atributo_id)
    if atributo is None:
        return None
    if nombre_atributo is not None:
        atributo.nombre_atributo = str(nombre_atributo.strip())
    if etiqueta_amigable is not None:
        atributo.etiqueta_amigable = str(etiqueta_amigable.strip())
    if tipo_dato is not None:
        atributo.tipo_dato = str(tipo_dato.strip().lower())
    if opciones_json is not None or actualizar_opciones:
        atributo.opciones_json = opciones_json
    db.flush()
    return atributo


def eliminar_atributo_config(
    atributo_id: int,
    db_session: Session | None = None,
) -> bool:
    db = _get_db(db_session)
    atributo = db.get(AtributoConfig, atributo_id)
    if atributo is None:
        return False
    db.delete(atributo)
    db.flush()
    return True
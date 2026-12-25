"""CRUD categorías: las escrituras hacen flush; confirma el servicio llamador."""

from sqlalchemy.orm import Session

from consistencia.database import session
from consistencia.models import AtributoConfig, Categoria


def _get_db(db_session: Session | None = None) -> Session:
    """Selecciona la sesión ORM recibida o la sesión compartida.

    Args:
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La sesión recibida o la sesión SQLAlchemy compartida.
    """
    return db_session if db_session is not None else session


def crear_categoria(
    nombre: str,
    descripcion: str | None = None,
    db_session: Session | None = None,
) -> Categoria:
    """Crea una categoría y ejecuta ``flush``; la transacción queda al llamador.

    Args:
        nombre: Nombre que se crea, valida o asigna.
        descripcion: Descripción opcional de la categoría.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La instancia de Categoria creada y agregada a la sesión.
    """
    db = _get_db(db_session)
    categoria = Categoria(
        nombre=nombre.strip(),
        descripcion=descripcion.strip() if isinstance(descripcion, str) and descripcion.strip() else None,
    )
    db.add(categoria)
    db.flush()
    return categoria


def listar_categorias(db_session: Session | None = None) -> list[Categoria]:
    """Obtiene las categorías mediante la capa CRUD.

    Args:
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La lista de registros que satisface la consulta.
    """
    db = _get_db(db_session)
    return db.query(Categoria).order_by(Categoria.nombre.asc(), Categoria.id.asc()).all()


def obtener_categoria(
    categoria_id: int,
    db_session: Session | None = None,
) -> Categoria | None:
    """Obtiene una categoría por identificador mediante la capa CRUD.

    Args:
        categoria_id: Identificador de la categoría usada como filtro o asociación.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        El registro solicitado si existe; None si no se encuentra.
    """
    db = _get_db(db_session)
    return db.get(Categoria, categoria_id)


def obtener_categoria_por_nombre(
    nombre: str,
    db_session: Session | None = None,
) -> Categoria | None:
    """Busca una categoría por nombre sin distinguir mayúsculas.

    Args:
        nombre: Nombre que se crea, valida o asigna.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        El registro solicitado si existe; None si no se encuentra.
    """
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
    """Actualiza una categoría y ejecuta ``flush`` sin confirmar la transacción.

    Args:
        categoria_id: Identificador de la categoría usada como filtro o asociación.
        nombre: Nombre que se crea, valida o asigna.
        descripcion: Descripción opcional de la categoría.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        El registro solicitado si existe; None si no se encuentra.
    """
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
    """Elimina una categoría y ejecuta ``flush`` sin confirmar la transacción.

    Args:
        categoria_id: Identificador de la categoría usada como filtro o asociación.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        True si la operación se realizó; False si el registro no existe.
    """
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
    """Crea un atributo y ejecuta ``flush``; la transacción queda al llamador.

    Args:
        categoria_id: Identificador de la categoría usada como filtro o asociación.
        nombre_atributo: Nombre técnico del atributo dinámico.
        etiqueta_amigable: Etiqueta visible del atributo.
        tipo_dato: Tipo de dato configurado para el atributo.
        opciones_json: Opciones disponibles para un atributo de selección.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La instancia de AtributoConfig creada y agregada a la sesión.
    """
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
    """Obtiene las configuraciones de atributos mediante la capa CRUD.

    Args:
        categoria_id: Identificador de la categoría usada como filtro o asociación.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La lista de registros que satisface la consulta.
    """
    db = _get_db(db_session)
    query = db.query(AtributoConfig)
    if categoria_id is not None:
        query = query.filter(AtributoConfig.categoria_id == categoria_id)
    return query.order_by(AtributoConfig.id.asc()).all()


def obtener_atributo_config(
    atributo_id: int,
    db_session: Session | None = None,
) -> AtributoConfig | None:
    """Busca la configuración de un atributo por identificador.

    Args:
        atributo_id: Identificador de la configuración de atributo.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        El registro solicitado si existe; None si no se encuentra.
    """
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
    """Actualiza una configuración y ejecuta ``flush`` sin confirmar la transacción.

    Args:
        atributo_id: Identificador de la configuración de atributo.
        nombre_atributo: Nombre técnico del atributo dinámico.
        etiqueta_amigable: Etiqueta visible del atributo.
        tipo_dato: Tipo de dato configurado para el atributo.
        opciones_json: Opciones disponibles para un atributo de selección.
        actualizar_opciones: Indica si deben actualizarse las opciones aunque sean None.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La configuración de atributo editada y sincronizada con la sesión.
    """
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
    """Elimina una configuración y ejecuta ``flush`` sin confirmar la transacción.

    Args:
        atributo_id: Identificador de la configuración de atributo.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        True si la operación se realizó; False si el registro no existe.
    """
    db = _get_db(db_session)
    atributo = db.get(AtributoConfig, atributo_id)
    if atributo is None:
        return False
    db.delete(atributo)
    db.flush()
    return True

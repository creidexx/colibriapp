"""Validación y gestión de categorías y atributos dinámicos."""

import re
from sqlalchemy.orm import Session

from consistencia.database import session
from cruds.crud_categoria import (
    crear_atributo_config as crud_crear_atributo,
    crear_categoria as crud_crear_categoria,
    editar_atributo_config as crud_editar_atributo,
    editar_categoria as crud_editar_categoria,
    eliminar_atributo_config as crud_eliminar_atributo,
    eliminar_categoria as crud_eliminar_categoria,
    listar_atributos_config as crud_listar_atributos,
    listar_categorias as crud_listar_categorias,
    obtener_atributo_config as crud_obtener_atributo,
    obtener_categoria as crud_obtener_categoria,
    obtener_categoria_por_nombre as crud_obtener_categoria_por_nombre,
)


TIPOS_DATO_VALIDOS = {"texto", "numero", "seleccion"}


def _get_db(db_session: Session | None = None) -> Session:
    """Selecciona la sesión ORM recibida o la sesión compartida.

    Args:
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La sesión recibida o la sesión SQLAlchemy compartida.
    """
    return db_session if db_session is not None else session


def _normalizar_clave_atributo(nombre_atributo: str) -> str:
    """Convierte el nombre de atributo en una clave técnica normalizada.

    Args:
        nombre_atributo: Nombre técnico del atributo dinámico.

    Returns:
        La clave técnica normalizada.

    Raises:
        ValueError: Cuando los datos no cumplen las validaciones del flujo.
    """
    clave = re.sub(r"[^a-zA-Z0-9]+", "_", (nombre_atributo or "").strip().lower()).strip("_")
    if not clave:
        raise ValueError("El nombre técnico del atributo es obligatorio.")
    return clave


def registrar_categoria(
    nombre: str,
    descripcion: str | None = None,
    db_session: Session | None = None,
):
    """Valida, crea y confirma una categoría.

    Args:
        nombre: Nombre que se crea, valida o asigna.
        descripcion: Descripción opcional de la categoría.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La categoría creada y confirmada.

    Raises:
        ValueError: Cuando los datos no cumplen las validaciones del flujo.
    """
    db = _get_db(db_session)
    if not nombre or not str(nombre).strip():
        raise ValueError("El nombre de la categoría es obligatorio.")

    existente = crud_obtener_categoria_por_nombre(nombre, db_session=db)
    if existente is not None:
        raise ValueError(f"Ya existe una categoría con el nombre '{nombre.strip()}'.")

    categoria = crud_crear_categoria(nombre=nombre, descripcion=descripcion, db_session=db)
    db.commit()
    db.refresh(categoria)
    return categoria


def listar_categorias(db_session: Session | None = None):
    """Obtiene las categorías mediante la capa CRUD.

    Args:
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Lista de objetos Categoria ordenados por nombre e identificador.
    """
    return crud_listar_categorias(db_session=_get_db(db_session))


def obtener_categoria(categoria_id: int, db_session: Session | None = None):
    """Obtiene una categoría por identificador mediante la capa CRUD.

    Args:
        categoria_id: Identificador de la categoría usada como filtro o asociación.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La Categoria solicitada, o None si no existe.
    """
    return crud_obtener_categoria(categoria_id, db_session=_get_db(db_session))


def editar_categoria(
    categoria_id: int,
    nombre: str | None = None,
    descripcion: str | None = None,
    db_session: Session | None = None,
):
    """Valida, actualiza y confirma una categoría existente.

    Args:
        categoria_id: Identificador de la categoría usada como filtro o asociación.
        nombre: Nombre que se crea, valida o asigna.
        descripcion: Descripción opcional de la categoría.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La Categoria actualizada y confirmada.

    Raises:
        ValueError: Cuando los datos no cumplen las validaciones del flujo.
    """
    db = _get_db(db_session)
    if nombre is not None and not str(nombre).strip():
        raise ValueError("El nombre de la categoría no puede estar vacío.")
    categoria = crud_editar_categoria(
        categoria_id=categoria_id,
        nombre=nombre,
        descripcion=descripcion,
        db_session=db,
    )
    if categoria is None:
        raise ValueError(f"La categoría con id {categoria_id} no existe.")
    db.commit()
    db.refresh(categoria)
    return categoria


def eliminar_categoria(categoria_id: int, db_session: Session | None = None) -> bool:
    """Elimina y confirma una categoría si existe.

    Args:
        categoria_id: Identificador de la categoría usada como filtro o asociación.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        True si la operación se realizó; False si el registro no existe.
    """
    db = _get_db(db_session)
    eliminada = crud_eliminar_categoria(categoria_id=categoria_id, db_session=db)
    if eliminada:
        db.commit()
    return eliminada


def registrar_atributo_config(
    categoria_id: int,
    nombre_atributo: str,
    etiqueta_amigable: str,
    tipo_dato: str = "texto",
    opciones_json=None,
    db_session: Session | None = None,
):
    """Valida y registra la configuración de un atributo.

    Args:
        categoria_id: Identificador de la categoría usada como filtro o asociación.
        nombre_atributo: Nombre técnico del atributo dinámico.
        etiqueta_amigable: Etiqueta visible del atributo.
        tipo_dato: Tipo de dato configurado para el atributo.
        opciones_json: Opciones disponibles para un atributo de selección.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La configuración de atributo creada y confirmada.

    Raises:
        ValueError: Cuando los datos no cumplen las validaciones del flujo.
    """
    db = _get_db(db_session)
    categoria = crud_obtener_categoria(categoria_id, db_session=db)
    if categoria is None:
        raise ValueError(f"La categoría con id {categoria_id} no existe.")

    clave = _normalizar_clave_atributo(nombre_atributo)
    if not etiqueta_amigable or not str(etiqueta_amigable).strip():
        raise ValueError("La etiqueta amigable del atributo es obligatoria.")

    tipo = (tipo_dato or "texto").strip().lower()
    if tipo not in TIPOS_DATO_VALIDOS:
        raise ValueError(f"Tipo de dato inválido '{tipo_dato}'. Use: texto, numero o seleccion.")

    opciones = None
    if opciones_json is not None:
        if not isinstance(opciones_json, list):
            raise ValueError("opciones_json debe ser una lista de opciones.")
        opciones = [str(op).strip() for op in opciones_json if str(op).strip()]

    atributo = crud_crear_atributo(
        categoria_id=categoria_id,
        nombre_atributo=clave,
        etiqueta_amigable=etiqueta_amigable,
        tipo_dato=tipo,
        opciones_json=opciones,
        db_session=db,
    )
    db.commit()
    db.refresh(atributo)
    return atributo


def listar_atributos_config(
    categoria_id: int | None = None,
    db_session: Session | None = None,
):
    """Obtiene las configuraciones de atributos mediante la capa CRUD.

    Args:
        categoria_id: Identificador de la categoría usada como filtro o asociación.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Lista de objetos AtributoConfig, opcionalmente limitada a una categoría.
    """
    return crud_listar_atributos(categoria_id=categoria_id, db_session=_get_db(db_session))


def editar_atributo_config(
    atributo_id: int,
    nombre_atributo: str | None = None,
    etiqueta_amigable: str | None = None,
    tipo_dato: str | None = None,
    opciones_json=None,
    db_session: Session | None = None,
):
    """Valida, actualiza y confirma una configuración de atributo.

    Args:
        atributo_id: Identificador de la configuración de atributo.
        nombre_atributo: Nombre técnico del atributo dinámico.
        etiqueta_amigable: Etiqueta visible del atributo.
        tipo_dato: Tipo de dato configurado para el atributo.
        opciones_json: Opciones disponibles para un atributo de selección.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La configuración de atributo editada y confirmada.

    Raises:
        ValueError: Cuando los datos no cumplen las validaciones del flujo.
    """
    db = _get_db(db_session)
    actual = crud_obtener_atributo(atributo_id, db_session=db)
    if actual is None:
        raise ValueError(f"El atributo con id {atributo_id} no existe.")

    clave = _normalizar_clave_atributo(nombre_atributo) if nombre_atributo is not None else None
    if etiqueta_amigable is not None and not str(etiqueta_amigable).strip():
        raise ValueError("La etiqueta amigable no puede estar vacía.")

    tipo = None
    if tipo_dato is not None:
        tipo = tipo_dato.strip().lower()
        if tipo not in TIPOS_DATO_VALIDOS:
            raise ValueError(f"Tipo de dato inválido '{tipo_dato}'.")

    opciones = None
    actualizar_opciones = False
    if opciones_json is not None:
        if not isinstance(opciones_json, list):
            raise ValueError("opciones_json debe ser una lista.")
        opciones = [str(op).strip() for op in opciones_json if str(op).strip()]
        actualizar_opciones = True

    editado = crud_editar_atributo(
        atributo_id=atributo_id,
        nombre_atributo=clave,
        etiqueta_amigable=etiqueta_amigable,
        tipo_dato=tipo,
        opciones_json=opciones,
        actualizar_opciones=actualizar_opciones,
        db_session=db,
    )
    db.commit()
    db.refresh(editado)
    return editado


def eliminar_atributo_config(atributo_id: int, db_session: Session | None = None) -> bool:
    """Elimina y confirma una configuración de atributo si existe.

    Args:
        atributo_id: Identificador de la configuración de atributo.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        True si la operación se realizó; False si el registro no existe.
    """
    db = _get_db(db_session)
    eliminado = crud_eliminar_atributo(atributo_id=atributo_id, db_session=db)
    if eliminado:
        db.commit()
    return eliminado

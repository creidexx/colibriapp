"""Validación y gestión de categorías y atributos dinámicos."""

import re
import unicodedata

from sqlalchemy.orm import Session

from comun.enums import TipoDatoAtributo
from comun.errores import (
    DatoObligatorioError,
    EntidadNoEncontrada,
    ErrorValidacion,
    ReglaNegocioError,
)
from comun.normalizacion import normalizar_entero, normalizar_texto_obligatorio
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


def _get_db(db_session: Session | None = None) -> Session:
    """Selecciona la sesión ORM recibida o la sesión compartida.

    Args:
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La sesión recibida o la sesión SQLAlchemy compartida.
    """
    return db_session if db_session is not None else session


def _normalizar_tipo_dato(valor: str | TipoDatoAtributo) -> TipoDatoAtributo:
    """Convierte una entrada a su tipo de atributo de dominio.

    Args:
        valor: Texto recibido desde la interfaz o miembro del enum.

    Returns:
        El tipo de atributo admitido.

    Raises:
        ErrorValidacion: Si el valor no pertenece al conjunto permitido.
    """
    if isinstance(valor, TipoDatoAtributo):
        return valor
    if not isinstance(valor, str):
        raise ErrorValidacion(
            "El tipo de dato debe ser texto o TipoDatoAtributo."
        )
    try:
        return TipoDatoAtributo(valor.strip().lower())
    except ValueError as exc:
        opciones = ", ".join(tipo.value for tipo in TipoDatoAtributo)
        raise ErrorValidacion(
            f"Tipo de dato inválido '{valor}'. Use: {opciones}."
        ) from exc


def _normalizar_clave_atributo(nombre_atributo: str) -> str:
    """Deriva una clave interna estable a partir de la etiqueta visible.

    Args:
        nombre_atributo: Etiqueta visible del atributo dinámico.

    Returns:
        La clave interna normalizada para almacenar valores del producto.

    Raises:
        DatoObligatorioError: Si la etiqueta no puede generar una clave.
    """
    normalizado = unicodedata.normalize("NFKD", (nombre_atributo or "").strip())
    sin_acentos = "".join(
        caracter for caracter in normalizado if not unicodedata.combining(caracter)
    )
    clave = re.sub(r"[^a-zA-Z0-9]+", "_", sin_acentos.lower()).strip("_")
    if not clave:
        raise DatoObligatorioError("etiqueta del atributo")
    return clave


def _normalizar_opciones_seleccion(opciones_json: object) -> list[str]:
    """Normaliza opciones de selección.

    Args:
        opciones_json: Lista de opciones ingresada por el usuario.

    Returns:
        Opciones no vacías y únicas sin distinción de mayúsculas.

    Raises:
        ErrorValidacion: Si no se recibe una lista con al menos una opción válida.
    """
    if not isinstance(opciones_json, list):
        raise ErrorValidacion("Las opciones deben proporcionarse como una lista.")
    opciones = [
        str(opcion).strip() for opcion in opciones_json if str(opcion).strip()
    ]
    unicas: list[str] = []
    vistas: set[str] = set()
    for opcion in opciones:
        clave = opcion.casefold()
        if clave not in vistas:
            unicas.append(opcion)
            vistas.add(clave)
    if not unicas:
        raise ErrorValidacion("Agrega al menos una opción de selección.")
    return unicas


def _validar_etiqueta_atributo_unica(
    categoria_id: int,
    etiqueta: str,
    db: Session,
    atributo_id_excluido: int | None = None,
) -> None:
    """Impide etiquetas repetidas dentro de la misma categoría.

    Args:
        categoria_id: Categoría cuyos atributos se comparan.
        etiqueta: Etiqueta visible que se quiere guardar.
        db: Sesión SQLAlchemy usada para consultar atributos existentes.
        atributo_id_excluido: Atributo ignorado durante una edición.

    Raises:
        ErrorValidacion: Si otra configuración usa la misma etiqueta.
    """
    normalizada = unicodedata.normalize("NFC", etiqueta.strip()).casefold()
    existe = any(
        atributo.id != atributo_id_excluido
        and unicodedata.normalize(
            "NFC", atributo.etiqueta_amigable.strip()
        ).casefold()
        == normalizada
        for atributo in crud_listar_atributos(
            categoria_id=categoria_id,
            db_session=db,
        )
    )
    if existe:
        raise ErrorValidacion(
            f"Ya existe el atributo '{etiqueta.strip()}' en esta categoría."
        )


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
        DatoObligatorioError: Si ``nombre`` está vacío o ausente.
        ErrorValidacion: Si ya existe una categoría con el mismo nombre.
    """
    db = _get_db(db_session)
    nombre_limpio = normalizar_texto_obligatorio(nombre, "nombre")

    existente = crud_obtener_categoria_por_nombre(nombre_limpio, db_session=db)
    if existente is not None:
        raise ErrorValidacion(
            f"Ya existe una categoría con el nombre '{nombre_limpio}'."
        )

    try:
        categoria = crud_crear_categoria(
            nombre=nombre_limpio, descripcion=descripcion, db_session=db
        )
        db.commit()
        db.refresh(categoria)
    except Exception:
        db.rollback()
        raise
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
    """Obtiene una categoría o falla si el identificador no existe.

    Args:
        categoria_id: Identificador de la categoría usada como filtro o asociación.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La categoría solicitada.

    Raises:
        ErrorValidacion: Si ``categoria_id`` no es un entero positivo.
        EntidadNoEncontrada: Si no existe la categoría solicitada.
    """
    cid = normalizar_entero(categoria_id, "categoria_id", minimo=1)
    categoria = crud_obtener_categoria(cid, db_session=_get_db(db_session))
    if categoria is None:
        raise EntidadNoEncontrada("categoría", cid)
    return categoria


def editar_categoria(
    categoria_id: int,
    nombre: str | None = None,
    descripcion: str | None = None,
    db_session: Session | None = None,
):
    """Valida, actualiza y confirma una categoría existente.

    Args:
        categoria_id: Identificador de la categoría usada como filtro o asociación.
        nombre: Nombre nuevo de la categoría, si se desea actualizar.
        descripcion: Descripción opcional de la categoría.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La ``Categoria`` actualizada y confirmada.

    Raises:
        ErrorValidacion: Cuando los datos no cumplen las validaciones del flujo.
        EntidadNoEncontrada: Si la categoría no existe.
    """
    cid = normalizar_entero(categoria_id, "categoria_id", minimo=1)
    db = _get_db(db_session)
    nombre_limpio: str | None = None
    if nombre is not None:
        nombre_limpio = normalizar_texto_obligatorio(nombre, "nombre")
        nombre_normalizado = unicodedata.normalize(
            "NFC", nombre_limpio
        ).casefold()
        existente = next(
            (
                categoria_existente
                for categoria_existente in crud_listar_categorias(db_session=db)
                if categoria_existente.id != cid
                and unicodedata.normalize(
                    "NFC", categoria_existente.nombre.strip()
                ).casefold()
                == nombre_normalizado
            ),
            None,
        )
        if existente is not None:
            raise ErrorValidacion(
                f"Ya existe una categoría con el nombre '{nombre_limpio}'."
            )
    try:
        categoria = crud_editar_categoria(
            categoria_id=cid,
            nombre=nombre_limpio,
            descripcion=descripcion,
            db_session=db,
        )
        if categoria is None:
            raise EntidadNoEncontrada("categoría", cid)
        db.commit()
        db.refresh(categoria)
    except Exception:
        db.rollback()
        raise
    return categoria


def eliminar_categoria(
    categoria_id: int,
    db_session: Session | None = None,
) -> bool:
    """Elimina una categoría vacía existente y confirma la operación.

    Args:
        categoria_id: Identificador de la categoría usada como filtro o asociación.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        ``True`` si la operación se realizó.

    Raises:
        ReglaNegocioError: Si hay productos asociados a la categoría.
        EntidadNoEncontrada: Si no existe la categoría solicitada.
    """
    cid = normalizar_entero(categoria_id, "categoria_id", minimo=1)
    db = _get_db(db_session)
    categoria = crud_obtener_categoria(cid, db_session=db)
    if categoria is None:
        raise EntidadNoEncontrada("categoría", cid)
    if categoria.productos:
        raise ReglaNegocioError(
            "No se puede eliminar una categoría que tiene productos asociados."
        )
    try:
        eliminada = crud_eliminar_categoria(
            categoria_id=cid, db_session=db
        )
        if not eliminada:
            raise EntidadNoEncontrada("categoría", cid)
        db.commit()
        return True
    except Exception:
        db.rollback()
        raise


def registrar_atributo_config(
    categoria_id: int,
    nombre_atributo: str,
    etiqueta_amigable: str,
    tipo_dato: str | TipoDatoAtributo = TipoDatoAtributo.SELECCION,
    opciones_json: object = None,
    db_session: Session | None = None,
):
    """Valida y registra la configuración de un atributo.

    Args:
        categoria_id: Identificador de la categoría usada como filtro o asociación.
        nombre_atributo: Etiqueta usada para derivar la clave interna.
        etiqueta_amigable: Etiqueta visible del atributo.
        tipo_dato: Tipo de dato del atributo, limitado a selección.
        opciones_json: Opciones de selección que se mostrarán al registrar productos.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La configuración de atributo creada y confirmada.

    Raises:
        EntidadNoEncontrada: Si la categoría no existe.
        ErrorValidacion: Cuando los datos no cumplen las validaciones del flujo.
    """
    cid = normalizar_entero(categoria_id, "categoria_id", minimo=1)
    db = _get_db(db_session)
    categoria = crud_obtener_categoria(cid, db_session=db)
    if categoria is None:
        raise EntidadNoEncontrada("categoría", cid)

    etiqueta = normalizar_texto_obligatorio(
        etiqueta_amigable,
        "etiqueta del atributo",
    )
    _validar_etiqueta_atributo_unica(cid, etiqueta, db)
    tipo = _normalizar_tipo_dato(tipo_dato)
    if tipo is not TipoDatoAtributo.SELECCION:
        raise ErrorValidacion("Los atributos solo pueden ser de tipo selección.")
    opciones = _normalizar_opciones_seleccion(opciones_json)
    clave = _normalizar_clave_atributo(nombre_atributo or etiqueta)
    if any(
        atributo.nombre_atributo == clave
        for atributo in crud_listar_atributos(
            categoria_id=cid,
            db_session=db,
        )
    ):
        raise ErrorValidacion(
            "La etiqueta genera una clave que ya usa otro campo de esta categoría."
        )

    try:
        atributo = crud_crear_atributo(
            categoria_id=cid,
            nombre_atributo=clave,
            etiqueta_amigable=etiqueta,
            tipo_dato=tipo.value,
            opciones_json=opciones,
            db_session=db,
        )
        db.commit()
        db.refresh(atributo)
    except Exception:
        db.rollback()
        raise
    return atributo


def listar_atributos_config(
    categoria_id: int | None = None,
    db_session: Session | None = None,
):
    """Obtiene las configuraciones de atributos mediante la capa CRUD.

    Args:
        categoria_id: Identificador opcional de categoría.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Lista de objetos AtributoConfig, opcionalmente limitada a una categoría.
    """
    cid = (
        normalizar_entero(categoria_id, "categoria_id", minimo=1)
        if categoria_id is not None
        else None
    )
    return crud_listar_atributos(
        categoria_id=cid, db_session=_get_db(db_session)
    )


def editar_atributo_config(
    atributo_id: int,
    nombre_atributo: str | None = None,
    etiqueta_amigable: str | None = None,
    tipo_dato: str | TipoDatoAtributo | None = TipoDatoAtributo.SELECCION,
    opciones_json: object = None,
    db_session: Session | None = None,
):
    """Valida, actualiza y confirma una configuración de atributo.

    Args:
        atributo_id: Identificador de la configuración de atributo.
        nombre_atributo: Clave interna heredada; no se cambia al editar.
        etiqueta_amigable: Etiqueta visible del atributo.
        tipo_dato: Tipo del campo, limitado a selección.
        opciones_json: Opciones de selección que se guardarán.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La configuración de atributo editada y confirmada.

    Raises:
        EntidadNoEncontrada: Si el atributo no existe.
        ErrorValidacion: Cuando los datos no cumplen las validaciones del flujo.
    """
    aid = normalizar_entero(atributo_id, "atributo_id", minimo=1)
    db = _get_db(db_session)
    actual = crud_obtener_atributo(aid, db_session=db)
    if actual is None:
        raise EntidadNoEncontrada("atributo", aid)
    if (
        nombre_atributo is not None
        and _normalizar_clave_atributo(nombre_atributo) != actual.nombre_atributo
    ):
        raise ErrorValidacion(
            "La clave interna del atributo no se cambia para conservar los datos de productos."
        )

    etiqueta = (
        normalizar_texto_obligatorio(etiqueta_amigable, "etiqueta del atributo")
        if etiqueta_amigable is not None
        else actual.etiqueta_amigable
    )
    _validar_etiqueta_atributo_unica(
        actual.categoria_id,
        etiqueta,
        db,
        atributo_id_excluido=aid,
    )

    tipo = (
        _normalizar_tipo_dato(tipo_dato)
        if tipo_dato is not None
        else TipoDatoAtributo.SELECCION
    )
    if tipo is not TipoDatoAtributo.SELECCION:
        raise ErrorValidacion("Los atributos solo pueden ser de tipo selección.")
    opciones = _normalizar_opciones_seleccion(
        opciones_json if opciones_json is not None else actual.opciones_json
    )

    try:
        editado = crud_editar_atributo(
            atributo_id=aid,
            nombre_atributo=None,
            etiqueta_amigable=etiqueta,
            tipo_dato=tipo.value,
            opciones_json=opciones,
            actualizar_opciones=True,
            db_session=db,
        )
        if editado is None:
            raise EntidadNoEncontrada("atributo", aid)
        db.commit()
        db.refresh(editado)
    except Exception:
        db.rollback()
        raise
    return editado


def eliminar_atributo_config(
    atributo_id: int,
    db_session: Session | None = None,
) -> bool:
    """Elimina la configuración sin borrar valores ya guardados en productos.

    Args:
        atributo_id: Identificador de la configuración de atributo.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        ``True`` si la operación se realizó.

    Raises:
        EntidadNoEncontrada: Si no existe la configuración solicitada.
    """
    aid = normalizar_entero(atributo_id, "atributo_id", minimo=1)
    db = _get_db(db_session)
    try:
        eliminado = crud_eliminar_atributo(
            atributo_id=aid, db_session=db
        )
        if not eliminado:
            raise EntidadNoEncontrada("atributo", aid)
        db.commit()
        return True
    except Exception:
        db.rollback()
        raise
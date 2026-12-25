"""Adaptadores de categorías y atributos entre la interfaz y los servicios."""

from sqlalchemy.orm import Session

from controllers._boundary import frontera_controlador
from comun.enums import TipoDatoAtributo
from consistencia.database import session
from services.categoria_services import (
    editar_atributo_config as srv_editar_atributo,
    editar_categoria as srv_editar_categoria,
    eliminar_atributo_config as srv_eliminar_atributo,
    eliminar_categoria as srv_eliminar_categoria,
    listar_atributos_config as srv_listar_atributos,
    listar_categorias as srv_listar_categorias,
    obtener_categoria as srv_obtener_categoria,
    registrar_atributo_config as srv_registrar_atributo,
    registrar_categoria as srv_registrar_categoria,
)


def _get_db(db_session: Session | None = None) -> Session:
    """Selecciona la sesión inyectada o la sesión compartida.

    Args:
        db_session: Sesión opcional para la operación.

    Returns:
        La sesión recibida o la sesión compartida de la aplicación.
    """
    return db_session if db_session is not None else session


def _serializar_atributo(atributo) -> dict:
    """Convierte una configuración de atributo en un diccionario plano.

    Args:
        atributo: Configuración ORM cuyos campos se exponen a la interfaz.

    Returns:
        Diccionario con identificadores, etiquetas, tipo y opciones del atributo.
    """
    return {
        "id": atributo.id,
        "categoria_id": atributo.categoria_id,
        "nombre_atributo": atributo.nombre_atributo,
        "etiqueta_amigable": atributo.etiqueta_amigable,
        "tipo_dato": atributo.tipo_dato,
        "opciones_json": list(atributo.opciones_json or [])
        if isinstance(atributo.opciones_json, list)
        else atributo.opciones_json,
    }


def _serializar_categoria(categoria, incluir_atributos: bool = True) -> dict:
    """Convierte una categoría ORM y, opcionalmente, sus atributos a diccionarios.

    Args:
        categoria: Categoría ORM que se va a serializar.
        incluir_atributos: Indica si se incluye la lista de atributos configurados.

    Returns:
        Diccionario de la categoría, con ``atributos`` cuando se solicitan.
    """
    data = {
        "id": categoria.id,
        "nombre": categoria.nombre,
        "descripcion": categoria.descripcion,
    }
    if incluir_atributos:
        atributos = getattr(categoria, "atributos_config", []) or []
        data["atributos"] = [_serializar_atributo(a) for a in atributos]
    return data


@frontera_controlador
class CategoriaController:
    """Expone operaciones de categorías y atributos como datos serializados."""

    @staticmethod
    def crear(
        nombre: str,
        descripcion: str | None = None,
        db_session: Session | None = None,
    ) -> dict:
        """Crea una categoría y devuelve sus datos para la interfaz.

        Args:
            nombre: Nombre de la categoría.
            descripcion: Descripción opcional.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario de la categoría creada, incluidos sus atributos.
        """
        categoria = srv_registrar_categoria(
            nombre=nombre,
            descripcion=descripcion,
            db_session=_get_db(db_session),
        )
        return _serializar_categoria(categoria)

    @staticmethod
    def listar(db_session: Session | None = None) -> list[dict]:
        """Lista las categorías serializadas.

        Args:
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Lista de categorías con sus atributos configurados.
        """
        categorias = srv_listar_categorias(db_session=_get_db(db_session))
        return [_serializar_categoria(c) for c in categorias]

    @staticmethod
    def obtener(categoria_id: int, db_session: Session | None = None) -> dict | None:
        """Busca una categoría por identificador y la serializa si existe.

        Args:
            categoria_id: Identificador de la categoría.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario de la categoría o ``None`` si no existe.
        """
        categoria = srv_obtener_categoria(categoria_id, db_session=_get_db(db_session))
        if categoria is None:
            return None
        return _serializar_categoria(categoria)

    @staticmethod
    def editar(
        categoria_id: int,
        nombre: str | None = None,
        descripcion: str | None = None,
        db_session: Session | None = None,
    ) -> dict:
        """Edita una categoría y devuelve sus datos actualizados.

        Args:
            categoria_id: Identificador de la categoría.
            nombre: Nuevo nombre, si se proporciona.
            descripcion: Nueva descripción, si se proporciona.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario de la categoría editada.
        """
        categoria = srv_editar_categoria(
            categoria_id=categoria_id,
            nombre=nombre,
            descripcion=descripcion,
            db_session=_get_db(db_session),
        )
        return _serializar_categoria(categoria)

    @staticmethod
    def eliminar(categoria_id: int, db_session: Session | None = None) -> bool:
        """Solicita la eliminación de una categoría.

        Args:
            categoria_id: Identificador de la categoría.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Resultado booleano devuelto por el servicio.
        """
        return srv_eliminar_categoria(categoria_id, db_session=_get_db(db_session))

    @staticmethod
    def crear_atributo(
        categoria_id: int,
        nombre_atributo: str,
        etiqueta_amigable: str,
        tipo_dato: str | TipoDatoAtributo = TipoDatoAtributo.SELECCION,
        opciones_json=None,
        db_session: Session | None = None,
    ) -> dict:
        """Registra un atributo dinámico y devuelve su representación plana.

        Args:
            categoria_id: Categoría a la que pertenece el atributo.
            nombre_atributo: Clave interna derivada de la etiqueta visible.
            etiqueta_amigable: Etiqueta visible para el usuario.
            tipo_dato: Tipo del valor, limitado a selección.
            opciones_json: Opciones configuradas, si corresponde.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario serializado del atributo creado.
        """
        atributo = srv_registrar_atributo(
            categoria_id=categoria_id,
            nombre_atributo=nombre_atributo,
            etiqueta_amigable=etiqueta_amigable,
            tipo_dato=tipo_dato,
            opciones_json=opciones_json,
            db_session=_get_db(db_session),
        )
        return _serializar_atributo(atributo)

    @staticmethod
    def listar_atributos(
        categoria_id: int | None = None,
        db_session: Session | None = None,
    ) -> list[dict]:
        """Lista atributos configurados, opcionalmente filtrados por categoría.

        Args:
            categoria_id: Identificador opcional de categoría para filtrar.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Lista de atributos serializados.
        """
        atributos = srv_listar_atributos(
            categoria_id=categoria_id,
            db_session=_get_db(db_session),
        )
        return [_serializar_atributo(a) for a in atributos]

    @staticmethod
    def editar_atributo(
        atributo_id: int,
        nombre_atributo: str | None = None,
        etiqueta_amigable: str | None = None,
        tipo_dato: str | TipoDatoAtributo | None = None,
        opciones_json=None,
        db_session: Session | None = None,
    ) -> dict:
        """Edita la configuración de un atributo y serializa el resultado.

        Args:
            atributo_id: Identificador del atributo.
            nombre_atributo: Clave interna heredada; no se cambia al editar.
            etiqueta_amigable: Nueva etiqueta, si se proporciona.
            tipo_dato: Nuevo tipo, si se proporciona.
            opciones_json: Nuevas opciones, si se proporcionan.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario serializado del atributo actualizado.
        """
        atributo = srv_editar_atributo(
            atributo_id=atributo_id,
            nombre_atributo=nombre_atributo,
            etiqueta_amigable=etiqueta_amigable,
            tipo_dato=tipo_dato,
            opciones_json=opciones_json,
            db_session=_get_db(db_session),
        )
        return _serializar_atributo(atributo)

    @staticmethod
    def eliminar_atributo(
        atributo_id: int,
        db_session: Session | None = None,
    ) -> bool:
        """Solicita la eliminación de una configuración de atributo.

        Args:
            atributo_id: Identificador del atributo.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Resultado booleano devuelto por el servicio.
        """
        return srv_eliminar_atributo(atributo_id, db_session=_get_db(db_session))
"""Adaptadores de las operaciones de clientes para las vistas."""

from sqlalchemy.orm import Session

from controllers._boundary import frontera_controlador
from consistencia.database import session
from services.cliente_services import (
    buscar_clientes as srv_buscar_clientes,
    crear_cliente as srv_crear_cliente,
    editar_cliente as srv_editar_cliente,
    eliminar_cliente as srv_eliminar_cliente,
    obtener_cliente as srv_obtener_cliente,
    obtener_clientes as srv_obtener_clientes,
    obtener_historial_compras_cliente as srv_historial_compras,
)


def _get_db(db_session: Session | None = None) -> Session:
    """Selecciona la sesión inyectada o la sesión compartida.

    Args:
        db_session: Sesión opcional para la operación.

    Returns:
        La sesión recibida o la sesión compartida de la aplicación.
    """
    return db_session if db_session is not None else session


@frontera_controlador
class ClienteController:
    """Agrupa las operaciones de clientes y delega su lógica a servicios."""

    @staticmethod
    def crear(
        nombre: str | None,
        telefono: str | None,
        db_session: Session | None = None,
    ) -> dict:
        """Registra un cliente.

        Args:
            nombre: Nombre del cliente.
            telefono: Teléfono del cliente.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario con los datos del cliente creado.
        """
        return srv_crear_cliente(
            nombre=nombre,
            telefono=telefono,
            db_session=_get_db(db_session),
        )

    @staticmethod
    def listar(db_session: Session | None = None) -> list[dict]:
        """Obtiene los clientes para mostrarlos en la interfaz.

        Args:
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Lista de diccionarios de clientes.
        """
        return srv_obtener_clientes(db_session=_get_db(db_session))

    @staticmethod
    def obtener(cliente_id: int, db_session: Session | None = None) -> dict:
        """Obtiene un cliente por identificador.

        Args:
            cliente_id: Identificador del cliente.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario del cliente.

        Raises:
            ErrorColibri: Si no existe el cliente solicitado.
        """
        return srv_obtener_cliente(cliente_id, db_session=_get_db(db_session))

    @staticmethod
    def obtener_por_id(
        cliente_id: int,
        db_session: Session | None = None,
    ) -> dict:
        """Obtiene un cliente por identificador.

        Args:
            cliente_id: Identificador del cliente.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario del cliente.

        Raises:
            ErrorColibri: Si no existe el cliente solicitado.
        """
        return ClienteController.obtener(cliente_id, db_session=db_session)

    @staticmethod
    def actualizar(
        cliente_id: int,
        nombre: str | None = None,
        telefono: str | None = None,
        db_session: Session | None = None,
    ) -> dict:
        """Actualiza los datos de un cliente.

        Args:
            cliente_id: Identificador del cliente.
            nombre: Nombre nuevo, si se proporciona.
            telefono: Teléfono nuevo, si se proporciona.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario con los datos actualizados.
        """
        return srv_editar_cliente(
            cliente_id=cliente_id,
            nombre=nombre,
            telefono=telefono,
            db_session=_get_db(db_session),
        )

    @staticmethod
    def editar(
        cliente_id: int,
        nombre: str | None = None,
        telefono: str | None = None,
        db_session: Session | None = None,
    ) -> dict:
        """Alias de ``actualizar`` para editar los datos de un cliente.

        Args:
            cliente_id: Identificador del cliente.
            nombre: Nombre nuevo, si se proporciona.
            telefono: Teléfono nuevo, si se proporciona.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario con los datos actualizados.
        """
        return srv_editar_cliente(
            cliente_id=cliente_id,
            nombre=nombre,
            telefono=telefono,
            db_session=_get_db(db_session),
        )

    @staticmethod
    def eliminar(cliente_id: int, db_session: Session | None = None) -> bool:
        """Solicita la eliminación de un cliente.

        Args:
            cliente_id: Identificador del cliente.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Resultado booleano devuelto por el servicio.
        """
        return srv_eliminar_cliente(cliente_id, db_session=_get_db(db_session))

    @staticmethod
    def buscar(termino: str | None, db_session: Session | None = None) -> list[dict]:
        """Busca clientes mediante el término indicado.

        Args:
            termino: Texto opcional de búsqueda.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Lista de clientes coincidentes serializados por el servicio.
        """
        return srv_buscar_clientes(termino=termino, db_session=_get_db(db_session))

    @staticmethod
    def historial_compras(
        cliente_id: int,
        db_session: Session | None = None,
    ) -> list[dict]:
        """Consulta las compras asociadas a un cliente.

        Args:
            cliente_id: Identificador del cliente.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Lista de registros del historial de compras.
        """
        return srv_historial_compras(
            cliente_id=cliente_id,
            db_session=_get_db(db_session),
        )
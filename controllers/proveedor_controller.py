"""Adaptadores de proveedores y asesores para las vistas."""

from sqlalchemy.orm import Session

from controllers._boundary import frontera_controlador
from consistencia.database import session
from services.proveedor_services import (
    actualizar_asesor as srv_actualizar_asesor,
    buscar_proveedores as srv_buscar_proveedores,
    crear_asesor as srv_crear_asesor,
    crear_proveedor as srv_crear_proveedor,
    desactivar_asesor as srv_desactivar_asesor,
    editar_asesor as srv_editar_asesor,
    editar_proveedor as srv_editar_proveedor,
    eliminar_asesor as srv_eliminar_asesor,
    eliminar_proveedor as srv_eliminar_proveedor,
    listar_asesores as srv_listar_asesores,
    listar_todos_los_asesores as srv_listar_todos_los_asesores,
    obtener_asesor as srv_obtener_asesor,
    obtener_proveedor as srv_obtener_proveedor,
    obtener_proveedores as srv_obtener_proveedores,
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
class ProveedorController:
    """Agrupa operaciones de proveedores y sus asesores."""

    @staticmethod
    def crear(
        nombre: str,
        detalle_empresa: str | None = None,
        db_session: Session | None = None,
        *,
        nombre_asesor: str | None = None,
        telefono_asesor: str | None = None,
        cargo_o_zona_asesor: str | None = None,
        notas_asesor: str | None = None,
    ) -> dict:
        """Registra un proveedor junto con su primer asesor.

        Args:
            nombre: Nombre de la empresa proveedora.
            detalle_empresa: Descripción opcional de sus actividades.
            nombre_asesor: Nombre obligatorio del primer asesor.
            telefono_asesor: Teléfono obligatorio del primer asesor.
            cargo_o_zona_asesor: Cargo o zona opcional del primer asesor.
            notas_asesor: Notas opcionales del primer asesor.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario con los datos del proveedor creado.
        """
        return srv_crear_proveedor(
            nombre=nombre,
            detalle_empresa=detalle_empresa,
            nombre_asesor=nombre_asesor,
            telefono_asesor=telefono_asesor,
            cargo_o_zona_asesor=cargo_o_zona_asesor,
            notas_asesor=notas_asesor,
            db_session=_get_db(db_session),
        )

    @staticmethod
    def listar(db_session: Session | None = None) -> list[dict]:
        """Lista proveedores.

        Args:
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Lista de proveedores serializados por el servicio.
        """
        return srv_obtener_proveedores(db_session=_get_db(db_session))

    @staticmethod
    def obtener(proveedor_id: int, db_session: Session | None = None) -> dict:
        """Obtiene un proveedor por identificador.

        Args:
            proveedor_id: Identificador del proveedor.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario del proveedor.

        Raises:
            ErrorColibri: Si no existe el proveedor solicitado.
        """
        return srv_obtener_proveedor(proveedor_id, db_session=_get_db(db_session))

    @staticmethod
    def editar(
        proveedor_id: int,
        nombre: str | None = None,
        detalle_empresa: str | None = None,
        actualizar_detalle: bool = False,
        db_session: Session | None = None,
    ) -> dict:
        """Edita un proveedor.

        Args:
            proveedor_id: Identificador del proveedor.
            nombre: Nombre nuevo, si se proporciona.
            detalle_empresa: Nuevo detalle, si se proporciona.
            actualizar_detalle: Indica si se aplica el detalle recibido.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario con los datos del proveedor actualizado.
        """
        return srv_editar_proveedor(
            proveedor_id=proveedor_id,
            nombre=nombre,
            detalle_empresa=detalle_empresa,
            actualizar_detalle=actualizar_detalle,
            db_session=_get_db(db_session),
        )

    @staticmethod
    def eliminar(proveedor_id: int, db_session: Session | None = None) -> bool:
        """Solicita la eliminación de un proveedor.

        Args:
            proveedor_id: Identificador del proveedor.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Resultado booleano devuelto por el servicio.
        """
        return srv_eliminar_proveedor(proveedor_id, db_session=_get_db(db_session))

    @staticmethod
    def buscar(termino: str | None, db_session: Session | None = None) -> list[dict]:
        """Busca proveedores mediante el término indicado.

        Args:
            termino: Texto opcional de búsqueda.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Lista de proveedores coincidentes.
        """
        return srv_buscar_proveedores(termino=termino, db_session=_get_db(db_session))

    @staticmethod
    def crear_asesor(
        id_proveedor: int,
        nombre: str,
        telefono: str,
        cargo_o_zona: str | None = None,
        notas: str | None = None,
        activo: bool = True,
        db_session: Session | None = None,
    ) -> dict:
        """Registra un asesor asociado a un proveedor.

        Args:
            id_proveedor: Identificador del proveedor.
            nombre: Nombre del asesor.
            telefono: Teléfono del asesor.
            cargo_o_zona: Cargo o zona opcional.
            notas: Notas opcionales.
            activo: Estado inicial del asesor.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario con los datos del asesor creado.
        """
        return srv_crear_asesor(
            id_proveedor=id_proveedor,
            nombre=nombre,
            telefono=telefono,
            cargo_o_zona=cargo_o_zona,
            notas=notas,
            activo=activo,
            db_session=_get_db(db_session),
        )

    @staticmethod
    def listar_asesores(
        id_proveedor: int,
        solo_activos: bool = False,
        db_session: Session | None = None,
    ) -> list[dict]:
        """Lista los asesores de un proveedor.

        Args:
            id_proveedor: Identificador del proveedor.
            solo_activos: Si es verdadero, solicita solo asesores activos.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Lista de asesores serializados.
        """
        return srv_listar_asesores(
            id_proveedor=id_proveedor,
            solo_activos=solo_activos,
            db_session=_get_db(db_session),
        )

    @staticmethod
    def listar_todos_asesores(db_session: Session | None = None) -> list[dict]:
        """Lista todos los asesores con el proveedor al que pertenecen.

        Args:
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Lista de asesores serializados.
        """
        return srv_listar_todos_los_asesores(db_session=_get_db(db_session))

    @staticmethod
    def obtener_asesor(asesor_id: int, db_session: Session | None = None) -> dict:
        """Obtiene un asesor por identificador.

        Args:
            asesor_id: Identificador del asesor.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario del asesor.

        Raises:
            ErrorColibri: Si no existe el asesor solicitado.
        """
        return srv_obtener_asesor(asesor_id, db_session=_get_db(db_session))

    @staticmethod
    def editar_asesor(
        asesor_id: int,
        nombre: str | None = None,
        telefono: str | None = None,
        cargo_o_zona: str | None = None,
        notas: str | None = None,
        activo: bool | None = None,
        db_session: Session | None = None,
    ) -> dict:
        """Edita los datos de un asesor.

        Args:
            asesor_id: Identificador del asesor.
            nombre: Nuevo nombre, si se proporciona.
            telefono: Nuevo teléfono, si se proporciona.
            cargo_o_zona: Nuevo cargo o zona, si se proporciona.
            notas: Nuevas notas, si se proporcionan.
            activo: Nuevo estado, si se proporciona.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario con los datos actualizados del asesor.
        """
        return srv_editar_asesor(
            asesor_id=asesor_id,
            nombre=nombre,
            telefono=telefono,
            cargo_o_zona=cargo_o_zona,
            notas=notas,
            activo=activo,
            db_session=_get_db(db_session),
        )

    @staticmethod
    def actualizar_asesor(
        asesor_id: int,
        nombre: str | None = None,
        telefono: str | None = None,
        cargo_o_zona: str | None = None,
        notas: str | None = None,
        activo: bool | None = None,
        db_session: Session | None = None,
    ) -> dict:
        """Actualiza un asesor mediante el servicio de actualización.

        Args:
            asesor_id: Identificador del asesor.
            nombre: Nuevo nombre, si se proporciona.
            telefono: Nuevo teléfono, si se proporciona.
            cargo_o_zona: Nuevo cargo o zona, si se proporciona.
            notas: Nuevas notas, si se proporcionan.
            activo: Nuevo estado, si se proporciona.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario con los datos actualizados del asesor.
        """
        return srv_actualizar_asesor(
            asesor_id=asesor_id,
            nombre=nombre,
            telefono=telefono,
            cargo_o_zona=cargo_o_zona,
            notas=notas,
            activo=activo,
            db_session=_get_db(db_session),
        )

    @staticmethod
    def desactivar_asesor(asesor_id: int, db_session: Session | None = None) -> dict:
        """Desactiva un asesor.

        Args:
            asesor_id: Identificador del asesor.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario con los datos del asesor actualizado.
        """
        return srv_desactivar_asesor(asesor_id, db_session=_get_db(db_session))

    @staticmethod
    def eliminar_asesor(asesor_id: int, db_session: Session | None = None) -> bool:
        """Solicita la eliminación de un asesor.

        Args:
            asesor_id: Identificador del asesor.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Resultado booleano devuelto por el servicio.
        """
        return srv_eliminar_asesor(asesor_id, db_session=_get_db(db_session))
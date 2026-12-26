"""Adaptadores de ventas, devoluciones y consultas del punto de venta."""

from sqlalchemy.orm import Session

from controllers._boundary import frontera_controlador
from consistencia.database import session
from services.venta_services import (
    anular_venta as srv_anular_venta,
    listar_ventas as srv_listar_ventas,
    obtener_historial_ventas_producto as srv_historial_producto,
    obtener_venta as srv_obtener_venta,
    registrar_venta as srv_registrar_venta,
    registrar_devolucion_venta as srv_registrar_devolucion,
)
from controllers.producto_controller import ProductoController


def _get_db(db_session: Session | None = None) -> Session:
    """Selecciona la sesión inyectada o la sesión compartida.

    Args:
        db_session: Sesión opcional para la operación.

    Returns:
        La sesión recibida o la sesión compartida de la aplicación.
    """
    return db_session if db_session is not None else session


@frontera_controlador
class VentaController:
    """Coordina los servicios de ventas y adapta sus datos a las vistas."""

    @staticmethod
    def registrar(
        items: list[dict],
        cliente_id: int | None = None,
        metodo_pago: str = "Efectivo",
        fecha=None,
        db_session: Session | None = None,
    ) -> dict:
        """Registra una venta y devuelve un resumen de su cabecera.

        Args:
            items: Líneas de productos y cantidades de la venta.
            cliente_id: Identificador opcional del cliente.
            metodo_pago: Medio de pago de la venta.
            fecha: Fecha opcional de la operación.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario con identificador, fecha, cliente, pago, total y estado.
        """
        venta = srv_registrar_venta(
            items=items,
            cliente_id=cliente_id,
            metodo_pago=metodo_pago,
            fecha=fecha,
            db_session=_get_db(db_session),
        )
        return {
            "id": venta.id,
            "fecha": venta.fecha,
            "cliente_id": venta.cliente_id,
            "metodo_pago": venta.metodo_pago,
            "total": float(venta.total or 0.0),  # type: ignore[arg-type]
            "estado": venta.estado,
        }

    @staticmethod
    def listar(
        fecha_desde: str | None = None,
        fecha_hasta: str | None = None,
        cliente_id: int | None = None,
        termino: str | None = None,
        db_session: Session | None = None,
    ) -> list[dict]:
        """Lista ventas aplicando los filtros indicados.

        Args:
            fecha_desde: Límite inicial de fecha opcional.
            fecha_hasta: Límite final de fecha opcional.
            cliente_id: Identificador opcional del cliente.
            termino: Texto opcional de búsqueda.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Lista de ventas serializadas por el servicio.
        """
        return srv_listar_ventas(
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            cliente_id=cliente_id,
            termino=termino,
            db_session=_get_db(db_session),
        )

    @staticmethod
    def obtener_por_id(
        venta_id: int,
        db_session: Session | None = None,
    ) -> dict:
        """Obtiene una venta por identificador.

        Args:
            venta_id: Identificador de la venta.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario de la venta.

        Raises:
            ErrorColibri: Si no existe la venta solicitada.
        """
        return srv_obtener_venta(venta_id, db_session=_get_db(db_session))

    @staticmethod
    def historial_producto(
        producto_id: int,
        db_session: Session | None = None,
    ) -> list[dict]:
        """Consulta el historial de ventas de un producto.

        Args:
            producto_id: Identificador del producto.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Lista de registros del historial del producto.
        """
        return srv_historial_producto(
            producto_id=producto_id,
            db_session=_get_db(db_session),
        )

    @staticmethod
    def devolver(
        venta_id: int,
        items: list[dict],
        metodo_reembolso: str,
        observaciones: str | None = None,
        fecha=None,
        db_session: Session | None = None,
    ) -> dict:
        """Registra la devolución de líneas de una venta.

        Args:
            venta_id: Identificador de la venta original.
            items: Líneas y cantidades que se devuelven.
            metodo_reembolso: Medio usado para reembolsar.
            observaciones: Notas opcionales de la devolución.
            fecha: Fecha opcional de la operación.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Resultado serializado por el servicio de devoluciones.
        """
        return srv_registrar_devolucion(
            venta_id=venta_id,
            items=items,
            metodo_reembolso=metodo_reembolso,
            observaciones=observaciones,
            fecha=fecha,
            db_session=_get_db(db_session),
        )

    @staticmethod
    def anular(venta_id: int, db_session: Session | None = None) -> dict:
        """Solicita la anulación de una venta.

        Args:
            venta_id: Identificador de la venta.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Resultado serializado por el servicio.
        """
        return srv_anular_venta(venta_id, db_session=_get_db(db_session))

    @staticmethod
    def buscar_productos(
        termino: str | None = None,
        db_session: Session | None = None,
    ) -> list[dict]:
        """Busca productos mediante el controlador de productos.

        Args:
            termino: Texto opcional de búsqueda.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Productos adaptados por ``ProductoController``.
        """
        return ProductoController.buscar(termino, db_session=_get_db(db_session))
"""Adaptadores para compras, devoluciones y consultas de productos."""

from sqlalchemy.orm import Session

from controllers._boundary import frontera_controlador
from consistencia.database import session
from services.compra_services import (
    buscar_productos_proveedor as srv_buscar_productos_proveedor,
    listar_compras as srv_listar_compras,
    obtener_compra as srv_obtener_compra,
    obtener_historial_compras_producto as srv_historial_producto,
    registrar_devolucion_compra as srv_registrar_devolucion,
    registrar_compra as srv_registrar_compra,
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
class CompraController:
    """Coordina llamadas a servicios de compras y serializa sus resultados."""

    @staticmethod
    def registrar(
        proveedor_id: int,
        items: list[dict],
        fecha=None,
        referencia_campana: str | None = None,
        observaciones: str | None = None,
        modo_costo: str = "ponderado",
        db_session: Session | None = None,
    ) -> dict:
        """Registra una compra y devuelve los campos de su cabecera.

        Args:
            proveedor_id: Identificador obligatorio del proveedor registrado.
            items: Líneas de productos recibidas.
            fecha: Fecha opcional de la compra.
            referencia_campana: Referencia o campaña asociada.
            observaciones: Notas opcionales de la compra.
            modo_costo: Modo de actualización de costo enviado al servicio.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario de cabecera; convierte ``total_pagado`` a ``float``.
        """
        compra = srv_registrar_compra(
            proveedor_id=proveedor_id,
            items=items,
            fecha=fecha,
            referencia_campana=referencia_campana,
            observaciones=observaciones,
            modo_costo=modo_costo,
            db_session=_get_db(db_session),
        )
        return {
            "id": compra.id,
            "fecha": compra.fecha,
            "proveedor_id": compra.id_proveedor,
            "proveedor_nombre": compra.proveedor_nombre,
            "referencia_campana": compra.referencia_campana,
            "total_pagado": float(compra.total_pagado or 0.0),  # type: ignore[arg-type]
            "observaciones": compra.observaciones,
        }

    @staticmethod
    def listar(
        fecha_desde: str | None = None,
        fecha_hasta: str | None = None,
        termino: str | None = None,
        proveedor_id: int | None = None,
        db_session: Session | None = None,
    ) -> list[dict]:
        """Lista compras aplicando los filtros proporcionados.

        Args:
            fecha_desde: Límite inicial de fecha opcional.
            fecha_hasta: Límite final de fecha opcional.
            termino: Texto opcional para buscar.
            proveedor_id: Identificador opcional del proveedor.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Lista de compras serializadas por el servicio.
        """
        return srv_listar_compras(
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            termino=termino,
            proveedor_id=proveedor_id,
            db_session=_get_db(db_session),
        )

    @staticmethod
    def obtener_por_id(
        compra_id: int,
        db_session: Session | None = None,
    ) -> dict:
        """Obtiene una compra por identificador.

        Args:
            compra_id: Identificador de la compra.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario de la compra.

        Raises:
            ErrorColibri: Si no existe la compra solicitada.
        """
        return srv_obtener_compra(compra_id, db_session=_get_db(db_session))

    @staticmethod
    def devolver(
        compra_id: int,
        items: list[dict],
        tipo_compensacion: str,
        referencia_compensacion: str | None = None,
        observaciones: str | None = None,
        fecha=None,
        db_session: Session | None = None,
    ) -> dict:
        """Registra la devolución de líneas de una compra.

        Args:
            compra_id: Identificador de la compra original.
            items: Líneas y cantidades que se devuelven.
            tipo_compensacion: Tipo de compensación indicado.
            referencia_compensacion: Referencia opcional de la compensación.
            observaciones: Notas opcionales de la devolución.
            fecha: Fecha opcional de la operación.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Resultado serializado por el servicio de devoluciones.
        """
        return srv_registrar_devolucion(
            compra_id=compra_id,
            items=items,
            tipo_compensacion=tipo_compensacion,
            referencia_compensacion=referencia_compensacion,
            observaciones=observaciones,
            fecha=fecha,
            db_session=_get_db(db_session),
        )

    @staticmethod
    def historial_producto(
        producto_id: int,
        db_session: Session | None = None,
    ) -> list[dict]:
        """Consulta el historial de compras de un producto.

        Args:
            producto_id: Identificador del producto.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Lista de movimientos de compra del producto.
        """
        return srv_historial_producto(
            producto_id=producto_id,
            db_session=_get_db(db_session),
        )

    @staticmethod
    def buscar_productos(
        proveedor_id: int | None = None,
        termino: str = "",
        db_session: Session | None = None,
    ) -> list[dict]:
        """Busca productos activos que pertenecen al proveedor seleccionado.

        Args:
            proveedor_id: Identificador del proveedor seleccionado.
            termino: Texto opcional de búsqueda.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Productos activos asociados al proveedor y coincidentes con el texto.
        """
        return srv_buscar_productos_proveedor(
            proveedor_id=proveedor_id,
            termino=termino,
            db_session=_get_db(db_session),
        )
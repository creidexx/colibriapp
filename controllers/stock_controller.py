"""Adaptadores de consultas y ajustes de existencias."""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy.orm import Session

from controllers._boundary import frontera_controlador
from consistencia.database import session
from consistencia.models import MovimientoInventario
from services.stock_services import (
    obtener_detalle as srv_obtener_detalle,
    obtener_entradas_extra as srv_obtener_extras,
    obtener_inventario as srv_obtener_inventario,
    obtener_movimientos as srv_obtener_movimientos,
    obtener_stock as srv_obtener_stock,
    registrar_entrada_extra as srv_registrar_entrada,
    registrar_salida_extra as srv_registrar_salida,
)


def _get_db(db_session: Session | None = None) -> Session:
    """Selecciona la sesión recibida o la sesión compartida.

    Args:
        db_session: Sesión SQLAlchemy opcional.

    Returns:
        La sesión recibida o la sesión compartida.
    """
    return db_session if db_session is not None else session


def _serializar_movimiento(movimiento: MovimientoInventario) -> dict:
    """Convierte un movimiento de inventario ORM en un diccionario simple.

    Args:
        movimiento: Movimiento de inventario devuelto por el servicio.

    Returns:
        Diccionario plano sin referencias a entidades ORM.
    """
    fecha = movimiento.fecha
    return {
        "id": movimiento.id,
        "producto_id": movimiento.producto_id,
        "tipo": movimiento.tipo,
        "cantidad": movimiento.cantidad,
        "stock_anterior": movimiento.stock_anterior,
        "stock_nuevo": movimiento.stock_nuevo,
        "costo_unitario": (
            float(movimiento.costo_unitario)
            if isinstance(movimiento.costo_unitario, Decimal)
            else movimiento.costo_unitario
        ),
        "motivo": movimiento.motivo,
        "documento": movimiento.referencia_origen or "",
        "referencia_origen": movimiento.referencia_origen,
        "fecha": fecha.isoformat() if isinstance(fecha, (date, datetime)) else fecha,
    }


@frontera_controlador
class StockController:
    """Expone operaciones de inventario implementadas por los servicios."""

    @staticmethod
    def listar(db_session: Session | None = None) -> list[dict]:
        """Obtiene el inventario completo para su presentación.

        Args:
            db_session: Sesión opcional enviada al servicio.

        Returns:
            Lista de productos con sus existencias y precios.
        """
        return srv_obtener_inventario(db_session=_get_db(db_session))

    @staticmethod
    def obtener_stock(id_producto: int, db_session: Session | None = None) -> int:
        """Consulta las existencias actuales de un producto.

        Args:
            id_producto: Identificador del producto.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Existencias devueltas por el servicio.
        """
        return srv_obtener_stock(id_producto, db_session=_get_db(db_session))

    @staticmethod
    def listar_entradas(
        id_producto: int | None = None,
        db_session: Session | None = None,
    ) -> list[dict]:
        """Obtiene entradas extra, opcionalmente para un producto.

        Args:
            id_producto: Identificador opcional del producto.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Entradas devueltas por el servicio.
        """
        return srv_obtener_movimientos(
            producto_id=id_producto,
            tipo="AJUSTE_ENTRADA",
            db_session=_get_db(db_session),
        )

    @staticmethod
    def listar_movimientos(db_session: Session | None = None) -> list[dict]:
        """Lista movimientos de inventario.

        Args:
            db_session: Sesión opcional enviada al servicio.

        Returns:
            Movimientos devueltos por el servicio.
        """
        return srv_obtener_movimientos(db_session=_get_db(db_session))

    @staticmethod
    def obtener_detalle(id_producto: int, db_session: Session | None = None) -> dict:
        """Obtiene el detalle de inventario y movimientos de un producto.

        Args:
            id_producto: Identificador del producto.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Detalle devuelto por el servicio.
        """
        return srv_obtener_detalle(id_producto, db_session=_get_db(db_session))

    @staticmethod
    def listar_entradas_extra(db_session: Session | None = None) -> list[dict]:
        """Lista los ajustes manuales de inventario.

        Args:
            db_session: Sesión opcional enviada al servicio.

        Returns:
            Entradas extra devueltas por el servicio.
        """
        return srv_obtener_extras(db_session=_get_db(db_session))

    @staticmethod
    def registrar_entrada_extra(
        producto_id: int,
        cantidad,
        tipo: str,
        motivo: str = "",
        db_session: Session | None = None,
    ) -> dict:
        """Registra un movimiento manual de entrada.

        Args:
            producto_id: Identificador del producto.
            cantidad: Cantidad que se registra.
            tipo: Tipo del movimiento de entrada.
            motivo: Descripción opcional del movimiento.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario plano con datos del movimiento registrado.
        """
        movimiento = srv_registrar_entrada(
            producto_id,
            cantidad,
            tipo,
            motivo,
            db_session=_get_db(db_session),
        )
        return _serializar_movimiento(movimiento)

    @staticmethod
    def registrar_salida_extra(
        producto_id: int,
        cantidad,
        motivo: str,
        db_session: Session | None = None,
    ) -> dict:
        """Registra una salida manual de existencias.

        Args:
            producto_id: Identificador del producto.
            cantidad: Cantidad que se descuenta.
            motivo: Motivo de la salida.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario plano con datos del movimiento registrado.
        """
        movimiento = srv_registrar_salida(
            producto_id,
            cantidad,
            motivo,
            db_session=_get_db(db_session),
        )
        return _serializar_movimiento(movimiento)
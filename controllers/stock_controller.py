"""Adaptadores de consultas y ajustes de existencias."""

from services.stock_services import (
    obtener_detalle as srv_obtener_detalle,
    obtener_entradas_extra as srv_obtener_extras,
    obtener_inventario as srv_obtener_inventario,
    obtener_movimientos as srv_obtener_movimientos,
    obtener_stock as srv_obtener_stock,
    registrar_entrada_extra as srv_registrar_entrada,
    registrar_salida_extra as srv_registrar_salida,
)


class StockController:
    """Expone operaciones de inventario implementadas por los servicios."""

    @staticmethod
    def listar(db_session=None) -> list[dict]:
        """Obtiene el inventario completo para su presentación.

        Args:
            db_session: Sesión opcional enviada al servicio.

        Returns:
            Lista de productos con sus existencias y precios.
        """
        return srv_obtener_inventario(db_session=db_session)

    @staticmethod
    def obtener_stock(id_producto):
        """Consulta las existencias actuales de un producto.

        Args:
            id_producto: Identificador del producto.

        Returns:
            Existencias devueltas por el servicio.
        """
        return srv_obtener_stock(id_producto)

    @staticmethod
    def listar_entradas(id_producto=None):
        """Obtiene entradas extra, opcionalmente para un producto.

        Args:
            id_producto: Identificador opcional del producto.

        Returns:
            Entradas devueltas por el servicio.
        """
        return srv_obtener_extras(id_producto)

    @staticmethod
    def listar_movimientos(db_session=None):
        """Lista movimientos de inventario.

        Args:
            db_session: Sesión opcional enviada al servicio.

        Returns:
            Movimientos devueltos por el servicio.
        """
        return srv_obtener_movimientos(db_session=db_session)

    @staticmethod
    def obtener_detalle(id_producto):
        """Obtiene el detalle de inventario y movimientos de un producto.

        Args:
            id_producto: Identificador del producto.

        Returns:
            Detalle devuelto por el servicio.
        """
        return srv_obtener_detalle(id_producto)

    @staticmethod
    def listar_entradas_extra(db_session=None):
        """Lista los ajustes manuales de inventario.

        Args:
            db_session: Sesión opcional enviada al servicio.

        Returns:
            Entradas extra devueltas por el servicio.
        """
        return srv_obtener_extras(db_session=db_session)

    @staticmethod
    def registrar_entrada_extra(producto_id, cantidad, tipo, motivo=""):
        """Registra un movimiento manual de entrada.

        Args:
            producto_id: Identificador del producto.
            cantidad: Cantidad que se registra.
            tipo: Tipo del movimiento de entrada.
            motivo: Descripción opcional del movimiento.

        Returns:
            Movimiento devuelto por el servicio.
        """
        return srv_registrar_entrada(producto_id, cantidad, tipo, motivo)

    @staticmethod
    def registrar_salida_extra(producto_id, cantidad, motivo):
        """Registra una salida manual de existencias.

        Args:
            producto_id: Identificador del producto.
            cantidad: Cantidad que se descuenta.
            motivo: Motivo de la salida.

        Returns:
            Movimiento devuelto por el servicio.
        """
        return srv_registrar_salida(producto_id, cantidad, motivo)
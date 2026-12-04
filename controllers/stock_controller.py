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
    @staticmethod
    def listar():
        return srv_obtener_inventario()

    @staticmethod
    def obtener_stock(id_producto):
        return srv_obtener_stock(id_producto)

    @staticmethod
    def listar_entradas(id_producto=None):
        return srv_obtener_extras(id_producto)

    @staticmethod
    def listar_movimientos(db_session=None):
        return srv_obtener_movimientos(db_session=db_session)

    @staticmethod
    def obtener_detalle(id_producto):
        return srv_obtener_detalle(id_producto)

    @staticmethod
    def listar_entradas_extra(db_session=None):
        return srv_obtener_extras(db_session=db_session)

    @staticmethod
    def registrar_entrada_extra(producto_id, cantidad, tipo, motivo=""):
        return srv_registrar_entrada(producto_id, cantidad, tipo, motivo)

    @staticmethod
    def registrar_salida_extra(producto_id, cantidad, motivo):
        return srv_registrar_salida(producto_id, cantidad, motivo)
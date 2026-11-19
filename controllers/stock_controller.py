from services.stock_services import (
    obtener_detalle,
    obtener_entradas,
    obtener_entradas_extra,
    obtener_inventario,
    obtener_movimientos,
    obtener_stock,
    registrar_entrada_extra,
    registrar_salida_extra,
)


class StockController:
    @staticmethod
    def listar():
        return obtener_inventario()

    @staticmethod
    def obtener_stock(id_producto):
        return obtener_stock(id_producto)

    @staticmethod
    def listar_entradas(id_producto=None):
        return obtener_entradas(id_producto)

    @staticmethod
    def listar_movimientos(db_session=None):
        return obtener_movimientos(db_session=db_session)

    @staticmethod
    def obtener_detalle(id_producto):
        return obtener_detalle(id_producto)

    @staticmethod
    def listar_entradas_extra():
        return obtener_entradas_extra()

    @staticmethod
    def registrar_entrada_extra(producto_id, cantidad, tipo, motivo=""):
        return registrar_entrada_extra(producto_id, cantidad, tipo, motivo)

    @staticmethod
    def registrar_salida_extra(producto_id, cantidad, motivo):
        return registrar_salida_extra(producto_id, cantidad, motivo)

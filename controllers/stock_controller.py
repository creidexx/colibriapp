from services.stock_services import obtener_entradas, obtener_inventario, obtener_stock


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

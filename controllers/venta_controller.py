from services.venta_services import obtener_venta, obtener_ventas, registrar_venta


class VentaController:
    @staticmethod
    def crear(cliente_id, detalles):
        return registrar_venta(cliente_id, detalles)

    @staticmethod
    def registrar(cliente_id, detalles):
        return registrar_venta(cliente_id, detalles)

    @staticmethod
    def listar():
        return obtener_ventas()

    @staticmethod
    def obtener_por_id(id_venta):
        return obtener_venta(id_venta)

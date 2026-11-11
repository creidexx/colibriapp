from services.compra_services import obtener_compra, obtener_compras, registrar_compra


class CompraController:
    @staticmethod
    def crear(proveedor_id, detalles):
        return registrar_compra(proveedor_id, detalles)

    @staticmethod
    def registrar(proveedor_id, detalles):
        return registrar_compra(proveedor_id, detalles)

    @staticmethod
    def listar():
        return obtener_compras()

    @staticmethod
    def obtener_por_id(id_compra):
        return obtener_compra(id_compra)

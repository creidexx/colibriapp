from services.compra_services import obtener_compra, obtener_compras, registrar_compra


class CompraController:
    @staticmethod
    def crear(proveedor_id, detalles):
        return registrar_compra(proveedor_id, detalles)

    @staticmethod
    def registrar(proveedor_id, detalles):
        return registrar_compra(proveedor_id, detalles)

    @staticmethod
    def listar(db_session=None):
        return obtener_compras(db_session=db_session)

    @staticmethod
    def obtener_por_id(id_compra, db_session=None):
        return obtener_compra(id_compra, db_session=db_session)

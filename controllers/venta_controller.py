from services.venta_services import (
    anular_venta,
    buscar_productos_venta,
    obtener_historial_ventas_producto,
    obtener_venta,
    obtener_ventas,
    registrar_venta,
)


class VentaController:
    @staticmethod
    def crear(cliente_id, detalles):
        return registrar_venta(cliente_id, detalles)

    @staticmethod
    def anular(id_venta):
        return anular_venta(id_venta)

    @staticmethod
    def registrar(cliente_id, detalles):
        return registrar_venta(cliente_id, detalles)

    @staticmethod
    def listar():
        return obtener_ventas()

    @staticmethod
    def obtener_por_id(id_venta):
        return obtener_venta(id_venta)

    @staticmethod
    def buscar_productos(termino="", db_session=None):
        return buscar_productos_venta(termino, db_session=db_session)

    @staticmethod
    def historial_producto(producto_id, db_session=None):
        return obtener_historial_ventas_producto(
            producto_id, db_session=db_session
        )

from services.producto_services import (
    actualizar_producto,
    buscar_productos,
    buscar_producto_por_nombre,
    eliminar_producto,
    obtener_producto,
    obtener_productos,
    obtener_productos_del_proveedor,
    registrar_producto,
)


class ProductoController:
    @staticmethod
    def listar():
        return obtener_productos()

    @staticmethod
    def crear(nombre, precio_venta, proveedor_id):
        return registrar_producto(nombre, precio_venta, proveedor_id)

    @staticmethod
    def obtener_por_id(id_producto):
        return obtener_producto(id_producto)

    @staticmethod
    def buscar_por_nombre(nombre):
        return buscar_producto_por_nombre(nombre)

    @staticmethod
    def buscar(termino):
        return buscar_productos(termino)

    @staticmethod
    def listar_por_proveedor(proveedor_id):
        return obtener_productos_del_proveedor(proveedor_id)

    @staticmethod
    def actualizar(id_producto, nombre=None, precio_venta=None, proveedor_id=None):
        return actualizar_producto(
            id_producto,
            nombre=nombre,
            precio_venta=precio_venta,
            proveedor_id=proveedor_id,
        )

    @staticmethod
    def eliminar(id_producto):
        return eliminar_producto(id_producto)

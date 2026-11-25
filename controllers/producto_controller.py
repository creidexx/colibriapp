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
from services.busqueda_services import buscar_productos_inteligente
from services.busqueda_services import inferir_categoria_por_nombre


class ProductoController:
    @staticmethod
    def listar():
        return obtener_productos()

    @staticmethod
    def crear(
        nombre,
        precio_venta=None,
        proveedor_id=None,
        marca=None,
        categoria_id=None,
        atributos_json=None,
        costo_actual=None,
    ):
        return registrar_producto(
            nombre,
            precio_venta,
            proveedor_id,
            marca=marca,
            categoria_id=categoria_id,
            atributos_json=atributos_json,
            costo_actual=costo_actual,
        )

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
    def buscar_inteligente(termino, categoria_id=None, filtros=None):
        return buscar_productos_inteligente(
            termino=termino,
            categoria_id=categoria_id,
            filtros=filtros,
        )

    @staticmethod
    def inferir_categoria(nombre):
        return inferir_categoria_por_nombre(nombre)

    @staticmethod
    def listar_por_proveedor(proveedor_id):
        return obtener_productos_del_proveedor(proveedor_id)

    @staticmethod
    def actualizar(
        id_producto,
        nombre=None,
        precio_venta=None,
        proveedor_id=None,
        marca=None,
        costo_actual=None,
        categoria_id=None,
        atributos_json=None,
    ):
        return actualizar_producto(
            id_producto,
            nombre=nombre,
            precio_venta=precio_venta,
            proveedor_id=proveedor_id,
            marca=marca,
            costo_actual=costo_actual,
            categoria_id=categoria_id,
            atributos_json=atributos_json,
        )

    @staticmethod
    def eliminar(id_producto):
        return eliminar_producto(id_producto)

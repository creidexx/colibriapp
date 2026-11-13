from services.proveedor_services import (
    actualizar_proveedor,
    buscar_proveedores,
    buscar_proveedor_por_nombre,
    eliminar_proveedor,
    obtener_proveedor,
    obtener_proveedores,
    registrar_proveedor,
)


class ProveedorController:
    @staticmethod
    def listar():
        return obtener_proveedores()

    @staticmethod
    def crear(nombre, asesor_nombre, telefono, whatsapp):
        return registrar_proveedor(nombre, asesor_nombre, telefono, whatsapp)

    @staticmethod
    def obtener_por_id(id_proveedor):
        return obtener_proveedor(id_proveedor)

    @staticmethod
    def buscar_por_nombre(nombre):
        return buscar_proveedor_por_nombre(nombre)

    @staticmethod
    def buscar(termino):
        return buscar_proveedores(termino)

    @staticmethod
    def actualizar(
        id_proveedor, nombre=None, asesor_nombre=None, telefono=None, whatsapp=None
    ):
        return actualizar_proveedor(
            id_proveedor,
            nombre=nombre,
            asesor_nombre=asesor_nombre,
            telefono=telefono,
            whatsapp=whatsapp,
        )

    @staticmethod
    def eliminar(id_proveedor):
        return eliminar_proveedor(id_proveedor)

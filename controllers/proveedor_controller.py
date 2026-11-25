from services.proveedor_services import (
    actualizar_asesor,
    actualizar_proveedor,
    buscar_proveedores,
    buscar_proveedor_por_nombre,
    desactivar_asesor,
    eliminar_proveedor,
    obtener_asesores,
    obtener_proveedor,
    obtener_proveedores,
    registrar_asesor,
    registrar_proveedor,
)


class ProveedorController:
    @staticmethod
    def listar():
        return obtener_proveedores()

    @staticmethod
    def crear(nombre, detalle_empresa=""):
        return registrar_proveedor(nombre, detalle_empresa)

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
    def actualizar(id_proveedor, nombre=None, detalle_empresa=None):
        return actualizar_proveedor(
            id_proveedor,
            nombre=nombre,
            detalle_empresa=detalle_empresa,
        )

    @staticmethod
    def listar_asesores(id_proveedor):
        return obtener_asesores(id_proveedor)

    @staticmethod
    def crear_asesor(
        id_proveedor,
        nombre,
        telefono,
        cargo_o_zona="",
        notas="",
    ):
        return registrar_asesor(
            id_proveedor,
            nombre,
            telefono,
            cargo_o_zona=cargo_o_zona,
            notas=notas,
        )

    @staticmethod
    def actualizar_asesor(
        id_asesor,
        nombre=None,
        telefono=None,
        cargo_o_zona=None,
        notas=None,
        activo=None,
    ):
        return actualizar_asesor(
            id_asesor,
            nombre=nombre,
            telefono=telefono,
            cargo_o_zona=cargo_o_zona,
            notas=notas,
            activo=activo,
        )

    @staticmethod
    def desactivar_asesor(id_asesor):
        return desactivar_asesor(id_asesor)

    @staticmethod
    def eliminar(id_proveedor):
        return eliminar_proveedor(id_proveedor)

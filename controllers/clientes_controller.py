from services.cliente_services import (
    actualizar_cliente,
    buscar_clientes,
    buscar_cliente_por_correo,
    buscar_cliente_por_nombre,
    eliminar_cliente,
    obtener_cliente,
    obtener_clientes,
    registrar_cliente,
)


class ClienteController:
    @staticmethod
    def listar():
        return obtener_clientes()

    @staticmethod
    def crear(nombre, telefono="", whatsapp="", correo_electronico=""):
        return registrar_cliente(nombre, telefono, whatsapp, correo_electronico)

    @staticmethod
    def obtener_por_id(id_cliente):
        return obtener_cliente(id_cliente)

    @staticmethod
    def buscar_por_nombre(nombre):
        return buscar_cliente_por_nombre(nombre)

    @staticmethod
    def buscar_por_correo(correo):
        return buscar_cliente_por_correo(correo)

    @staticmethod
    def buscar(termino):
        return buscar_clientes(termino)

    @staticmethod
    def actualizar(
        id_cliente, nombre=None, telefono=None, whatsapp=None, correo_electronico=None
    ):
        return actualizar_cliente(
            id_cliente,
            nombre=nombre,
            telefono=telefono,
            whatsapp=whatsapp,
            correo_electronico=correo_electronico,
        )

    @staticmethod
    def eliminar(id_cliente):
        return eliminar_cliente(id_cliente)

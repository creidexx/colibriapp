from services.compra_services import (
    buscar_productos_compra,
    obtener_compra,
    obtener_compras,
    obtener_historial_producto,
    registrar_compra,
)


class CompraController:
    @staticmethod
    def crear(
        proveedor_id,
        detalles,
        fecha=None,
        referencia_campana=None,
        observaciones=None,
        proveedor_nombre=None,
    ):
        compra = registrar_compra(
            proveedor_id,
            detalles,
            fecha=fecha,
            referencia_campana=referencia_campana,
            observaciones=observaciones,
            proveedor_nombre=proveedor_nombre,
        )
        return obtener_compra(compra.id)

    @staticmethod
    def registrar(
        proveedor_id,
        detalles,
        fecha=None,
        referencia_campana=None,
        observaciones=None,
        proveedor_nombre=None,
    ):
        return CompraController.crear(
            proveedor_id,
            detalles,
            fecha=fecha,
            referencia_campana=referencia_campana,
            observaciones=observaciones,
            proveedor_nombre=proveedor_nombre,
        )

    @staticmethod
    def listar(
        db_session=None,
        fecha_desde=None,
        fecha_hasta=None,
        proveedor_id=None,
        termino=None,
    ):
        return obtener_compras(
            db_session=db_session,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            proveedor_id=proveedor_id,
            termino=termino,
        )

    @staticmethod
    def obtener_por_id(id_compra, db_session=None):
        return obtener_compra(id_compra, db_session=db_session)

    @staticmethod
    def buscar_productos(proveedor_id, termino="", db_session=None):
        return buscar_productos_compra(
            proveedor_id,
            termino=termino,
            db_session=db_session,
        )

    @staticmethod
    def historial_producto(producto_id, db_session=None):
        return obtener_historial_producto(producto_id, db_session=db_session)

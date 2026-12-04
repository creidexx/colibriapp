from sqlalchemy.orm import Session

from consistencia.database import session
from services.venta_services import (
    anular_venta as srv_anular_venta,
    listar_ventas as srv_listar_ventas,
    obtener_historial_ventas_producto as srv_historial_producto,
    obtener_venta as srv_obtener_venta,
    registrar_venta as srv_registrar_venta,
    registrar_devolucion_venta as srv_registrar_devolucion,
)
from controllers.producto_controller import ProductoController


def _get_db(db_session: Session | None = None) -> Session:
    return db_session if db_session is not None else session


class VentaController:
    @staticmethod
    def registrar(
        items: list[dict],
        cliente_id: int | None = None,
        metodo_pago: str = "Efectivo",
        fecha=None,
        db_session: Session | None = None,
    ) -> dict:
        venta = srv_registrar_venta(
            items=items,
            cliente_id=cliente_id,
            metodo_pago=metodo_pago,
            fecha=fecha,
            db_session=_get_db(db_session),
        )
        return {
            "id": venta.id,
            "fecha": venta.fecha,
            "cliente_id": venta.cliente_id,
            "metodo_pago": venta.metodo_pago,
            "total": float(venta.total or 0.0),  # type: ignore[arg-type]
            "estado": venta.estado,
        }

    @staticmethod
    def listar(
        fecha_desde: str | None = None,
        fecha_hasta: str | None = None,
        cliente_id: int | None = None,
        termino: str | None = None,
        db_session: Session | None = None,
    ) -> list[dict]:
        return srv_listar_ventas(
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            cliente_id=cliente_id,
            termino=termino,
            db_session=_get_db(db_session),
        )

    @staticmethod
    def obtener_por_id(
        venta_id: int,
        db_session: Session | None = None,
    ) -> dict | None:
        return srv_obtener_venta(venta_id, db_session=_get_db(db_session))

    @staticmethod
    def historial_producto(
        producto_id: int,
        db_session: Session | None = None,
    ) -> list[dict]:
        return srv_historial_producto(
            producto_id=producto_id,
            db_session=_get_db(db_session),
        )

    @staticmethod
    def devolver(
        venta_id: int,
        items: list[dict],
        metodo_reembolso: str,
        observaciones: str | None = None,
        fecha=None,
        db_session: Session | None = None,
    ) -> dict:
        return srv_registrar_devolucion(
            venta_id=venta_id,
            items=items,
            metodo_reembolso=metodo_reembolso,
            observaciones=observaciones,
            fecha=fecha,
            db_session=_get_db(db_session),
        )

    @staticmethod
    def anular(venta_id: int, db_session: Session | None = None) -> dict:
        return srv_anular_venta(venta_id, db_session=_get_db(db_session))

    @staticmethod
    def buscar_productos(
        termino: str | None = None,
        db_session: Session | None = None,
    ) -> list[dict]:
        return ProductoController.buscar(termino, db_session=_get_db(db_session))
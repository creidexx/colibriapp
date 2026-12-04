from sqlalchemy import or_
from sqlalchemy.orm import Session

from consistencia.database import session
from consistencia.models import Producto
from services.compra_services import (
    listar_compras as srv_listar_compras,
    obtener_compra as srv_obtener_compra,
    obtener_historial_compras_producto as srv_historial_producto,
    registrar_devolucion_compra as srv_registrar_devolucion,
    registrar_compra as srv_registrar_compra,
)


def _get_db(db_session: Session | None = None) -> Session:
    return db_session if db_session is not None else session


class CompraController:
    @staticmethod
    def registrar(
        proveedor_id: int | None,
        items: list[dict],
        proveedor_nombre: str | None = None,
        fecha=None,
        referencia_campana: str | None = None,
        observaciones: str | None = None,
        modo_costo: str = "ponderado",
        db_session: Session | None = None,
    ) -> dict:
        compra = srv_registrar_compra(
            proveedor_id=proveedor_id,
            items=items,
            proveedor_nombre=proveedor_nombre,
            fecha=fecha,
            referencia_campana=referencia_campana,
            observaciones=observaciones,
            modo_costo=modo_costo,
            db_session=_get_db(db_session),
        )
        return {
            "id": compra.id,
            "fecha": compra.fecha,
            "proveedor_id": compra.id_proveedor,
            "proveedor_nombre": compra.proveedor_nombre,
            "referencia_campana": compra.referencia_campana,
            "total_pagado": float(compra.total_pagado or 0.0),  # type: ignore[arg-type]
            "observaciones": compra.observaciones,
        }

    @staticmethod
    def listar(
        fecha_desde: str | None = None,
        fecha_hasta: str | None = None,
        termino: str | None = None,
        proveedor_id: int | None = None,
        db_session: Session | None = None,
    ) -> list[dict]:
        return srv_listar_compras(
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            termino=termino,
            proveedor_id=proveedor_id,
            db_session=_get_db(db_session),
        )

    @staticmethod
    def obtener_por_id(
        compra_id: int,
        db_session: Session | None = None,
    ) -> dict | None:
        return srv_obtener_compra(compra_id, db_session=_get_db(db_session))

    @staticmethod
    def devolver(
        compra_id: int,
        items: list[dict],
        tipo_compensacion: str,
        referencia_compensacion: str | None = None,
        observaciones: str | None = None,
        fecha=None,
        db_session: Session | None = None,
    ) -> dict:
        return srv_registrar_devolucion(
            compra_id=compra_id,
            items=items,
            tipo_compensacion=tipo_compensacion,
            referencia_compensacion=referencia_compensacion,
            observaciones=observaciones,
            fecha=fecha,
            db_session=_get_db(db_session),
        )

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
    def buscar_productos(
        proveedor_id: int | None = None,
        termino: str = "",
        db_session: Session | None = None,
    ) -> list[dict]:
        db = _get_db(db_session)
        query = db.query(Producto).filter(Producto.activo.is_(True))

        texto = (termino or "").strip()
        if texto:
            patron = f"%{texto}%"
            query = query.filter(
                or_(
                    Producto.nombre.ilike(patron),
                    Producto.marca.ilike(patron),
                    Producto.codigo_barras.ilike(patron),
                )
            )

        productos = query.order_by(Producto.nombre.asc(), Producto.id.asc()).all()
        return [
            {
                "id": p.id,
                "nombre": p.nombre,
                "marca": p.marca,
                "codigo_barras": p.codigo_barras,
                "costo_actual": float(p.costo_actual or 0.0),  # type: ignore[arg-type]
                "precio_venta": float(p.precio_venta or 0.0),  # type: ignore[arg-type]
                "stock_actual": int(p.stock_actual or 0),  # type: ignore[arg-type]
            }
            for p in productos
        ]
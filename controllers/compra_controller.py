"""Adaptadores para compras, devoluciones y consultas de productos."""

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
    """Selecciona la sesión inyectada o la sesión compartida.

    Args:
        db_session: Sesión opcional para la operación.

    Returns:
        La sesión recibida o la sesión compartida de la aplicación.
    """
    return db_session if db_session is not None else session


class CompraController:
    """Coordina llamadas a servicios de compras y serializa sus resultados."""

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
        """Registra una compra y devuelve los campos de su cabecera.

        Args:
            proveedor_id: Identificador opcional del proveedor registrado.
            items: Líneas de productos recibidas.
            proveedor_nombre: Nombre libre del proveedor, si no está registrado.
            fecha: Fecha opcional de la compra.
            referencia_campana: Referencia o campaña asociada.
            observaciones: Notas opcionales de la compra.
            modo_costo: Modo de actualización de costo enviado al servicio.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario de cabecera; convierte ``total_pagado`` a ``float``.
        """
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
        """Lista compras aplicando los filtros proporcionados.

        Args:
            fecha_desde: Límite inicial de fecha opcional.
            fecha_hasta: Límite final de fecha opcional.
            termino: Texto opcional para buscar.
            proveedor_id: Identificador opcional del proveedor.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Lista de compras serializadas por el servicio.
        """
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
        """Obtiene una compra por identificador.

        Args:
            compra_id: Identificador de la compra.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario de la compra o ``None`` si no existe.
        """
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
        """Registra la devolución de líneas de una compra.

        Args:
            compra_id: Identificador de la compra original.
            items: Líneas y cantidades que se devuelven.
            tipo_compensacion: Tipo de compensación indicado.
            referencia_compensacion: Referencia opcional de la compensación.
            observaciones: Notas opcionales de la devolución.
            fecha: Fecha opcional de la operación.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Resultado serializado por el servicio de devoluciones.
        """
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
        """Consulta el historial de compras de un producto.

        Args:
            producto_id: Identificador del producto.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Lista de movimientos de compra del producto.
        """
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
        """Busca productos activos por nombre, marca o código de barras.

        Args:
            proveedor_id: Identificador opcional del proveedor seleccionado.
                La consulta actual no lo usa para restringir resultados.
            termino: Texto opcional de búsqueda.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Lista de diccionarios con identificador, nombre, marca, código,
            costo, precio y existencias.
        """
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
from sqlalchemy.orm import Session

from consistencia.database import session
from services.busqueda_services import (
    buscar_productos_inteligente as srv_buscar_inteligente,
    inferir_categoria_por_nombre as srv_inferir_categoria,
)
from services.producto_services import (
    adaptar_producto_para_vista,
    buscar_productos as srv_buscar_productos,
    crear_producto_servicio,
    editar_producto_servicio,
    eliminar_producto_servicio,
    obtener_producto as srv_obtener_producto,
    obtener_productos as srv_obtener_productos,
)


def _get_db(db_session: Session | None = None) -> Session:
    return db_session if db_session is not None else session


class ProductoController:
    @staticmethod
    def crear(
        nombre: str,
        precio_venta: float,
        proveedor_id: int | None = None,
        categoria_id: int | None = None,
        marca: str | None = None,
        codigo_barras: str | None = None,
        costo_actual: float | None = None,
        stock_actual: int = 0,
        stock_minimo: int = 1,
        atributos_json=None,
        db_session: Session | None = None,
    ) -> dict:
        producto = crear_producto_servicio(
            nombre=nombre,
            precio_venta=precio_venta,
            proveedor_id=proveedor_id,
            categoria_id=categoria_id,
            marca=marca,
            codigo_barras=codigo_barras,
            costo_actual=costo_actual,
            stock_actual=stock_actual,
            stock_minimo=stock_minimo,
            atributos_json=atributos_json,
            db_session=_get_db(db_session),
        )
        return adaptar_producto_para_vista(producto)

    @staticmethod
    def editar(
        producto_id: int,
        nombre: str | None = None,
        precio_venta: float | None = None,
        proveedor_id: int | None = None,
        categoria_id: int | None = None,
        marca: str | None = None,
        codigo_barras: str | None = None,
        costo_actual: float | None = None,
        stock_minimo: int | None = None,
        nuevos_atributos_json=None,
        reemplazar_atributos: bool = False,
        activo: bool | None = None,
        db_session: Session | None = None,
    ) -> dict:
        producto = editar_producto_servicio(
            producto_id=producto_id,
            nombre=nombre,
            precio_venta=precio_venta,
            proveedor_id=proveedor_id,
            categoria_id=categoria_id,
            marca=marca,
            codigo_barras=codigo_barras,
            costo_actual=costo_actual,
            stock_minimo=stock_minimo,
            nuevos_atributos_json=nuevos_atributos_json,
            reemplazar_atributos=reemplazar_atributos,
            activo=activo,
            db_session=_get_db(db_session),
        )
        return adaptar_producto_para_vista(producto)

    @staticmethod
    def listar(
        solo_activos: bool = False,
        db_session: Session | None = None,
    ) -> list[dict]:
        productos = srv_obtener_productos(
            solo_activos=solo_activos,
            db_session=_get_db(db_session),
        )
        return [adaptar_producto_para_vista(p) for p in productos]

    @staticmethod
    def obtener(producto_id: int, db_session: Session | None = None) -> dict | None:
        producto = srv_obtener_producto(producto_id, db_session=_get_db(db_session))
        if producto is None:
            return None
        return adaptar_producto_para_vista(producto)

    @staticmethod
    def eliminar(producto_id: int, db_session: Session | None = None) -> bool:
        return eliminar_producto_servicio(producto_id, db_session=_get_db(db_session))

    @staticmethod
    def buscar(termino: str | None, db_session: Session | None = None) -> list[dict]:
        productos = srv_buscar_productos(termino=termino, db_session=_get_db(db_session))
        return [adaptar_producto_para_vista(p) for p in productos]

    @staticmethod
    def inferir_categoria(
        nombre_producto: str,
        db_session: Session | None = None,
    ) -> dict | None:
        categoria = srv_inferir_categoria(
            nombre_producto=nombre_producto,
            db_session=_get_db(db_session),
        )
        if categoria is None:
            return None
        return {
            "id": categoria.id,
            "nombre": categoria.nombre,
            "descripcion": categoria.descripcion,
        }

    @staticmethod
    def buscar_inteligente(
        termino: str | None = None,
        categoria_id: int | None = None,
        filtros_atributos: dict | None = None,
        solo_con_stock: bool = False,
        limite: int = 20,
        db_session: Session | None = None,
    ) -> list[dict]:
        return srv_buscar_inteligente(
            termino=termino,
            categoria_id=categoria_id,
            filtros_atributos=filtros_atributos,
            solo_con_stock=solo_con_stock,
            limite=limite,
            db_session=_get_db(db_session),
        )
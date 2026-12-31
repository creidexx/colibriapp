"""Adaptadores de productos y búsqueda inteligente para las vistas."""

from sqlalchemy.orm import Session

from controllers._boundary import frontera_controlador
from comun.normalizacion import SIN_CAMBIO, TipoActualizable
from consistencia.database import session
from services.importacion_perfumes import (
    ResultadoImportacionPerfumes,
    importar_perfumes_desde_excel as srv_importar_perfumes_desde_excel,
)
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
    """Selecciona la sesión inyectada o la sesión compartida.

    Args:
        db_session: Sesión opcional para la operación.

    Returns:
        La sesión recibida o la sesión compartida de la aplicación.
    """
    return db_session if db_session is not None else session


@frontera_controlador
class ProductoController:
    """Ofrece operaciones de productos y convierte entidades a datos de vista."""

    @staticmethod
    def importar_perfumes_desde_excel(
        ruta_archivo: str,
        db_session: Session | None = None,
    ) -> ResultadoImportacionPerfumes:
        """Importa perfumes desde Excel y devuelve un resumen por fila.

        Args:
            ruta_archivo: Ruta del archivo `.xlsx` seleccionado.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Resultado con el conteo de altas y filas omitidas.
        """
        return srv_importar_perfumes_desde_excel(
            ruta_archivo,
            db_session=_get_db(db_session),
        )

    @staticmethod
    def crear(
        nombre: str,
        precio_venta: float,
        categoria_id: int,
        marca: str,
        codigo_barras: str | None = None,
        costo_actual: float | None = None,
        stock_actual: int = 0,
        stock_minimo: int = 1,
        atributos_json: object = None,
        db_session: Session | None = None,
    ) -> dict:
        """Crea un producto y adapta su entidad al formato de vista.

        Args:
            nombre: Nombre del producto.
            precio_venta: Precio de venta.
            categoria_id: Identificador obligatorio de categoría.
            marca: Nombre del proveedor registrado asociado al producto.
            codigo_barras: Código de barras opcional.
            costo_actual: Costo de adquisición opcional.
            stock_actual: Existencias iniciales.
            stock_minimo: Nivel mínimo de existencias.
            atributos_json: Atributos dinámicos del producto.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario producido por el adaptador de producto para vistas.
        """
        producto = crear_producto_servicio(
            nombre=nombre,
            precio_venta=precio_venta,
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
        nombre: str | None | TipoActualizable = SIN_CAMBIO,
        precio_venta: float | None | TipoActualizable = SIN_CAMBIO,
        categoria_id: int | None | TipoActualizable = SIN_CAMBIO,
        marca: str | None | TipoActualizable = SIN_CAMBIO,
        codigo_barras: str | None | TipoActualizable = SIN_CAMBIO,
        stock_minimo: int | None | TipoActualizable = SIN_CAMBIO,
        nuevos_atributos_json: object | TipoActualizable = SIN_CAMBIO,
        reemplazar_atributos: bool = False,
        activo: bool | TipoActualizable = SIN_CAMBIO,
        db_session: Session | None = None,
    ) -> dict:
        """Edita un producto y adapta la entidad actualizada al formato de vista.

        Args:
            producto_id: Identificador del producto.
            nombre: Nombre nuevo; omitirlo conserva el nombre actual.
            precio_venta: Precio nuevo; omitirlo conserva el precio actual.
            categoria_id: Categoría nueva; ``None`` elimina la asociación.
            marca: Proveedor nuevo registrado para el producto.
            codigo_barras: Código nuevo; ``None`` o texto vacío lo limpia.
            stock_minimo: Nivel mínimo nuevo; omitirlo conserva el actual.
            nuevos_atributos_json: Atributos que se aplican al producto;
                omitirlo conserva los atributos.
            reemplazar_atributos: Indica si se reemplazan en vez de combinarse.
            activo: Estado booleano nuevo; omitirlo conserva el actual.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario producido por el adaptador para vistas.
        """
        producto = editar_producto_servicio(
            producto_id=producto_id,
            nombre=nombre,
            precio_venta=precio_venta,
            categoria_id=categoria_id,
            marca=marca,
            codigo_barras=codigo_barras,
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
        """Lista productos y adapta cada entidad al formato de vista.

        Args:
            solo_activos: Si es verdadero, solicita solo productos activos.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Lista de productos adaptados.
        """
        productos = srv_obtener_productos(
            solo_activos=solo_activos,
            db_session=_get_db(db_session),
        )
        return [adaptar_producto_para_vista(p) for p in productos]

    @staticmethod
    def obtener(producto_id: int, db_session: Session | None = None) -> dict:
        """Obtiene un producto y lo adapta si existe.

        Args:
            producto_id: Identificador del producto.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario adaptado del producto.

        Raises:
            ErrorColibri: Si no existe el producto solicitado.
        """
        producto = srv_obtener_producto(producto_id, db_session=_get_db(db_session))
        return adaptar_producto_para_vista(producto)

    @staticmethod
    def eliminar(producto_id: int, db_session: Session | None = None) -> bool:
        """Solicita la eliminación de un producto.

        Args:
            producto_id: Identificador del producto.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Resultado booleano devuelto por el servicio.
        """
        return eliminar_producto_servicio(producto_id, db_session=_get_db(db_session))

    @staticmethod
    def buscar(termino: str | None, db_session: Session | None = None) -> list[dict]:
        """Busca productos y adapta las entidades encontradas.

        Args:
            termino: Texto opcional de búsqueda.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Lista de productos adaptados.
        """
        productos = srv_buscar_productos(termino=termino, db_session=_get_db(db_session))
        return [adaptar_producto_para_vista(p) for p in productos]

    @staticmethod
    def inferir_categoria(
        nombre_producto: str,
        db_session: Session | None = None,
    ) -> dict | None:
        """Infiere la categoría sugerida a partir del nombre del producto.

        Args:
            nombre_producto: Nombre que se analiza.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Diccionario con identificador y datos básicos de la categoría, o
            ``None`` si no se infiere ninguna.
        """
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
        """Busca productos mediante texto, categoría y filtros dinámicos.

        Args:
            termino: Texto opcional para nombre o marca.
            categoria_id: Identificador opcional de categoría.
            filtros_atributos: Valores de atributos por los que filtrar.
            solo_con_stock: Si es verdadero, limita resultados con existencias.
            limite: Máximo de resultados solicitado al servicio.
            db_session: Sesión opcional de SQLAlchemy.

        Returns:
            Lista de resultados serializados por el servicio de búsqueda.
        """
        return srv_buscar_inteligente(
            termino=termino,
            categoria_id=categoria_id,
            filtros_atributos=filtros_atributos,
            solo_con_stock=solo_con_stock,
            limite=limite,
            db_session=_get_db(db_session),
        )
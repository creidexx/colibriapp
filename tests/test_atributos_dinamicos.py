"""Pruebas de atributos JSON, categorías dinámicas y búsqueda inteligente de productos."""

import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from comun.enums import TipoDatoAtributo
from comun.esquemas.esquemas_producto import (
    ProductoActualizacionEntrada,
    ProductoCreacionEntrada,
)
from comun.validacion import validar_entrada
from consistencia.models import Base, Categoria, Producto, Proveedor
from cruds.crud_categoria import (
    crear_atributo_config,
    editar_atributo_config,
    eliminar_atributo_config,
)
from cruds.crud_producto import crear_producto, editar_producto
from services.busqueda_services import (
    buscar_productos_inteligente,
    inferir_categoria_por_nombre,
)
from services.categoria_services import (
    editar_atributo_config as editar_atributo_service,
    editar_categoria as editar_categoria_service,
    eliminar_atributo_config as eliminar_atributo_service,
    eliminar_categoria as eliminar_categoria_service,
    registrar_atributo_config,
    registrar_categoria,
)
from services.excepciones import RegistroNoEncontradoError
from services.producto_services import (
    crear_producto_servicio,
    editar_producto_servicio,
)


def _crear_producto_crud(db, **campos):
    """Valida la entrada y crea un producto directamente mediante el CRUD."""
    if "categoria_id" not in campos:
        categoria = db.query(Categoria).first()
        if categoria is None:
            categoria = registrar_categoria("General", db_session=db)
        campos["categoria_id"] = categoria.id
    if "marca" not in campos:
        campos["marca"] = "Marca general"
    datos = validar_entrada(ProductoCreacionEntrada, campos)
    return crear_producto(datos, db_session=db)


def _editar_producto_crud(producto_id, db, **campos):
    """Valida un parche y lo aplica directamente mediante el CRUD."""
    cambios = validar_entrada(ProductoActualizacionEntrada, campos)
    return editar_producto(producto_id, cambios, db_session=db)


class AtributosDinamicosTests(unittest.TestCase):
    """Ejecuta escenarios de categorías y atributos dinámicos sobre SQLite en memoria."""
    def setUp(self):
        """Prepara una base SQLite en memoria y una sesión limpia para cada prueba."""
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine, expire_on_commit=False)
        self.db = self.Session()
        self.proveedor = Proveedor(nombre="Proveedor")
        self.db.add(self.proveedor)
        self.db.flush()

    def tearDown(self):
        """Cierra la sesión y libera el motor SQLite creado por la prueba."""
        self.db.close()
        self.engine.dispose()

    def test_producto_requiere_proveedor_registrado_y_normaliza_su_nombre(self):
        """Exige un proveedor existente y conserva su nombre canónico en el producto."""
        categoria = registrar_categoria("Perfumes", db_session=self.db)

        with self.assertRaisesRegex(ValueError, "proveedor registrado"):
            crear_producto_servicio(
                "Sin proveedor",
                0,
                categoria_id=categoria.id,
                marca="Proveedor inexistente",
                db_session=self.db,
            )

        producto = crear_producto_servicio(
            "Producto asociado",
            0,
            categoria_id=categoria.id,
            marca=" proveedor ",
            db_session=self.db,
        )

        self.assertEqual(producto.marca, self.proveedor.nombre)

    def test_inferencia_y_busqueda_json_con_fallback(self):
        """Comprueba inferencia de categoría, coincidencia exacta JSON y fallback a productos parecidos."""
        categoria = registrar_categoria("Cremas", db_session=self.db)
        atributo = registrar_atributo_config(
            categoria.id,
            "tipo_piel",
            "Tipo de piel",
            TipoDatoAtributo.SELECCION,
            opciones_json=["seca", "mixta", "grasa"],
            db_session=self.db,
        )
        self.assertEqual(atributo.tipo_dato, "seleccion")
        with self.assertRaisesRegex(ValueError, "Tipo de dato inválido"):
            registrar_atributo_config(
                categoria.id,
                "formato",
                "Formato",
                "decimal",
                db_session=self.db,
            )
        producto = Producto(
            nombre="Crema corporal hidratante",
            marca="Linea A",
            codigo_barras="770123",
            precio_venta=30.0,
            costo_actual=10.0,
            stock_actual=5,
            categoria_id=categoria.id,
            atributos_json={"tipo_piel": "seca", "volumen_ml": 200},
        )
        otro = Producto(
            nombre="Crema corporal",
            marca="Linea B",
            precio_venta=28.0,
            stock_actual=3,
            categoria_id=categoria.id,
            atributos_json={"tipo_piel": "mixta", "volumen_ml": 250},
        )
        self.db.add_all([producto, otro])
        self.db.commit()

        inferida = inferir_categoria_por_nombre("Crema corporal", db_session=self.db)
        exactos = buscar_productos_inteligente(
            "Crema",
            categoria.id,
            {"tipo_piel": "seca"},
            db_session=self.db,
        )
        parecidos = buscar_productos_inteligente(
            "Crema",
            categoria.id,
            {"tipo_piel": "grasa"},
            db_session=self.db,
        )
        por_codigo = buscar_productos_inteligente(
            "770123",
            categoria.id,
            db_session=self.db,
        )
        por_id = buscar_productos_inteligente(
            str(producto.id),
            categoria.id,
            db_session=self.db,
        )
        todos = buscar_productos_inteligente(
            "Todas",
            categoria.id,
            {"tipo_piel": "Todas"},
            db_session=self.db,
        )

        self.assertIsNotNone(inferida)
        self.assertEqual(inferida.id, categoria.id)
        self.assertEqual(exactos[0]["id"], producto.id)
        self.assertTrue(parecidos)
        self.assertEqual(por_codigo[0]["id"], producto.id)
        self.assertEqual(por_id[0]["id"], producto.id)
        self.assertEqual(len(todos), 2)
        self.assertTrue(
            all(resultado["categoria_id"] == categoria.id for resultado in parecidos)
        )

    def test_crud_producto_persiste_atributos_json_con_sesion_aislada(self):
        """Verifica que crear y editar productos conserve atributos JSON dentro de la sesión proporcionada."""
        categoria = registrar_categoria("Perfumes", db_session=self.db)
        producto = _crear_producto_crud(
            self.db,
            nombre="Eau de parfum",
            precio_venta=45.0,
            categoria_id=categoria.id,
            atributos_json={"volumen_ml": 50},
        )

        editado = _editar_producto_crud(
            producto.id,
            self.db,
            nuevos_atributos_json={"volumen_ml": 100, "concentracion": "EDP"},
        )

        self.assertEqual(
            editado.atributos_json,
            {"volumen_ml": 100, "concentracion": "EDP"},
        )
        self.assertEqual(
            self.db.get(Producto, producto.id).atributos_json,
            {"volumen_ml": 100, "concentracion": "EDP"},
        )

    def test_crud_producto_rechaza_categoria_o_json_invalidos(self):
        """Exige rechazar categorías inexistentes y atributos JSON que no sean diccionarios."""
        with self.assertRaisesRegex(ValueError, "categoría"):
            _crear_producto_crud(
                self.db,
                nombre="Producto",
                precio_venta=10.0,
                categoria_id=999,
            )
        with self.assertRaisesRegex(ValueError, "diccionario"):
            _crear_producto_crud(
                self.db,
                nombre="Producto",
                precio_venta=10.0,
                atributos_json=["no", "es", "un", "diccionario"],
            )
        self.assertEqual(self.db.query(Producto).count(), 0)

    def test_creacion_servicio_exige_todos_los_atributos_dinamicos(self):
        """Impide crear productos con atributos configurados ausentes o vacíos."""
        categoria = registrar_categoria("Lociones", db_session=self.db)
        registrar_atributo_config(
            categoria.id,
            "volumen_ml",
            "Volumen (ml)",
            TipoDatoAtributo.SELECCION,
            opciones_json=["0", "50", "100"],
            db_session=self.db,
        )

        with self.assertRaisesRegex(ValueError, "Volumen"):
            crear_producto_servicio(
                "Loción",
                0,
                categoria_id=categoria.id,
                marca=self.proveedor.nombre,
                atributos_json={},
                db_session=self.db,
            )
        with self.assertRaisesRegex(ValueError, "Volumen"):
            crear_producto_servicio(
                "Loción",
                0,
                categoria_id=categoria.id,
                marca=self.proveedor.nombre,
                atributos_json={"volumen_ml": "   "},
                db_session=self.db,
            )
        with self.assertRaisesRegex(ValueError, "no pertenece a sus opciones"):
            crear_producto_servicio(
                "Loción",
                0,
                categoria_id=categoria.id,
                marca=self.proveedor.nombre,
                atributos_json={"volumen_ml": "75"},
                db_session=self.db,
            )
        self.assertEqual(self.db.query(Producto).count(), 0)

        creado = crear_producto_servicio(
            "Loción",
            0,
            categoria_id=categoria.id,
            marca=self.proveedor.nombre,
            atributos_json={"volumen_ml": "0"},
            db_session=self.db,
        )
        self.assertEqual(creado.atributos_json, {"volumen_ml": "0"})
        with self.assertRaisesRegex(ValueError, "Volumen"):
            editar_producto_servicio(
                creado.id,
                nuevos_atributos_json={"volumen_ml": ""},
                reemplazar_atributos=True,
                db_session=self.db,
            )
        with self.assertRaisesRegex(ValueError, "no pertenece a sus opciones"):
            editar_producto_servicio(
                creado.id,
                nuevos_atributos_json={"volumen_ml": "75"},
                reemplazar_atributos=True,
                db_session=self.db,
            )
        self.assertEqual(creado.atributos_json, {"volumen_ml": "0"})

    def test_nombre_producto_unico_por_categoria(self):
        """Impide duplicados del mismo nombre y permite reutilizarlo en otra categoría."""
        perfumes = registrar_categoria("Perfumes", db_session=self.db)
        desodorantes = registrar_categoria("Desodorantes", db_session=self.db)
        perfume = crear_producto_servicio(
            "Brisa",
            0,
            categoria_id=perfumes.id,
            marca=self.proveedor.nombre,
            db_session=self.db,
        )

        with self.assertRaisesRegex(ValueError, "esta categoría"):
            crear_producto_servicio(
                " brisa ",
                0,
                categoria_id=perfumes.id,
                marca=self.proveedor.nombre,
                db_session=self.db,
            )

        desodorante = crear_producto_servicio(
            "Brisa",
            0,
            categoria_id=desodorantes.id,
            marca=self.proveedor.nombre,
            db_session=self.db,
        )
        self.assertNotEqual(perfume.id, desodorante.id)

        with self.assertRaisesRegex(ValueError, "esta categoría"):
            editar_producto_servicio(
                desodorante.id,
                categoria_id=perfumes.id,
                db_session=self.db,
            )
        self.assertEqual(desodorante.categoria_id, desodorantes.id)

    def test_edicion_producto_distingue_omision_de_limpieza(self):
        """Preserva campos omitidos y permite limpiar valores opcionales explícitamente."""
        categoria = registrar_categoria("Perfumes", db_session=self.db)
        producto = _crear_producto_crud(
            self.db,
            nombre="Eau de parfum",
            precio_venta=0,
            categoria_id=categoria.id,
            marca="Marca A",
            codigo_barras="123",
            stock_minimo=4,
            atributos_json={"volumen_ml": 50},
        )

        editado = _editar_producto_crud(
            producto.id,
            self.db,
            marca="Marca B",
            codigo_barras=" ",
            precio_venta=0,
            stock_minimo=0,
            activo=False,
            nuevos_atributos_json={},
            reemplazar_atributos=True,
        )

        self.assertEqual(editado.nombre, "Eau de parfum")
        self.assertEqual(editado.categoria_id, categoria.id)
        self.assertEqual(editado.marca, "Marca B")
        self.assertIsNone(editado.codigo_barras)
        self.assertEqual(editado.precio_venta, 0)
        self.assertEqual(editado.stock_minimo, 0)
        self.assertFalse(editado.activo)
        self.assertEqual(editado.atributos_json, {})

    def test_edicion_producto_invalida_no_muta_campos_previos(self):
        """Valida la edición completa antes de modificar la entidad en sesión."""
        producto = _crear_producto_crud(
            self.db,
            nombre="Nombre original",
            precio_venta=10,
        )

        with self.assertRaisesRegex(ValueError, "finito"):
            _editar_producto_crud(
                producto.id,
                self.db,
                nombre="Nombre modificado",
                precio_venta=float("nan"),
            )

        self.assertEqual(producto.nombre, "Nombre original")
        self.assertEqual(producto.precio_venta, 10)

    def test_crud_atributo_config_permite_editar_y_eliminar(self):
        """Comprueba edición y eliminación idempotente de la configuración de atributos."""
        categoria = registrar_categoria("Cremas", db_session=self.db)
        atributo = crear_atributo_config(
            categoria.id,
            "tipo_piel",
            "Tipo de piel",
            "seleccion",
            opciones_json=["seca", "mixta"],
            db_session=self.db,
        )
        self.assertEqual(atributo.opciones_json, ["seca", "mixta"])

        actualizado = editar_atributo_config(
            atributo.id,
            "familia_piel",
            "Familia de piel",
            "texto",
            db_session=self.db,
        )

        self.assertEqual(actualizado.nombre_atributo, "familia_piel")
        self.assertEqual(actualizado.etiqueta_amigable, "Familia de piel")
        self.assertTrue(eliminar_atributo_config(atributo.id, db_session=self.db))
        with self.assertRaises(RegistroNoEncontradoError):
            eliminar_atributo_service(atributo.id, db_session=self.db)

    def test_servicio_eliminar_atributo_rechaza_id_inexistente(self):
        """El servicio expresa un id inexistente con una excepción de dominio."""
        with self.assertRaises(RegistroNoEncontradoError):
            eliminar_atributo_service(999, db_session=self.db)

    def test_atributos_se_crean_y_editan_con_etiqueta_y_opciones(self):
        """Genera una clave interna desde la etiqueta y conserva valores al renombrar o borrar."""
        categoria = registrar_categoria("Cuidado facial", db_session=self.db)
        atributo = registrar_atributo_config(
            categoria.id,
            "Tono de piel",
            "Tono de piel",
            opciones_json=["Seca", "Mixta"],
            db_session=self.db,
        )
        self.assertEqual(atributo.nombre_atributo, "tono_de_piel")
        self.assertEqual(atributo.tipo_dato, "seleccion")

        producto = Producto(
            nombre="Crema",
            marca="Marca",
            categoria_id=categoria.id,
            precio_venta=0,
            atributos_json={"tono_de_piel": "Seca"},
        )
        self.db.add(producto)
        self.db.commit()

        actualizado = editar_atributo_service(
            atributo.id,
            etiqueta_amigable="Acabado",
            opciones_json=["Mate", "Brillante"],
            db_session=self.db,
        )
        self.assertEqual(actualizado.nombre_atributo, "tono_de_piel")
        self.assertEqual(actualizado.etiqueta_amigable, "Acabado")
        self.assertEqual(actualizado.opciones_json, ["Mate", "Brillante"])

        with self.assertRaisesRegex(ValueError, "tipo selección"):
            registrar_atributo_config(
                categoria.id,
                "Material",
                "Material",
                TipoDatoAtributo.TEXTO,
                opciones_json=["Vidrio"],
                db_session=self.db,
            )
        with self.assertRaisesRegex(ValueError, "al menos una opción"):
            registrar_atributo_config(
                categoria.id,
                "Tamaño",
                "Tamaño",
                opciones_json=[],
                db_session=self.db,
            )
        with self.assertRaisesRegex(ValueError, "Ya existe el atributo"):
            registrar_atributo_config(
                categoria.id,
                "otro-atributo",
                "Acabado",
                opciones_json=["Mate"],
                db_session=self.db,
            )

        self.assertTrue(eliminar_atributo_service(atributo.id, db_session=self.db))
        self.assertEqual(producto.atributos_json, {"tono_de_piel": "Seca"})

    def test_editar_categoria_y_bloquear_eliminacion_con_productos(self):
        """Permite renombrar categorías y evita desasociar productos al eliminarlas."""
        categoria = registrar_categoria("Perfumes", db_session=self.db)
        otra = registrar_categoria("Cremas", db_session=self.db)
        producto = Producto(
            nombre="Brisa",
            marca="Marca",
            categoria_id=categoria.id,
            precio_venta=0,
        )
        self.db.add(producto)
        self.db.commit()

        editada = editar_categoria_service(
            categoria.id,
            nombre="Fragancias",
            db_session=self.db,
        )
        self.assertEqual(editada.nombre, "Fragancias")
        with self.assertRaisesRegex(ValueError, "Ya existe"):
            editar_categoria_service(
                categoria.id,
                nombre=otra.nombre,
                db_session=self.db,
            )
        with self.assertRaisesRegex(ValueError, "productos asociados"):
            eliminar_categoria_service(categoria.id, db_session=self.db)
        self.assertEqual(producto.categoria_id, categoria.id)

if __name__ == "__main__":
    unittest.main()
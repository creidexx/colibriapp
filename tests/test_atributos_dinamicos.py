"""Pruebas de atributos JSON, categorías dinámicas y búsqueda inteligente de productos."""

import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from comun.enums import TipoDatoAtributo
from comun.esquemas_producto import (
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
    registrar_atributo_config,
    registrar_categoria,
)


def _crear_producto_crud(db, **campos):
    """Valida la entrada y crea un producto directamente mediante el CRUD."""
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

        self.assertIsNotNone(inferida)
        self.assertEqual(inferida.id, categoria.id)
        self.assertEqual(exactos[0]["id"], producto.id)
        self.assertTrue(parecidos)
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
            marca=None,
            codigo_barras=" ",
            precio_venta=0,
            stock_minimo=0,
            activo=False,
            nuevos_atributos_json={},
            reemplazar_atributos=True,
        )

        self.assertEqual(editado.nombre, "Eau de parfum")
        self.assertEqual(editado.categoria_id, categoria.id)
        self.assertIsNone(editado.marca)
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
        self.assertFalse(eliminar_atributo_config(atributo.id, db_session=self.db))

if __name__ == "__main__":
    unittest.main()
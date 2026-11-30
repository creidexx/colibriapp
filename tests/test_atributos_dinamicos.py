import unittest

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker

from consistencia.migrations import migrate_catalog_columns, migrate_contact_columns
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


class AtributosDinamicosTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine, expire_on_commit=False)
        self.db = self.Session()
        self.proveedor = Proveedor(nombre="Proveedor")
        self.db.add(self.proveedor)
        self.db.flush()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_inferencia_y_busqueda_json_con_fallback(self):
        categoria = registrar_categoria("Cremas", db_session=self.db)
        registrar_atributo_config(
            categoria.id,
            "tipo_piel",
            "Tipo de piel",
            "seleccion",
            opciones_json=["seca", "mixta", "grasa"],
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
        categoria = registrar_categoria("Perfumes", db_session=self.db)
        producto = crear_producto(
            "Eau de parfum",
            45.0,
            categoria_id=categoria.id,
            atributos_json={"volumen_ml": 50},
            db_session=self.db,
        )

        editado = editar_producto(
            producto.id,
            nuevos_atributos_json={"volumen_ml": 100, "concentracion": "EDP"},
            db_session=self.db,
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
        with self.assertRaisesRegex(ValueError, "categoría"):
            crear_producto(
                "Producto",
                10.0,
                categoria_id=999,
                db_session=self.db,
            )
        with self.assertRaisesRegex(ValueError, "diccionario"):
            crear_producto(
                "Producto",
                10.0,
                atributos_json=["no", "es", "un", "diccionario"],
                db_session=self.db,
            )
        self.assertEqual(self.db.query(Producto).count(), 0)

    def test_crud_atributo_config_permite_editar_y_eliminar(self):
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

    def test_migracion_agrega_json_y_campos_sin_perder_datos(self):
        engine = create_engine("sqlite:///:memory:")
        try:
            with engine.begin() as connection:
                connection.execute(
                    text(
                        "CREATE TABLE proveedores "
                        "(id INTEGER PRIMARY KEY, nombre VARCHAR NOT NULL)"
                    )
                )
                connection.execute(
                    text(
                        "CREATE TABLE productos "
                        "(id INTEGER PRIMARY KEY, nombre VARCHAR NOT NULL, "
                        "precio_venta FLOAT NOT NULL, precio_compra FLOAT, "
                        "proveedor_id INTEGER)"
                    )
                )
                connection.execute(
                    text(
                        "INSERT INTO productos "
                        "(nombre, precio_venta, precio_compra, proveedor_id) "
                        "VALUES ('Producto legado', 15.0, 9.5, 1)"
                    )
                )
                connection.execute(
                    text(
                        "CREATE TABLE atributos_config "
                        "(id INTEGER PRIMARY KEY, categoria_id INTEGER NOT NULL, "
                        "nombre_atributo VARCHAR NOT NULL, "
                        "etiqueta_amigable VARCHAR NOT NULL, tipo_dato VARCHAR NOT NULL)"
                    )
                )

            migrate_contact_columns(engine)
            migrate_catalog_columns(engine)
            migrate_contact_columns(engine)
            migrate_catalog_columns(engine)

            columnas = {
                columna["name"]
                for columna in inspect(engine).get_columns("productos")
            }
            self.assertTrue(
                {"marca", "costo_actual", "categoria_id", "atributos_json"}.issubset(
                    columnas
                )
            )
            self.assertNotIn("precio_compra", columnas)

            columnas_atributo = {
                columna["name"]
                for columna in inspect(engine).get_columns("atributos_config")
            }
            self.assertIn("opciones_json", columnas_atributo)

            with engine.connect() as connection:
                dato = connection.execute(
                    text("SELECT nombre, precio_venta, costo_actual FROM productos")
                ).one()
            self.assertEqual(dato, ("Producto legado", 15.0, 9.5))
        finally:
            engine.dispose()


if __name__ == "__main__":
    unittest.main()
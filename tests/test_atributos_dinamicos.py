import unittest

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker

from consistencia.database import session
from consistencia.migrations import migrate_contact_columns
from consistencia.models import Base, Categoria, Producto, Proveedor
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
            db_session=self.db,
        )
        producto = Producto(
            nombre="Crema corporal hidratante",
            marca="Linea A",
            precio_venta=30,
            precio_compra=10,
            proveedor_id=self.proveedor.id,
            categoria_id=categoria.id,
            atributos_json={"tipo_piel": "seca", "volumen_ml": 200},
        )
        otro = Producto(
            nombre="Crema corporal",
            marca="Linea B",
            precio_venta=28,
            proveedor_id=self.proveedor.id,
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

        self.assertEqual(inferida.id, categoria.id)
        self.assertEqual(exactos[0]["id"], producto.id)
        self.assertTrue(parecidos)
        self.assertTrue(all(resultado["categoria_id"] == categoria.id for resultado in parecidos))

    def test_migracion_agrega_json_y_campos_sin_perder_datos(self):
        engine = create_engine("sqlite:///:memory:")
        try:
            with engine.begin() as connection:
                connection.execute(text(
                    "CREATE TABLE proveedores "
                    "(id INTEGER PRIMARY KEY, nombre VARCHAR NOT NULL)"
                ))
                connection.execute(text(
                    "CREATE TABLE productos "
                    "(id INTEGER PRIMARY KEY, nombre VARCHAR NOT NULL, "
                    "precio_venta FLOAT NOT NULL, proveedor_id INTEGER NOT NULL)"
                ))
                connection.execute(text(
                    "INSERT INTO productos (nombre, precio_venta, proveedor_id) "
                    "VALUES ('Producto legado', 15.0, 1)"
                ))

            migrate_contact_columns(engine)
            migrate_contact_columns(engine)
            columnas = {
                columna["name"]
                for columna in inspect(engine).get_columns("productos")
            }
            self.assertTrue(
                {"marca", "precio_compra", "categoria_id", "atributos_json"}
                .issubset(columnas)
            )
            with engine.connect() as connection:
                dato = connection.execute(text(
                    "SELECT nombre, precio_venta FROM productos"
                )).one()
            self.assertEqual(dato, ("Producto legado", 15.0))
        finally:
            engine.dispose()


if __name__ == "__main__":
    unittest.main()

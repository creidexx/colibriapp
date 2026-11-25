import unittest

from sqlalchemy import create_engine, inspect, text

from consistencia.migrations import (
    migrate_client_telephone_not_null,
    migrate_contact_columns,
    migrate_purchase_columns,
    migrate_stock_actual,
)


class ContactColumnMigrationTests(unittest.TestCase):
    def test_required_phone_migration_reports_legacy_customers_without_phone(self):
        engine = create_engine("sqlite:///:memory:")
        try:
            with engine.begin() as connection:
                connection.execute(
                    text(
                        "CREATE TABLE clientes "
                        "(id INTEGER PRIMARY KEY, nombre VARCHAR NOT NULL)"
                    )
                )
                connection.execute(
                    text("INSERT INTO clientes (nombre) VALUES ('Cliente legado')")
                )

            migrate_contact_columns(engine)
            with self.assertRaisesRegex(ValueError, "sin teléfono"):
                migrate_client_telephone_not_null(engine)

            with engine.connect() as connection:
                cliente = connection.execute(
                    text("SELECT nombre, telefono FROM clientes")
                ).one()
            self.assertEqual(cliente, ("Cliente legado", None))
        finally:
            engine.dispose()

    def test_adds_contact_columns_without_losing_existing_data(self):
        engine = create_engine("sqlite:///:memory:")
        try:
            with engine.begin() as connection:
                connection.execute(
                    text(
                        "CREATE TABLE clientes "
                        "(id INTEGER PRIMARY KEY, nombre VARCHAR NOT NULL, "
                        "whatsapp VARCHAR, correo_electronico VARCHAR NOT NULL)"
                    )
                )
                connection.execute(
                    text(
                        "CREATE TABLE ventas "
                        "(id INTEGER PRIMARY KEY, cliente_id INTEGER, "
                        "FOREIGN KEY(cliente_id) REFERENCES clientes(id))"
                    )
                )
                connection.execute(
                    text(
                        "CREATE TABLE proveedores "
                        "(id INTEGER PRIMARY KEY, nombre VARCHAR NOT NULL, "
                        "correo_electronico VARCHAR NOT NULL, "
                        "asesor_nombre VARCHAR, telefono VARCHAR, whatsapp VARCHAR)"
                    )
                )
                connection.execute(
                    text(
                        "CREATE TABLE asesores "
                        "(id INTEGER PRIMARY KEY, id_proveedor INTEGER NOT NULL, "
                        "nombre VARCHAR NOT NULL, telefono VARCHAR NOT NULL, "
                        "cargo_o_zona VARCHAR, notas TEXT, "
                        "activo BOOLEAN NOT NULL DEFAULT 1, "
                        "FOREIGN KEY(id_proveedor) REFERENCES proveedores(id))"
                    )
                )
                connection.execute(
                    text(
                        "INSERT INTO clientes "
                        "(nombre, whatsapp, correo_electronico) "
                        "VALUES ('Cliente existente', '555-0000', 'legacy@example.com')"
                    )
                )
                connection.execute(
                    text("INSERT INTO ventas (id, cliente_id) VALUES (10, 1)")
                )
                connection.execute(
                    text(
                        "INSERT INTO proveedores "
                        "(id, nombre, correo_electronico, asesor_nombre, telefono, whatsapp) "
                        "VALUES (7, 'Natura', 'legacy@example.com', 'Ana', "
                        "'555-0101', '555-0101')"
                    )
                )
                connection.execute(
                    text(
                        "CREATE TABLE entradas "
                        "(id INTEGER PRIMARY KEY, producto_id INTEGER NOT NULL, "
                        "cantidad_ingresada INTEGER NOT NULL, "
                        "cantidad_restante INTEGER NOT NULL)"
                    )
                )
                connection.execute(
                    text(
                        "INSERT INTO entradas "
                        "(producto_id, cantidad_ingresada, cantidad_restante) "
                        "VALUES (1, 5, 3)"
                    )
                )

            migrate_contact_columns(engine)
            migrate_client_telephone_not_null(engine)
            migrate_contact_columns(engine)
            migrate_client_telephone_not_null(engine)

            inspector = inspect(engine)
            self.assertTrue(
                {"telefono"}.issubset(
                    {column["name"] for column in inspector.get_columns("clientes")}
                )
            )
            columnas_cliente = {
                column["name"] for column in inspector.get_columns("clientes")
            }
            self.assertEqual(columnas_cliente, {"id", "nombre", "telefono"})
            self.assertFalse(inspector.get_columns("clientes")[2]["nullable"])
            columnas_proveedor = {
                column["name"] for column in inspector.get_columns("proveedores")
            }
            self.assertEqual(
                columnas_proveedor,
                {"id", "nombre", "detalle_empresa"},
            )
            columnas_asesor = {
                column["name"] for column in inspector.get_columns("asesores")
            }
            self.assertEqual(
                columnas_asesor,
                {
                    "id",
                    "id_proveedor",
                    "nombre",
                    "telefono",
                    "cargo_o_zona",
                    "notas",
                    "activo",
                },
            )
            columnas_asesor_por_nombre = {
                column["name"]: column
                for column in inspector.get_columns("asesores")
            }
            self.assertFalse(columnas_asesor_por_nombre["nombre"]["nullable"])
            self.assertFalse(columnas_asesor_por_nombre["telefono"]["nullable"])
            self.assertTrue(
                {"tipo", "motivo"}.issubset(
                    {column["name"] for column in inspector.get_columns("entradas")}
                )
            )
            with engine.connect() as connection:
                cliente = connection.execute(
                    text("SELECT nombre, telefono FROM clientes")
                ).one()
                venta = connection.execute(
                    text("SELECT cliente_id FROM ventas WHERE id = 10")
                ).scalar_one()
                fk_venta = connection.execute(
                    text("PRAGMA foreign_key_list(ventas)")
                ).one()
                asesor = connection.execute(
                    text(
                        "SELECT id_proveedor, nombre, telefono, activo FROM asesores"
                    )
                ).one()
                entrada = connection.execute(
                    text("SELECT cantidad_restante, tipo, motivo FROM entradas")
                ).one()
            self.assertEqual(cliente, ("Cliente existente", "555-0000"))
            self.assertEqual(venta, 1)
            self.assertEqual(fk_venta[2], "clientes")
            self.assertEqual(asesor, (7, "Ana", "555-0101", 1))
            self.assertEqual(entrada, (3, "compra", None))
        finally:
            engine.dispose()

    def test_purchase_migration_is_idempotent_and_preserves_rows(self):
        engine = create_engine("sqlite:///:memory:")
        try:
            with engine.begin() as connection:
                connection.execute(
                    text(
                        "CREATE TABLE compras "
                        "(id INTEGER PRIMARY KEY, proveedor_id INTEGER NOT NULL, "
                        "fecha DATETIME, total FLOAT)"
                    )
                )
                connection.execute(
                    text(
                        "CREATE TABLE compra_detalles "
                        "(id INTEGER PRIMARY KEY, compra_id INTEGER NOT NULL, "
                        "producto_id INTEGER NOT NULL, cantidad INTEGER NOT NULL, "
                        "costo_unitario FLOAT NOT NULL, subtotal FLOAT NOT NULL)"
                    )
                )
                connection.execute(
                    text(
                        "CREATE TABLE entradas "
                        "(id INTEGER PRIMARY KEY, producto_id INTEGER NOT NULL, "
                        "cantidad_ingresada INTEGER NOT NULL, "
                        "cantidad_restante INTEGER NOT NULL)"
                    )
                )
                connection.execute(
                    text(
                        "INSERT INTO compras (id, proveedor_id, total) "
                        "VALUES (1, 2, 15)"
                    )
                )
                connection.execute(
                    text(
                        "INSERT INTO compra_detalles "
                        "(id, compra_id, producto_id, cantidad, costo_unitario, subtotal) "
                        "VALUES (1, 1, 3, 2, 7.5, 15)"
                    )
                )
                connection.execute(
                    text(
                        "INSERT INTO entradas "
                        "(id, producto_id, cantidad_ingresada, cantidad_restante) "
                        "VALUES (1, 3, 2, 2)"
                    )
                )

            migrate_purchase_columns(engine)
            migrate_purchase_columns(engine)

            inspector = inspect(engine)
            self.assertTrue(
                {"referencia", "observaciones"}.issubset(
                    {column["name"] for column in inspector.get_columns("compras")}
                )
            )
            self.assertIn(
                "codigo_campana_proveedor",
                {column["name"] for column in inspector.get_columns("compra_detalles")},
            )
            self.assertTrue(
                {"compra_id", "costo_unitario"}.issubset(
                    {column["name"] for column in inspector.get_columns("entradas")}
                )
            )
            with engine.connect() as connection:
                compra = connection.execute(
                    text("SELECT proveedor_id, total, referencia FROM compras")
                ).one()
                detalle = connection.execute(
                    text(
                        "SELECT cantidad, costo_unitario, codigo_campana_proveedor "
                        "FROM compra_detalles"
                    )
                ).one()
                entrada = connection.execute(
                    text(
                        "SELECT cantidad_restante, compra_id, costo_unitario "
                        "FROM entradas"
                    )
                ).one()
            self.assertEqual(compra, (2, 15, None))
            self.assertEqual(detalle, (2, 7.5, None))
            self.assertEqual(entrada, (2, None, None))
        finally:
            engine.dispose()

    def test_stock_migration_backfills_available_stock_once(self):
        engine = create_engine("sqlite:///:memory:")
        try:
            with engine.begin() as connection:
                connection.execute(
                    text(
                        "CREATE TABLE productos "
                        "(id INTEGER PRIMARY KEY, nombre VARCHAR NOT NULL)"
                    )
                )
                connection.execute(
                    text(
                        "CREATE TABLE entradas "
                        "(id INTEGER PRIMARY KEY, producto_id INTEGER NOT NULL, "
                        "cantidad_ingresada INTEGER NOT NULL, "
                        "cantidad_restante INTEGER NOT NULL)"
                    )
                )
                connection.execute(
                    text(
                        "INSERT INTO productos (id, nombre) VALUES "
                        "(1, 'Perfume'), (2, 'Crema')"
                    )
                )
                connection.execute(
                    text(
                        "INSERT INTO entradas "
                        "(producto_id, cantidad_ingresada, cantidad_restante) "
                        "VALUES (1, 5, 3), (1, 4, 2)"
                    )
                )

            migrate_stock_actual(engine)

            with engine.begin() as connection:
                producto = connection.execute(
                    text(
                        "SELECT nombre, stock_actual FROM productos WHERE id = 1"
                    )
                ).one()
                producto_sin_entradas = connection.execute(
                    text("SELECT stock_actual FROM productos WHERE id = 2")
                ).scalar_one()
                connection.execute(
                    text("UPDATE productos SET stock_actual = 7 WHERE id = 1")
                )

            migrate_stock_actual(engine)

            with engine.connect() as connection:
                stock_tras_repetir = connection.execute(
                    text("SELECT stock_actual FROM productos WHERE id = 1")
                ).scalar_one()
            self.assertEqual(producto, ("Perfume", 5))
            self.assertEqual(producto_sin_entradas, 0)
            self.assertEqual(stock_tras_repetir, 7)
        finally:
            engine.dispose()


if __name__ == "__main__":
    unittest.main()

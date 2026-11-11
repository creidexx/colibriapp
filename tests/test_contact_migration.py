import unittest

from sqlalchemy import create_engine, inspect, text

from consistencia.migrations import migrate_contact_columns


class ContactColumnMigrationTests(unittest.TestCase):
    def test_adds_contact_columns_without_losing_existing_data(self):
        engine = create_engine("sqlite:///:memory:")
        try:
            with engine.begin() as connection:
                connection.execute(
                    text(
                        "CREATE TABLE clientes "
                        "(id INTEGER PRIMARY KEY, nombre VARCHAR NOT NULL, "
                        "correo_electronico VARCHAR NOT NULL)"
                    )
                )
                connection.execute(
                    text(
                        "CREATE TABLE proveedores "
                        "(id INTEGER PRIMARY KEY, nombre VARCHAR NOT NULL, "
                        "correo_electronico VARCHAR NOT NULL)"
                    )
                )
                connection.execute(
                    text(
                        "INSERT INTO clientes (nombre, correo_electronico) "
                        "VALUES ('Cliente existente', 'legacy@example.com')"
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
            migrate_contact_columns(engine)

            inspector = inspect(engine)
            self.assertTrue(
                {"telefono", "whatsapp"}.issubset(
                    {column["name"] for column in inspector.get_columns("clientes")}
                )
            )
            self.assertTrue(
                {"asesor_nombre", "telefono", "whatsapp"}.issubset(
                    {column["name"] for column in inspector.get_columns("proveedores")}
                )
            )
            self.assertTrue(
                {"tipo", "motivo"}.issubset(
                    {column["name"] for column in inspector.get_columns("entradas")}
                )
            )
            with engine.connect() as connection:
                cliente = connection.execute(
                    text("SELECT nombre, correo_electronico FROM clientes")
                ).one()
                entrada = connection.execute(
                    text("SELECT cantidad_restante, tipo, motivo FROM entradas")
                ).one()
            self.assertEqual(cliente, ("Cliente existente", "legacy@example.com"))
            self.assertEqual(entrada, (3, "compra", None))
        finally:
            engine.dispose()


if __name__ == "__main__":
    unittest.main()

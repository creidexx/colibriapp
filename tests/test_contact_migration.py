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
            with engine.connect() as connection:
                cliente = connection.execute(
                    text("SELECT nombre, correo_electronico FROM clientes")
                ).one()
            self.assertEqual(cliente, ("Cliente existente", "legacy@example.com"))
        finally:
            engine.dispose()


if __name__ == "__main__":
    unittest.main()

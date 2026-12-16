"""Pruebas del esquema SQLite para nombres únicos y teléfonos compartidos de clientes."""

import unittest

from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from consistencia.models import Base, Cliente


class ContactSchemaTests(unittest.TestCase):
    """Comprueba las restricciones del esquema ORM de clientes en una base aislada."""
    def setUp(self):
        """Prepara una base SQLite en memoria y una sesión limpia para cada prueba."""
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.db = sessionmaker(bind=self.engine, expire_on_commit=False)()

    def tearDown(self):
        """Cierra la sesión y libera el motor SQLite creado por la prueba."""
        self.db.close()
        self.engine.dispose()

    def test_customer_name_index_is_unique_and_phone_can_repeat(self):
        """Exige nombres normalizados únicos mientras permite reutilizar un mismo teléfono."""
        self.db.add(Cliente(nombre="Ana", telefono="555-0100"))
        self.db.commit()

        self.db.add(Cliente(nombre=" ana ", telefono="555-0101"))
        with self.assertRaises(IntegrityError):
            self.db.commit()
        self.db.rollback()

        self.db.add(Cliente(nombre="María", telefono="555-0100"))
        self.db.commit()
        self.assertEqual(self.db.query(Cliente).count(), 2)


if __name__ == "__main__":
    unittest.main()

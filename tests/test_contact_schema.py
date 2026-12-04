import unittest

from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from consistencia.models import Base, Cliente


class ContactSchemaTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.db = sessionmaker(bind=self.engine, expire_on_commit=False)()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_customer_name_index_is_unique_and_phone_can_repeat(self):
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

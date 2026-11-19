import unittest
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from consistencia.models import Base
from controllers.clientes_controller import ClienteController
from controllers.proveedor_controller import ProveedorController
from cruds.crud_cliente import crear_cliente


class ContactCrudTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.db = sessionmaker(bind=self.engine, expire_on_commit=False)()
        self.patches = [
            patch("cruds.crud_cliente.session", self.db),
            patch("cruds.crud_proveedor.session", self.db),
        ]
        for patcher in self.patches:
            patcher.start()

    def tearDown(self):
        for patcher in reversed(self.patches):
            patcher.stop()
        self.db.close()
        self.engine.dispose()

    def test_customer_email_is_created_updated_and_searchable(self):
        cliente = ClienteController.crear("Ana")
        self.assertEqual(cliente.telefono, "")
        self.assertEqual(cliente.whatsapp, "")

        actualizado = ClienteController.actualizar(
            cliente.id,
            correo_electronico="ana@example.com",
        )

        self.assertEqual(actualizado.correo_electronico, "ana@example.com")
        self.assertIs(ClienteController.buscar_por_correo("ANA@EXAMPLE.COM"), actualizado)
        self.assertEqual(ClienteController.buscar("example.com"), [actualizado])

    def test_supplier_email_is_created_updated_and_searchable(self):
        proveedor = ProveedorController.crear("Aromas del Sur")
        self.assertEqual(proveedor.asesor_nombre, "")
        self.assertEqual(proveedor.telefono, "")

        actualizado = ProveedorController.actualizar(
            proveedor.id,
            correo_electronico="ventas@example.com",
        )

        self.assertEqual(actualizado.correo_electronico, "ventas@example.com")
        self.assertIs(
            ProveedorController.buscar_por_correo("VENTAS@EXAMPLE.COM"),
            actualizado,
        )
        self.assertEqual(ProveedorController.buscar("example.com"), [actualizado])

    def test_failed_catalog_write_rolls_back_session(self):
        with self.assertRaises(IntegrityError):
            crear_cliente(None)

        cliente = ClienteController.crear("Cliente válido")
        self.assertEqual(cliente.nombre, "Cliente válido")


if __name__ == "__main__":
    unittest.main()

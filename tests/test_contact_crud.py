import unittest
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from consistencia.models import Base, Producto, Proveedor, Venta, VentaDetalle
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
            patch("cruds.crud_asesor.session", self.db),
        ]
        for patcher in self.patches:
            patcher.start()

    def tearDown(self):
        for patcher in reversed(self.patches):
            patcher.stop()
        self.db.close()
        self.engine.dispose()

    def test_customer_name_and_phone_are_required_and_searchable(self):
        cliente = ClienteController.crear("Ana", "555-0100")
        self.assertEqual(cliente["nombre"], "Ana")
        self.assertEqual(cliente["telefono"], "555-0100")

        actualizado = ClienteController.actualizar(
            cliente["id"],
            telefono="555-0101",
        )

        self.assertEqual(actualizado["telefono"], "555-0101")
        self.assertEqual(ClienteController.buscar("555-0101"), [actualizado])

        with self.assertRaisesRegex(ValueError, "teléfono"):
            ClienteController.crear("Bruno", "")
        with self.assertRaisesRegex(ValueError, "nombre"):
            ClienteController.crear(" ", "555-0102")

    def test_supplier_company_details_and_advisor_crud(self):
        with self.assertRaisesRegex(ValueError, "nombre"):
            ProveedorController.crear(" ", "Detalle")

        proveedor = ProveedorController.crear(
            "Aromas del Sur",
            "Distribución de perfumes",
        )
        self.assertEqual(proveedor["nombre"], "Aromas del Sur")
        self.assertEqual(
            proveedor["detalle_empresa"],
            "Distribución de perfumes",
        )

        asesor = ProveedorController.crear_asesor(
            proveedor["id"],
            "Ana López",
            "555-0101",
            cargo_o_zona="Zona norte",
        )
        self.assertEqual(asesor["telefono"], "555-0101")
        self.assertTrue(asesor["activo"])

        actualizado = ProveedorController.actualizar_asesor(
            asesor["id"],
            telefono="555-0102",
            notas="Pedidos los lunes",
        )
        self.assertEqual(actualizado["telefono"], "555-0102")
        self.assertEqual(actualizado["notas"], "Pedidos los lunes")

        self.assertTrue(ProveedorController.desactivar_asesor(asesor["id"]))
        asesores = ProveedorController.listar_asesores(proveedor["id"])
        self.assertEqual(len(asesores), 1)
        self.assertFalse(asesores[0]["activo"])

        with self.assertRaisesRegex(ValueError, "teléfono"):
            ProveedorController.crear_asesor(
                proveedor["id"],
                "Asesor sin teléfono",
                " ",
            )
        with self.assertRaisesRegex(ValueError, "nombre"):
            ProveedorController.crear_asesor(
                proveedor["id"],
                " ",
                "555-0103",
            )
        self.assertEqual(
            ProveedorController.buscar("Distribución"),
            [proveedor],
        )

    def test_customer_purchase_history_is_serialized(self):
        cliente = ClienteController.crear("Ana", "555-0100")
        proveedor = Proveedor(nombre="Distribuidora")
        self.db.add(proveedor)
        self.db.flush()
        producto = Producto(
            nombre="Perfume",
            precio_venta=25,
            proveedor_id=proveedor.id,
        )
        venta = Venta(
            cliente_id=cliente["id"],
            total=50,
        )
        self.db.add_all([producto, venta])
        self.db.flush()
        self.db.add(
            VentaDetalle(
                venta_id=venta.id,
                producto_id=producto.id,
                cantidad_vendida=2,
                precio_unitario=25,
                subtotal=50,
            )
        )
        self.db.commit()

        historial = ClienteController.historial_compras(cliente["id"])

        self.assertEqual(len(historial), 1)
        self.assertEqual(historial[0]["venta_id"], venta.id)
        self.assertEqual(historial[0]["productos"][0]["producto"], "Perfume")
        self.assertEqual(historial[0]["productos"][0]["cantidad"], 2)
        self.assertEqual(historial[0]["total"], 50)

    def test_failed_catalog_write_rolls_back_session(self):
        with self.assertRaises(IntegrityError):
            crear_cliente(None, "555-0100")

        cliente = ClienteController.crear("Cliente válido", "555-0100")
        self.assertEqual(cliente["nombre"], "Cliente válido")


if __name__ == "__main__":
    unittest.main()

"""Pruebas de controladores CRUD y serialización para clientes, proveedores y asesores."""

import unittest
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from consistencia.models import (
    Base,
    DetalleVenta,
    Producto,
    Venta,
)
from controllers.clientes_controller import ClienteController
from controllers.proveedor_controller import ProveedorController
from cruds.crud_cliente import crear_cliente


class ContactCrudTests(unittest.TestCase):
    """Verifica altas, búsquedas, ediciones y reglas de integridad mediante controladores."""
    def setUp(self):
        """Prepara una base SQLite en memoria y una sesión limpia para cada prueba."""
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.db = sessionmaker(bind=self.engine, expire_on_commit=False)()
        self.patches = [
            patch("cruds.crud_cliente.session", self.db),
            patch("cruds.crud_proveedor.session", self.db),
            patch("cruds.crud_asesor.session", self.db),
            patch("services.cliente_services.session", self.db),
            patch("services.proveedor_services.session", self.db),
            patch("controllers.clientes_controller.session", self.db),
            patch("controllers.proveedor_controller.session", self.db),
        ]
        for patcher in self.patches:
            patcher.start()

    def tearDown(self):
        """Cierra la sesión y libera el motor SQLite creado por la prueba."""
        for patcher in reversed(self.patches):
            patcher.stop()
        self.db.close()
        self.engine.dispose()

    def test_customer_name_and_phone_are_required_and_searchable(self):
        """Comprueba nombres y teléfonos obligatorios, edición y búsqueda por teléfono."""
        cliente = ClienteController.crear("Ana", "555-0100")
        self.assertEqual(cliente["nombre"], "Ana")
        self.assertEqual(cliente["telefono"], "555-0100")

        obtenido = ClienteController.obtener_por_id(cliente["id"])
        self.assertEqual(obtenido, cliente)

        actualizado = ClienteController.editar(
            cliente["id"],
            telefono="555-0101",
        )
        self.assertEqual(actualizado["telefono"], "555-0101")
        self.assertEqual(ClienteController.buscar("555-0101"), [actualizado])

        with self.assertRaisesRegex(ValueError, "teléfono"):
            ClienteController.crear("Bruno", "")
        with self.assertRaisesRegex(ValueError, "nombre"):
            ClienteController.crear(" ", "555-0102")

    def test_customer_names_are_unique_but_phones_can_be_shared(self):
        """Valida unicidad insensible a mayúsculas y espacios, permitiendo teléfonos compartidos."""
        primero = ClienteController.crear("Ana López", "555-0100")
        familiar = ClienteController.crear("María López", "555-0100")
        self.assertEqual(familiar["telefono"], primero["telefono"])

        with self.assertRaisesRegex(ValueError, "nombre diferente"):
            ClienteController.crear("  ana lópez  ", "555-0102")

        with self.assertRaisesRegex(ValueError, "nombre diferente"):
            ClienteController.editar(
                familiar["id"],
                nombre="ANA LÓPEZ",
            )

        actualizado = ClienteController.editar(
            primero["id"],
            nombre="Ana López",
        )
        self.assertEqual(actualizado["nombre"], "Ana López")

    def test_supplier_company_details_and_advisor_crud(self):
        """Verifica datos de proveedores y asesores, incluyendo altas, edición, búsqueda y validaciones."""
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
        self.assertEqual(
            ProveedorController.obtener(proveedor["id"]),
            proveedor,
        )
        actualizado_proveedor = ProveedorController.editar(
            proveedor["id"],
            nombre="Aromas del Sur",
            detalle_empresa="",
            actualizar_detalle=True,
        )
        self.assertIsNone(actualizado_proveedor["detalle_empresa"])
        ProveedorController.editar(
            proveedor["id"],
            detalle_empresa="Distribución de perfumes",
            actualizar_detalle=True,
        )

        asesor = ProveedorController.crear_asesor(
            proveedor["id"],
            "Ana López",
            "555-0101",
            cargo_o_zona="Zona norte",
        )
        self.assertEqual(asesor["telefono"], "555-0101")
        self.assertTrue(asesor["activo"])

        actualizado = ProveedorController.editar_asesor(
            asesor["id"],
            telefono="555-0102",
            notas="Pedidos los lunes",
        )
        self.assertEqual(actualizado["telefono"], "555-0102")
        self.assertEqual(actualizado["notas"], "Pedidos los lunes")
        asesor_sin_opcionales = ProveedorController.actualizar_asesor(
            asesor["id"],
            cargo_o_zona="",
            notas="",
        )
        self.assertIsNone(asesor_sin_opcionales["cargo_o_zona"])
        self.assertIsNone(asesor_sin_opcionales["notas"])
        self.assertTrue(ProveedorController.eliminar_asesor(asesor["id"]))
        self.assertFalse(ProveedorController.eliminar_asesor(asesor["id"]))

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

        proveedor_actualizado = ProveedorController.obtener(proveedor["id"])
        self.assertEqual(
            ProveedorController.buscar("Distribución"),
            [proveedor_actualizado],
        )
        self.assertTrue(ProveedorController.eliminar(proveedor["id"]))
        self.assertFalse(ProveedorController.eliminar(proveedor["id"]))

    def test_customer_purchase_history_is_serialized(self):
        """Comprueba que el historial de compras de un cliente exponga la venta y su importe."""
        cliente = ClienteController.crear("Ana", "555-0100")
        producto = Producto(
            nombre="Perfume",
            precio_venta=25.0,
            stock_actual=5,
        )
        venta = Venta(
            cliente_id=cliente["id"],
            metodo_pago="Efectivo",
            total=50.0,
            estado="COMPLETADA",
        )
        self.db.add_all([producto, venta])
        self.db.flush()
        self.db.add(
            DetalleVenta(
                venta_id=venta.id,
                producto_id=producto.id,
                cantidad_vendida=2,
                precio_unitario=25.0,
                subtotal=50.0,
            )
        )
        self.db.commit()

        historial = ClienteController.historial_compras(cliente["id"])
        self.assertEqual(len(historial), 1)
        self.assertEqual(historial[0]["venta_id"], venta.id)
        self.assertEqual(historial[0]["total"], 50.0)

    def test_failed_catalog_write_rolls_back_session(self):
        """Confirma que un fallo de integridad no impida continuar con una escritura válida."""
        with self.assertRaises(IntegrityError):
            crear_cliente(None, "555-0100")

        cliente = ClienteController.crear("Cliente válido", "555-0100")
        self.assertEqual(cliente["nombre"], "Cliente válido")


if __name__ == "__main__":
    unittest.main()
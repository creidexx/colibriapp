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
from services.excepciones import RegistroNoEncontradoError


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
        with self.assertRaises(RegistroNoEncontradoError):
            ClienteController.obtener_por_id(999)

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
        with self.assertRaisesRegex(ValueError, "formato válido"):
            ClienteController.crear("Carlos", "abc-123")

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
        with self.assertRaisesRegex(ValueError, "nombre del asesor"):
            ProveedorController.crear("Proveedor sin asesor")
        self.assertEqual(ProveedorController.listar(), [])

        proveedor = ProveedorController.crear(
            "Aromas del Sur",
            "Distribución de perfumes",
            nombre_asesor="Asesora inicial",
            telefono_asesor="555-0100",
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
        self.assertEqual(len(proveedor["asesores"]), 1)
        self.assertEqual(proveedor["asesores"][0]["nombre"], "Asesora inicial")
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
        self.assertEqual(len(ProveedorController.listar_asesores(proveedor["id"])), 2)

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
        with self.assertRaises(RegistroNoEncontradoError):
            ProveedorController.eliminar_asesor(asesor["id"])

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
        with self.assertRaises(RegistroNoEncontradoError):
            ProveedorController.eliminar(proveedor["id"])

    def test_supplier_always_keeps_one_active_advisor(self):
        """Impide desactivar o eliminar al último asesor activo del proveedor."""
        proveedor = ProveedorController.crear(
            "Proveedor con asesor",
            nombre_asesor="Asesor principal",
            telefono_asesor="555-0110",
        )
        asesor_principal = proveedor["asesores"][0]

        with self.assertRaisesRegex(ValueError, "al menos un asesor activo"):
            ProveedorController.actualizar_asesor(
                asesor_principal["id"],
                activo=False,
            )
        with self.assertRaisesRegex(ValueError, "al menos un asesor activo"):
            ProveedorController.eliminar_asesor(asesor_principal["id"])

        asesor_secundario = ProveedorController.crear_asesor(
            proveedor["id"],
            "Asesor secundario",
            "555-0111",
        )
        ProveedorController.actualizar_asesor(asesor_principal["id"], activo=False)
        activos = ProveedorController.listar_asesores(
            proveedor["id"],
            solo_activos=True,
        )
        self.assertEqual(
            [asesor["id"] for asesor in activos],
            [asesor_secundario["id"]],
        )
        with self.assertRaisesRegex(ValueError, "al menos un asesor activo"):
            ProveedorController.actualizar_asesor(
                asesor_secundario["id"],
                activo=False,
            )
        self.assertTrue(ProveedorController.eliminar_asesor(asesor_principal["id"]))

    def test_supplier_names_are_unique_ignoring_case_and_outer_spaces(self):
        """Impide duplicar nombres de proveedor al crear o editar empresas."""
        proveedor = ProveedorController.crear(
            "Aromas del Sur",
            nombre_asesor="Asesora inicial",
            telefono_asesor="555-0120",
        )
        segundo = ProveedorController.crear(
            "Esencias del Norte",
            nombre_asesor="Asesor inicial",
            telefono_asesor="555-0121",
        )

        with self.assertRaisesRegex(ValueError, "proveedor con ese nombre"):
            ProveedorController.crear(
                "  AROMAS DEL SUR ",
                nombre_asesor="Asesora duplicada",
                telefono_asesor="555-0122",
            )
        with self.assertRaisesRegex(ValueError, "proveedor con ese nombre"):
            ProveedorController.editar(
                segundo["id"],
                nombre="aromas del sur",
            )

        self.assertEqual(len(ProveedorController.listar()), 2)
        self.assertEqual(ProveedorController.obtener(proveedor["id"])["nombre"], "Aromas del Sur")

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
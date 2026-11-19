import unittest
from types import SimpleNamespace
from unittest.mock import patch

from services.cliente_services import buscar_clientes
from services.producto_services import buscar_productos
from services.proveedor_services import buscar_proveedores


class BusquedasCatalogosTests(unittest.TestCase):
    def test_busca_clientes_por_nombre_o_contacto_sin_distinguir_mayusculas(self):
        clientes = [
            SimpleNamespace(
                id=1,
                nombre="Ana López",
                telefono="555-0101",
                whatsapp="555-0101",
                correo_electronico="ana@example.com",
            ),
            SimpleNamespace(
                id=2,
                nombre="Bruno",
                telefono="555-0102",
                whatsapp="555-0102",
                correo_electronico="bruno@example.com",
            ),
        ]

        with patch("services.cliente_services.obtener_clientes", return_value=clientes):
            self.assertEqual(buscar_clientes("ANA"), [clientes[0]])
            self.assertEqual(buscar_clientes("0102"), [clientes[1]])
            self.assertEqual(buscar_clientes("example.com"), clientes)
            self.assertEqual(buscar_clientes(" "), clientes)

    def test_busca_productos_por_id_nombre_o_proveedor(self):
        producto = SimpleNamespace(
            id=12,
            nombre="Brisa",
            proveedor=SimpleNamespace(nombre="Aromas del Sur"),
        )

        with patch("services.producto_services.obtener_productos", return_value=[producto]):
            self.assertEqual(buscar_productos("12"), [producto])
            self.assertEqual(buscar_productos("BRISA"), [producto])
            self.assertEqual(buscar_productos("sur"), [producto])

    def test_busca_proveedores_por_datos_de_contacto(self):
        proveedor = SimpleNamespace(
            id=3,
            nombre="Distribuidora",
            asesor_nombre="María",
            telefono="555-0123",
            whatsapp="555-0456",
            correo_electronico="ventas@example.com",
        )

        with patch(
            "services.proveedor_services.obtener_proveedores",
            return_value=[proveedor],
        ):
            self.assertEqual(buscar_proveedores("MARÍA"), [proveedor])
            self.assertEqual(buscar_proveedores("0456"), [proveedor])
            self.assertEqual(buscar_proveedores("example.com"), [proveedor])


if __name__ == "__main__":
    unittest.main()

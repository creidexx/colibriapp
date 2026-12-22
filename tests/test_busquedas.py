"""Pruebas unitarias de las búsquedas por nombre, teléfono, marca y detalle en catálogos."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from services.cliente_services import buscar_clientes
from services.producto_services import buscar_productos
from services.proveedor_services import buscar_proveedores
from views.productos_view import ProductosView


class BusquedasCatalogosTests(unittest.TestCase):
    """Agrupa casos de búsqueda sin distinción de mayúsculas sobre catálogos simulados."""
    def test_busca_clientes_por_nombre_o_telefono_sin_distinguir_mayusculas(self):
        """Verifica búsquedas de clientes por nombre o teléfono sin importar mayúsculas y el caso vacío."""
        clientes = [
            {"id": 1, "nombre": "Ana López", "telefono": "555-0101"},
            {"id": 2, "nombre": "Bruno", "telefono": "555-0102"},
        ]

        with patch("services.cliente_services.listar_clientes", return_value=clientes):
            self.assertEqual(buscar_clientes("ANA"), [clientes[0]])
            self.assertEqual(buscar_clientes("0102"), [clientes[1]])
            self.assertEqual(buscar_clientes(" "), clientes)

    def test_busca_productos_por_id_nombre_o_marca(self):
        """Comprueba que productos sean localizables por identificador, nombre o marca."""
        producto = SimpleNamespace(
            id=12,
            nombre="Brisa",
            marca="Aromas del Sur",
            codigo_barras="770123",
        )

        with patch(
            "services.producto_services.listar_productos",
            return_value=[producto],
        ):
            self.assertEqual(buscar_productos("12"), [producto])
            self.assertEqual(buscar_productos("BRISA"), [producto])
            self.assertEqual(buscar_productos("sur"), [producto])

    def test_busca_proveedores_por_nombre_o_detalle_empresa(self):
        """Valida búsquedas de proveedores por razón social o detalle de empresa."""
        proveedor = {
            "id": 3,
            "nombre": "Distribuidora",
            "detalle_empresa": "Distribución de fragancias",
        }

        with patch(
            "services.proveedor_services.listar_proveedores",
            return_value=[proveedor],
        ):
            self.assertEqual(buscar_proveedores("DISTRIBUIDORA"), [proveedor])
            self.assertEqual(buscar_proveedores("fragancias"), [proveedor])

    def test_marcas_disponibles_incluyen_nombres_de_proveedores(self):
        """Incluye proveedores como marcas y evita duplicados entre catálogos."""
        vista = ProductosView.__new__(ProductosView)
        vista.controller = SimpleNamespace(
            buscar=lambda _termino: [
                {"marca": "Aromas del Sur"},
                {"marca": "Zara"},
            ]
        )
        proveedores = [
            {"nombre": "Aromas del Sur"},
            {"nombre": "Fragancias Norte"},
        ]

        with patch(
            "views.productos_view.ProveedorController.listar",
            return_value=proveedores,
        ):
            marcas = vista._listar_marcas_disponibles()

        self.assertEqual(
            marcas,
            ["Aromas del Sur", "Fragancias Norte", "Zara"],
        )


if __name__ == "__main__":
    unittest.main()
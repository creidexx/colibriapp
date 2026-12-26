"""Pruebas unitarias de las búsquedas por nombre, teléfono, marca y detalle en catálogos."""

import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from controllers.proveedor_controller import ProveedorController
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

    def test_proveedores_disponibles_son_los_del_catalogo(self):
        """Solo ofrece proveedores registrados para asignarlos a productos."""
        vista = ProductosView.__new__(ProductosView)
        proveedores = [
            {"nombre": "Aromas del Sur"},
            {"nombre": "Fragancias Norte"},
        ]
        with patch.object(ProveedorController, "listar", return_value=proveedores):
            nombres = vista._listar_proveedores_disponibles()

        self.assertEqual(
            nombres,
            ["Aromas del Sur", "Fragancias Norte"],
        )

    def test_aviso_de_categoria_navega_despues_de_montar_vista(self):
        """Difiere el cambio de vista para no destruir Productos durante su construcción."""
        callbacks = []
        mostrar_categorias = Mock()
        toplevel = SimpleNamespace(show_categorias=mostrar_categorias)
        vista = ProductosView.__new__(ProductosView)
        vista.categorias = []
        vista.proveedores_disponibles = ["Proveedor"]
        vista.after_idle = callbacks.append
        vista.winfo_exists = lambda: True
        vista.winfo_toplevel = lambda: toplevel

        with patch(
            "views.productos_view.messagebox.askyesno",
            return_value=True,
        ) as preguntar:
            ProductosView._programar_revision_requisitos(vista)
            self.assertEqual(mostrar_categorias.call_count, 0)
            callbacks.pop()()

        preguntar.assert_called_once()
        mostrar_categorias.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
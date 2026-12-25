"""Prueba la estructura declarativa de navegación de la vista principal."""

import unittest

from views.main_view import MENU_SECTIONS, MainView
from views.bienvenida_view import BienvenidaView


class MainViewStructureTests(unittest.TestCase):
    """Comprueba que cada entrada del menú apunta a una ruta existente."""

    def test_menu_agrupa_callbacks_unicos(self) -> None:
        """Exige secciones completas y callbacks sin duplicados."""
        nombres = [
            callback_name
            for _section, items in MENU_SECTIONS
            for _title, callback_name in items
        ]

        self.assertEqual(len(nombres), len(set(nombres)))
        self.assertIn(("GENERAL", (("Inicio", "show_bienvenida"),)), MENU_SECTIONS)
        for callback_name in nombres:
            self.assertTrue(callable(getattr(MainView, callback_name)))

    def test_tablero_incluye_todos_los_modulos_excepto_inicio(self) -> None:
        """Exige que el tablero muestre todas las secciones operativas."""
        callbacks_menu = {
            callback_name
            for _section, items in MENU_SECTIONS
            for _title, callback_name in items
            if callback_name != "show_bienvenida"
        }
        callbacks_tablero = {
            callback_name
            for _titulo, _descripcion, _insignia, callback_name, _color
            in BienvenidaView.APPS
        }

        self.assertEqual(callbacks_tablero, callbacks_menu)


if __name__ == "__main__":
    unittest.main()

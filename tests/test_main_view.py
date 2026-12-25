"""Prueba la estructura declarativa de navegación de la vista principal."""

import unittest

from views.bienvenida_view import BienvenidaView
from views.main_view import MainView


class MainViewStructureTests(unittest.TestCase):
    """Comprueba que cada entrada del menú apunta a una ruta existente."""

    def test_tablero_cubre_callbacks_publicos_unicos(self) -> None:
        """Exige que cada callback de navegación tenga una ruta pública."""
        nombres = [
            callback_name
            for app in BienvenidaView.APPS
            for callback_name in (
                app.callback_principal,
                app.callback_secundario,
            )
            if callback_name is not None
        ]
        callbacks_publicos = {
            nombre
            for nombre in dir(MainView)
            if nombre.startswith("show_") and nombre != "show_bienvenida"
        }

        self.assertEqual(len(nombres), len(set(nombres)))
        for callback_name in nombres:
            self.assertTrue(callable(getattr(MainView, callback_name)))
        self.assertEqual(set(nombres), callbacks_publicos)


if __name__ == "__main__":
    unittest.main()

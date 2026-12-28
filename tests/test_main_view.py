"""Prueba la estructura declarativa de navegación de la vista principal."""

from types import SimpleNamespace
import unittest

from views.bienvenida_view import BienvenidaView
from views.main_view import MainView


class MainViewStructureTests(unittest.TestCase):
    """Comprueba que cada entrada del menú apunta a una ruta existente."""

    def test_comprobacion_manual_esta_disponible_en_la_vista_principal(self) -> None:
        """El botón de actualización puede enrutar al callback de la ventana."""
        llamadas: list[str] = []
        ventana = SimpleNamespace(
            comprobar_actualizacion_manual=lambda: llamadas.append("comprobar")
        )
        vista = SimpleNamespace(winfo_toplevel=lambda: ventana)

        BienvenidaView._navegar(vista, "comprobar_actualizacion_manual")

        self.assertEqual(llamadas, ["comprobar"])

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

"""Pruebas focalizadas de componentes visuales reutilizables."""

import unittest
from unittest.mock import MagicMock, patch

from views.components import crear_chip_acceso


class CrearChipAccesoTests(unittest.TestCase):
    """Comprueba el texto y la validación del icono opcional de un chip."""

    def _crear_chip(self, *, icono: object = None) -> MagicMock:
        """Construye el componente sustituyendo los widgets Tk por mocks."""
        chip = MagicMock()
        boton = MagicMock()
        crear_boton = MagicMock(return_value=boton)
        with (
            patch("views.components.tk.Frame", return_value=chip),
            patch("views.components.tk.Button", crear_boton),
        ):
            crear_chip_acceso(
                MagicMock(),
                "Inventario",
                "#3D7A9B",
                lambda: None,
                icono=icono,  # type: ignore[arg-type]
            )
        return crear_boton

    def test_icono_opcional_se_recorta_y_aparece_antes_del_texto(self) -> None:
        """Normaliza espacios alrededor del símbolo y conserva su separación."""
        crear_boton = self._crear_chip(icono="  ▦  ")

        self.assertEqual(crear_boton.call_args.kwargs["text"], "▦  Inventario")

    def test_sin_icono_conserva_etiqueta_original(self) -> None:
        """Las llamadas existentes sin icono conservan el texto del chip."""
        crear_boton = self._crear_chip()

        self.assertEqual(crear_boton.call_args.kwargs["text"], "Inventario")

    def test_icono_vacio_se_rechaza(self) -> None:
        """No permite especificar un icono compuesto únicamente por espacios."""
        with self.assertRaisesRegex(ValueError, "no puede estar vacío"):
            crear_chip_acceso(
                MagicMock(),
                "Inventario",
                "#3D7A9B",
                lambda: None,
                icono="  ",
            )

    def test_icono_de_tipo_incorrecto_se_rechaza(self) -> None:
        """Informa explícitamente cuando el icono no es texto."""
        with self.assertRaisesRegex(TypeError, "cadena o None"):
            crear_chip_acceso(
                MagicMock(),
                "Inventario",
                "#3D7A9B",
                lambda: None,
                icono=1,  # type: ignore[arg-type]
            )


if __name__ == "__main__":
    unittest.main()

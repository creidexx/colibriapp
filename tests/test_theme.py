"""Pruebas de estilos de campos por módulo."""

import unittest
from unittest.mock import patch

from views import theme


class EstiloCampoSeccionTests(unittest.TestCase):
    """Comprueba el registro cacheado y los estados visuales del campo."""

    def setUp(self) -> None:
        """Aísla la caché entre pruebas."""
        theme._ESTILOS_MODULO_REGISTRADOS.clear()

    def tearDown(self) -> None:
        """Evita que la caché afecte otras pruebas."""
        theme._ESTILOS_MODULO_REGISTRADOS.clear()

    def test_registra_estilo_con_superficie_blanca_y_tinte_de_estado(self) -> None:
        """Mantiene el campo blanco en reposo y tiñe foco, hover y selección."""
        for clase_base in ("TEntry", "TCombobox"):
            with self.subTest(clase_base=clase_base):
                configuraciones = []
                mapas = []

                class EstiloFalso:
                    """Registra las opciones ttk solicitadas durante la prueba."""

                    def configure(self, nombre, **opciones):
                        """Conserva las opciones de configuración del estilo."""
                        configuraciones.append((nombre, opciones))

                    def map(self, nombre, **opciones):
                        """Conserva los mapas de estados del estilo."""
                        mapas.append((nombre, opciones))

                with patch("views.theme.ttk.Style", return_value=EstiloFalso()):
                    nombre = theme.estilo_campo_seccion(
                        object(),
                        theme.COLORES_MODULOS["ventas"],
                        clase_base=clase_base,
                        prefijo="PruebaVentas",
                    )

                self.assertEqual(nombre, f"PruebaVentas.{clase_base}")
                self.assertEqual(
                    configuraciones[0][1]["fieldbackground"],
                    theme.COLORES["superficie"],
                )
                opciones_mapa = mapas[0][1]
                estados_fondo = dict(opciones_mapa["fieldbackground"])
                self.assertEqual(
                    estados_fondo["focus"],
                    theme.mezclar_color(
                        theme.COLORES_MODULOS["ventas"],
                        theme.COLORES["superficie"],
                        0.14,
                    ),
                )
                self.assertEqual(estados_fondo["hover"], estados_fondo["focus"])
                if clase_base == "TCombobox":
                    self.assertEqual(
                        opciones_mapa["selectbackground"][0][1],
                        estados_fondo["focus"],
                    )
                else:
                    self.assertEqual(
                        configuraciones[0][1]["selectbackground"],
                        estados_fondo["focus"],
                    )

    def test_reutiliza_el_estilo_ya_registrado(self) -> None:
        """Evita configurar dos veces el mismo estilo de sección."""
        configurar = []

        class EstiloFalso:
            """Registra la configuración ttk para comprobar la caché."""

            def configure(self, nombre, **opciones):
                """Conserva el nombre configurado."""
                configurar.append(nombre)

            def map(self, nombre, **opciones):
                """Acepta los estados mapeados sin alterar el resultado."""
                pass

        with patch("views.theme.ttk.Style", return_value=EstiloFalso()) as estilo:
            primer_nombre = theme.estilo_campo_seccion(
                object(), "#2F6B57", clase_base="TEntry", prefijo="PruebaCompras"
            )
            segundo_nombre = theme.estilo_campo_seccion(
                object(), "#2F6B57", clase_base="TEntry", prefijo="PruebaCompras"
            )

        self.assertEqual(primer_nombre, segundo_nombre)
        estilo.assert_called_once()
        self.assertEqual(configurar, [primer_nombre])


if __name__ == "__main__":
    unittest.main()

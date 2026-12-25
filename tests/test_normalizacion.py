"""Pruebas de los validadores y normalizadores compartidos."""

import unittest
from decimal import Decimal

from comun.normalizacion import (
    SIN_CAMBIO,
    normalizar_booleano,
    normalizar_diccionario,
    normalizar_entero,
    normalizar_monto,
    normalizar_numero_finito,
    normalizar_texto_obligatorio,
    normalizar_texto_opcional,
)


class NormalizacionTests(unittest.TestCase):
    """Verifica normalización explícita de datos en los límites de entrada."""

    def test_textos_obligatorios_y_opcionales(self):
        """Recorta textos y convierte solo los opcionales vacíos a None."""
        self.assertEqual(normalizar_texto_obligatorio("  Producto  ", "nombre"), "Producto")
        self.assertIsNone(normalizar_texto_opcional("  ", "marca"))
        self.assertIsNone(normalizar_texto_opcional(None, "marca"))
        with self.assertRaisesRegex(ValueError, "obligatorio"):
            normalizar_texto_obligatorio(" ", "nombre")
        with self.assertRaisesRegex(ValueError, "texto"):
            normalizar_texto_opcional(0, "marca")

    def test_enteros_rechazan_booleanos_y_no_truncan(self):
        """Acepta enteros válidos y rechaza booleanos o partes fraccionarias."""
        self.assertEqual(normalizar_entero("0", "stock", minimo=0), 0)
        with self.assertRaisesRegex(ValueError, "entero"):
            normalizar_entero(True, "stock")
        with self.assertRaisesRegex(ValueError, "entero"):
            normalizar_entero(1.5, "stock")

    def test_numeros_rechazan_booleanos_y_valores_no_finitos(self):
        """Conserva cero y rechaza booleanos, NaN e infinito."""
        self.assertEqual(normalizar_numero_finito(0, "precio", minimo=0), 0)
        for valor in (True, float("nan"), float("inf")):
            with self.subTest(valor=valor):
                with self.assertRaises(ValueError):
                    normalizar_numero_finito(valor, "precio")

    def test_montos_se_redondean_a_centavos_y_rechazan_no_finitos(self):
        """Usa decimales monetarios y rechaza NaN e infinito."""
        self.assertEqual(normalizar_monto("1.005", "precio"), Decimal("1.01"))
        self.assertEqual(normalizar_monto(0, "precio"), Decimal("0.00"))
        for valor in (
            True,
            float("nan"),
            float("inf"),
            Decimal("-0.01"),
            Decimal("-0.001"),
        ):
            with self.subTest(valor=valor):
                with self.assertRaises(ValueError):
                    normalizar_monto(valor, "precio")

    def test_booleanos_y_diccionarios_preservan_valores_validos(self):
        """Conserva False y diccionarios vacíos y normaliza None como vacío."""
        self.assertFalse(normalizar_booleano(False, "activo"))
        self.assertEqual(normalizar_diccionario(None, "atributos"), {})
        self.assertEqual(normalizar_diccionario({}, "atributos"), {})
        self.assertEqual(normalizar_diccionario({"x": 0}, "atributos"), {"x": 0})
        ciclo = []
        ciclo.append(ciclo)
        for datos in (
            {1: "x"},
            {"anidado": {1: "x"}},
            {"no_finito": float("nan")},
            {"no_serializable": object()},
            {"ciclo": ciclo},
        ):
            with self.subTest(datos=datos):
                with self.assertRaisesRegex(ValueError, "JSON|diccionario"):
                    normalizar_diccionario(datos, "atributos")

    def test_centinela_es_distinto_de_none(self):
        """Mantiene separado un campo omitido de uno explícitamente nulo."""
        self.assertIsNot(SIN_CAMBIO, None)


if __name__ == "__main__":
    unittest.main()

import csv
import unittest
from pathlib import Path


FIXTURE_PATH = (
    Path(__file__).parent / "fixtures" / "inventario_2026_pruebas.csv"
)


class InventarioFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with FIXTURE_PATH.open(encoding="utf-8-sig", newline="") as fixture:
            cls.rows = list(csv.DictReader(fixture))

    def test_fixture_conserva_referencias_unidades_y_valor_fuente(self):
        self.assertEqual(len(self.rows), 202)
        self.assertEqual(sum(int(row["cantidad"]) for row in self.rows), 614)
        self.assertEqual(sum(int(row["total_cop"]) for row in self.rows), 32_756_000)

    def test_precio_faltante_y_duplicado_candidato_quedan_identificados(self):
        precios_faltantes = [
            row for row in self.rows if not row["precio_venta_cop"]
        ]
        self.assertEqual(len(precios_faltantes), 1)
        self.assertEqual(precios_faltantes[0]["nombre"], "CREMA DE PEINAR NATURA")

        candidatos = [
            row for row in self.rows if row["posible_duplicado"] == "DUPLICADO_CANDIDATO"
        ]
        self.assertEqual(len(candidatos), 2)
        self.assertTrue(all(row["nombre"] == "DANCING" for row in candidatos))
        self.assertEqual(sum(int(row["cantidad"]) for row in candidatos), 9)

    def test_datos_limpios_preservan_fila_origen_y_normalizan_etiquetas(self):
        self.assertEqual(
            len({row["fila_origen"] for row in self.rows}),
            len(self.rows),
        )
        self.assertNotIn("CREMAS", {row["categoria"] for row in self.rows})
        self.assertNotIn("DAMA", {row["genero"] for row in self.rows})
        self.assertIn("SIN ESPECIFICAR", {row["genero"] for row in self.rows})
        dama = next(row for row in self.rows if row["genero_original"] == "DAMA")
        self.assertEqual(dama["genero"], "MUJER")
        self.assertTrue(all(row["nombre"] == row["nombre"].strip() for row in self.rows))


if __name__ == "__main__":
    unittest.main()

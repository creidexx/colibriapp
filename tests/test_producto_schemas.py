"""Pruebas de contratos Pydantic para entradas de productos."""

import unittest

from comun.errores import DatoObligatorioError, ErrorValidacion
from comun.esquemas.esquemas_producto import (
    ProductoActualizacionEntrada,
    ProductoCreacionEntrada,
)
from comun.validacion import validar_entrada


class ProductoSchemasTests(unittest.TestCase):
    """Verifica campos requeridos, tipos estrictos y semántica de parches."""

    def test_creacion_exige_nombre_y_precio(self):
        """Rechaza campos requeridos ausentes o vacíos."""
        with self.assertRaisesRegex(DatoObligatorioError, "nombre"):
            validar_entrada(ProductoCreacionEntrada, {"precio_venta": 10})
        with self.assertRaisesRegex(ErrorValidacion, "precio_venta: es obligatorio"):
            validar_entrada(ProductoCreacionEntrada, {"nombre": "Perfume"})
        with self.assertRaisesRegex(ErrorValidacion, "obligatorio"):
            validar_entrada(
                ProductoCreacionEntrada,
                {"nombre": " ", "precio_venta": 10},
            )
        with self.assertRaisesRegex(ErrorValidacion, "categoria_id"):
            validar_entrada(
                ProductoCreacionEntrada,
                {"nombre": "Perfume", "precio_venta": 10},
            )
        with self.assertRaisesRegex(ErrorValidacion, "marca"):
            validar_entrada(
                ProductoCreacionEntrada,
                {
                    "nombre": "Perfume",
                    "precio_venta": 10,
                    "categoria_id": 2,
                    "marca": " ",
                },
            )

    def test_creacion_normaliza_y_preserva_cero_false_y_mapa_vacio(self):
        """Normaliza textos opcionales sin perder cero, False ni mapas vacíos."""
        producto = validar_entrada(
            ProductoCreacionEntrada,
            {
                "nombre": "  Perfume  ",
                "precio_venta": "0",
                "categoria_id": "2",
                "marca": "  Aroma  ",
                "costo_actual": 0,
                "stock_actual": "0",
                "stock_minimo": 0,
                "activo": False,
                "atributos_json": None,
            },
        )

        self.assertEqual(producto.nombre, "Perfume")
        self.assertEqual(producto.precio_venta, 0)
        self.assertEqual(producto.categoria_id, 2)
        self.assertEqual(producto.marca, "Aroma")
        self.assertEqual(producto.costo_actual, 0)
        self.assertEqual(producto.stock_actual, 0)
        self.assertEqual(producto.stock_minimo, 0)
        self.assertFalse(producto.activo)
        self.assertEqual(producto.atributos_json, {})

    def test_creacion_rechaza_booleanos_nan_y_campos_desconocidos(self):
        """Evita conversiones silenciosas y entradas que no pertenecen al contrato."""
        for datos in (
            {"nombre": "Perfume", "precio_venta": True},
            {"nombre": "Perfume", "precio_venta": float("nan")},
            {"nombre": "Perfume", "precio_venta": -0.01},
            {"nombre": "Perfume", "precio_venta": 10, "stock_actual": True},
            {"nombre": "Perfume", "precio_venta": 10, "categoria_id": 0},
            {"nombre": "Perfume", "precio_venta": 10, "stock_minimo": -1},
            {"nombre": "Perfume", "precio_venta": 10, "activo": 1},
            {"nombre": "x" * 151, "precio_venta": 10},
            {"nombre": "Perfume", "precio_venta": 10, "marca": 7},
            {"nombre": "Perfume", "precio_venta": 10, "campo_extra": "x"},
        ):
            with self.subTest(datos=datos):
                with self.assertRaises(ErrorValidacion):
                    validar_entrada(ProductoCreacionEntrada, datos)

    def test_edicion_distingue_campo_omitido_de_null_explicito(self):
        """Conserva presencia del campo y permite limpiar solo campos anulables."""
        cambios = validar_entrada(
            ProductoActualizacionEntrada,
            {
                "categoria_id": 2,
                "marca": "Marca B",
                "precio_venta": 0,
                "activo": False,
                "nuevos_atributos_json": None,
            },
        )

        self.assertEqual(
            cambios.campos_enviados,
            {
                "categoria_id",
                "marca",
                "precio_venta",
                "activo",
                "nuevos_atributos_json",
            },
        )
        self.assertEqual(cambios.categoria_id, 2)
        self.assertEqual(cambios.marca, "Marca B")
        self.assertEqual(cambios.precio_venta, 0)
        self.assertFalse(cambios.activo)
        self.assertEqual(cambios.nuevos_atributos_json, {})
        self.assertEqual(
            validar_entrada(ProductoActualizacionEntrada, {}).campos_enviados,
            set(),
        )

    def test_edicion_rechaza_null_en_campos_no_anulables(self):
        """Rechaza limpiar nombre, precio, stock mínimo o estado con None."""
        for campo in (
            "nombre",
            "precio_venta",
            "categoria_id",
            "stock_minimo",
            "activo",
        ):
            with self.subTest(campo=campo):
                with self.assertRaisesRegex(ErrorValidacion, "no admite None"):
                    validar_entrada(ProductoActualizacionEntrada, {campo: None})
        for marca in (None, " "):
            with self.subTest(marca=marca):
                with self.assertRaises(ErrorValidacion):
                    validar_entrada(
                        ProductoActualizacionEntrada,
                        {"marca": marca},
                    )


if __name__ == "__main__":
    unittest.main()

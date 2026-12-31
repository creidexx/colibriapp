"""Pruebas de importación de perfumes desde libros de Excel."""

from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
import unittest

from openpyxl import Workbook
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from consistencia.models import (
    AtributoConfig,
    Base,
    Categoria,
    MovimientoInventario,
    Producto,
    Proveedor,
    Venta,
)
from services.importacion_perfumes import importar_perfumes_desde_excel


class ImportacionPerfumesTests(unittest.TestCase):
    """Prueba importaciones con SQLite aislado y libros temporales."""

    def setUp(self) -> None:
        """Prepara base de datos y proveedor de prueba."""
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine, expire_on_commit=False)
        self.db = self.Session()
        self.db.add(Proveedor(nombre="Ésika"))
        self.db.commit()
        self.directorio = TemporaryDirectory()

    def tearDown(self) -> None:
        """Cierra recursos de base de datos y archivos temporales."""
        self.directorio.cleanup()
        self.db.close()
        self.engine.dispose()

    def _crear_libro(self, filas: list[tuple[Any, ...]]) -> Path:
        """Crea un catálogo de Excel con la cabecera oficial."""
        ruta = Path(self.directorio.name) / "perfumes.xlsx"
        libro = Workbook()
        hoja = libro.create_sheet("Inventario Perfumes")
        hoja.append(("Catálogo de fragancias",))
        hoja.append((None,))
        hoja.append((None,))
        hoja.append(
            (
                "Perfume",
                "Familia aromática",
                "Nota de salida",
                "Nota de corazón",
                "Nota de fondo",
                "Capacidad (ml)",
                "Proveedor",
            )
        )
        for fila in filas:
            hoja.append(fila)
        libro.save(ruta)
        libro.close()
        return ruta

    def test_importa_perfumes_y_reporta_filas_invalidas_y_duplicadas(self) -> None:
        """Crea productos con atributos y omite duplicados y datos incompletos."""
        ruta = self._crear_libro(
            [
                (
                    "Vibranza",
                    "Oriental Vainilla",
                    "Bergamota",
                    "Orquídea",
                    "Vainilla",
                    "45ml",
                    "Ésika",
                ),
                (
                    "Vibranza",
                    "Oriental Vainilla",
                    "Bergamota",
                    "Orquídea",
                    "Vainilla",
                    45,
                    "Ésika",
                ),
                (
                    "Fragancia externa",
                    "Floral",
                    "Rosa",
                    "Jazmín",
                    "Almizcle",
                    50,
                    "Proveedor desconocido",
                ),
                (
                    "Capacidad inválida",
                    "Floral",
                    "Rosa",
                    "Jazmín",
                    "Almizcle",
                    "grande",
                    "Ésika",
                ),
            ]
        )

        resultado = importar_perfumes_desde_excel(ruta, db_session=self.db)

        self.assertEqual(resultado["importados"], 1)
        self.assertEqual(resultado["omitidos"], 3)
        self.assertEqual(len(resultado["errores"]), 3)
        producto = self.db.query(Producto).one()
        self.assertEqual(producto.nombre, "Vibranza")
        self.assertEqual(producto.precio_venta, 0)
        self.assertIsNone(producto.costo_actual)
        self.assertEqual(producto.stock_actual, 0)
        self.assertEqual(
            producto.atributos_json,
            {
                "familia_aromatica": "Oriental Vainilla",
                "nota_salida": "Bergamota",
                "nota_corazon": "Orquídea",
                "nota_fondo": "Vainilla",
                "capacidad_ml": "45 ml",
            },
        )
        categoria = self.db.query(Categoria).one()
        self.assertEqual(categoria.nombre, "Perfumes")
        self.assertEqual(self.db.query(AtributoConfig).count(), 5)
        self.assertEqual(self.db.query(MovimientoInventario).count(), 0)
        self.assertEqual(self.db.query(Venta).count(), 0)

    def test_reimportar_no_duplica_productos_y_amplia_opciones(self) -> None:
        """Evita crear otra vez el perfume y conserva valores existentes."""
        primera = self._crear_libro(
            [
                (
                    "Vibranza",
                    "Oriental Vainilla",
                    "Bergamota",
                    "Orquídea",
                    "Vainilla",
                    45,
                    "Ésika",
                )
            ]
        )
        segunda = Path(self.directorio.name) / "mas_perfumes.xlsx"
        libro = Workbook()
        hoja = libro.create_sheet("Inventario Perfumes")
        hoja.append(
            (
                "Perfume",
                "Familia aromática",
                "Nota de salida",
                "Nota de corazón",
                "Nota de fondo",
                "Capacidad (ml)",
                "Proveedor",
            )
        )
        hoja.append(
            (
                "Vibranza",
                "Oriental Vainilla",
                "Bergamota",
                "Orquídea",
                "Vainilla",
                45,
                "Ésika",
            )
        )
        hoja.append(
            (
                "Nueva fragancia",
                "Floral",
                "Rosa",
                "Jazmín",
                "Almizcle",
                50,
                "Ésika",
            )
        )
        libro.save(segunda)
        libro.close()

        primera_resultado = importar_perfumes_desde_excel(
            primera,
            db_session=self.db,
        )
        segunda_resultado = importar_perfumes_desde_excel(
            segunda,
            db_session=self.db,
        )

        self.assertEqual(primera_resultado["importados"], 1)
        self.assertEqual(segunda_resultado["importados"], 1)
        self.assertEqual(segunda_resultado["omitidos"], 1)
        self.assertEqual(self.db.query(Producto).count(), 2)
        capacidad = (
            self.db.query(AtributoConfig)
            .filter_by(nombre_atributo="capacidad_ml")
            .one()
        )
        self.assertEqual(capacidad.opciones_json, ["45 ml", "50 ml"])

    def test_reutiliza_categoria_singular_y_atributos_con_nombres_equivalentes(
        self,
    ) -> None:
        """Aprovecha configuraciones existentes con claves o etiquetas equivalentes."""
        categoria = Categoria(nombre="Perfume")
        self.db.add(categoria)
        self.db.flush()
        atributos_existentes = (
            ("familia_olfativa", "Familia aromática"),
            ("nota_salida", "Nota de salida"),
            ("nota_corazon", "Nota de corazón"),
            ("corazon", "Nota de corazón"),
            ("nota_fondo", "Nota de fondo"),
            ("volumen_ml", "Volumen (ml)"),
        )
        for clave, etiqueta in atributos_existentes:
            self.db.add(
                AtributoConfig(
                    categoria_id=categoria.id,
                    nombre_atributo=clave,
                    etiqueta_amigable=etiqueta,
                    tipo_dato="seleccion",
                    opciones_json=[],
                )
            )
        self.db.commit()
        ruta = self._crear_libro(
            [
                (
                    "Vibranza",
                    "Oriental Vainilla",
                    "Bergamota",
                    "Orquídea",
                    "Vainilla",
                    45,
                    "Ésika",
                )
            ]
        )

        resultado = importar_perfumes_desde_excel(ruta, db_session=self.db)

        self.assertEqual(resultado["categoria_id"], categoria.id)
        self.assertEqual(resultado["importados"], 1)
        self.assertEqual(self.db.query(Categoria).count(), 1)
        self.assertEqual(
            self.db.query(AtributoConfig)
            .filter_by(categoria_id=categoria.id)
            .count(),
            6,
        )
        perfume = self.db.query(Producto).one()
        self.assertEqual(
            perfume.atributos_json,
            {
                "familia_olfativa": "Oriental Vainilla",
                "nota_salida": "Bergamota",
                "nota_corazon": "Orquídea",
                "corazon": "Orquídea",
                "nota_fondo": "Vainilla",
                "volumen_ml": "45 ml",
            },
        )

    def test_rechaza_archivo_con_extension_no_admitida(self) -> None:
        """Exige un libro XLSX antes de procesar el contenido."""
        ruta = Path(self.directorio.name) / "perfumes.csv"
        ruta.write_text("Perfume", encoding="utf-8")

        with self.assertRaisesRegex(ValueError, r"\.xlsx"):
            importar_perfumes_desde_excel(ruta, db_session=self.db)

        self.assertEqual(self.db.query(Producto).count(), 0)


if __name__ == "__main__":
    unittest.main()

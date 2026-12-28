"""Pruebas de rutas de escritorio y conservación de bases SQLite anteriores."""

import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

from sqlalchemy.engine import make_url

from consistencia.database import (
    _copiar_bd_anterior_si_necesario,
    obtener_database_url,
    obtener_ruta_bd,
)


class DatabasePathsTests(unittest.TestCase):
    """Verifica rutas diferenciadas y la importación no destructiva del legado."""

    def test_installed_database_path_uses_local_appdata(self):
        """La aplicación empaquetada guarda la base bajo la carpeta local."""
        with tempfile.TemporaryDirectory() as temporal:
            with (
                patch.dict(os.environ, {"LOCALAPPDATA": temporal}),
                patch.object(sys, "frozen", True, create=True),
            ):
                ruta = obtener_ruta_bd()

        self.assertEqual(
            ruta,
            Path(temporal) / "ColibriApp" / "bd" / "mi_bd.db",
        )

    def test_development_database_path_uses_project_bd_directory(self):
        """El código fuente guarda la base bajo bd/ junto a la raíz del proyecto."""
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            archivo_modulo = raiz / "consistencia" / "database.py"
            archivo_modulo.parent.mkdir()
            archivo_modulo.touch()
            with (
                patch("consistencia.database.__file__", str(archivo_modulo)),
                patch.dict(os.environ, {"LOCALAPPDATA": str(raiz / "appdata")}),
                patch.object(sys, "frozen", False, create=True),
            ):
                ruta = obtener_ruta_bd()

        self.assertEqual(ruta, raiz / "bd" / "mi_bd.db")

    def test_database_url_is_valid_for_absolute_windows_or_posix_paths(self):
        """Genera URL SQLAlchemy cuyo destino coincide con el archivo calculado."""
        with tempfile.TemporaryDirectory() as temporal:
            with (
                patch.dict(os.environ, {"LOCALAPPDATA": temporal}),
                patch.object(sys, "frozen", True, create=True),
            ):
                ruta = obtener_ruta_bd()
                url = obtener_database_url()

        self.assertEqual(Path(make_url(url).database), ruta)

    def test_legacy_database_is_copied_without_modifying_the_original(self):
        """Importa los datos existentes solo si AppData todavía no tiene archivo."""
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            origen = raiz / "bd" / "mi_bd.db"
            destino = raiz / "AppData" / "ColibriApp" / "bd" / "mi_bd.db"
            origen.parent.mkdir()
            conexion = sqlite3.connect(origen)
            try:
                conexion.execute("CREATE TABLE datos (valor TEXT)")
                conexion.execute("INSERT INTO datos VALUES ('conservar')")
                conexion.commit()
            finally:
                conexion.close()

            _copiar_bd_anterior_si_necesario(destino, [origen])

            self.assertTrue(origen.is_file())
            conexion = sqlite3.connect(origen)
            try:
                original = conexion.execute("SELECT valor FROM datos").fetchone()
            finally:
                conexion.close()
            conexion = sqlite3.connect(destino)
            try:
                copia = conexion.execute("SELECT valor FROM datos").fetchone()
            finally:
                conexion.close()

        self.assertEqual(original, ("conservar",))
        self.assertEqual(copia, original)

    def test_existing_appdata_database_is_never_overwritten(self):
        """No reemplaza datos nuevos si ya existe el destino bajo AppData."""
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            origen = raiz / "legacy.db"
            destino = raiz / "appdata.db"
            for ruta, valor in ((origen, "legacy"), (destino, "actual")):
                conexion = sqlite3.connect(ruta)
                try:
                    conexion.execute("CREATE TABLE datos (valor TEXT)")
                    conexion.execute("INSERT INTO datos VALUES (?)", (valor,))
                    conexion.commit()
                finally:
                    conexion.close()

            _copiar_bd_anterior_si_necesario(destino, [origen])

            conexion = sqlite3.connect(destino)
            try:
                guardado = conexion.execute("SELECT valor FROM datos").fetchone()
            finally:
                conexion.close()

        self.assertEqual(guardado, ("actual",))


if __name__ == "__main__":
    unittest.main()

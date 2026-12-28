"""Pruebas de consulta, comparación y descarga de releases de GitHub."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import MagicMock, patch
import zipfile

from packaging.version import Version

from services.actualizador import (
    ReleaseInfo,
    buscar_actualizacion,
    descargar_asset,
    eliminar_asset_temporal,
    extraer_ejecutable_zip,
    iniciar_instalador_temporal,
)


class ActualizadorTests(unittest.TestCase):
    """Verifica la selección de versiones y el manejo de assets publicados."""

    def _respuesta_github(self, datos: dict[str, object]) -> MagicMock:
        """Prepara una respuesta HTTP simulada con un cuerpo JSON."""
        respuesta = MagicMock()
        respuesta.__enter__.return_value = respuesta
        respuesta.read.return_value = json.dumps(datos).encode("utf-8")
        return respuesta

    def test_busca_version_superior_y_prefiere_instalador_exe(self) -> None:
        """Normaliza el prefijo v y selecciona .exe antes que .zip."""
        respuesta = self._respuesta_github(
            {
                "tag_name": "v1.2.0",
                "body": "Correcciones",
                "assets": [
                    {
                        "name": "paquete.zip",
                        "browser_download_url": (
                            "https://github.com/creidexx/colibriapp/releases/"
                            "download/v1.2.0/paquete.zip"
                        ),
                    },
                    {
                        "name": "instalador.exe",
                        "browser_download_url": (
                            "https://github.com/creidexx/colibriapp/releases/"
                            "download/v1.2.0/instalador.exe"
                        ),
                    },
                ],
            }
        )
        with patch("services.actualizador.urlopen", return_value=respuesta):
            release = buscar_actualizacion("1.1.9")

        self.assertIsNotNone(release)
        assert release is not None
        self.assertEqual(release.version, Version("1.2.0"))
        self.assertEqual(release.nombre_asset, "instalador.exe")
        self.assertEqual(release.notas, "Correcciones")

    def test_no_ofrece_release_igual_o_anterior(self) -> None:
        """No muestra actualización cuando la versión local ya está al día."""
        respuesta = self._respuesta_github(
            {"tag_name": "v1.2.0", "assets": []}
        )
        with patch("services.actualizador.urlopen", return_value=respuesta):
            release = buscar_actualizacion("1.2.0")
        self.assertIsNone(release)

    def test_descarga_asset_y_reporta_bytes_recibidos(self) -> None:
        """Guarda la respuesta en temporal y comunica progreso al consumidor."""
        respuesta = MagicMock()
        respuesta.__enter__.return_value = respuesta
        respuesta.headers = {"Content-Length": "5"}
        respuesta.read.side_effect = [b"hello", b""]
        release = ReleaseInfo(
            version=Version("1.2.0"),
            tag_name="v1.2.0",
            notas="",
            nombre_asset="setup.exe",
            url_asset=(
                "https://github.com/creidexx/colibriapp/releases/"
                "download/v1.2.0/setup.exe"
            ),
        )
        progreso: list[tuple[int, int | None]] = []
        with tempfile.TemporaryDirectory() as temporal:
            with patch("services.actualizador.tempfile.gettempdir", return_value=temporal):
                with patch("services.actualizador.urlopen", return_value=respuesta):
                    archivo = descargar_asset(
                        release,
                        lambda recibidos, total: progreso.append((recibidos, total)),
                    )
            self.assertEqual(archivo.read_bytes(), b"hello")
            self.assertEqual(progreso, [(5, 5)])

    def test_zip_con_ruta_externa_se_rechaza(self) -> None:
        """Impide que un ZIP descargado escriba fuera de su directorio temporal."""
        with tempfile.TemporaryDirectory() as temporal:
            archivo_zip = Path(temporal) / "paquete.zip"
            with zipfile.ZipFile(archivo_zip, "w") as paquete:
                paquete.writestr("../fuera.exe", "contenido")
            with self.assertRaises(ValueError):
                extraer_ejecutable_zip(archivo_zip)

    def test_zip_extrae_instalador_conocido(self) -> None:
        """Prepara el instalador del ZIP y conserva su ubicación temporal."""
        with tempfile.TemporaryDirectory() as temporal:
            archivo_zip = Path(temporal) / "paquete.zip"
            with zipfile.ZipFile(archivo_zip, "w") as paquete:
                paquete.writestr("ColibriApp_Setup_1.2.0.exe", "instalador")

            instalador = extraer_ejecutable_zip(archivo_zip)
            try:
                self.assertEqual(instalador.name, "ColibriApp_Setup_1.2.0.exe")
                self.assertTrue(instalador.is_file())
            finally:
                shutil.rmtree(instalador.parent, ignore_errors=True)

    def test_lanzador_espera_cierre_y_abre_instalador(self) -> None:
        """Crea un script temporal que espera el PID y limpia archivos tras instalar."""
        with tempfile.TemporaryDirectory() as temporal:
            directorio = Path(temporal) / "ColibriApp_update_prueba" / "paquete's"
            directorio.mkdir(parents=True)
            instalador = directorio / "setup.exe"
            instalador.touch()
            with (
                patch("services.actualizador.sys.platform", "win32"),
                patch(
                    "services.actualizador.tempfile.gettempdir",
                    return_value=temporal,
                ),
                patch("services.actualizador.subprocess.Popen") as iniciar,
            ):
                iniciar_instalador_temporal(instalador, 1234)

            argumentos = iniciar.call_args.args[0]
            script = Path(argumentos[-1])
            try:
                contenido = script.read_text(encoding="utf-8-sig")
                self.assertIn("Get-Process -Id $targetPid", contenido)
                self.assertIn("Start-Process -FilePath $installerPath -Wait", contenido)
                self.assertIn("paquete''s", contenido)
                self.assertIn("-Recurse -Force", contenido)
                self.assertEqual(argumentos[0], "powershell.exe")
            finally:
                script.unlink(missing_ok=True)

    def test_limpia_descarga_y_directorio_temporal(self) -> None:
        """Limpia solo el asset propio de la carpeta temporal."""
        with tempfile.TemporaryDirectory() as temporal:
            base = Path(temporal)
            descarga = base / "ColibriApp_setup.exe"
            descarga.touch()
            directorio_extraido = base / "ColibriApp_update_prueba"
            ejecutable = directorio_extraido / "paquete" / "setup.exe"
            ejecutable.parent.mkdir(parents=True)
            ejecutable.touch()

            with patch(
                "services.actualizador.tempfile.gettempdir",
                return_value=temporal,
            ):
                eliminar_asset_temporal(descarga)
                eliminar_asset_temporal(ejecutable)

            self.assertFalse(descarga.exists())
            self.assertFalse(directorio_extraido.exists())


if __name__ == "__main__":
    unittest.main()

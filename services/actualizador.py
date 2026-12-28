"""Consulta y descarga versiones publicadas de COLIBRIAPP."""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from typing import Callable
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from zipfile import ZipFile

from packaging.version import InvalidVersion, Version

from comun.version import __version__

URL_RELEASES = "https://api.github.com/repos/creidexx/colibriapp/releases/latest"
_TIMEOUT_SEGUNDOS = 8
_TAMANO_BLOQUE = 64 * 1024


@dataclass(frozen=True)
class ReleaseInfo:
    """Datos de un release más reciente que la versión instalada."""

    version: Version
    tag_name: str
    notas: str
    nombre_asset: str | None
    url_asset: str | None


def _normalizar_tag(tag_name: str) -> Version:
    """Convierte un tag con o sin prefijo ``v`` en una versión comparable.

    Args:
        tag_name: Tag publicado en GitHub.

    Returns:
        Versión PEP 440 del tag.

    Raises:
        InvalidVersion: Si el tag no representa una versión válida.
    """
    version_texto = tag_name[1:] if tag_name.lower().startswith("v") else tag_name
    return Version(version_texto)


def buscar_actualizacion(
    version_actual: str = __version__,
    timeout: int = _TIMEOUT_SEGUNDOS,
) -> ReleaseInfo | None:
    """Consulta el último release y devuelve sus datos si supera la versión local.

    Args:
        version_actual: Versión instalada en formato PEP 440.
        timeout: Tiempo máximo de espera de la consulta HTTP, en segundos.

    Returns:
        Datos del release nuevo o ``None`` si no hay una actualización.

    Raises:
        OSError: Si falla la conexión o GitHub devuelve un error HTTP.
        ValueError: Si la respuesta de GitHub no tiene el formato esperado.
        InvalidVersion: Si el tag remoto o local no es una versión válida.
    """
    solicitud = Request(
        URL_RELEASES,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "COLIBRIAPP-updater",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urlopen(solicitud, timeout=timeout) as respuesta:
        datos = json.loads(respuesta.read().decode("utf-8"))

    if not isinstance(datos, dict):
        raise ValueError("GitHub devolvió una respuesta de release inválida.")
    tag_name = datos.get("tag_name")
    if not isinstance(tag_name, str) or not tag_name.strip():
        raise ValueError("El release de GitHub no contiene un tag válido.")

    version_remota = _normalizar_tag(tag_name.strip())
    if version_remota <= Version(version_actual):
        return None

    assets = datos.get("assets", [])
    if not isinstance(assets, list):
        raise ValueError("La lista de archivos del release no es válida.")
    assets_validos = [
        asset
        for asset in assets
        if isinstance(asset, dict)
        and isinstance(asset.get("name"), str)
        and isinstance(asset.get("browser_download_url"), str)
        and Path(asset["name"]).suffix.lower() in (".exe", ".zip")
        and urlparse(asset["browser_download_url"]).scheme == "https"
        and urlparse(asset["browser_download_url"]).netloc.lower() == "github.com"
        and urlparse(asset["browser_download_url"]).path.startswith(
            "/creidexx/colibriapp/releases/download/"
        )
    ]
    assets_validos.sort(
        key=lambda asset: Path(asset["name"]).suffix.lower() != ".exe"
    )
    asset = assets_validos[0] if assets_validos else None
    cuerpo = datos.get("body")
    return ReleaseInfo(
        version=version_remota,
        tag_name=tag_name.strip(),
        notas=cuerpo if isinstance(cuerpo, str) else "",
        nombre_asset=asset["name"] if asset else None,
        url_asset=asset["browser_download_url"] if asset else None,
    )


def descargar_asset(
    release: ReleaseInfo,
    informar_progreso: Callable[[int, int | None], None],
    timeout: int = 30,
) -> Path:
    """Descarga el asset a un archivo temporal y elimina descargas incompletas.

    Args:
        release: Release con URL y nombre del asset elegido.
        informar_progreso: Callback con bytes recibidos y total conocido o ``None``.
        timeout: Tiempo máximo de espera por bloque HTTP, en segundos.

    Returns:
        Ruta del archivo temporal descargado.

    Raises:
        ValueError: Si el release no contiene un asset descargable.
        OSError: Si falla la red o la escritura del archivo.
    """
    if not release.url_asset or not release.nombre_asset:
        raise ValueError("El release no contiene un instalador descargable.")

    extension = Path(release.nombre_asset).suffix.lower()
    if extension not in (".exe", ".zip"):
        raise ValueError("El release contiene un formato de instalador no admitido.")
    solicitud = Request(
        release.url_asset,
        headers={"User-Agent": "COLIBRIAPP-updater"},
    )
    with urlopen(solicitud, timeout=timeout) as respuesta:
        longitud = respuesta.headers.get("Content-Length")
        try:
            total = int(longitud) if longitud is not None else None
        except ValueError:
            total = None
        if total is not None and total <= 0:
            total = None

        descriptor, nombre_temporal = tempfile.mkstemp(
            prefix=f"ColibriApp_{release.version}_",
            suffix=extension,
            dir=tempfile.gettempdir(),
        )
        ruta_temporal = Path(nombre_temporal)
        recibidos = 0
        try:
            with os.fdopen(descriptor, "wb") as archivo:
                while True:
                    bloque = respuesta.read(_TAMANO_BLOQUE)
                    if not bloque:
                        break
                    archivo.write(bloque)
                    recibidos += len(bloque)
                    informar_progreso(recibidos, total)
        except Exception:
            ruta_temporal.unlink(missing_ok=True)
            raise
        if total is not None and recibidos != total:
            ruta_temporal.unlink(missing_ok=True)
            raise OSError(
                f"La descarga quedó incompleta: se recibieron {recibidos} de {total} bytes."
            )
    return ruta_temporal


def extraer_ejecutable_zip(archivo_zip: Path) -> Path:
    """Extrae un paquete ZIP temporal y localiza su instalador ejecutable.

    Args:
        archivo_zip: Archivo ZIP descargado desde el release oficial.

    Returns:
        Ruta del instalador o ejecutable incluido en el paquete.

    Raises:
        OSError: Si el archivo ZIP no contiene un ejecutable utilizable.
        ValueError: Si el ZIP contiene una ruta de extracción fuera del destino.
    """
    directorio = Path(
        tempfile.mkdtemp(prefix="ColibriApp_update_")
    ).resolve()
    try:
        with ZipFile(archivo_zip) as paquete:
            for entrada in paquete.infolist():
                ruta_destino = (directorio / entrada.filename).resolve()
                if (
                    ruta_destino != directorio
                    and directorio not in ruta_destino.parents
                ):
                    raise ValueError(
                        "El ZIP contiene una ruta de archivo no permitida."
                    )
            paquete.extractall(directorio)

        instaladores = sorted(
            (
                ruta
                for ruta in directorio.rglob("*")
                if ruta.is_file()
                and ruta.suffix.lower() == ".exe"
                and (
                    "setup" in ruta.stem.lower()
                    or "instal" in ruta.stem.lower()
                )
            ),
            key=lambda ruta: ruta.name.lower(),
        )
        if not instaladores:
            raise OSError(
                "El ZIP no contiene un instalador identificable por su nombre."
            )
        return instaladores[0]
    except Exception:
        shutil.rmtree(directorio, ignore_errors=True)
        raise


def eliminar_asset_temporal(archivo: Path) -> None:
    """Elimina una descarga propia del actualizador sin salir de la carpeta temporal.

    Args:
        archivo: Ejecutable temporal descargado o extraído desde un ZIP.

    Raises:
        OSError: Si falla la eliminación del archivo o directorio.
        ValueError: Si la ruta no pertenece al directorio temporal.
    """
    directorio_temporal = Path(tempfile.gettempdir()).resolve()
    ruta_archivo = archivo.resolve()
    if directorio_temporal not in ruta_archivo.parents:
        raise ValueError("El archivo de actualización no está en la carpeta temporal.")

    directorio_extraido = next(
        (
            padre
            for padre in ruta_archivo.parents
            if padre.parent == directorio_temporal
            and padre.name.startswith("ColibriApp_update_")
        ),
        None,
    )
    if directorio_extraido is not None:
        shutil.rmtree(directorio_extraido, ignore_errors=False)
    else:
        ruta_archivo.unlink(missing_ok=True)


def iniciar_instalador_temporal(
    archivo: Path,
    pid_aplicacion: int,
) -> None:
    """Inicia un instalador tras cerrar la aplicación usando un script temporal.

    Args:
        archivo: Instalador descargado o extraído desde un release oficial.
        pid_aplicacion: PID de COLIBRIAPP que debe terminar antes de instalar.

    Raises:
        FileNotFoundError: Si el instalador ya no existe.
        OSError: Si no se puede crear o ejecutar el lanzador temporal.
        ValueError: Si el PID no es positivo.
    """
    if (
        isinstance(pid_aplicacion, bool)
        or not isinstance(pid_aplicacion, int)
        or pid_aplicacion <= 0
    ):
        raise ValueError("El PID de la aplicación debe ser un entero positivo.")
    if not archivo.is_file():
        raise FileNotFoundError(f"No se encuentra el instalador descargado: {archivo}")
    if sys.platform != "win32":
        raise OSError("La instalación automática solo está disponible en Windows.")

    directorio_temporal = Path(tempfile.gettempdir()).resolve()
    ruta_archivo = archivo.resolve()
    directorio_extraido = next(
        (
            padre
            for padre in ruta_archivo.parents
            if padre.parent == directorio_temporal
            and padre.name.startswith("ColibriApp_update_")
        ),
        None,
    )

    instalador_ps = str(ruta_archivo).replace("'", "''")
    lineas_limpieza = [
        "$null = Remove-Item -LiteralPath $installerPath -Force "
        "-ErrorAction SilentlyContinue"
    ]
    if directorio_extraido is not None:
        directorio_limpieza_ps = str(directorio_extraido).replace("'", "''")
        lineas_limpieza.append(
            f"$null = Remove-Item -LiteralPath '{directorio_limpieza_ps}' "
            "-Recurse -Force -ErrorAction SilentlyContinue"
        )
    lineas = [
        f"$targetPid = {pid_aplicacion}",
        f"$installerPath = '{instalador_ps}'",
        "while ($null -ne (Get-Process -Id $targetPid "
        "-ErrorAction SilentlyContinue)) { Start-Sleep -Milliseconds 250 }",
        "$installerStarted = $false",
        "try {",
        "    Start-Process -FilePath $installerPath -Wait",
        "    $installerStarted = $true",
        "}",
        "finally {",
        "    if ($installerStarted) {",
        *[f"        {linea}" for linea in lineas_limpieza],
        "    }",
        "    $null = Remove-Item -LiteralPath $MyInvocation.MyCommand.Path "
        "-Force -ErrorAction SilentlyContinue",
        "}",
    ]
    contenido = "\n".join(lineas) + "\n"

    descriptor, nombre_script = tempfile.mkstemp(
        prefix="ColibriApp_instalar_",
        suffix=".ps1",
        dir=directorio_temporal,
    )
    ruta_script = Path(nombre_script)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8-sig") as script:
            script.write(contenido)
        subprocess.Popen(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(ruta_script),
            ],
            close_fds=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except Exception:
        ruta_script.unlink(missing_ok=True)
        raise

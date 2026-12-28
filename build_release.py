"""Construye COLIBRIAPP y genera su instalador de Windows."""

from importlib.util import find_spec
import os
from pathlib import Path
import shutil
import subprocess
import sys

from packaging.version import Version

from comun.version import __version__

RAIZ_PROYECTO = Path(__file__).resolve().parent


def encontrar_iscc() -> Path | None:
    """Localiza el compilador de Inno Setup en PATH, entorno o rutas habituales.

    Returns:
        Ruta a ``ISCC.exe``, o ``None`` si no está instalado.
    """
    ruta_configurada = os.environ.get("ISCC_PATH")
    candidatos: list[Path] = [Path(ruta_configurada)] if ruta_configurada else []

    for ejecutable in ("ISCC.exe", "ISCC"):
        ruta_path = shutil.which(ejecutable)
        if ruta_path:
            candidatos.append(Path(ruta_path))

    for variable in ("ProgramFiles(x86)", "ProgramFiles"):
        carpeta_programas = os.environ.get(variable)
        if carpeta_programas:
            base = Path(carpeta_programas)
            candidatos.append(base / "Inno Setup 7" / "ISCC.exe")
            candidatos.append(base / "Inno Setup 6" / "ISCC.exe")

    return next((ruta for ruta in candidatos if ruta.is_file()), None)


def main() -> int:
    """Compila la aplicación y genera el instalador versionado.

    Returns:
        Código de salida cero cuando ambos procesos finalizan correctamente.

    Raises:
        RuntimeError: Si falta PyInstaller, ``ColibriApp.spec`` o Inno Setup.
        packaging.version.InvalidVersion: Si ``__version__`` no es válida.
        subprocess.CalledProcessError: Si falla PyInstaller o ``ISCC.exe``.
    """
    Version(__version__)

    if find_spec("PyInstaller") is None:
        raise RuntimeError(
            "Falta PyInstaller. Instálalo con: python -m pip install pyinstaller"
        )

    iscc = encontrar_iscc()
    if iscc is None:
        raise RuntimeError(
            "No se encontró ISCC.exe. Instala Inno Setup 7.1.1 (o 6) o define ISCC_PATH."
        )

    spec_path = RAIZ_PROYECTO / "ColibriApp.spec"
    if not spec_path.is_file():
        raise RuntimeError(f"No se encontró el archivo de especificación: {spec_path}")

    subprocess.run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--clean",
            str(spec_path),
        ],
        cwd=RAIZ_PROYECTO,
        check=True,
    )

    carpeta_instalador = RAIZ_PROYECTO / "dist" / "installer"
    carpeta_instalador.mkdir(parents=True, exist_ok=True)

    subprocess.run(
        [
            str(iscc),
            f"/DAppVersion={__version__}",
            str(RAIZ_PROYECTO / "installer.iss"),
        ],
        cwd=RAIZ_PROYECTO,
        check=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
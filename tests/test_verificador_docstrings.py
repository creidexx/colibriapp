"""Prueba el verificador automatizado de cobertura documental."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from auditorias.verificar_docstrings import calcular_resultado


class VerificadorDocstringsTests(unittest.TestCase):
    """Comprueba el resultado compacto y el código de salida del verificador."""

    def test_verificador_informa_cero_pendientes(self) -> None:
        """Exige que el verificador reconozca todos los docstrings vigentes."""
        raiz = Path(__file__).resolve().parent.parent
        proceso = subprocess.run(
            [
                sys.executable,
                str(raiz / "auditorias" / "verificar_docstrings.py"),
                "--json",
            ],
            cwd=raiz,
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(proceso.returncode, 0, proceso.stderr)
        resultado = json.loads(proceso.stdout)
        self.assertEqual(resultado["pendientes"], [])
        self.assertEqual(
            resultado["modulos"],
            resultado["modulos_con_docstring"],
        )
        self.assertEqual(
            resultado["definiciones"],
            resultado["documentadas"],
        )

    def test_verificador_incluye_modulos_python_de_la_raiz(self) -> None:
        """Incluye módulos raíz en la cobertura y detecta sus definiciones."""
        with tempfile.TemporaryDirectory() as directorio:
            raiz = Path(directorio)
            (raiz / "main.py").write_text(
                '"""Punto de entrada."""\n\n'
                'def iniciar():\n    """Inicia la aplicación."""\n'
                "    return None\n",
                encoding="utf-8",
            )

            resultado = calcular_resultado(raiz)

        capa_raiz = next(capa for capa in resultado["capas"] if capa["capa"] == "raiz")
        self.assertEqual(capa_raiz["modulos"], 1)
        self.assertEqual(capa_raiz["modulos_con_docstring"], 1)
        self.assertEqual(capa_raiz["definiciones"], 1)
        self.assertEqual(capa_raiz["documentadas"], 1)


if __name__ == "__main__":
    unittest.main()

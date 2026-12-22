"""Prueba el verificador automatizado de cobertura documental."""

import json
import subprocess
import sys
import unittest
from pathlib import Path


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


if __name__ == "__main__":
    unittest.main()

"""Verifica cobertura de docstrings en las capas auditables de COLIBRIAPP."""

import argparse
import ast
import json
import sys
from pathlib import Path


RAICES = (
    "comun",
    "consistencia",
    "cruds",
    "services",
    "controllers",
    "views",
    "tests",
)
DOCSTRINGS_GENERICOS = {
    "",
    "...",
    "docstring",
    "pendiente",
    "por completar",
    "todo",
    "pass",
}


def leer_docstring(
    nodo: ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef,
) -> str | None:
    """Obtiene el docstring limpio de un nodo AST."""
    return ast.get_docstring(nodo, clean=True)


def es_docstring_util(
    nodo: ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef,
) -> bool:
    """Indica si el nodo tiene docstring significativo."""
    texto = leer_docstring(nodo)
    if texto is None:
        return False
    return texto.strip().lower().rstrip(".") not in DOCSTRINGS_GENERICOS


def inspeccionar_raiz(raiz: Path) -> dict:
    """Cuenta módulos y definiciones con docstrings útiles por capa."""
    modulos = 0
    modulos_con_docstring = 0
    definiciones = 0
    documentadas = 0
    pendientes = []

    for ruta in sorted(raiz.glob("*.py")):
        modulos += 1
        fuente = ruta.read_text(encoding="utf-8-sig")
        modulo = ast.parse(fuente, filename=str(ruta))

        if es_docstring_util(modulo):
            modulos_con_docstring += 1
        else:
            pendientes.append(f"{ruta.as_posix()}:<module>")

        for nodo in ast.walk(modulo):
            if not isinstance(nodo, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            definiciones += 1
            if es_docstring_util(nodo):
                documentadas += 1
            else:
                pendientes.append(f"{ruta.as_posix()}:{nodo.lineno}:{nodo.name}")

    return {
        "capa": raiz.name,
        "modulos": modulos,
        "modulos_con_docstring": modulos_con_docstring,
        "definiciones": definiciones,
        "documentadas": documentadas,
        "pendientes": pendientes,
    }


def calcular_resultado(base: Path) -> dict:
    """Recopila el resultado completo de todas las capas."""
    capas = [inspeccionar_raiz(base / nombre) for nombre in RAICES]
    return {
        "capa": "TOTAL",
        "modulos": sum(capa["modulos"] for capa in capas),
        "modulos_con_docstring": sum(capa["modulos_con_docstring"] for capa in capas),
        "definiciones": sum(capa["definiciones"] for capa in capas),
        "documentadas": sum(capa["documentadas"] for capa in capas),
        "pendientes": [
            pendiente
            for capa in capas
            for pendiente in capa["pendientes"]
        ],
        "capas": capas,
    }


def imprimir_texto(resultado: dict) -> None:
    """Imprime una tabla compacta y una lista breve de pendientes."""
    print("capa | modulos | modulos_doc | definiciones | documentadas | pendientes")
    for capa in resultado["capas"] + [resultado]:
        pendientes = len(capa["pendientes"]) if capa["capa"] == "TOTAL" else len(capa["pendientes"])
        print(
            f"{capa['capa']} | {capa['modulos']} | "
            f"{capa['modulos_con_docstring']} | {capa['definiciones']} | "
            f"{capa['documentadas']} | {pendientes}"
        )

    if resultado["pendientes"]:
        print("Pendientes:")
        for pendiente in resultado["pendientes"]:
            print(f"- {pendiente}")


def main() -> int:
    """Ejecuta la auditoría desde la raíz del repositorio."""
    parser = argparse.ArgumentParser(
        description="Verifica docstrings presentes y significativos.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Imprime el resultado estructurado en JSON.",
    )
    args = parser.parse_args()

    base = Path(__file__).resolve().parent.parent
    resultado = calcular_resultado(base)

    if args.json:
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
    else:
        imprimir_texto(resultado)

    return 1 if resultado["pendientes"] else 0


if __name__ == "__main__":
    sys.exit(main())

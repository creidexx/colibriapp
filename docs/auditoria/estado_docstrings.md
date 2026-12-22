# Estado de docstrings

## Estado actual

La medición se obtiene con
`python auditorias/verificar_docstrings.py`. El alcance incluye módulos,
clases, funciones y métodos privados dentro de `consistencia/`, `cruds/`,
`services/`, `controllers/`, `views/`, `tests/` y `comun/`, además de cada
módulo `*.py` en la raíz del repositorio.

Medición inicial mantenida para referencia histórica eliminada: esta página
reporta únicamente el estado vigente.

| Capa | Módulos | Módulos con docstring | Clases, funciones y métodos | Con docstring | Pendientes |
|---|---:|---:|---:|---:|---:|
| `comun/` | 6 | 6 | 26 | 26 | 0 |
| `consistencia/` | 3 | 3 | 21 | 21 | 0 |
| `cruds/` | 9 | 9 | 55 | 55 | 0 |
| `services/` | 9 | 9 | 86 | 86 | 0 |
| `controllers/` | 8 | 8 | 74 | 74 | 0 |
| `views/` | 17 | 17 | 136 | 136 | 0 |
| `tests/` | 9 | 9 | 84 | 84 | 0 |
| `raiz` | 1 | 1 | 0 | 0 | 0 |
| **Total** | **62** | **62** | **482** | **482** | **0** |

Los 62 módulos y las 482 clases, funciones y métodos del alcance tienen
docstrings presentes.

## Mantenimiento de la cobertura

1. Al añadir una clase, función o método, agregar su docstring en el mismo
   cambio y mantener el estilo español Google.
2. Al modificar una función, revisar que `Args`, `Returns` y `Raises` sigan
   describiendo su firma y comportamiento real.
3. Al modificar el alcance o agregar módulos al proyecto, actualizar esta tabla
   y todas las páginas de auditoría afectadas.
4. Ejecutar el verificador antes de cerrar el cambio. El comando falla si
   encuentra módulos o definiciones sin docstring y puede generar JSON con
   `python auditorias/verificar_docstrings.py --json`.
5. No contar como completa una definición cuyo docstring esté vacío, genérico
   o ya no describa el comportamiento vigente.

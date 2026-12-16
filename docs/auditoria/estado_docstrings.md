# Estado de docstrings

## Criterio y alcance

Inventario estático de los archivos `*.py` directamente dentro de
`consistencia/`, `cruds/`, `services/`, `controllers/`, `views/` y `tests/`.
Cuenta cada clase, función y método, incluidos los privados, que tenga un nodo
AST de definición; la cobertura significa únicamente que existe un docstring,
no que ya cumpla el estándar Google ni que su contenido se haya auditado.
Los conteos de módulos incluyen los `__init__.py`.

## Línea base observada

Medición inicial previa al primer lote de docstrings:

| Capa | Módulos | Módulos con docstring | Clases, funciones y métodos | Con docstring | Pendientes |
|---|---:|---:|---:|---:|---:|
| `consistencia/` | 3 | 0 | 21 | 2 | 19 |
| `cruds/` | 9 | 0 | 55 | 1 | 54 |
| `services/` | 9 | 0 | 85 | 12 | 73 |
| `controllers/` | 8 | 0 | 74 | 0 | 74 |
| `views/` | 17 | 0 | 136 | 0 | 136 |
| `tests/` | 6 | 0 | 65 | 0 | 65 |
| **Total** | **52** | **0** | **436** | **15** | **421** |

El primer lote de esta iniciativa documentó `consistencia/database.py`,
`consistencia/models.py` y `consistencia/__init__.py`: las 21 definiciones
contabilizadas de `consistencia/` ya tienen docstring y sus tres módulos tienen
docstring de módulo. En el total del inventario, quedan 402 definiciones sin
docstring (436 en total; 34 con docstring).

## Prioridad de continuación

1. Servicios que ejecutan operaciones multi-entidad: compras, devoluciones,
   ventas, inventario, catálogo y búsqueda.
2. CRUDs llamados por esos servicios; documentar con precisión quién gestiona
   `commit` y `rollback` y cuándo se usa `db_session`.
3. Controladores y serializadores; precisar tipos de retorno reales.
4. Clases y callbacks de las vistas que conectan los flujos prioritarios.
5. Pruebas: documentar fixtures y aislamiento sin duplicar la descripción de
   cada aserción.

Al cerrar cada lote, volver a contar el alcance descrito arriba y reemplazar
esta línea base con una fecha/resultado actualizado. No marcar una definición
como completa por tener un docstring vacío o genérico.

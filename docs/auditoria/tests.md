# Auditoría: pruebas

## Inventario modular

- `tests/test_atributos_dinamicos.py`: inferencia, atributos JSON, búsqueda y
  operaciones de configuración.
- `tests/test_busquedas.py`: búsquedas de clientes, productos y proveedores.
- `tests/test_contact_crud.py`: CRUD y comportamiento de contactos.
- `tests/test_contact_schema.py`: restricciones de esquema de clientes.
- `tests/test_inventario_fixture.py`: validación de los fixtures de inventario.
- `tests/test_normalizacion.py`: validadores compartidos de datos.
- `tests/test_producto_schemas.py`: campos requeridos, tipos y semántica de parches.
- `tests/test_operaciones.py`: flujos de producto, compras, ventas, devoluciones,
  movimientos e inventario.
- `tests/test_verificador_docstrings.py`: cobertura de documentación.

## Límites de aislamiento

- La suite usa `unittest`. Las pruebas de persistencia deben crear sus propios
  motores SQLite en memoria y sesiones, nunca conectarse a `bd/mi_bd.db`.
- `test_operaciones.py` crea explícitamente `sqlite:///:memory:`, crea el
  esquema en ese motor y cierra sesión y motor en `tearDown`.
- Al añadir una prueba transaccional, comprobar tanto el error propagado como
  que no queden escrituras parciales en la sesión aislada.
- Los CSV/XLSX de `tests/fixtures/` son datos de prueba; no son la base de datos
  activa de la aplicación.

## Comando de validación

Desde la raíz del proyecto:

```powershell
python -m unittest discover -s tests -v
```

Las 83 clases, funciones y métodos de los nueve módulos de pruebas tienen
docstring. Las pruebas describen su propósito de comportamiento sin duplicar
cada aserción. Al incorporar fixtures o helpers reutilizables, documentar su
aislamiento, datos y alcance sin modificar su semántica.

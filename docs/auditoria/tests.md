# Auditoría: pruebas

## Inventario modular

- `tests/test_atributos_dinamicos.py`: inferencia, atributos JSON, búsqueda y
  operaciones de configuración.
- `tests/test_busquedas.py`: búsquedas de clientes, productos y proveedores.
- `tests/test_contact_crud.py`: CRUD y comportamiento de contactos.
- `tests/test_contact_schema.py`: restricciones de esquema de clientes.
- `tests/test_inventario_fixture.py`: validación de los fixtures de inventario.
- `tests/test_operaciones.py`: flujos de producto, compras, ventas, devoluciones,
  movimientos e inventario.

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

La medición inicial encontró 65 definiciones sin docstring en seis módulos de
pruebas. Añadir documentación a una fixture o helper reutilizable cuando aporte
contexto, sin documentar cada aserción con texto redundante.

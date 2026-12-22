# Auditoría: capa CRUD

## Inventario modular

| Archivo | Alcance indicado por sus operaciones |
|---|---|
| `cruds/crud_asesor.py` | Crear, listar, obtener, editar y eliminar asesores. |
| `cruds/crud_categoria.py` | CRUD de categorías y configuraciones de atributos. |
| `cruds/crud_cliente.py` | CRUD de clientes. |
| `cruds/crud_compras.py` | Crear cabeceras y detalles de compra. |
| `cruds/crud_producto.py` | CRUD de productos; recibe DTOs validados y consulta atributos JSON. |
| `cruds/crud_proveedor.py` | CRUD de proveedores. |
| `cruds/crud_stock.py` | Crear y consultar movimientos de inventario. |
| `cruds/crud_ventas.py` | Crear, listar y mantener ventas y detalles. |

La tabla refleja los nombres de funciones localizados en los módulos; no
reemplaza la revisión del SQLAlchemy query, restricciones o transacción de cada
función.

## Límites al inspeccionar

- Mantener aquí las consultas y escrituras SQLAlchemy; la vista no debe acceder
  directamente a sesiones ni modelos.
- Seguir el comportamiento de `_get_db` y verificar la firma concreta antes de
  pasar `db_session`: la inyección no debe darse por supuesta para todos los
  CRUDs.
- Revisar si cada escritura hace `flush`, `commit` o delega la confirmación al
  servicio. No describir atomicidad sin verificar todos los CRUDs usados en el
  flujo.
- La capa no debe reintroducir lotes físicos o cálculo FIFO. Compras registran
  detalles con referencia de campaña según el esquema vigente.

## Estado documental

Las 55 clases, funciones y métodos de estos módulos tienen docstring. La
documentación identifica parámetros, resultados y excepciones reales, además
de los casos en que `db_session` sustituye la sesión compartida o la operación
se delega a un servicio para su transacción. Al cambiar un CRUD, actualizar
ejemplos y contratos cuando cambien `flush`, `commit`, `rollback` o validaciones.

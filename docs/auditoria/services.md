# Auditoría: capa de servicios

## Inventario modular

| Archivo | Símbolos de dominio observados |
|---|---|
| `services/busqueda_services.py` | Inferencia de categoría, filtros por atributos, serialización y búsqueda inteligente. |
| `services/categoria_services.py` | Normalización de clave, tipos enumerados y operaciones de categoría/atributos. |
| `services/cliente_services.py` | Validación, serialización, CRUD, búsqueda e historial de compras de clientes. |
| `services/compra_services.py` | Registro/listado/consulta de compras, devoluciones y costo de adquisición. |
| `services/producto_services.py` | Adaptación, CRUD, búsqueda y serialización de productos. |
| `services/proveedor_services.py` | Proveedores, asesores, búsqueda y serialización. |
| `services/stock_services.py` | Consulta de inventario y movimientos; entradas/salidas extra. |
| `services/venta_services.py` | Ventas, devoluciones, historial por producto y anulación. |

## Flujos relevantes observados

- `registrar_compra` admite modo de costo `ponderado` o `ultimo`, acepta un
  proveedor o nombre libre, y procesa artículos con cantidad, costo y código
  opcional de campaña. Su docstring describe el aumento de stock unificado, la
  actualización de costo y el registro en Kardex dentro de una operación
  atómica.
- `registrar_venta` valida la lista de artículos, cliente opcional, producto,
  cantidades y stock; su docstring describe el descuento de stock, el Kardex y
  el rollback ante fallos.
- Las pruebas de `test_operaciones.py` ejercitan rollback ante fallos en compra,
  venta y devoluciones, además de límites de stock y unidades devueltas.
- Los servicios de compra y venta usan `ValueError` en las validaciones leídas.
  No se confirmó una jerarquía `ErrorColibri` en estos flujos; no documentarla
  como existente sin encontrarla en código.

## Límites al modificar

- Validación y reglas de negocio van en servicios; las escrituras relacionadas
  con stock/costo/Kardex deben conservar la atomicidad ya probada.
- Mantener el stock maestro unificado y los códigos temporales en el detalle de
  compra; no agregar lotes físicos ni FIFO.
- Documentar el contrato real de `db_session`, valores opcionales, normalización
  y excepciones efectivamente lanzadas.
- Para cambios en inferencia o búsqueda, consultar `test_atributos_dinamicos.py`
  y `test_busquedas.py`; para compras/ventas/inventario, consultar
  `test_operaciones.py`.

## Estado documental

Las 85 clases, funciones y métodos contabilizados en esta capa tienen
docstring. Los comentarios deben seguir describiendo reglas de negocio,
validaciones, efectos transaccionales, sesiones inyectables y excepciones
reales. Al modificar un flujo, completar o corregir `Args`, `Returns` y
`Raises`; no registrar excepciones que el código no lance.

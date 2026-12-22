# Auditoría: capa de controladores

## Inventario modular

| Archivo | Controlador |
|---|---|
| `controllers/categoria_controller.py` | `CategoriaController`, incluye serializadores de categorías y atributos. |
| `controllers/clientes_controller.py` | `ClienteController`. |
| `controllers/compra_controller.py` | `CompraController`. |
| `controllers/producto_controller.py` | `ProductoController`, incluye búsqueda e inferencia. |
| `controllers/proveedor_controller.py` | `ProveedorController`, incluye asesores. |
| `controllers/stock_controller.py` | `StockController`. |
| `controllers/venta_controller.py` | `VentaController`. |

Los nombres se obtuvieron del código actual. Para modificar un endpoint o
acción, inspeccionar el método del controlador junto con el servicio invocado y
la vista llamante; verificar el tipo de retorno en la implementación antes de
documentarlo como DTO/diccionario plano.

## Límites al modificar

- Adaptar acciones y argumentos de UI a servicios; no trasladar consultas SQL o
  reglas de dominio a controladores.
- Conservar la inyección opcional de `db_session` solo donde ya esté soportada.
- Hacer visibles los errores de dominio y no sustituirlos por valores de éxito
  por defecto.

## Estado documental

Los 74 métodos y clases contabilizados en esta capa tienen docstring. Los
comentarios describen los adaptadores, parámetros, resultados serializados y
sesiones opcionales. Al modificar un controlador, conservar contrato y
documentación sincronizados con el servicio real que invoca.

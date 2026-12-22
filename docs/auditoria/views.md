# Auditoría: capa de vistas

## Inventario modular

| Archivo | Vista / ventana |
|---|---|
| `views/bienvenida_view.py` | `BienvenidaView`. |
| `views/busqueda_inteligente_view.py` | `BusquedaInteligenteView`. |
| `views/categorias_config_view.py` | `CategoriasConfigView`. |
| `views/clientes_view.py` | `ClientesView`. |
| `views/compras_historial_window.py` | `ComprasHistorialView`. |
| `views/compras_view.py` | `ComprasView`. |
| `views/control_economico_view.py` | `ControlEconomicoView`. |
| `views/entradas_extra_view.py` | `EntradasExtraView`. |
| `views/main_view.py` | `MainView` y navegación. |
| `views/productos_view.py` | `ProductosView`. |
| `views/proveedores_view.py` | `ProveedoresView`. |
| `views/stock_detalle_window.py` | `StockDetalleWindow`. |
| `views/stock_movimientos_window.py` | `StockMovimientosWindow`. |
| `views/stock_view.py` | `StockView`. |
| `views/ventas_historial_window.py` | `VentasHistorialView`. |
| `views/ventas_view.py` | `VentasView`. |

## Límites al modificar

- Las vistas capturan entradas, presentan resultados y llaman a controladores;
  mantener SQLAlchemy, consultas ORM y reglas de negocio fuera de esta capa.
- Documentar callbacks clave con el evento que atienden, estado que actualizan y
  controlador invocado. No llenar docstrings con detalles visuales obvios.
- Mantener diferenciadas la consulta de productos y la operación de cobro.

## Estado documental

Las 136 clases, funciones y métodos contabilizados en esta capa tienen
docstring. Los comentarios describen responsabilidades relevantes, callbacks,
estado actualizado y controladores utilizados sin repetir detalles visuales
obvios. Al cambiar un flujo, mantener sincronizada la documentación con los
eventos y contratos que realmente consume.

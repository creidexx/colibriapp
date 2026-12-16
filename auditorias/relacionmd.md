# Diagrama Entidad-Relación Actual — COLIBRIAPP (`base de datos.pdf`)

> **Propósito de este archivo:** Documentar el estado actual del diagrama ER exportado desde la herramienta de modelado (`base de datos.pdf`) para que el agente revise tablas, columnas y relaciones, detecte discrepancias frente a las reglas vigentes de **COLIBRIAPP** y sepa qué ajustar o depurar al modificar la base de datos.

---

## 1. Mapa Visual de Entidades y Relaciones (Estado Actual en el Diagrama)

```text
+---------------------------+
|    devoluciones_compra    |
+---------------------------+
| id                        |
| compra_id                 |
| fecha                     |
| tipo_compensacion       |
| referencia_compensacion   |
| monto_compensado          |
| observaciones             |
+---------------------------+
      │               │
      │ (línea)       │ (línea)
      ▼               ▼
+---------------------------+         +---------------------------+
|   movimientos_inventario  |         |     devoluciones_venta    |
+---------------------------+         +---------------------------+
| id                        |         | id                        |
| producto_id               |         | venta_id                  |
| tipo                      |         | fecha                     |
| cantidad                  |         | metodo_reembolso          |
| costo_unitario            |         | total_reembolsado         |
| motivo                    |         | observaciones             |
| stock_anterior            |         +---------------------------+
| stock_nuevo               |                       │
| referencia_origen         |                       │ (línea)
| id_detalle_compra         |                       ▼
| id_detalle_venta          |         +---------------------------+
| fecha                     |         |          compras          |
+---------------------------+         +---------------------------+
      ▲               ▲               | fecha                     |
      │               │               | id_proveedor              |
      │ (líneas)      │ (líneas)      | proveedor_nombre          |
      │               │               | referencia_campana        |
+---------------------------+         | total_pagado              |
|      detalle_compras      |         | observaciones             |
+---------------------------+         +---------------------------+
| id                        |                       ▲
| id_compra                 |                       │ (línea)
| id_producto               |                       │
| codigo_campana_proveedor  |         +---------------------------+
| cantidad_comprada         |         |        proveedores        |
| costo_unitario            |         +---------------------------+
| subtotal                  |         | id                        |
+---------------------------+         | nombre                    |
      ▲               ▲               | detalle_empresa           |
      │               │               +---------------------------+
      │ (líneas)      │ (líneas)                    ▲
      │               │                               │ (1:N en modelo/vista)
+---------------------------+         +---------------------------+
|         productos         |         |          asesores         |
+---------------------------+         +---------------------------+
| id                        |         | id                        |
| categoria_id              |         | id_proveedor              |
| nombre                    |         | nombre                    |
| marca                     |         | telefono                  |
| codigo_barras             |         | cargo_o_zona              |
| costo_actual              |         | notas                     |
| precio_venta              |         | activo                    |
| stock_actual              |         +---------------------------+
| stock_minimo              |
| atributos_json            |
| activo                    |
+---------------------------+
      ▲               ▲
      │               │ (líneas)
      │               ▼
      │         +---------------------------+
      │         |         categorias        |
      │         +---------------------------+
      │         | id                        |
      │         | nombre                    |
      │         | descripcion               |
      │         +---------------------------+
      │                       ▲
      │                       │ (línea)
      │                       ▼
      │         +---------------------------+
      └─────────|      atributos_config     |
                +---------------------------+
                | id                        |
                | categoria_id              |
                | nombre_atributo           |
                | etiqueta_amigable         |
                | tipo_dato                 |
                | opciones_json             |
                +---------------------------+

+---------------------------+         +---------------------------+
|          ventas           |         |          clientes         |
+---------------------------+         +---------------------------+
| id                        |         | id                        |
| fecha                     |◇───────| nombre                    |
| cliente_id                |         | telefono                  |
| metodo_pago               |         +---------------------------+
| total                     |
| anulada                  |
| estado                    |
+---------------------------+
# COLIBRIAPP

**COLIBRIAPP** es un sistema ERP/POS en Python diseñado para la gestión operativa de una tienda de perfumería y productos complementarios (cremas, lociones, geles, sets de regalo, velas aromáticas, aceites y artículos afines).

El proyecto se encuentra en desarrollo activo sobre una base ya construida: utiliza **Tkinter** como interfaz actual y laboratorio de usabilidad (UX) para el mostrador, con persistencia mediante **SQLAlchemy** y **SQLite**, manteniendo el núcleo desacoplado para facilitar una futura evolución hacia **FastAPI** y **Docker**.

---

## Arquitectura del proyecto

El código está organizado por responsabilidades en capas para mantener claridad, mantenibilidad y desacoplamiento:

- `main.py`: punto de entrada de la aplicación, encargado de inicializar la base de datos e instanciar `views.main_view.MainView`.
- `consistencia/`: configuración de conexión, motor SQLAlchemy, `Base`, sesiones, modelos ORM (`models.py`) y migraciones idempotentes (`migrations.py`).
- `cruds/`: operaciones de acceso y persistencia sobre los modelos ORM (`crear_*`, `listar_*`, `obtener_*`, `editar_*`, `eliminar_*`).
- `services/`: validaciones y normalización de datos, reglas de negocio, excepciones de dominio, algoritmos (inferencia de categoría y búsqueda inteligente con *fallback*) y transacciones atómicas (`commit` / `rollback`).
- `controllers/`: adaptan acciones de la interfaz hacia los servicios y retornan estructuras limpias y serializadas (como diccionarios) hacia las vistas.
- `views/`: ventanas, frames, modales y widgets Tkinter enfocadas en presentación, captura de eventos y navegación. No deben contener consultas SQL ni lógica de negocio[cite: 40, 43].
- `comun/`: esquemas, enumeraciones, validadores compartidos y utilidades transversales del proyecto.
- `tests/`: suite de pruebas con `unittest` ejecutada sobre bases SQLite en memoria (`sqlite:///:memory:`) con sesiones aisladas.

---

## Reglas de dominio vigentes

- **Catálogo dinámico y atributos en JSON:** las categorías (`Categoria`) pueden definir atributos configurables (`AtributoConfig`) con clave técnica, etiqueta amigable, tipo de dato y opciones cuando corresponda, almacenando los valores específicos del producto en `Producto.atributos_json`.
- **Inferencia y búsqueda inteligente:** al crear o editar productos se puede inferir o sugerir categoría por palabras clave del nombre. La búsqueda aplica filtros según los atributos configurados de la categoría y, si no hay coincidencia exacta, recurre a un *fallback* de "parecidos" priorizando disponibilidad de stock y coincidencias parciales dentro de la categoría.
- **Inventario unificado y Kardex (sin lotes ni FIFO):** no se maneja inventario por lotes físicos ni descuentos FIFO. El stock y el costo viven en el producto (`stock_actual` y `costo_actual`), y cada entrada, salida, venta, anulación o ajuste queda trazado en `movimientos_inventario`.
- **Compras rápidas y campañas:** las compras registran cabecera (incluyendo proveedor/revista y referencia de campaña) y detalle (con `codigo_campana_proveedor` para cotejar revista frente a factura sin contaminar el catálogo maestro), actualizando de forma atómica el stock, el costo y el Kardex.
- **Ventas / POS y estados:** las ventas validan disponibilidad de stock, operan con transacciones atómicas (`commit` o `rollback`) y manejan estados explícitos (como `COMPLETADA` y `ANULADA` con reintegro de stock y movimiento correspondiente. En el POS se separa la consulta rápida del carrito activo para reducir errores de cobro.
- **Clientes, proveedores y asesores:** en `clientes` y `asesores`, `nombre` y `telefono` son obligatorios y no se utiliza `email`. Los proveedores registran su nombre y detalle opcional de empresa, y se vinculan `1:N` con asesores (`id_proveedor`, `nombre`, `telefono`, `cargo_o_zona`, `notas`, `activo`). El historial de compras del cliente se consulta a partir de sus ventas registradas.

---

## Base de datos y pruebas

- La base de datos local es un archivo generado en ejecución (`bd/mi_bd.db` o la ruta configurada mediante `COLIBRIAPP_DATABASE_URL`); no debe editarse manualmente ni usarse como base para las pruebas automatizadas.
- Los cambios en tablas existentes deben contemplar migraciones idempotentes en `consistencia/migrations.py` para poder ejecutarse repetidamente sin perder datos.
- Las pruebas unitarias deben usar `sqlite:///:memory:` y sesiones aisladas para garantizar repetibilidad y limpieza entre casos

---

## Ejecución y comprobaciones

Ejecutar la suite de pruebas desde la raíz del proyecto:

```bash
python -m unittest discover -s tests -v
```

Iniciar la aplicación de escritorio (y probar flujos interactivamente como usuario):

```bash
python main.py
```

Si el entorno no dispone de interfaz gráfica (por ejemplo, ejecución headless o CI), indica claramente que no se pudo abrir la ventana Tkinter en lugar de reportarlo como exitoso.

---

## Módulos y funcionalidades planificadas a futuro

Además del núcleo actual, quedan contempladas para etapas posteriores funcionalidades como apartados y abonos, gestión de campañas/catálogos con vigencias, caja/arqueo diario, cuentas por cobrar/pagar, avances/préstamos y análisis económico (márgenes, rotación de inventario y ventas por categoría o periodo).
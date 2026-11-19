# Instrucciones de Copilot para COLIBRIAPP

## Contexto del proyecto

COLIBRIAPP es una aplicación de escritorio en Python para gestionar clientes, proveedores, productos, compras, ventas/POS e inventario de una perfumería. La interfaz usa Tkinter, la persistencia usa SQLAlchemy y la base de datos local es SQLite.

La aplicación se inicia desde `main.py`, que crea `views.main_view.MainView`. La configuración de la base de datos y la inicialización del esquema están en `consistencia/database.py`.

## Estructura y límites entre capas

- `views/`: ventanas y frames Tkinter. Presentan datos, recogen entradas y conectan eventos con controladores; no deben contener consultas SQL ni reglas de negocio.
- `controllers/`: adaptan las acciones de la interfaz a los servicios.
- `services/`: validan entradas y coordinan reglas de negocio y operaciones CRUD.
- `cruds/`: consultas y escrituras SQLAlchemy.
- `consistencia/models.py`: modelos ORM y relaciones.
- `consistencia/migrations.py`: migraciones de compatibilidad para bases de datos existentes.
- `consistencia/database.py`: motor SQLite, fábrica de sesiones, creación inicial de tablas y ejecución de migraciones.
- `tests/`: pruebas `unittest` de servicios, operaciones de inventario y migraciones.

Mantén esta separación al añadir funcionalidad. Sigue el estilo procedural y los nombres en español ya usados (`crear_*`, `listar_*`, `obtener_*`, `editar_*`, `eliminar_*`); no introduzcas capas, dependencias o patrones nuevos sin una necesidad concreta.

## Reglas de dominio importantes

- Una compra pertenece a un proveedor y solo puede incluir productos de ese proveedor. Registrar la compra también crea los detalles de compra y las entradas de inventario correspondientes.
- El stock se calcula a partir de `Entrada.cantidad_restante`; no mantengas un contador de stock paralelo.
- Las ventas descuentan lotes en orden FIFO por fecha e ID. Una venta sin stock suficiente debe fallar y revertir toda la operación.
- Las entradas y salidas manuales se registran como movimientos de inventario con tipo y motivo; las salidas/mermas descuentan los lotes en orden FIFO y no deben registrarse como ventas.
- Clientes y proveedores pueden tener datos de contacto opcionales; conserva correo electrónico en altas, ediciones, listados y búsquedas.
- Conserva las validaciones de los servicios y los mensajes de error que consume la interfaz. No ocultes errores con valores por defecto o respuestas que aparenten éxito.

Al tocar compras, ventas o inventario, revisa las reglas existentes en `services/` y `cruds/` y cubre los cambios con pruebas de regresión.

## Base de datos y migraciones

- La base persistente de desarrollo es `bd/mi_bd.db`. Es estado generado/local: no la edites manualmente ni la incluyas como parte de un cambio normal.
- `Base.metadata.create_all(engine)` crea tablas nuevas, pero no actualiza tablas que ya existen. Si cambias un modelo y la aplicación debe funcionar con bases existentes, implementa la migración correspondiente en `consistencia/migrations.py`.
- Las migraciones deben poder ejecutarse más de una vez sin duplicar cambios ni perder datos. Añade pruebas que comprueben tanto la estructura final como la conservación de datos existentes.
- La aplicación usa una sesión compartida (`consistencia.database.session`). Algunos flujos de compra, venta e inventario aceptan `db_session` para inyectar una sesión; conserva ese patrón donde ya exista y no presupongas que todos los CRUD lo admiten.
- En las pruebas, usa bases SQLite en memoria y sesiones aisladas. No conectes pruebas a `bd/mi_bd.db`.

## Convenciones de implementación

- Antes de modificar un flujo, inspecciona el servicio, el CRUD, el controlador y la vista implicados; cambia solo las capas necesarias.
- Conserva el comportamiento y las convenciones existentes. Mantén las vistas centradas en la presentación y usa los controladores/servicios para acceder a la lógica de negocio.
- Para operaciones que escriben varias entidades, conserva la atomicidad: confirma solo cuando la operación completa sea válida y revierte la sesión si falla.
- Valida datos externos (incluidos los valores de widgets) en la capa de servicio o en la capa que ya realiza esa validación. Usa excepciones claras y coherentes con el estilo existente.
- Si agregas una vista o ventana, intégrala en la navegación de `views/main_view.py` y reutiliza los controladores del dominio.
- Actualiza las pruebas y la documentación directamente relacionadas con el comportamiento cambiado. Evita cambios ajenos al objetivo.

## Comprobaciones

No hay un manifiesto de dependencias ni una configuración formal de build o lint en el repositorio. Usa el entorno Python ya configurado y no instales dependencias ni agregues tooling salvo que el cambio lo requiera.

Prueba recomendada para cambios de comportamiento:

```bash
python -m unittest discover -s tests -v
```

La aplicación puede iniciarse desde la raíz con:

```bash
python main.py
```

Esto abre una ventana Tkinter, por lo que no es una comprobación apropiada para entornos sin interfaz gráfica. Si una comprobación no puede ejecutarse, indica claramente el motivo; no la presentes como exitosa.

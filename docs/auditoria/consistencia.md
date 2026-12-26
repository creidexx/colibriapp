# Auditoría: consistencia y persistencia

## Archivos

- `consistencia/database.py`: URL, motor SQLAlchemy, `Base`, fábrica de sesiones,
  sesión compartida e inicialización del esquema.
- `consistencia/models.py`: tipo JSON y modelos ORM.
- `consistencia/__init__.py`: paquete de persistencia.

## Hechos comprobados

- `COLIBRIAPP_DATABASE_URL` configura el motor; el valor por defecto es
  `mi_bd.db` bajo `%LOCALAPPDATA%\ColibriApp\bd` en Windows, con fallback a
  `~/.colibriapp/bd`. Si no hay URL personalizada y se encuentra una base
  anterior en `bd/mi_bd.db`, el primer arranque la copia con SQLite backup; el
  archivo original se conserva y un archivo de destino existente no se pisa.
  La configuración de conexión agrega `check_same_thread=False` para URLs SQLite.
- `SessionLocal` construye la sesión compartida `session`. Los servicios/CRUDs
  pueden resolver esa sesión o recibir `db_session`; verificar cada firma
  antes de asumir que admite inyección.
- `inicializar_base_datos` importa los modelos para registrarlos en metadata y
  ejecuta `Base.metadata.create_all`; el punto de entrada en `main.py` la llama
  antes de instanciar `MainView`. `create_all` crea tablas nuevas, pero no migra
  cambios de columnas, índices o restricciones sobre tablas existentes.
- `JSONEncodedDict` guarda `None` como `"{}"`, conserva valores de tipo `str`,
  serializa otros valores con `json.dumps` y decodifica el texto al leerlo.
  Los valores leídos vacíos se convierten en `{}`.
- Modelos definidos: `Categoria`, `AtributoConfig`, `Producto`, `Proveedor`,
  `Asesor`, `Compra`, `DetalleCompra`, `Cliente`, `Venta`, `DetalleVenta`,
  `DevolucionVenta`, `DetalleDevolucionVenta`, `DevolucionCompra`,
  `DetalleDevolucionCompra` y `MovimientoInventario`.
- El esquema actual contiene stock unificado (`Producto.stock_actual`,
  `Producto.costo_actual`), atributos JSON y movimientos de Kardex; no hay
  modelo de lotes físicos.
- `Cliente` requiere nombre y teléfono y no define `email`. `Asesor` requiere
  proveedor, nombre y teléfono; tampoco define `email`. `Proveedor` incluye
  `detalle_empresa` opcional.

## Límites / comprobaciones al modificar

- No editar manualmente `bd/mi_bd.db` ni usarla en pruebas; los tests deben
  crear motores SQLite en memoria con sesiones aisladas.
- En el entorno de desarrollo, un cambio de esquema se aplica desde los modelos
  y la inicialización de tablas; no se documenta aquí un flujo de migraciones.
- Si cambia una columna, relación o nulabilidad, actualizar esta página y
  comprobar los CRUDs, servicios y pruebas que la consumen.
- Las clases y funciones de este paquete tienen docstrings completos. Al
  modificar el esquema, mantener también actualizados estos comentarios,
  conservar el español estilo Google y verificar Args, Returns y Raises reales.

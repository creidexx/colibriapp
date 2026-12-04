# Instrucciones de Copilot para COLIBRIAPP

## 1. Contexto del proyecto y estrategia de evolución

**COLIBRIAPP** es un sistema ERP/POS en Python especializado en una tienda de perfumería y productos complementarios (cremas, lociones, geles, sets de regalo, velas aromáticas, aceites, etc.). El proyecto **ya existe y tiene avance construido**; el objetivo al trabajar aquí es **inspeccionar, implementar, modificar, refactorizar y mejorar** sobre el código actual sin romper lo que ya funciona.

- **Etapa actual (Prototipo funcional y laboratorio UX/UI en escritorio):** Interfaz gráfica con **Tkinter** (o variantes compatibles en el proyecto) para probar en uso real la ergonomía, tamaños de controles, distribución en bloques y flujos de mostrador antes de construir las plantillas web.
- **Persistencia actual:** **SQLite** con **SQLAlchemy**[cite: 1, 2].
- **Visión de evolución (Preparación para Web/API y Docker):** Mantener la lógica de negocio y el acceso a datos bien desacoplados de las ventanas Tkinter para que en el futuro se puedan exponer los mismos servicios/controladores mediante una API REST (como **FastAPI**) y desplegar en **Docker**, permitiendo operar desde la tablet en el local y desde la oficina central/casa con una única fuente de verdad.
- **Punto de entrada y esquema:** La aplicación arranca desde `main.py` instanciando la vista principal (`views.main_view.MainView`)[cite: 1, 3]. El motor, las sesiones y la creación de tablas residen en `consistencia/` (`database.py`, `models.py`)[cite: 1, 3].

---

## 2. Arquitectura, estructura de carpetas y límites entre capas

Respeta estrictamente la responsabilidad de cada carpeta del repositorio[cite: 1]:

- `views/`: ventanas, frames y widgets Tkinter[cite: 1]. Capturan eventos/entradas de usuario, renderizan datos y llaman a `controllers/` (o adaptadores/servicios ligeros ya establecidos)[cite: 1, 2]. **Prohibido poner consultas SQL, sesiones ORM directas o reglas de negocio dentro de `views/`.**[cite: 1, 2]
- `controllers/`: adaptan acciones y datos de la interfaz hacia los servicios y devuelven resultados o estructuras limpias para la vista[cite: 1, 2].
- `services/`: validan entradas, coordinan reglas de negocio, ejecutan algoritmos (inferencia de categoría, búsqueda por prioridades + fallback de parecidos, compras rápidas, ventas, inventario) y gestionan transacciones atómicas[cite: 1, 2, 3].
- `cruds/`: consultas y escrituras SQLAlchemy sobre los modelos ORM[cite: 1, 2].
- `consistencia/models.py`: modelos ORM, tipos personalizados (como soporte JSON para SQLite) y relaciones[cite: 1, 2, 3].
- `consistencia/database.py`: configuración del motor SQLite, sesión compartida/fábrica de sesiones y creación inicial de tablas desde los modelos[cite: 1, 3].
- `tests/`: suite de pruebas `unittest` con bases SQLite en memoria y sesiones aisladas[cite: 1, 3].

### Convenciones de código y desacoplamiento
- Mantén el estilo procedural y los nombres en español ya usados (`crear_*`, `listar_*`, `obtener_*`, `editar_*`, `eliminar_*`)[cite: 1, 3].
- No introduzcas frameworks, capas pesadas ni patrones nuevos sin una necesidad concreta justificada[cite: 1, 3].
- Usa funciones adaptadoras / serializadoras ligeras (DTOs en forma de diccionarios limpios y planos) cuando sea necesario desacoplar objetos ORM de las vistas o preparar estructuras reutilizables para una futura API[cite: 2, 3].
- Antes de tocar un flujo, inspecciona primero el modelo, CRUD, servicio, controlador y vista involucrados; modifica únicamente las capas necesarias[cite: 1, 3].

---

## 3. Reglas de dominio y algoritmos obligatorios

### A. Categorías y atributos dinámicos con JSON
- Soporta categorías administrables (`Categoria`) y su configuración de atributos (`AtributoConfig` con `categoria_id`, `nombre_atributo` como clave técnica, `etiqueta_amigable` como texto visible y `tipo_dato` como `texto`, `numero` o `seleccion`/opciones)[cite: 2, 3].
- Almacena los atributos específicos de cada producto en `Producto.atributos_json` (usando `JSONEncodedDict` o tipo JSON compatible con SQLite, manejando `None` y diccionarios vacíos `{}` de forma segura)[cite: 2, 3].
- **Propósito:** Permitir crear nuevas categorías y líneas de productos (perfumes, cremas, lociones, geles, sets, etc.) con atributos propios sin alterar columnas rígidas de `Producto` ni dejar columnas vacías innecesarias[cite: 2, 3].

### B. Inferencia de categoría por nombre
- Al registrar o editar productos, implementa/conserva una función de inferencia por palabras clave del nombre (ej. *"crema"*, *"corporal"*, *"loción"*, *"gel"*, *"perfume"*, *"eau de"*, *"edt"*, *"parfum"*, *"set"*, *"cofre"*, *"vela"*, *"aceite"*) para sugerir o preseleccionar la categoría correspondiente y facilitar el dibujado de sus atributos sin fricción[cite: 2, 3].

### C. Búsqueda inteligente, filtros dinámicos y fallback de "parecidos"
- Al seleccionar una categoría en la búsqueda, consulta los `AtributoConfig` asociados y genera únicamente los filtros relevantes a esa categoría (ignorando campos vacíos o no seleccionados)[cite: 2, 3].
- Aplica criterios ordenados por prioridad:
  1. **Categoría y nombre/marca:** Prioriza coincidencias directas por nombre o marca del producto cuando se indiquen[cite: 2, 3].
  2. **Filtros dinámicos en `atributos_json`:** Aplica los atributos filtrados (ej. volumen, tipo de piel, concentración, familia olfativa, notas)[cite: 2, 3].
  3. **Fallback de "parecidos":** Si la búsqueda combinada exacta no arroja resultados (por ejemplo, cuando falta un dato exacto o el producto viene en colecciones con igual marca/presentación/línea pero distinta fragancia o tamaño), relaja las restricciones dentro de la misma categoría —priorizando productos con `stock_actual > 0` y coincidencias parciales— para devolver opciones similares que el vendedor pueda ofrecer al cliente[cite: 2, 3].

### D. Compras rápidas sin lotes y códigos temporales de campaña
- En este negocio se trabaja con proveedores y revistas/catálogos que emiten códigos promocionales temporales por campaña y productos que suelen compartir código de barras o no requieren rastreo por lotes físicos[cite: 2, 3].
- **No** implementes ni reintroduzcas rastreo complejo de lotes físicos ni descuentos FIFO por lotes[cite: 2, 3].
- Al registrar una compra rápida (cabecera + detalles):
  1. Guarda el código temporal de campaña (`codigo_campana_proveedor`) en el detalle/historial de la compra sin saturar ni alterar el catálogo maestro de `Producto`[cite: 2, 3].
  2. Suma las unidades compradas directamente al `stock_actual` unificado del producto maestro[cite: 2, 3].
  3. Actualiza el costo de adquisición (`costo_actual` o costo promedio ponderado) del producto maestro y registra el movimiento en el historial de inventario dentro de una transacción atómica[cite: 2, 3].

### E. Ventas, POS y manejo de errores
- Las ventas deben validar disponibilidad de stock suficiente y ejecutarse de forma atómica (revirtiendo toda la transacción si falla cualquier paso)[cite: 1, 3].
- Las devoluciones de venta pueden ser parciales o totales, deben estar ligadas al detalle vendido, limitarse a las unidades pendientes, reembolsar al precio original y registrar método de reembolso y movimiento de entrada en Kardex. Una venta con devoluciones no puede anularse para evitar duplicar el stock.
- Las devoluciones a proveedor deben estar ligadas al detalle de compra original, limitarse a las unidades aún no devueltas y al stock disponible; registrar reembolso o nota de crédito, descontar stock y ajustar el costo promedio sin producir una valoración negativa. Cada devolución debe ser atómica.
- En el POS, mantén separada la consulta rápida de productos del carrito activo de cobro (por ejemplo, mediante un panel lateral colapsable de consulta) para evitar que se agreguen o cobren por error productos consultados[cite: 2, 3].
- Conserva datos de contacto opcionales (como correo electrónico en clientes y proveedores) en altas, ediciones, listados y búsquedas[cite: 1, 3].
- Conserva las validaciones de los servicios y mensajes de error claros; **nunca** ocultes errores devolviendo valores por defecto silenciosos ni respuestas que aparenten éxito[cite: 1, 3].

---

## 4. Base de datos y sesiones

- `bd/mi_bd.db` es la base persistente local de desarrollo: **no la edites manualmente** ni la incluyas en cambios normales[cite: 1, 3].
- El esquema actual se define en `consistencia/models.py` y se crea con `Base.metadata.create_all(engine)`. Durante esta etapa de desarrollo, si un cambio de esquema no se aplica a una base existente, se puede reiniciar `bd/mi_bd.db` y recrearla desde los modelos; los datos locales se consideran descartables.
- Respeta el uso de la sesión compartida (`consistencia.database.session`) y la inyección opcional de `db_session` donde ya exista; no asumas que todos los CRUD aceptan `db_session`[cite: 1, 3].
- En `tests/`, usa siempre bases SQLite en memoria (`:memory:`) y sesiones aisladas; **nunca** conectes pruebas a `bd/mi_bd.db`[cite: 1, 3].

---

## 5. Convenciones de implementación, UX/UI y gestión de vistas

Al trabajar en `views/`, distingue claramente entre **vistas nuevas a crear desde cero** y **vistas existentes a rediseñar/adaptar**[cite: 2, 3]:

### Vistas nuevas a crear desde cero
- **Panel de control de categorías y atributos dinámicos** (ej. `views/categorias_config_view.py`): layout de doble panel (izquierda para gestionar categorías; derecha para consultar y agregar atributos técnicos, etiquetas visibles y tipos de dato de la categoría activa) sin tocar código fuente[cite: 2, 3].
- **Buscador inteligente con filtros facetados:** interfaz que dibuja filtros según `AtributoConfig` de la categoría elegida y muestra resultados exactos y sugerencias de parecidos[cite: 2, 3].

### Vistas existentes a rediseñar / adaptar
- **Productos:** rediseñar para inferir categoría por nombre, redibujar dinámicamente los campos de atributos según la categoría elegida y leer/guardar `atributos_json`[cite: 2, 3].
- **POS / Ventas:** rediseñar separando carrito activo de cobro (izquierda) y panel lateral colapsable de consulta rápida (derecha)[cite: 2, 3].
- **Compras e historial:** adaptar/rediseñar para soportar registro rápido de compra con cabecera, buscador dinámico, tabla de detalle, códigos temporales de campaña, actualización automática de stock/costos, devoluciones ligadas a sus detalles originales y consulta de historial maestro-detalle[cite: 2, 3].
- **Historial de ventas:** permitir devoluciones parciales/totales ligadas al detalle original y mostrar unidades devueltas y pendientes junto con el estado de la venta.
- **Clientes y proveedores:** mantener coherencia visual, campos opcionales (como correo) y conexión limpia a controladores/servicios[cite: 1, 2, 3].

### Pautas UX/UI y atomicidad
- Aplica **Ley de Fitts** (botones claros y accesibles, pensando también en uso táctil), **Leyes de Gestalt** (agrupar campos fijos vs. dinámicos, carrito vs. consulta), **reducción de carga cognitiva** (mostrar solo campos/filtros relevantes), **prevención de errores** (separar consulta de cobro) y **feedback claro**[cite: 2, 3].
- Garantiza **atomicidad** en operaciones multi-entidad: `commit` únicamente cuando toda la operación sea válida y `rollback` ante cualquier fallo[cite: 1, 3].
- Valida entradas externas (incluidos valores de widgets Tkinter) en la capa correspondiente usando excepciones claras y coherentes con el proyecto[cite: 1, 3].
- Integra vistas nuevas en la navegación de `views/main_view.py` reutilizando los controladores del dominio[cite: 1, 3].
- Actualiza pruebas y documentación directamente relacionadas con el cambio, evitando refactors ajenos al objetivo[cite: 1, 3].

---

## 6. Comprobaciones

No hay manifiesto de dependencias ni configuración formal de build o lint en el repositorio. Usa el entorno Python configurado y no instales paquetes ni agregues herramientas salvo que el cambio lo requiera[cite: 1, 3].

Ejecuta la suite de pruebas para cambios de comportamiento:

```bash
python -m unittest discover -s tests -v
```[cite: 1, 3]

Para iniciar la aplicación desde la raíz:

```bash
python main.py
```[cite: 1, 3]

Esto abre una ventana Tkinter, por lo que no aplica en entornos sin interfaz gráfica (headless). Si una comprobación no puede ejecutarse, indícalo claramente sin presentarla como exitosa[cite: 1, 3].
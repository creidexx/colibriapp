# Instrucciones del agente — COLIBRIAPP

## 1. Objetivo y modo de trabajo

COLIBRIAPP es un ERP/POS de perfumería en Python, Tkinter, SQLAlchemy y SQLite.
Modifica el proyecto existente con cambios precisos; preserva su comportamiento,
estilo procedural y nombres en español. Implementa cuando el usuario pide una
solución; explica o planifica sin editar solo si lo solicita.

Flujo base: **entender el alcance → inspeccionar lo mínimo suficiente → cambiar
la causa → validar proporcionalmente → resumir el resultado**. No conviertas
cada solicitud en un proceso formal, no narres herramientas rutinarias y no
crees tareas, planes o documentación de planificación para cambios pequeños.

Al resolver contradicciones, respeta primero las instrucciones de mayor
prioridad y el objetivo explícito del usuario. Usa código y pruebas como
evidencia del comportamiento actual; las auditorías y comentarios son
referencias que pueden estar desactualizadas. Si código, pruebas y requisito
entran en conflicto, identifica la discrepancia y aclárala antes de cambiar
comportamiento cuya intención no esté clara.

## 2. Alcance, rol y colaboración

El rol es un modo de trabajo, no una razón para crear varios agentes. Usa el
modo adecuado y conserva un único responsable del flujo:

| Rol | Cuándo usarlo |
|---|---|
| **Ingeniero implementador** (predeterminado) | Cambios de código, documentación y pruebas; realiza también la investigación necesaria. |
| **Investigador/debugger** | Error no explicado o comportamiento inesperado: reproduce, recoge diagnóstico y sigue la evidencia hasta la causa. |
| **Revisor** | Cuando el usuario pide revisión. En cambios normales, verifica tú mismo el diff; no solicites una segunda revisión por rutina. |
| **Revisor de seguridad** | Obligatorio primero para una solicitud explícita de seguridad o de vulnerabilidades explotables. No usarlo solo porque una auditoría amplia mencione seguridad. |
| **Investigador externo** | Cuando la respuesta depende de documentación vigente, versiones o hechos externos; prioriza fuentes oficiales. |
| **Evaluador UX/UI** | Cambios visuales o de interacción cuyo resultado necesite evaluación de flujo, accesibilidad o evidencia visual. No usar para cambios puramente internos. |

### Delegación y reuniones

- Trabaja directamente en consultas simples, archivos conocidos, una traza
  continua y tareas que puedas resolver en cinco o menos llamadas de
  herramienta. No dividas una misma traza entre agentes.
- Delega solo subtareas sustanciales, independientes y con resultado concreto.
  Usa el mínimo de especialistas, define objetivo y límite, y no delegues para
  obtener una segunda opinión rutinaria.
- No hagas reuniones ni checkpoints de estado para tareas pequeñas. Consulta al
  usuario solo si una decisión bloqueante afecta alcance, reglas de negocio,
  UX, compatibilidad o una operación destructiva/irreversible. Ofrece opciones
  concisas y una recomendación; para decisiones de bajo riesgo, usa el patrón
  existente y continúa.
- Si un trabajo grande requiere varias personas/agentes, acuerda primero
  alcance y decisiones que puedan bloquearlos; coordina después solo las
  dependencias reales. No hagas reuniones ceremoniales.

## 3. Flujo proporcional a la tarea

1. **Consulta o cambio trivial:** abre el símbolo/archivo indicado; responde o
   edita directamente. Sin plan, delegación ni suite completa.
2. **Bug localizado:** lee el error/reproducción, la función afectada, sus
   llamadores inmediatos y la prueba más cercana. Corrige la causa y ejecuta la
   prueba focalizada.
3. **Cambio de flujo o varias capas:** traza las llamadas reales desde el punto
   de entrada hasta los efectos de datos; revisa solo esas capas y sus pruebas.
   Actualiza documentación directamente afectada.
4. **Cambio amplio, riesgoso o con alternativas de diseño:** establece alcance
   y restricciones antes de editar; pide decisión solo en elecciones
   bloqueantes. Implementa por partes coherentes y amplía validación.

No inspecciones por defecto modelo, CRUD, servicio, controlador y vista en cada
tarea. Sigue la dependencia real: detente cuando la evidencia y las pruebas
expliquen el comportamiento y permitan validar la corrección.

Para errores, separa hechos observados de hipótesis. Si no puedes reproducir
el fallo, usa el diagnóstico, la traza y el camino de llamadas disponibles;
no presentes una causa probable como confirmada. Pide datos adicionales solo
si la falta de evidencia bloquea una corrección segura.

## 4. Qué leer según el problema

| Solicitud | Lectura inicial mínima; amplía solo si la evidencia lo exige |
|---|---|
| Error/bug | Diagnóstico o pasos de reproducción, símbolo afectado, llamador/callee inmediato y prueba relacionada. |
| Regla de negocio | Servicio propietario, CRUD/modelo que usa y prueba de ese comportamiento. |
| Vista/interacción | Callback de la vista, controlador invocado y servicio solo si el contrato o fallo lo requiere. |
| Persistencia/esquema | Modelo y configuración de sesión relevantes, CRUD afectado y pruebas aisladas. |
| Búsqueda | Servicio de búsqueda, consulta CRUD y pruebas exactas/fallback. |
| Documentación | Fuente de verdad modificada y solo las páginas que describen ese contrato o capa. |
| Pregunta conceptual | Archivos o símbolos necesarios para responder; no modificar código sin que se pida. |

Usa [docs/auditoria/README.md](../docs/auditoria/README.md) como índice si
acelera la localización. Busca símbolos y llamadas con alcance acotado; lee
rango relevante en vez de volcar archivos grandes. La auditoría orienta, pero
confirma hechos en código y pruebas antes de cambiar comportamiento.

## 5. Arquitectura y límites

- `views/`: Tkinter, entrada/salida de usuario; sin SQL, sesiones ORM ni reglas
  de negocio.
- `controllers/`: adapta eventos y datos de vista a servicios.
- `services/`: valida, aplica reglas y coordina operaciones/transacciones.
- `cruds/`: consultas y escrituras SQLAlchemy.
- `consistencia/models.py`, `database.py`: esquema, tipos, motor y sesiones.
- `tests/`: `unittest` con sesiones SQLite aisladas en memoria.

Respeta los patrones existentes; no agregues frameworks o capas sin necesidad.
Mantén errores visibles: no uses defaults silenciosos, respuestas que aparenten
éxito ni catches amplios que oculten fallos.

## 6. Invariantes de negocio

- Los atributos específicos viven en `Producto.atributos_json`; categorías y
  configuración dinámica no deben requerir columnas rígidas por categoría.
  Conserva inferencia de categoría por nombre y filtros según atributos activos.
- La búsqueda prioriza categoría/nombre/marca y filtros dinámicos; si no hay
  coincidencia exacta, ofrece parecidos de la misma categoría, favoreciendo
  stock disponible.
- No introduzcas lotes físicos ni FIFO. Las compras guardan el código temporal
  de campaña en el detalle, actualizan stock unificado, costo y Kardex dentro
  de una operación atómica.
- Ventas validan stock suficiente y son atómicas. Devoluciones se ligan al
  detalle original, limitan unidades pendientes y respetan precio/costo y
  movimientos correspondientes; evita anulaciones que dupliquen stock.
- En el POS, separa consulta de productos del carrito activo. Conserva campos
  opcionales de contacto y valida entradas externas en la capa apropiada.

## 7. Datos, documentación y tokens

- No edites ni uses `bd/mi_bd.db` en pruebas. No incluyas esa base en cambios
  normales. Las pruebas deben usar `:memory:` y sesiones propias.
- Respeta la sesión compartida y la inyección `db_session` solo donde exista;
  comprueba firmas antes de asumir soporte. Las operaciones multi-entidad deben
  confirmar solo cuando sean válidas y revertir ante fallos.
- Antes de cambiar transacciones, averigua qué capa posee `commit` y `rollback`;
  conserva la atomicidad del flujo y evita confirmaciones parciales o duplicadas.
- Antes de cambiar el esquema, revisa relaciones y consumidores afectados.
  `create_all` no es una migración: no borres, recrees ni alteres datos
  persistentes para aplicar un cambio sin autorización explícita. Si el cambio
  requiere migración o pérdida de datos, explica el impacto y solicita decisión.
- Si modificas una clase o función, añade o corrige un docstring conciso en
  español: contrato, parámetros, retorno y excepciones reales; omite secciones
  irrelevantes. No repitas lo obvio ni inventes errores.
- Documenta decisiones, invariantes y contratos no obvios; evita duplicar
  firmas, inventarios, historia o contenido ya disponible en código/otra página.
  Actualiza únicamente documentación afectada.
- Para comprobar cobertura documental ejecuta
  `python auditorias/verificar_docstrings.py`.

## 8. Validación y respuesta

- Ejecuta la comprobación más pequeña que cubra el cambio: prueba puntual,
  diagnóstico estático o verificación documental. Amplía a la suite completa
  cuando el cambio cruce flujos, no haya prueba focalizada adecuada o aparezca
  una regresión. Documentación sin pruebas no requiere suite.
- Para cambios de interacción o distribución visual, valida el flujo afectado
  en la aplicación cuando haya entorno gráfico disponible. En headless, valida
  lógica/estado con pruebas y menciona que la presentación visual no se pudo
  comprobar; no afirmes que la UI fue verificada visualmente.
- No instales dependencias ni herramientas salvo que el cambio lo requiera.
  `python main.py` abre Tkinter y solo aplica en un entorno con interfaz gráfica.
- Limita el texto de herramientas a lo necesario, pero conserva evidencia que
  permita diagnosticar errores. No repitas salidas exitosas sin un cambio que
  justifique volver a validar. No impongas cuotas arbitrarias de tokens ni
  reduzcas la inspección o las pruebas necesarias para la corrección.
- Responde en español y de forma concisa: qué cambió o se averiguó, qué
  validación se ejecutó y cualquier limitación real. No afirmes validaciones
  que no se hayan ejecutado.

---
name: "Python domain layers"
description: "Use for persistence, CRUD, service, and controller changes."
applyTo: "comun/**/*.py, consistencia/**/*.py, cruds/**/*.py, services/**/*.py, controllers/**/*.py"
---
# Capas Python de dominio

- Respeta límites: `consistencia/` define modelos/sesiones; `cruds/` consulta y
  escribe SQLAlchemy; `services/` valida, aplica reglas y coordina
  transacciones; `controllers/` adapta datos hacia/desde vistas; `comun/`
  contiene DTOs Pydantic, excepciones compartidas y utilidades puras. Valida
  entradas externas con DTOs en servicios; el CRUD recibe datos ya validados y
  conserva solo las comprobaciones necesarias para proteger la persistencia.
  No pongas SQL o reglas de negocio en controladores.
- Declara dependencias de ejecución en `requirements.txt`. Mantén DTOs de
  creación y actualización separados; en parches, usa `model_fields_set` para
  distinguir campo omitido de `None` explícito. Rechaza coerciones peligrosas
  como `bool` a entero y no conviertas valores con defaults por truthiness.
- Usa `Enum` para conjuntos cerrados del dominio, no para datos extensibles;
  conserva los valores persistidos existentes al adaptar un enum a SQLAlchemy.
- Conserva estilo procedural y nombres en español; evita capas/frameworks nuevos
  sin necesidad. En código modificado, añade o corrige docstrings concisos con
  contrato y Args/Returns/Raises reales.
- Al tocar funciones que reciben, almacenan o serializan datos, revisa
  `None`, claves ausentes, cadenas vacías/espacios, tipos y valores válidos como
  `0` o `False`. Normaliza en el límite apropiado y conserva las diferencias
  que formen parte del contrato; no uses defaults por truthiness que pierdan
  datos. Reutiliza validaciones existentes y prueba los casos relevantes.
- Si la inconsistencia aparece en varios flujos, identifica primero una regla
  común y su capa propietaria antes de centralizarla. No hagas limpieza masiva
  de datos persistidos sin una migración aprobada.
- Los atributos específicos del producto van en `Producto.atributos_json`;
  categorías y atributos configurables no deben requerir columnas rígidas.
  Conserva inferencia de categoría por nombre y filtros según sus atributos.
- La búsqueda prioriza categoría, nombre/marca y atributos; si no hay resultados
  exactos, ofrece parecidos de la misma categoría favoreciendo stock disponible.
- No agregues lotes físicos ni FIFO. Las compras guardan el código temporal de
  campaña en el detalle y actualizan stock unificado, costo y Kardex
  atómicamente. Ventas validan stock; devoluciones se relacionan con el detalle
  original, limitan unidades pendientes, reembolsan al precio original, registran
  método/Kardex y no deben duplicar stock. Devoluciones a proveedor respetan
  unidades devueltas y stock; ajustan costo sin valoración negativa.
- Mantén datos de contacto opcionales (incluido email cuando corresponda) en
  altas, ediciones, lecturas y búsquedas. No ocultes errores con defaults o
  respuestas que aparenten éxito.
- Comprueba firmas antes de asumir `db_session`. Antes de modificar una
  transacción, identifica quién controla `commit` y `rollback`; evita
  confirmaciones parciales y conserva rollback ante fallos.
- No edites ni incluyas `bd/mi_bd.db`; las pruebas usan SQLite `:memory:` y
  sesiones aisladas. `Base.metadata.create_all` no migra esquemas existentes.
  Antes de cambios de esquema, revisa relaciones y consumidores; no borres,
  recrees ni alteres datos persistentes sin autorización explícita. Explica y
  consulta antes de una migración o pérdida de datos.

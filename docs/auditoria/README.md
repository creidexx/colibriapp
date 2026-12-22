# Auditoría técnica modular

Este directorio es el índice de referencia para inspeccionar y documentar
COLIBRIAPP por capas, sin releer el repositorio completo en cada tarea. Los
hallazgos describen el código inspeccionado; una regla escrita aquí no sustituye
la verificación del flujo fuente cuando vaya a modificarse.

## Índice

- [Estado de docstrings](estado_docstrings.md): medición actual y cierre de
  cobertura por capa.
- `comun/`: DTOs Pydantic, errores tipados y normalizadores puros compartidos;
  cubiertos por el verificador de docstrings y pruebas de contratos.
- [Persistencia y modelos](consistencia.md): motor, sesión, esquema ORM y JSON.
- [CRUDs](cruds.md): módulos de acceso a datos y sus límites.
- [Servicios](services.md): lógica de dominio y flujos transaccionales.
- [Controladores](controllers.md): adaptadores entre vistas y servicios.
- [Vistas](views.md): inventario de pantallas Tkinter.
- [Pruebas](tests.md): suite y límites de aislamiento.

Las dependencias de ejecución están declaradas en `requirements.txt`. Pydantic
se usa para validar DTOs en los servicios, no para reemplazar CRUDs ni modelos ORM.
Instalación en un entorno virtual: `python -m pip install -r requirements.txt`.
`TipoDatoAtributo` tipa las opciones cerradas y conserva los mismos valores
textuales al persistirlos.

## Convención de auditoría

1. Antes de cambiar un flujo, leer el módulo de esta capa y seguir las
   dependencias necesarias hacia las otras capas. La auditoría orienta; no
   reemplaza la lectura del código ni de las pruebas relacionadas.
2. Separar hechos comprobados en código o pruebas, reglas de dominio vigentes y
   observaciones pendientes. No presentar una aspiración arquitectónica como
   comportamiento implementado.
3. En cada actualización, ajustar únicamente la página afectada, incluir rutas
   reales y registrar discrepancias relevantes. No copiar datos de la base
   persistente ni credenciales.
4. Mantener el estilo procedural y los nombres en español ya usados. No cambiar
   comportamiento al añadir documentación.
5. Si una tarea modifica una función, método o clase, completar o corregir su
   docstring en español estilo Google, con Args, Returns y Raises cuando
   correspondan a su firma y comportamiento real. Documentar también valores
   opcionales, normalización, sesión inyectable y efectos transaccionales cuando
   existan. No inventar excepciones de dominio que el código no lance.
6. La cobertura de [estado_docstrings.md](estado_docstrings.md) es una medición
   puntual. Las 482 definiciones contabilizadas ya tienen docstring; al añadir
   clases o funciones, mantener esa cobertura al 100 %.

## Estrategia de contexto para optimizar tokens

Leer primero este índice y cargar únicamente las páginas requeridas por la
tarea. No abrir todas las auditorías ni copiar sus inventarios en la respuesta.

| Tipo de tarea | Contexto mínimo |
|---|---|
| Arranque o punto de entrada | `main.py`, inicialización de base y `MainView`; abrir la vista activa solo si cambia su flujo |
| Modelo, esquema o JSON | `consistencia.md`, modelo afectado y pruebas relacionadas |
| CRUD o escritura SQLAlchemy | Página CRUD correspondiente, servicio que la llama y prueba transaccional |
| Validación de entrada | DTO de `comun/`, servicio que lo consume y prueba de contrato |
| Regla de negocio o escritura | Servicio, CRUD/modelo involucrados y su prueba |
| Controlador o serialización | Controlador, servicio llamado y tipo de vista consumidor |
| Vista o Tkinter | Vista, controlador usado y flujo funcional relacionado |
| Cobertura documental | Ejecutar `python auditorias/verificar_docstrings.py` |

Orden recomendado:

1. Leer el índice y localizar el flujo.
2. Abrir solo el documento de la capa afectada.
3. Leer únicamente el código fuente de las funciones y clases vinculadas.
4. Usar las pruebas específicas para verificar contratos y efectos.
5. Actualizar solo las páginas que quedaron desactualizadas.

Evitar duplicar en la respuesta firmas, inventarios completos, docstrings ya
presentes en el código o contenido histórico. Documentar solo decisiones,
discrepancias, contratos no evidentes y relaciones necesarias.

## Límites de carga documental

- Docstring nuevo o corregido: explicar contrato, parámetros relevantes,
  retorno y excepciones reales; omitir secciones sin contenido.
- Resumen de módulo: 100–300 tokens cuando sea posible.
- Página de auditoría: mantener solo hechos vigentes, límites y estado puntual.
- Respuesta de auditoría: excluir la línea base histórica y reportar únicamente
  totales actuales, pendientes reales y archivos modificados.

## Observación sobre auditorías existentes

En el workspace también existe `auditorias/relacionmd.md`. Se conserva sin
modificar; su contenido es un diagrama descriptivo y debe contrastarse con
`consistencia/models.py` antes de usarlo como fuente del esquema actual.

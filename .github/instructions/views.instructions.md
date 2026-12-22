---
name: "Tkinter views"
description: "Use when changing desktop views, callbacks, or interaction flows."
applyTo: "views/**/*.py"
---
# Vistas Tkinter

- Las vistas capturan entradas, presentan resultados y llaman a controladores.
  No pongas consultas SQL, sesiones ORM ni reglas de negocio en `views/`.
- Sigue solo el callback y el controlador afectados; inspecciona el servicio
  cuando el contrato o el problema lo requiera.
- Mantén separadas la consulta de productos y el carrito de cobro. Muestra solo
  campos/filtros relevantes, agrupa controles y ofrece acciones accesibles a
  uso táctil con feedback claro.
- Para cambios visuales o de interacción, valida el flujo en una interfaz
  disponible. En headless, prueba lógica/estado y reporta que no hubo validación
  visual. No afirmes que se vio la UI si no se comprobó.

---
name: "Python tests"
description: "Use when creating or modifying tests."
applyTo: "tests/**/*.py"
---
# Pruebas Python

- Usa `unittest` y los patrones/fixtures existentes. Las pruebas de persistencia
  crean bases SQLite en memoria y sesiones aisladas; nunca acceden a
  `bd/mi_bd.db`.
- Prueba comportamiento observable y casos límite relevantes, no detalles
  triviales de implementación. En operaciones multi-entidad, verifica tanto el
  resultado como rollback/ausencia de escrituras parciales cuando aplique.
- Ejecuta primero el módulo o caso afectado; amplía a
  `python -m unittest discover -s tests` si el cambio cruza flujos, no hay una
  prueba focalizada adecuada o aparece una regresión.

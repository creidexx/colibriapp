---
name: "Project documentation"
description: "Use when editing Markdown documentation or docstring audits."
applyTo: "docs/**/*.md, auditorias/**/*.py"
---
# Documentación del proyecto

- Documenta decisiones, invariantes y contratos no obvios; evita repetir
  firmas, docstrings, inventarios o historia ya disponible en código u otras
  páginas. Actualiza solo documentos afectados.
- Mantén hechos y reglas vigentes separados de propuestas. Contrasta auditorías
  con código y pruebas; no presentes documentación antigua como estado actual.
- Al modificar funciones o clases, conserva docstrings concisos en español con
  comportamiento y Args/Returns/Raises reales.
- Para revisar cobertura de docstrings, ejecuta
  `python auditorias/verificar_docstrings.py`. Actualiza cifras solo con la
  salida vigente del verificador.

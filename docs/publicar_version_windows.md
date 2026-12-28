# Publicar una versión para Windows

1. Actualiza `__version__` en `comun/version.py` usando versión
   `MAJOR.MINOR.PATCH` (por ejemplo, `1.2.0`).
2. Confirma y publica el cambio en la rama principal.
3. Crea y publica el tag correspondiente: `git tag v1.2.0` y
   `git push origin v1.2.0`.
4. En Windows, instala las dependencias de desarrollo
   (`python -m pip install -r requirements-dev.txt`) e Inno Setup 6. Ejecuta
   `python build_release.py`. Si `ISCC.exe` no está en
   PATH ni en su carpeta estándar, define `ISCC_PATH` con su ruta completa.
5. Verifica el instalador `dist/installer/ColibriApp_Setup_1.2.0.exe` y
   adjúntalo a un GitHub Release cuyo tag sea `v1.2.0`.

La aplicación consulta el endpoint de releases de `creidexx/colibriapp` al
iniciar, sin bloquear Tkinter. Los datos persistentes permanecen en
`%LOCALAPPDATA%\ColibriApp\bd\`; el instalador no incluye ni elimina esa carpeta.

# Copilot instructions for COLIBRIAPP

## Project overview

This repository is a Python desktop application for warehouse/inventory/POS control for a perfumery. The current implementation follows a lightweight MVC layout:

- `main.py` is the app entry point and launches the Tkinter app.
- `views/` contains the UI frames/windows used by the application. Each file defines a `tk.Frame` subclass and is responsible for rendering widgets.
- `controllers/` and `services/` orchestrate the CRUD layer and contain the business rules for products, customers, suppliers, purchases, sales, and stock.
- `cruds/` contains the direct database access layer and SQLAlchemy query helpers for each domain entity.
- `consistencia/` contains the persistence layer: SQLAlchemy models and the SQLite session/engine configuration.
- `bd/mi_bd.db` is the SQLite database created automatically on startup if it does not already exist.

## Build, test, and lint commands

There is no formal build or lint configuration in this repository. The project does not currently include a `pyproject.toml`, `requirements.txt`, `setup.cfg`, `pytest.ini`, `Makefile`, or lint config file.

Use the app directly with:

```bash
python main.py
```

The purchase, sales, and inventory flows have isolated smoke tests. Run them with:

```bash
python -m unittest discover -s tests -v
```

If you need a lightweight syntax check during development, use:

```bash
python -m compileall .
```

## High-level architecture

The repository is structured around a simple Tkinter + SQLAlchemy pattern:

1. `main.py`
   - Starts the app by creating `MainView()`.

2. `views/main_view.py`
   - Builds the sidebar navigation for catalog management, inventory, purchases, and the POS, and swaps the main content area using `show_*()` methods.
   - `clear_content()` destroys the current content before loading the selected view.

3. `views/*.py`
   - Each view is a small frame for a domain area (for example: `BienvenidaView`, `ClientesView`, `ProductosView`, `ProveedoresView`).
   - Views should stay focused on UI rendering and event wiring, not on database logic.

4. `cruds/*.py`
   - These modules provide the concrete CRUD operations for each entity and are the primary place for SQLAlchemy access. Purchase creation records stock lots; sales consume lots in FIFO order inside an atomic transaction.
   - The existing naming convention is consistent: `crear_*`, `listar_*`, `obtener_*`, `editar_*`, `eliminar_*`.

5. `consistencia/models.py`
   - Defines the SQLAlchemy domain models: `Producto`, `Entrada`, `Cliente`, `Proveedor`, `Compra`, `CompraDetalle`, `Venta`, and `VentaDetalle`.
   - Relationships are established in the model layer, especially between products, vendors, purchases, and sales.

6. `consistencia/database.py`
   - Ensures the `bd/` folder exists, configures the SQLite engine and session factory, exposes the shared application session, and calls `Base.metadata.create_all(engine)`.
   - This means the database schema is created automatically when the app initializes.

## Key conventions specific to this codebase

- The app uses SQLAlchemy ORM patterns directly in the CRUD layer, with business validation and orchestration in services and controllers.
- Database access is centered around the global session imported from `consistencia.database` (`from consistencia.database import session`).
- `cruds/*.py` follow a direct, explicit style of queries using `session.query(Model)`, `filter_by(...)`, and `session.commit()`.
- Files under `views/` are stateful Tk `Frame` classes and are not meant to import the SQLAlchemy models directly for business logic.
- Navigation is centralized in `MainView.show_*`, which destroys the current content and replaces it with a new frame.
- The repo currently favors simple, procedural functions over class-based service layers. Preserve that style when extending the code unless an existing pattern demands otherwise.
- Database and model changes should be made in the `consistencia/` layer before building or testing app flows; do not manually edit the SQLite file as a normal development step.

## Working rules for future changes

- Keep UI concerns isolated in `views/`.
- Keep persistence logic in `cruds/` and/or `consistencia/`.
- When implementing higher-level workflows, prefer extending `services/` and `controllers/` rather than letting views talk directly to the database.
- Match the repository's existing naming conventions and module structure instead of introducing a new pattern without a clear reason.
- Treat `bd/mi_bd.db` as generated state, not source code.

# Changelog

## Unreleased (2026-12-27)

### New

- Add variables for product entry form in EntradasExtraView and initialize compra_detalle_actual in ComprasHistorialView.
    
- Add tests for CompraController and update registrar method in ComprasView.
    
- Add detailed instructions for project documentation, Python domain layers, tests, and Tkinter views.
    
- Add docstring coverage verification script and update documentation.
    
  - Introduced `verificar_docstrings.py` to check docstring coverage across modules.
  - Updated README and various documentation files to reflect the current state of docstrings.
  - Ensured all classes, functions, and methods in the codebase have meaningful docstrings.
- Add support for product returns in sales and purchases.
    
  - Introduced functionality to handle product returns in the sales and purchases history views.
  - Updated the UI to include buttons for returning selected lines in both the sales and purchases history.
  - Enhanced the data model to track returned quantities and available return amounts.
  - Implemented tests for return scenarios, ensuring correct calculations and state management.
  - Added error handling for insufficient stock during returns and ensured proper rollback on errors.
- Add .gitignore file to exclude common build and temporary files.
    
- Add CRUD functionality for Cliente, Producto, and Proveedor services.
    
  - Implemented CRUD operations for Cliente, including create, read, update, and delete functionalities.
  - Added Producto CRUD operations, allowing for product management within the application.
  - Developed Proveedor services to manage supplier information effectively.
  - Introduced validation methods for input fields in services to ensure data integrity.
  - Generated compiled Python files for all service modules to optimize performance.
- Add initial implementation of COLIBRIAPP with database models, CRUD operations, and views.
    
### Other

- Feat: Implement COLIBRIAPP update mechanism with GitHub release checks and installer download.
    
- Feat: Enhance database path handling and add tests for legacy database migration.
    
- Feat: Add unit tests for product search and enhance view initialization logic.
    
- Chore: Update .gitignore to include Colibri.App.spec and ensure proper formatting.
    
- Chore: Add requirements-dev.txt and update requirements.txt.
    
- Chore: Clean up .gitignore by removing unnecessary entries and organizing sections.
    
- Feat: Revamp intelligent search view with enhanced filtering and improved UI components.
    
- Feat: Enhance inventory adjustment view with improved layout and functionality.
    
- Implement code changes to enhance functionality and improve performance.
    
- Test database startup without index migration.
    
- Feat: Update database initialization documentation and add test for index migration behavior.
    
- Feat: Update error handling in CRUD operations to catch general exceptions and improve rollback behavior.
    
- Feat: Refactor CRUD operations to include rollback on IntegrityError and improve documentation.
    - Updated CRUD functions for asesores, categorías, clientes, compras, productos, proveedores, and stock to handle IntegrityError with rollback.
  - Enhanced docstrings for clarity on transaction behavior.
  - Added unit tests for CRUD operations to ensure integrity and functionality.
- Feat: Update obtener_historial_compras_cliente to filter by cliente_id and add unit test.
    
- Feat: Enhance product search and display in BusquedaInteligenteView.
    
  - Added dynamic result display for product search with exact and similar matches.
  - Improved error handling for attribute loading and product searching.
  - Updated table structure to include stock information and enhanced UI feedback.
  - Refactored filtering logic to ensure proper UI updates.

  **feat:** Integrate provider management in ComprasHistorialView and ComprasView

- Added provider controller to manage provider data., Update EntradasExtraView and Stock-related views for detailed stock management

- Added stock previous and new values in stock movement and entry views., Revamp main view error handling and loading mechanism

- Enhanced error display when loading views fails, allowing for retry., Introduce product catalog consultation in VentasView

- Added a separate panel for product catalog search and selection.

- Unify module accents across Tkinter fields.
    
- Actualiza la ventana principal y mejora la navegación entre vistas en COLIBRIAPP.
    
- Mejora del bienvenida de main viewa.
    
- Mejora del archivo de themas de la view.
    
- Create tablet-style ERP dashboard.
    
- First commit.
    
- Mejoras.
    
- Enhance supplier management: enforce unique supplier names, update product views to include suggested prices, and improve stock management functionality.
    
- Mejora de proveedores.
    
- Enhance product creation and update processes: enforce required fields for category and brand, improve validation for dynamic attributes, and update UI to reflect changes in product management.
    
- Enhance validation and normalization in product schemas and controllers; update documentation for clarity and consistency.
    
- Implementa validación de entrada con Pydantic para productos y atributos dinámicos.
    
  - Se añade un nuevo módulo `comun/validacion.py` que define funciones para validar DTOs utilizando Pydantic y manejar errores de validación.
  - Se actualizan los servicios de productos para utilizar la nueva validación de entrada, reemplazando la normalización manual de campos.
  - Se crean pruebas para los esquemas de productos, asegurando que se validen correctamente los campos requeridos y se manejen adecuadamente los errores.
  - Se ajustan las vistas de productos para manejar excepciones específicas de validación y errores de aplicación.
  - Se actualizan los módulos de CRUD para productos y atributos dinámicos, integrando la validación de entrada y mejorando la gestión de errores.
  - Se añaden dependencias de Pydantic y SQLAlchemy en `requirements.txt`.
- Enhance Python domain layers and normalization utilities.
    
  - Updated domain layer instructions to include a new 'comun/' directory for shared types and validators.
  - Added normalization utilities for strict data validation in 'comun/normalizacion.py'.
  - Refactored product controller and CRUD operations to utilize new normalization functions.
  - Improved docstring coverage and clarity across various modules, ensuring all functions have appropriate documentation.
  - Added unit tests for normalization functions to ensure expected behavior and error handling.
- Agregar documentacion.
    
- Enhance venta_services: introduce TypedDict for return items, improve type hints in registrar_devolucion_venta function, and clean up type annotations for stock management.
    
- Implement unique constraint for normalized customer names and enhance validation logic.
    
  - Added a unique index on the normalized customer name in the Cliente model to ensure uniqueness.
  - Introduced normalization and uniqueness validation functions in cliente_services.py to handle customer name checks during creation and editing.
  - Updated crear_cliente and editar_cliente functions to utilize the new validation logic, raising appropriate errors for duplicate names.
  - Removed obsolete migration tests and added new tests to validate the unique constraint and normalization behavior for customer names.
- Test pasados.
    
- Correcciones test de operaciones pasa.
    
- Mejora de tipos.
    
- Mejora de funcionamiento.
    
- Feat: Update compiled stock_movimientos_window.pyc file.
    
- Feat: Implement CRUD operations for dynamic attributes in products and categories.
    
- Feat: Enhance purchase and sales views with additional fields and functionalities.
    
  - Added fields for date, reference, and observations in the purchase view.
  - Implemented product filtering in the purchase view based on selected supplier.
  - Introduced editing functionality for purchase line items.
  - Updated total display in the purchase view to show item count and total amount.
  - Modified the stock detail view to reflect inventory movements instead of just lots.
  - Improved the sales history window layout and added detail view for selected sales.
  - Enhanced the stock movements window layout for better usability.
  - Updated the extra entries view to reflect impact on stock instead of available quantity.
- Feat: Update Producto model to set default price and adjust ProductoController and ProductosView for optional parameters.
    
- Feat: Add intelligent search and category configuration views.
    
  - Implemented BusquedaInteligenteView for enhanced product searching with dynamic filters based on categories and attributes.
  - Created CategoriasConfigView for managing categories and their attributes, allowing users to add and configure them.
  - Updated ClientesView and ProveedoresView to include email fields for better contact management.
  - Enhanced ComprasView with a button to access the purchase history.
  - Introduced ComprasHistorialWindow to display detailed purchase history and associated details.
  - Modified EntradasExtraView to support inventory adjustments including entries, exits, and losses.
  - Updated stock movement tracking in StockMovimientosWindow to reflect new movement types and improved UI.
  - Refined ProductosView to infer categories based on product names and dynamically display attributes based on selected categories.
  - Adjusted UI elements across various views for consistency and improved user experience.
- Feat: Implement search functionality for clients, products, and providers.
    
  - Added buscar_clientes, buscar_productos, and buscar_proveedores functions to their respective service modules.
  - Updated ClienteController, ProductoController, and ProveedorController to include static buscar methods.
  - Modified ClientesView, ProductosView, and ProveedoresView to utilize the new search methods for filtering results.
  - Introduced StockMovimientosWindow and VentasHistorialWindow for managing stock movements and viewing sales history.
  - Enhanced VentasView to include a button for accessing the sales history.
  - Added unit tests for search functionalities in test_busquedas.py.
- Feat: Add search and clear functionality for clients and products in their respective views.
    
- Feat: Add search functionality to Productos and Proveedores views with clear and refresh options.
    
- Feat: Implement Entradas Extra feature and enhance existing views.
    
  - Added EntradasExtraView for managing extra inventory entries.
  - Integrated EntradasExtraView into MainView.
  - Updated ClientesView to improve client management with insert, edit, and delete functionalities.
  - Enhanced ProductosView to support product management with similar CRUD operations.
  - Improved ProveedoresView for better supplier management.
  - Introduced StockDetalleWindow for detailed inventory management.
  - Enhanced StockView with search functionality and improved inventory display.
  - Added stock consultation feature in VentasView for better product management during sales.
- Feat: add contact columns to clientes and proveedores, update models and views.
    
  - Added 'telefono' and 'whatsapp' columns to 'clientes' and 'proveedores' tables.
  - Updated models to reflect new columns with appropriate defaults.
  - Created migration script to handle adding new columns without data loss.
  - Modified CRUD operations and services to accommodate new fields.
  - Updated views to include new input fields for 'telefono' and 'whatsapp'.
  - Adjusted client and provider creation and update logic to handle new fields.
  - Added unit tests for migration to ensure existing data is preserved.
- Implement CRUD operations for purchases and sales, including stock management and validation. Add views for purchases, sales, and inventory management in the GUI. Enhance error handling and input validation across services. Introduce unit tests for inventory flow and sales processes.
    
### Updates

- Remove merge conflict markers from test_crud_contracts.py.
    
- Remove automatic index migration.
    
- Refactor services to improve error handling and validation.
    
  - Introduced DatoObligatorioError for mandatory field validation across multiple services.
  - Updated obtener_cliente, obtener_compra, obtener_producto, obtener_proveedor, and obtener_asesor methods to raise EntidadNoEncontrada when the entity is not found.
  - Enhanced eliminar_cliente, eliminar_producto, eliminar_proveedor, and eliminar_asesor methods to raise EntidadNoEncontrada if the entity does not exist.
  - Refactored _validar_obligatorio function to handle non-string types and raise appropriate validation errors.
  - Added StockInsuficienteError for stock-related validations in stock_services and venta_services.
  - Updated views to handle exceptions and display error messages appropriately.
  - Improved test coverage for new error handling and validation logic.
- Refactor validation and error handling across services.
    
  - Updated `_validar_atributos_requeridos` to check for valid attribute options.
  - Changed validation errors from `ValueError` to `ErrorValidacion` in `proveedor_services.py`.
  - Enhanced error handling in `stock_services.py` for invalid input types and values.
  - Improved date parsing and validation in `venta_services.py`, ensuring proper error messages.
  - Added tests for new validation rules and error handling in `test_atributos_dinamicos.py`, `test_contact_crud.py`, and `test_operaciones.py`.
  - Introduced checks for finite values in monetary operations to prevent invalid data.
  - Ensured all services raise appropriate exceptions for invalid states and inputs.
- Refactor error handling in stock and sales services to use EntidadNoEncontrada.
    
  - Replaced ValueError with EntidadNoEncontrada in stock_services.py for product retrieval.
  - Updated venta_services.py to raise EntidadNoEncontrada for client and product lookups.
  - Added unit tests for error handling and output contracts in controller tests.
  - Simplified controller instantiation in views by directly calling controller methods.
  - Ensured consistent date formatting across views for better JSON serialization.
- Refactor BusquedaInteligenteView to enhance UI styling and integrate estilo_campo_seccion for consistent widget appearance.
    
- Refactor button creation across multiple views to use crear_boton for improved consistency and maintainability.
    
- Refactor button creation in CategoriasConfigView and ClientesView to use crear_boton for improved consistency and maintainability.
    
- Refactor stock and sales views to enhance UI consistency and usability.
    
  - Updated StockDetalleWindow to use a consistent color theme and improved layout.
  - Enhanced StockMovimientosWindow with a new header and button styles.
  - Improved StockView with a cohesive design and better button functionalities.
  - Refined theme.py to standardize button creation and color usage across views.
  - Updated VentasHistorialView and VentasView for better visual consistency and usability.
  - Adjusted font styles and colors for better readability and aesthetics.
- Refactor color handling in crear_chip_acceso and add crear_encabezado_vista function for improved UI header creation.
    
- Improve professional ERP interface.
    
- Refactor ProveedoresView and ContactCrudTests for improved functionality and validation.
    
  - Updated ProveedoresView to streamline the creation and management of suppliers and advisors.
  - Enhanced validation to ensure at least one active advisor remains for each supplier.
  - Improved user interface elements for better usability and clarity.
  - Added tests to verify supplier creation, advisor management, and validation rules.
  - Refactored code for better readability and maintainability.
- Improve categories.
    
- Refactor docstring coverage verification: update functions to include root modules, enhance documentation, and adjust test cases for accuracy.
    
- Refactor _SinCambio class to use Enum and update type aliases for consistency.
    
- Update Python domain layers instructions: enhance data handling guidelines and clarify rules for managing inconsistencies.
    
- Update copilot instructions: clarify conflict resolution guidelines and error handling procedures for improved accuracy and reliability.
    
- Update copilot instructions: refine project context, collaboration guidelines, and task flow for improved clarity and usability.
    
- Refactor docstring utility functions: enhance type hints for better clarity in leer_docstring and es_docstring_util functions.
    
- Refactor inventory management: remove unused return detail fields, enhance error handling in stock entry views, and update product listing logic. Improve type hints for better clarity in purchase and return services.
    
- Refactor product management: remove supplier handling, enforce stock management through inventory services, and enhance error handling for stock and cost updates. Update views and services to reflect changes in product attributes and improve search functionality. Add tests for new behaviors and ensure data integrity during product creation and deletion processes.
    
- Update opciones_json type to support list and dict in AtributoConfig model.
    
- Refactor inventory and purchase handling; update migration tests and views.
    
  - Added migration for inventory ledger and reconciled stock in tests.
  - Updated purchase columns migration to include new fields.
  - Refactored tests to check for new database structure and data integrity.
  - Changed references from 'Entrada' to 'MovimientoInventario' in tests and services.
  - Enhanced UI views for purchases, including optional provider input and campaign reference.
  - Implemented intelligent search for products using the new controller.
  - Updated stock movement views to reflect new types and improved data handling.
  - Added functionality to annul sales and return stock to inventory.
  - Adjusted history views to display updated purchase and sales data.
- Remove compiled Python files and database files from the project to clean up the repository. This includes .pyc files in __pycache__ directories and the mi_bd.db database file.
    
- Update compiled Python files and database schema.
    
  - Updated the database file `mi_bd.db` to reflect recent changes.
  - Updated compiled Python files in the `__pycache__` directories for various modules including:
    - `database.py`
    - `migrations.py`
    - `models.py`
    - `clientes_controller.py`
    - `proveedor_controller.py`
    - `venta_controller.py`
    - `crud_asesor.py`
    - `crud_categoria.py`
    - `crud_cliente.py`
    - `crud_producto.py`
    - `crud_proveedor.py`
    - `crud_ventas.py`
    - `cliente_services.py`
    - `proveedor_services.py`
    - `venta_services.py`
    - `clientes_view.py`
    - `compras_historial_window.py`
    - `compras_view.py`
    - `control_economico_view.py`
    - `main_view.py`
    - `productos_view.py`
    - `proveedores_view.py`
    - `ventas_historial_window.py`
    - `ventas_view.py`
- Refactor views to improve data handling and UI elements.
    
  - Updated ClientesView to require both name and phone number for client creation.
  - Removed unnecessary fields (WhatsApp, email) from the client form.
  - Added a button to view purchase history for selected clients.
  - Adjusted table columns in ClientesView to reflect the removed fields.
  - Enhanced ProveedoresView to manage company details and added functionality for managing advisors.
  - Refactored data handling in ComprasView, ProductosView, and VentasView to use dictionary-based access for better readability.
  - Improved UI labels and structure for clarity and consistency across views.
  - Added functionality to manage advisors associated with providers, including adding, editing, and toggling their active status.
- Refactor and enhance sales and purchase functionalities.
    
  - Added methods to search products in sales and retrieve sales history by product in the VentaController.
  - Updated the VentaServices to include new functionalities for product search and sales history retrieval.
  - Refactored the VentasHistorialWindow to a VentasHistorialView for better structure and added a new tab for product sales history.
  - Introduced a ControlEconomicoView to manage and display economic control features, integrating both purchase and sales history views.
  - Removed redundant code and improved the UI flow in the ComprasView and VentasView by eliminating unnecessary buttons and methods.
  - Enhanced test coverage for sales history and product search functionalities.
- Refactor: Update Base class definition to use DeclarativeBase and improve imports.
    


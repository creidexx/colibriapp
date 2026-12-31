"""Vista de productos con categorías y atributos dinámicos."""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox
from typing import Any

from comun.errores import EntidadNoEncontrada, ErrorAplicacion
from controllers.categoria_controller import CategoriaController
from controllers.producto_controller import (
    ProductoController,
    ResultadoImportacionPerfumes,
)
from controllers.proveedor_controller import ProveedorController
from views.components import (
    AccionBoton,
    crear_barra_busqueda,
    crear_boton,
    crear_campo_entrada,
    crear_combobox,
    crear_encabezado_vista,
    crear_etiqueta,
    crear_fila_acciones,
    crear_seccion_formulario,
    crear_tabla_datos,
    crear_ventana_modal,
    insertar_filas_alternadas,
)
from views.theme import COLORES, COLORES_MODULOS, FUENTE_TARJETA_TITULO
from views.ui_helpers import (
    ejecutar_accion,
    formatear_moneda,
    parsear_float_finito,
    requerir_id_seleccionado,
)


class ProductosView(tk.Frame):
    """Gestiona productos, infiere categorías y presenta atributos configurados."""

    _PREFIJO_ESTILO = "Productos"

    def __init__(self, parent: tk.Misc) -> None:
        """Construye el formulario, los atributos dinámicos y la tabla.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
        super().__init__(parent, bg=COLORES["fondo"])
        self._color_seccion = COLORES_MODULOS["productos"]
        self.categorias: list[dict[str, Any]] = []
        self.categoria_opciones: dict[str, dict[str, Any]] = {}
        self.proveedores_disponibles: list[str] = []
        self.atributos_form_vars: dict[str, tk.StringVar] = {}

        self._cargar_catalogos()

        crear_encabezado_vista(
            self,
            titulo="Gestión de productos",
            subtitulo="Catálogo general, inferencia por nombre y atributos dinámicos",
            color_acento=self._color_seccion,
            etiqueta_seccion="Productos",
        )

        self._construir_formulario()

        acciones: list[AccionBoton] = [
            ("Insertar producto", self.insertar_producto, "primario", "left"),
            (
                "Importar perfumes (Excel)",
                self.importar_perfumes_excel,
                "secundario",
                "left",
            ),
            ("Limpiar", self.limpiar_formulario, "secundario", "left"),
            ("Editar seleccionado", self.editar_producto, "secundario", "left"),
            ("Eliminar seleccionado", self.eliminar_producto, "secundario", "left"),
            ("Ver detalle seleccionado", self.ver_detalle, "secundario", "right"),
        ]
        crear_fila_acciones(
            self,
            acciones=acciones,
            color_seccion=self._color_seccion,
            padx=24,
            pady=5,
            separacion=8,
        )

        _, self.busqueda_var, self.busqueda_entry = crear_barra_busqueda(
            self,
            etiqueta="Buscar producto (ID, nombre, proveedor o código):",
            al_buscar=self.refresh_table,
            al_limpiar=self.limpiar_busqueda,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho_entrada=30,
            padx=24,
            pady=(6, 0),
        )

        contenedor, self.tabla = crear_tabla_datos(
            self,
            espec_columnas=(
                ("id", "ID", 60, "center"),
                ("nombre", "Nombre", 190, "w"),
                ("marca", "Proveedor", 120, "center"),
                ("categoria", "Categoría", 120, "center"),
                ("precio_sugerido", "Precio sugerido", 120, "e"),
                ("detalle", "Detalle", 100, "center"),
            ),
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            selectmode="browse",
        )
        contenedor.pack(fill="both", expand=True, padx=24, pady=(10, 20))
        self.tabla.bind("<Double-1>", lambda _event: self.editar_producto())
        self.tabla.bind("<ButtonRelease-1>", self._clic_detalle)

        self.refresh_table()
        self.after_idle(self._revisar_requisitos_iniciales)

    def _cargar_catalogos(self) -> None:
        """Sincroniza categorías y proveedores disponibles desde sus controladores."""
        self.categorias = list(CategoriaController.listar() or [])
        self.categoria_opciones = {
            f"{categoria['id']} - {categoria['nombre']}": categoria
            for categoria in self.categorias
        }
        self.proveedores_disponibles = self._listar_proveedores_disponibles()

    def actualizar_categorias(self) -> None:
        """Actualiza las categorías disponibles y sus opciones en el selector."""
        self.categorias = list(CategoriaController.listar() or [])
        self.categoria_opciones = {
            f"{categoria['id']} - {categoria['nombre']}": categoria
            for categoria in self.categorias
        }
        if hasattr(self, "categoria_combo"):
            self.categoria_combo.configure(values=list(self.categoria_opciones))

    def _construir_formulario(self) -> None:
        """Construye los campos principales y el contenedor de atributos dinámicos."""
        form = crear_seccion_formulario(
            self,
            titulo="Nuevo producto",
            color_seccion=self._color_seccion,
            padx=14,
            pady=10,
        )
        form.pack(fill="x", padx=24, pady=(0, 10))

        crear_etiqueta(form, "Nombre", superficie=True).grid(
            row=0, column=0, sticky="w", padx=(0, 10), pady=5
        )
        self.nombre_var = tk.StringVar()
        self.nombre_var.trace_add("write", lambda *_args: self.inferir_categoria())
        crear_campo_entrada(
            form,
            textvariable=self.nombre_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=35,
        ).grid(row=0, column=1, sticky="w", pady=5)

        crear_etiqueta(form, "Categoría", superficie=True).grid(
            row=1, column=0, sticky="w", padx=(0, 10), pady=5
        )
        self.categoria_var = tk.StringVar()
        self.categoria_combo = crear_combobox(
            form,
            valores=list(self.categoria_opciones),
            textvariable=self.categoria_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=35,
            solo_lectura=True,
            al_seleccionar=lambda: self.redibujar_atributos(form),
        )
        self.categoria_combo.grid(row=1, column=1, sticky="w", pady=5)

        crear_etiqueta(form, "Proveedor *", superficie=True).grid(
            row=2, column=0, sticky="w", padx=(0, 10), pady=5
        )
        self.marca_var = tk.StringVar()
        self.marca_combo = crear_combobox(
            form,
            valores=self.proveedores_disponibles,
            textvariable=self.marca_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=35,
            solo_lectura=True,
        )
        self.marca_combo.grid(row=2, column=1, sticky="w", pady=5)

        crear_etiqueta(form, "Precio sugerido de venta", superficie=True).grid(
            row=3, column=0, sticky="w", padx=(0, 10), pady=5
        )
        self.precio_sugerido_var = tk.StringVar(value="0.00")
        crear_campo_entrada(
            form,
            textvariable=self.precio_sugerido_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=35,
            al_enter=self.insertar_producto,
        ).grid(row=3, column=1, sticky="w", pady=5)

        self.atributos_frame = crear_seccion_formulario(
            form,
            titulo="Atributos",
            color_seccion=self._color_seccion,
            padx=10,
            pady=8,
        )
        self.atributos_frame.grid(
            row=4, column=0, columnspan=2, sticky="ew", pady=(8, 0)
        )

    def _poblar_atributos_en_contenedor(
        self,
        contenedor: tk.Misc,
        categoria: dict[str, Any] | None,
        valores_iniciales: dict[str, Any] | None = None,
    ) -> dict[str, tk.StringVar]:
        """Renderiza los combos de atributos de una categoría y devuelve sus variables.

        Args:
            contenedor: Contenedor destino para los controles dinámicos.
            categoria: Diccionario de categoría activa o ``None``.
            valores_iniciales: Valores guardados previamente para cada atributo.

        Returns:
            Diccionario que mapea ``nombre_atributo`` hacia su ``tk.StringVar``.
        """
        for widget in contenedor.winfo_children():
            widget.destroy()
        if categoria is None:
            return {}

        guardados = valores_iniciales if isinstance(valores_iniciales, dict) else {}
        atributos = CategoriaController.listar_atributos(categoria["id"]) or []
        vars_map: dict[str, tk.StringVar] = {}
        for indice, atributo in enumerate(atributos):
            clave = atributo["nombre_atributo"]
            valor_guardado = guardados.get(clave)
            variable = tk.StringVar(
                value="" if valor_guardado is None else str(valor_guardado)
            )
            vars_map[clave] = variable
            crear_etiqueta(
                contenedor, f"{atributo['etiqueta_amigable']} *", superficie=True
            ).grid(row=indice, column=0, sticky="w", padx=(0, 8), pady=2)
            crear_combobox(
                contenedor,
                valores=list(atributo.get("opciones_json") or []),
                textvariable=variable,
                color_seccion=self._color_seccion,
                prefijo_estilo=self._PREFIJO_ESTILO,
                ancho=30,
                solo_lectura=True,
            ).grid(row=indice, column=1, sticky="w", pady=2)
        return vars_map

    def _producto_id_seleccionado(self) -> int | None:
        """Devuelve el ID entero del producto seleccionado en la tabla o ``None``."""
        return requerir_id_seleccionado(
            self,
            self.tabla,
            mensaje="Selecciona un producto para continuar.",
        )

    def _navegar_a_requisito(self, mensaje_titulo: str, mensaje: str, metodo: str) -> None:
        """Solicita ir a una vista de configuración cuando falta un recurso previo."""
        if not messagebox.askyesno(mensaje_titulo, mensaje, parent=self):
            return
        toplevel = self.winfo_toplevel()
        accion = getattr(toplevel, metodo, None)
        if callable(accion):
            accion()

    def _revisar_requisitos_iniciales(self) -> None:
        """Ofrece crear datos requeridos solo después de montar la vista."""
        if not self.winfo_exists():
            return
        if not self.categorias:
            self._navegar_a_requisito(
                "Categoría requerida",
                "No hay categorías configuradas. ¿Quieres crear una categoría "
                "antes de registrar productos?",
                "show_categorias",
            )
            return
        if not self.proveedores_disponibles:
            self._navegar_a_requisito(
                "Proveedor requerido",
                "No hay proveedores registrados. ¿Quieres crear uno antes "
                "de registrar productos?",
                "show_proveedores",
            )

    def limpiar_formulario(self) -> None:
        """Limpia nombre, proveedor, categoría y controles de atributos dinámicos."""
        self.nombre_var.set("")
        self.marca_var.set("")
        self.precio_sugerido_var.set("0.00")
        self.categoria_combo.set("")
        self.redibujar_atributos(None)
        self.actualizar_categorias()
        self.actualizar_proveedores()

    def actualizar_proveedores(self) -> None:
        """Actualiza los proveedores disponibles para asignar a productos."""
        self.proveedores_disponibles = self._listar_proveedores_disponibles()
        if hasattr(self, "marca_combo"):
            self.marca_combo.configure(values=self.proveedores_disponibles)

    @staticmethod
    def _listar_proveedores_disponibles() -> list[str]:
        """Obtiene los nombres de proveedores registrados."""
        proveedores = {
            proveedor["nombre"].strip()
            for proveedor in (ProveedorController.listar() or [])
            if proveedor.get("nombre") and proveedor["nombre"].strip()
        }
        return sorted(proveedores, key=str.casefold)

    def inferir_categoria(self) -> None:
        """Sugiere una categoría según el nombre actual y actualiza sus atributos."""
        categoria = ProductoController.inferir_categoria(self.nombre_var.get())
        if categoria is None:
            return
        etiqueta = f"{categoria['id']} - {categoria['nombre']}"
        if etiqueta in self.categoria_opciones:
            self.categoria_var.set(etiqueta)
            self.redibujar_atributos(None)

    def redibujar_atributos(self, _parent: Any = None) -> None:
        """Dibuja los campos dinámicos de la categoría seleccionada."""
        categoria = self.categoria_opciones.get(self.categoria_var.get())
        self.atributos_form_vars = self._poblar_atributos_en_contenedor(
            self.atributos_frame, categoria
        )

    def limpiar_busqueda(self) -> None:
        """Limpia el término de búsqueda y refresca la tabla."""
        self.busqueda_var.set("")
        self.refresh_table()

    def _recolectar_atributos(self, vars_map: dict[str, tk.StringVar]) -> dict[str, str]:
        """Extrae pares clave/valor no vacíos de un mapa de variables de atributos."""
        return {
            clave: variable.get().strip()
            for clave, variable in vars_map.items()
            if variable.get().strip()
        }

    def insertar_producto(self) -> None:
        """Recoge categoría y atributos y solicita crear el producto."""
        nombre = self.nombre_var.get().strip()
        proveedor_nombre = self.marca_var.get().strip()

        if not nombre:
            messagebox.showwarning(
                "Datos incompletos",
                "El nombre del producto es obligatorio.",
                parent=self,
            )
            return

        if not proveedor_nombre:
            if not self.proveedores_disponibles:
                self._navegar_a_requisito(
                    "Proveedor requerido",
                    "No hay proveedores registrados. ¿Quieres crear uno "
                    "antes de registrar productos?",
                    "show_proveedores",
                )
                return
            messagebox.showwarning(
                "Proveedor requerido",
                "Selecciona un proveedor de la lista.",
                parent=self,
            )
            return

        categoria = self.categoria_opciones.get(self.categoria_var.get())
        if categoria is None:
            if not self.categorias:
                self._navegar_a_requisito(
                    "Categoría requerida",
                    "No hay categorías configuradas. ¿Quieres crear una categoría "
                    "antes de registrar productos?",
                    "show_categorias",
                )
                return
            messagebox.showwarning(
                "Categoría requerida",
                "Selecciona una categoría para cargar sus atributos.",
                parent=self,
            )
            return

        try:
            precio_sugerido = parsear_float_finito(
                self.precio_sugerido_var.get(), "El precio sugerido"
            )
        except ValueError:
            messagebox.showwarning(
                "Precio inválido",
                "El precio sugerido debe ser un número.",
                parent=self,
            )
            return

        atributos = self._recolectar_atributos(self.atributos_form_vars)

        def crear() -> object:
            """Solicita al controlador crear el producto capturado."""
            return ProductoController.crear(
                nombre=nombre,
                precio_venta=precio_sugerido,
                categoria_id=categoria["id"],
                marca=proveedor_nombre,
                atributos_json=atributos,
            )

        def al_crear(_resultado: object) -> None:
            """Actualiza la tabla y confirma el producto creado."""
            self.refresh_table()
            self.limpiar_formulario()
            messagebox.showinfo(
                "Producto insertado",
                "Producto creado correctamente.",
                parent=self,
            )

        ejecutar_accion(
            self,
            crear,
            titulo_error_validacion="Error de validación",
            mensaje_error_inesperado="No se pudo insertar el producto.",
            on_exito=al_crear,
        )

    def importar_perfumes_excel(self) -> None:
        """Selecciona y confirma un Excel para importar perfumes."""
        ruta = filedialog.askopenfilename(
            parent=self,
            title="Seleccionar catálogo de perfumes",
            filetypes=(("Libro de Excel", "*.xlsx"),),
        )
        if not ruta:
            return
        if not messagebox.askyesno(
            "Importar perfumes",
            "Los perfumes nuevos se crearán en la categoría «Perfumes» "
            "con precio 0 y costo sin definir. La importación solo crea "
            "productos; no registra ventas, clientes ni ajustes de inventario. "
            "Los duplicados y las filas inválidas se omitirán.\n\n"
            "¿Deseas continuar?",
            parent=self,
        ):
            return

        def al_importar(resultado: ResultadoImportacionPerfumes) -> None:
            """Actualiza la vista y presenta los resultados por fila."""
            self.actualizar_categorias()
            self.refresh_table()
            lineas = [
                f"Productos importados: {resultado['importados']}",
                f"Filas omitidas: {resultado['omitidos']}",
            ]
            if resultado["errores"]:
                lineas.append("")
                lineas.extend(
                    f"Fila {error['fila']} ({error['perfume'] or 'sin nombre'}): "
                    f"{error['motivo']}"
                    for error in resultado["errores"]
                )
            messagebox.showinfo(
                "Importación de perfumes",
                "\n".join(lineas),
                parent=self,
            )

        ejecutar_accion(
            self,
            lambda: ProductoController.importar_perfumes_desde_excel(ruta),
            titulo_error_validacion="No se pudo importar el Excel",
            mensaje_error_inesperado="No se pudo completar la importación.",
            on_exito=al_importar,
        )

    def editar_producto(self) -> None:
        """Abre un formulario modal para editar el producto seleccionado."""
        producto_id = self._producto_id_seleccionado()
        if producto_id is None:
            return

        try:
            producto = ProductoController.obtener(producto_id)
        except ErrorAplicacion as exc:
            messagebox.showerror("Producto no encontrado", str(exc), parent=self)
            self.refresh_table()
            return

        self.actualizar_categorias()
        self.actualizar_proveedores()

        ventana = crear_ventana_modal(
            self,
            "Editar producto",
            color_seccion=self._color_seccion,
            redimensionable=False,
            modal=True,
        )
        form = tk.Frame(ventana, bg=COLORES["superficie"], padx=18, pady=16)
        form.pack(fill="both", expand=True)

        nombre_var = tk.StringVar(value=producto["nombre"])
        categoria_var = tk.StringVar(
            value=next(
                (
                    etiqueta
                    for etiqueta, categoria in self.categoria_opciones.items()
                    if categoria["id"] == producto["categoria_id"]
                ),
                "",
            )
        )
        marca_var = tk.StringVar(value=producto["marca"] or "")
        precio_base = producto["precio_venta"]
        precio_sugerido_var = tk.StringVar(
            value=f"{float(precio_base if precio_base is not None else 0.0):.2f}"
        )

        atributos_frame = crear_seccion_formulario(
            form,
            titulo="Atributos",
            color_seccion=self._color_seccion,
            padx=8,
            pady=8,
        )
        atributos_frame.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        atributos_vars: dict[str, tk.StringVar] = self._poblar_atributos_en_contenedor(
            atributos_frame,
            self.categoria_opciones.get(categoria_var.get()),
            producto.get("atributos_json"),
        )

        def redibujar_categoria_edicion() -> None:
            """Redibuja atributos dinámicos según la categoría elegida."""
            atributos_vars.clear()
            nuevas = self._poblar_atributos_en_contenedor(
                atributos_frame, self.categoria_opciones.get(categoria_var.get())
            )
            atributos_vars.update(nuevas)

        def guardar_cambios() -> None:
            """Valida y persiste la edición del producto seleccionado."""
            categoria_seleccionada = self.categoria_opciones.get(categoria_var.get())
            if categoria_seleccionada is None:
                messagebox.showwarning(
                    "Categoría requerida",
                    "Selecciona una categoría para el producto.",
                    parent=ventana,
                )
                return
            if not marca_var.get().strip():
                messagebox.showwarning(
                    "Proveedor requerido",
                    "Selecciona un proveedor de la lista.",
                    parent=ventana,
                )
                return

            def actualizar_producto() -> dict[str, Any]:
                """Persiste los cambios y confirma que el producto sigue disponible."""
                actualizado = ProductoController.editar(
                    producto_id,
                    nombre=nombre_var.get(),
                    precio_venta=parsear_float_finito(
                        precio_sugerido_var.get(), "El precio sugerido"
                    ),
                    categoria_id=categoria_seleccionada["id"],
                    marca=marca_var.get(),
                    nuevos_atributos_json=self._recolectar_atributos(atributos_vars),
                    reemplazar_atributos=True,
                )
                if actualizado is None:
                    raise EntidadNoEncontrada("producto", producto_id)
                return actualizado

            def al_actualizar_producto(_resultado: dict[str, Any]) -> None:
                """Cierra el editor, recarga los datos y confirma el éxito."""
                ventana.destroy()
                self.refresh_table()
                self.actualizar_proveedores()
                messagebox.showinfo(
                    "Producto actualizado",
                    "Producto actualizado correctamente.",
                    parent=self,
                )

            ejecutar_accion(
                ventana,
                actualizar_producto,
                titulo_error_validacion="Error de validación",
                mensaje_error_inesperado="No se pudo actualizar el producto.",
                on_exito=al_actualizar_producto,
            )

        crear_etiqueta(form, "Nombre", superficie=True).grid(
            row=0, column=0, sticky="w", pady=5, padx=(0, 10)
        )
        crear_campo_entrada(
            form,
            textvariable=nombre_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=36,
            al_enter=guardar_cambios,
        ).grid(row=0, column=1, pady=5)

        crear_etiqueta(form, "Categoría", superficie=True).grid(
            row=1, column=0, sticky="w", pady=5, padx=(0, 10)
        )
        crear_combobox(
            form,
            valores=list(self.categoria_opciones),
            textvariable=categoria_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=34,
            solo_lectura=True,
            al_seleccionar=redibujar_categoria_edicion,
        ).grid(row=1, column=1, pady=5)

        crear_etiqueta(form, "Proveedor *", superficie=True).grid(
            row=2, column=0, sticky="w", pady=5, padx=(0, 10)
        )
        crear_combobox(
            form,
            valores=self.proveedores_disponibles,
            textvariable=marca_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=34,
            solo_lectura=True,
        ).grid(row=2, column=1, pady=5)

        crear_etiqueta(form, "Precio sugerido de venta", superficie=True).grid(
            row=3, column=0, sticky="w", pady=5, padx=(0, 10)
        )
        crear_campo_entrada(
            form,
            textvariable=precio_sugerido_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=36,
            al_enter=guardar_cambios,
        ).grid(row=3, column=1, pady=5)

        fila_acciones = tk.Frame(form, bg=COLORES["superficie"])
        fila_acciones.grid(
            row=5,
            column=0,
            columnspan=2,
            sticky="ew",
            pady=(12, 0),
        )
        crear_fila_acciones(
            fila_acciones,
            acciones=[
                ("Guardar cambios", guardar_cambios, "primario", "right"),
                ("Cancelar", ventana.destroy, "secundario", "right"),
            ],
            color_seccion=self._color_seccion,
            bg=COLORES["superficie"],
            padx=0,
            pady=0,
            separacion=8,
        )

    def eliminar_producto(self) -> None:
        """Solicita confirmación y elimina el producto seleccionado."""
        producto_id = self._producto_id_seleccionado()
        if producto_id is None:
            return
        if not messagebox.askyesno(
            "Confirmar eliminación",
            f"¿Deseas eliminar el producto ID {producto_id}?",
            parent=self,
        ):
            return

        def al_eliminar(_resultado: object) -> None:
            """Actualiza la vista tras eliminar correctamente el producto."""
            self.refresh_table()
            self.limpiar_formulario()
            messagebox.showinfo(
                "Producto eliminado",
                "Producto eliminado correctamente.",
                parent=self,
            )

        ejecutar_accion(
            self,
            lambda: ProductoController.eliminar(producto_id),
            titulo_error_validacion="No se pudo eliminar el producto",
            mensaje_error_inesperado="No se pudo eliminar el producto.",
            on_exito=al_eliminar,
        )

    def refresh_table(self) -> None:
        """Repuebla la tabla aplicando el término de búsqueda actual."""
        termino = self.busqueda_var.get().strip().casefold()
        ejecutar_accion(
            self,
            lambda: ProductoController.buscar(termino),
            mensaje_error_inesperado="No se pudo cargar el catálogo de productos.",
            on_exito=lambda productos: self._mostrar_productos(list(productos or [])),
        )

    def _mostrar_productos(self, productos: list[dict[str, Any]]) -> None:
        """Presenta el catálogo devuelto por el controlador."""
        filas = [
            [
                producto["id"],
                producto["nombre"],
                producto["marca"] or "",
                producto["categoria_nombre"] or "",
                formatear_moneda(producto["precio_venta"]),
                "Ver detalle",
            ]
            for producto in productos
        ]
        iids = [str(producto["id"]) for producto in productos]
        insertar_filas_alternadas(self.tabla, filas, iids=iids)

    def _clic_detalle(self, event: tk.Event[Any]) -> None:
        """Abre el detalle cuando se pulsa la celda de acción de la tabla."""
        if (
            self.tabla.identify_region(event.x, event.y) == "cell"
            and self.tabla.identify_column(event.x) == "#6"
        ):
            self.ver_detalle()

    def ver_detalle(self) -> None:
        """Muestra una ventana con los datos y atributos del producto seleccionado."""
        producto_id = self._producto_id_seleccionado()
        if producto_id is None:
            return

        try:
            producto = ProductoController.obtener(producto_id)
        except ErrorAplicacion as exc:
            messagebox.showerror("Producto no encontrado", str(exc), parent=self)
            return

        ventana = crear_ventana_modal(
            self,
            f"Detalle del producto #{producto['id']}",
            color_seccion=self._color_seccion,
            redimensionable=False,
            modal=True,
        )

        detalle = tk.Frame(ventana, bg=COLORES["superficie"], padx=18, pady=16)
        detalle.pack(fill="both", expand=True)

        tk.Label(
            detalle,
            text=producto["nombre"],
            font=FUENTE_TARJETA_TITULO,
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))

        atributos = (
            producto["atributos_json"]
            if isinstance(producto.get("atributos_json"), dict)
            else {}
        )
        precio_valor = producto.get("precio_venta")
        campos: list[tuple[str, str]] = [
            ("Proveedor:", producto["marca"] or ""),
            ("Categoría:", producto["categoria_nombre"] or "Sin categoría"),
            (
                "Precio sugerido de venta:",
                f"${float(precio_valor if precio_valor is not None else 0.0):.2f}",
            ),
        ]
        if producto.get("categoria_id") is not None:
            for atributo in (
                CategoriaController.listar_atributos(producto["categoria_id"]) or []
            ):
                valor = atributos.get(atributo["nombre_atributo"])
                texto_valor = (
                    "Sin definir"
                    if valor is None or str(valor).strip() == ""
                    else str(valor)
                )
                campos.append((f"{atributo['etiqueta_amigable']}:", texto_valor))
        elif not atributos:
            campos.append(("Atributos:", "Sin atributos personalizados."))

        for fila, (etiqueta, valor) in enumerate(campos, start=1):
            crear_etiqueta(detalle, etiqueta, superficie=True).grid(
                row=fila, column=0, sticky="w", pady=3, padx=(0, 10)
            )
            crear_etiqueta(detalle, valor, superficie=True).grid(
                row=fila, column=1, sticky="w", pady=3
            )

        crear_boton(
            detalle,
            "Cerrar",
            ventana.destroy,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=5,
        ).grid(row=len(campos) + 1, column=0, columnspan=2, sticky="e", pady=(12, 0))
        
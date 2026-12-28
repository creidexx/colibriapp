"""Vista de productos con categorías y atributos dinámicos."""

import tkinter as tk
from tkinter import messagebox, ttk

from comun.errores import EntidadNoEncontrada, ErrorAplicacion
from controllers.categoria_controller import CategoriaController
from controllers.producto_controller import ProductoController
from controllers.proveedor_controller import ProveedorController
from views.theme import (
    COLORES,
    COLORES_MODULOS,
    FUENTE_ETIQUETA,
    estilo_campo_seccion,
)

from views.components import crear_boton, crear_encabezado_vista
from views.theme import COLORES, COLORES_MODULOS, estilo_campo_seccion

class ProductosView(tk.Frame):
    """Gestiona productos, infiere categorías y presenta atributos configurados."""

    def __init__(self, parent: tk.Misc) -> None:
        """Construye el formulario, los atributos dinámicos y la tabla.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
        super().__init__(parent, bg=COLORES["fondo"])
        self._color_seccion = COLORES_MODULOS["productos"]
        self._estilo_entry = estilo_campo_seccion(
            self, self._color_seccion, clase_base="TEntry", prefijo="Productos"
        )
        self._estilo_combo = estilo_campo_seccion(
            self, self._color_seccion, clase_base="TCombobox", prefijo="Productos"
        )
        self.categorias = CategoriaController.listar()
        self.categoria_opciones = {
            f"{categoria['id']} - {categoria['nombre']}": categoria
            for categoria in self.categorias
        }
        self.proveedores_disponibles = self._listar_proveedores_disponibles()
        self.atributos_form_vars: dict[str, tk.StringVar] = {}
        color_seccion = COLORES_MODULOS["productos"]

        crear_encabezado_vista(
            self,
            titulo="Gestión de productos",
            subtitulo="Catálogo general, inferencia por nombre y atributos dinámicos",
            color_acento=color_seccion,
        )

        form = tk.LabelFrame(
            self,
            text="Nuevo producto",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
            highlightbackground=COLORES["borde"],
            padx=14,
            pady=10,
        )
        form.pack(fill="x", padx=24, pady=(0, 10))

        tk.Label(
            form,
            text="Nombre",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).grid(row=0, column=0, sticky="w", padx=(0, 10), pady=5)
        self.nombre_var = tk.StringVar()
        ttk.Entry(
            form,
            textvariable=self.nombre_var,
            width=35,
            style=self._estilo_entry,
        ).grid(row=0, column=1, sticky="w", pady=5)

        tk.Label(
            form,
            text="Categoría",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).grid(row=1, column=0, sticky="w", padx=(0, 10), pady=5)
        self.categoria_var = tk.StringVar()
        self.categoria_combo = ttk.Combobox(
            form,
            textvariable=self.categoria_var,
            state="readonly",
            width=35,
            values=list(self.categoria_opciones),
            style=self._estilo_combo,
        )
        self.categoria_combo.grid(row=1, column=1, sticky="w", pady=5)
        self.categoria_combo.bind(
            "<<ComboboxSelected>>", lambda _event: self.redibujar_atributos(form)
        )
        self.nombre_var.trace_add("write", lambda *_args: self.inferir_categoria())

        tk.Label(
            form,
            text="Proveedor *",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).grid(row=2, column=0, sticky="w", padx=(0, 10), pady=5)
        self.marca_var = tk.StringVar()
        self.marca_combo = ttk.Combobox(
            form,
            textvariable=self.marca_var,
            state="readonly",
            width=35,
            values=self.proveedores_disponibles,
            style=self._estilo_combo,
        )
        self.marca_combo.grid(row=2, column=1, sticky="w", pady=5)

        tk.Label(
            form,
            text="Precio sugerido de venta",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).grid(row=3, column=0, sticky="w", padx=(0, 10), pady=5)
        self.precio_sugerido_var = tk.StringVar(value="0.00")
        ttk.Entry(
            form,
            textvariable=self.precio_sugerido_var,
            width=35,
            style=self._estilo_entry,
        ).grid(row=3, column=1, sticky="w", pady=5)

        self.atributos_frame = tk.LabelFrame(
            form,
            text="Atributos",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
            highlightbackground=COLORES["borde"],
        )
        self.atributos_frame.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(8, 0))

        buttons = tk.Frame(self, bg=COLORES["fondo"])
        buttons.pack(fill="x", padx=24, pady=5)

        crear_boton(
            buttons,
            "Insertar producto",
            self.insertar_producto,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=5,
        ).pack(side="left", padx=(0, 8))
        crear_boton(
            buttons,
            "Limpiar",
            self.limpiar_formulario,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=5,
        ).pack(side="left", padx=(0, 8))
        crear_boton(
            buttons,
            "Editar seleccionado",
            self.editar_producto,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=5,
        ).pack(side="left", padx=(0, 8))
        crear_boton(
            buttons,
            "Eliminar seleccionado",
            self.eliminar_producto,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=5,
        ).pack(side="left")
        crear_boton(
            buttons,
            "Ver detalle seleccionado",
            self.ver_detalle,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=5,
        ).pack(side="right")

        busqueda = tk.Frame(self, bg=COLORES["fondo"])
        busqueda.pack(fill="x", padx=24, pady=(6, 0))
        tk.Label(
            busqueda,
            text="Buscar producto (ID, nombre, proveedor o código):",
            bg=COLORES["fondo"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).pack(side="left")
        self.busqueda_var = tk.StringVar()
        self.busqueda_entry = ttk.Entry(
            busqueda,
            textvariable=self.busqueda_var,
            width=30,
            style=self._estilo_entry,
        )
        self.busqueda_entry.pack(side="left", padx=8)
        self.busqueda_entry.bind("<Return>", lambda _event: self.refresh_table())
        crear_boton(
            busqueda,
            "Buscar",
            self.refresh_table,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=4,
        ).pack(side="left", padx=4)
        crear_boton(
            busqueda,
            "Limpiar",
            self.limpiar_busqueda,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=4,
        ).pack(side="left", padx=4)

        table_container = tk.Frame(self, bg=COLORES["fondo"])
        table_container.pack(fill="both", expand=True, padx=24, pady=(10, 20))

        self.tabla = ttk.Treeview(
            table_container,
            columns=("id", "nombre", "marca", "categoria", "precio_sugerido", "detalle"),
            show="headings",
        )
        self.tabla.heading("id", text="ID")
        self.tabla.heading("nombre", text="Nombre")
        self.tabla.heading("marca", text="Proveedor")
        self.tabla.heading("categoria", text="Categoría")
        self.tabla.heading("precio_sugerido", text="Precio sugerido")
        self.tabla.heading("detalle", text="Detalle")
        self.tabla.column("id", width=60, anchor="center")
        self.tabla.column("nombre", width=190)
        self.tabla.column("marca", width=120, anchor="center")
        self.tabla.column("categoria", width=120, anchor="center")
        self.tabla.column("precio_sugerido", width=120, anchor="e")
        self.tabla.column("detalle", width=100, anchor="center")
        self.tabla.pack(fill="both", expand=True)
        self.tabla.bind("<Double-1>", lambda _event: self.editar_producto())
        self.tabla.bind("<ButtonRelease-1>", self._clic_detalle)

        self.refresh_table()
        self._programar_revision_requisitos()

    def _programar_revision_requisitos(self) -> None:
        """Difiere el aviso hasta que Tkinter termine de montar la vista.

        Returns:
            None.
        """
        self.after_idle(self._revisar_requisitos_iniciales)

    def _revisar_requisitos_iniciales(self) -> None:
        """Ofrece crear datos requeridos solo después de montar la vista.

        Returns:
            None.
        """
        if not self.winfo_exists():
            return

        if not self.categorias:
            crear = messagebox.askyesno(
                "Categoría requerida",
                "No hay categorías configuradas. ¿Quieres crear una categoría "
                "antes de registrar productos?",
            )
            if crear:
                toplevel = self.winfo_toplevel()
                if hasattr(toplevel, "show_categorias"):
                    toplevel.show_categorias()
        elif not self.proveedores_disponibles:
            crear = messagebox.askyesno(
                "Proveedor requerido",
                "No hay proveedores registrados. ¿Quieres crear uno antes "
                "de registrar productos?",
            )
            if crear:
                toplevel = self.winfo_toplevel()
                if hasattr(toplevel, "show_proveedores"):
                    toplevel.show_proveedores()

    def limpiar_formulario(self) -> None:
        """Limpia nombre, proveedor, categoría y controles de atributos dinámicos."""
        self.nombre_var.set("")
        self.marca_var.set("")
        self.precio_sugerido_var.set("0.00")
        self.categoria_combo.set("")
        self.redibujar_atributos(None)
        self.actualizar_proveedores()

    def actualizar_proveedores(self) -> None:
        """Actualiza los proveedores disponibles para asignar a productos."""
        self.proveedores_disponibles = self._listar_proveedores_disponibles()
        if hasattr(self, "marca_combo"):
            self.marca_combo.configure(values=self.proveedores_disponibles)

    def _listar_proveedores_disponibles(self) -> list[str]:
        """Obtiene los nombres de proveedores registrados."""
        proveedores = {
            proveedor["nombre"].strip()
            for proveedor in ProveedorController.listar()
            if proveedor["nombre"] and proveedor["nombre"].strip()
        }
        return sorted(proveedores, key=str.casefold)

    def inferir_categoria(self) -> None:
        """Sugiere una categoría según el nombre actual y actualiza sus atributos."""
        categoria = ProductoController.inferir_categoria(self.nombre_var.get())
        if categoria is not None:
            etiqueta = f"{categoria['id']} - {categoria['nombre']}"
            if etiqueta in self.categoria_opciones:
                self.categoria_var.set(etiqueta)
                self.redibujar_atributos(None)

    def redibujar_atributos(self, _parent) -> None:
        """Dibuja los campos dinámicos de la categoría seleccionada."""
        for widget in self.atributos_frame.winfo_children():
            widget.destroy()
        self.atributos_form_vars = {}
        categoria = self.categoria_opciones.get(self.categoria_var.get())
        if categoria is None:
            return
        for indice, atributo in enumerate(
            CategoriaController.listar_atributos(categoria["id"])
        ):
            variable = tk.StringVar()
            self.atributos_form_vars[atributo["nombre_atributo"]] = variable
            tk.Label(
                self.atributos_frame,
                text=f"{atributo['etiqueta_amigable']} *",
                bg=COLORES["superficie"],
                fg=COLORES["texto"],
                font=FUENTE_ETIQUETA,
            ).grid(row=indice, column=0, sticky="w", padx=(0, 8), pady=2)
            ttk.Combobox(
                self.atributos_frame,
                textvariable=variable,
                state="readonly",
                width=30,
                values=atributo["opciones_json"] or [],
                style=self._estilo_combo,
            ).grid(row=indice, column=1, sticky="w", pady=2)

    def limpiar_busqueda(self) -> None:
        """Limpia el término de búsqueda y refresca la tabla."""
        self.busqueda_var.set("")
        self.refresh_table()

    def insertar_producto(self) -> None:
        """Recoge categoría y atributos y solicita crear el producto."""
        nombre = self.nombre_var.get().strip()
        proveedor_nombre = self.marca_var.get().strip()

        if not nombre:
            messagebox.showwarning(
                "Datos incompletos", "El nombre del producto es obligatorio."
            )
            return
        if not proveedor_nombre:
            if not self.proveedores_disponibles:
                crear = messagebox.askyesno(
                    "Proveedor requerido",
                    "No hay proveedores registrados. ¿Quieres crear uno "
                    "antes de registrar productos?",
                )
                if crear:
                    toplevel = self.winfo_toplevel()
                    if hasattr(toplevel, "show_proveedores"):
                        toplevel.show_proveedores()
            else:
                messagebox.showwarning(
                    "Proveedor requerido",
                    "Selecciona un proveedor de la lista.",
                )
            return

        categoria = self.categoria_opciones.get(self.categoria_var.get())
        if categoria is None:
            if not self.categorias:
                crear = messagebox.askyesno(
                    "Categoría requerida",
                    "No hay categorías configuradas. ¿Quieres crear una categoría "
                    "antes de registrar productos?",
                )
                if crear:
                    toplevel = self.winfo_toplevel()
                    if hasattr(toplevel, "show_categorias"):
                        toplevel.show_categorias()
                return
            messagebox.showwarning(
                "Categoría requerida",
                "Selecciona una categoría para cargar sus atributos.",
            )
            return

        try:
            atributos = {
                clave: variable.get().strip()
                for clave, variable in self.atributos_form_vars.items()
                if variable.get().strip()
            }
            try:
                precio_sugerido = float(self.precio_sugerido_var.get())
            except ValueError:
                messagebox.showwarning(
                    "Precio inválido",
                    "El precio sugerido debe ser un número.",
                )
                return
            ProductoController.crear(
                nombre=nombre,
                precio_venta=precio_sugerido,
                categoria_id=categoria["id"],
                marca=proveedor_nombre,
                atributos_json=atributos,
            )
            self.refresh_table()
            self.limpiar_formulario()
            messagebox.showinfo("Producto insertado", "Producto creado correctamente.")
        except ErrorAplicacion as exc:
            messagebox.showerror("Error de validación", str(exc))
        except Exception as exc:  # pragma: no cover
            messagebox.showerror("Error", f"No se pudo insertar el producto: {exc}")

    def editar_producto(self) -> None:
        """Abre un formulario modal para editar el producto seleccionado."""
        selected = self.tabla.selection()
        if not selected:
            messagebox.showwarning("Sin selección", "Selecciona un producto para editar.")
            return

        producto_id = int(self.tabla.item(selected[0], "values")[0])
        try:
            producto = ProductoController.obtener(producto_id)
        except ErrorAplicacion as exc:
            messagebox.showerror("Producto no encontrado", str(exc))
            self.refresh_table()
            return

        color_seccion = COLORES_MODULOS["productos"]
        ventana = tk.Toplevel(self)
        ventana.title("Editar producto")
        ventana.configure(bg=COLORES["fondo"])
        ventana.transient(self.winfo_toplevel())
        ventana.resizable(False, False)
        ventana.grab_set()
        form = tk.Frame(ventana, bg=COLORES["superficie"], padx=18, pady=16)
        form.pack(fill="both", expand=True)

        nombre_var = tk.StringVar(value=producto["nombre"])
        categoria_var = tk.StringVar()
        categoria_opciones = {
            f"{categoria['id']} - {categoria['nombre']}": categoria
            for categoria in CategoriaController.listar()
        }
        categoria_combo = ttk.Combobox(
            form,
            textvariable=categoria_var,
            state="readonly",
            width=34,
            values=list(categoria_opciones),
            style=self._estilo_combo,
        )
        categoria_actual = next(
            (
                etiqueta
                for etiqueta, categoria in categoria_opciones.items()
                if categoria["id"] == producto["categoria_id"]
            ),
            "",
        )
        categoria_var.set(categoria_actual)

        tk.Label(form, text="Nombre", bg=COLORES["superficie"]).grid(
            row=0, column=0, sticky="w", pady=5, padx=(0, 10)
        )
        ttk.Entry(
            form,
            textvariable=nombre_var,
            width=36,
            style=self._estilo_entry,
        ).grid(row=0, column=1, pady=5)
        tk.Label(form, text="Categoría", bg=COLORES["superficie"]).grid(
            row=1, column=0, sticky="w", pady=5, padx=(0, 10)
        )
        categoria_combo.grid(row=1, column=1, pady=5)
        marca_var = tk.StringVar(value=producto["marca"] or "")
        precio_sugerido_var = tk.StringVar(
            value=f"{producto['precio_venta']:.2f}"
        )
        proveedores = self._listar_proveedores_disponibles()
        tk.Label(form, text="Proveedor *", bg=COLORES["superficie"]).grid(
            row=2, column=0, sticky="w", pady=5, padx=(0, 10)
        )
        ttk.Combobox(
            form,
            textvariable=marca_var,
            state="readonly",
            width=34,
            values=proveedores,
            style=self._estilo_combo,
        ).grid(row=2, column=1, pady=5)
        tk.Label(form, text="Precio sugerido de venta", bg=COLORES["superficie"]).grid(
            row=3, column=0, sticky="w", pady=5, padx=(0, 10)
        )
        ttk.Entry(
            form,
            textvariable=precio_sugerido_var,
            width=36,
            style=self._estilo_entry,
        ).grid(row=3, column=1, pady=5)

        atributos_frame = tk.LabelFrame(form, text="Atributos", bg=COLORES["superficie"], padx=8, pady=8)
        atributos_frame.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        atributos_vars: dict[str, tk.StringVar] = {}
        categoria_seleccionada = categoria_opciones.get(categoria_var.get())
        if categoria_seleccionada:
            atributos_guardados = (
                producto["atributos_json"]
                if isinstance(producto["atributos_json"], dict)
                else {}
            )
            for indice, atributo in enumerate(
                CategoriaController.listar_atributos(
                    categoria_seleccionada["id"]
                )
            ):
                variable = tk.StringVar(
                    value=str(
                        atributos_guardados.get(atributo["nombre_atributo"], "") or ""
                    )
                )
                atributos_vars[atributo["nombre_atributo"]] = variable
                tk.Label(
                    atributos_frame,
                    text=f"{atributo['etiqueta_amigable']} *",
                    bg=COLORES["superficie"],
                ).grid(
                    row=indice, column=0, sticky="w", padx=(0, 8), pady=2
                )
                ttk.Combobox(
                    atributos_frame,
                    textvariable=variable,
                    state="readonly",
                    width=30,
                    values=atributo["opciones_json"] or [],
                    style=self._estilo_combo,
                ).grid(row=indice, column=1, sticky="w", pady=2)

        def redibujar_categoria_edicion(_event=None) -> None:
            """Redibuja atributos dinámicos según la categoría elegida."""
            for widget in atributos_frame.winfo_children():
                widget.destroy()
            atributos_vars.clear()
            categoria = categoria_opciones.get(categoria_var.get())
            if categoria is None:
                return
            for indice, atributo in enumerate(
                CategoriaController.listar_atributos(categoria["id"])
            ):
                variable = tk.StringVar()
                atributos_vars[atributo["nombre_atributo"]] = variable
                tk.Label(
                    atributos_frame,
                    text=f"{atributo['etiqueta_amigable']} *",
                    bg=COLORES["superficie"],
                ).grid(
                    row=indice, column=0, sticky="w", padx=(0, 8), pady=2
                )
                ttk.Combobox(
                    atributos_frame,
                    textvariable=variable,
                    state="readonly",
                    width=30,
                    values=atributo["opciones_json"] or [],
                    style=self._estilo_combo,
                ).grid(row=indice, column=1, sticky="w", pady=2)

        categoria_combo.bind("<<ComboboxSelected>>", redibujar_categoria_edicion)

        def guardar_cambios() -> None:
            """Valida y persiste la edición del producto seleccionado."""
            categoria_seleccionada = categoria_opciones.get(categoria_var.get())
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
            try:
                actualizado = ProductoController.editar(
                    producto_id,
                    nombre=nombre_var.get(),
                    precio_venta=float(precio_sugerido_var.get()),
                    categoria_id=categoria_seleccionada["id"],
                    marca=marca_var.get(),
                    nuevos_atributos_json={
                        clave: variable.get().strip()
                        for clave, variable in atributos_vars.items()
                        if variable.get().strip()
                    },
                    reemplazar_atributos=True,
                )
                if actualizado is None:
                    raise EntidadNoEncontrada("El producto ya no existe.")
            except ErrorAplicacion as exc:
                messagebox.showerror("Error de validación", str(exc), parent=ventana)
                return
            except Exception as exc:  # pragma: no cover
                messagebox.showerror("Error", f"No se pudo actualizar el producto: {exc}", parent=ventana)
                return

            ventana.destroy()
            self.refresh_table()
            self.actualizar_proveedores()
            messagebox.showinfo("Producto actualizado", "Producto actualizado correctamente.")

        acciones = tk.Frame(form, bg=COLORES["superficie"])
        acciones.grid(row=5, column=0, columnspan=2, sticky="e", pady=(12, 0))
        crear_boton(
            acciones,
            "Cancelar",
            ventana.destroy,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=5,
        ).pack(side="right", padx=(8, 0))
        crear_boton(
            acciones,
            "Guardar cambios",
            guardar_cambios,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=5,
        ).pack(side="right")

    def eliminar_producto(self) -> None:
        """Solicita confirmación y elimina el producto seleccionado."""
        selected = self.tabla.selection()
        if not selected:
            messagebox.showwarning("Sin selección", "Selecciona un producto antes de eliminar.")
            return
        producto_id = int(self.tabla.item(selected[0], "values")[0])

        confirmacion = messagebox.askyesno(
            "Confirmar eliminación",
            f"¿Deseas eliminar el producto ID {producto_id}?",
        )
        if not confirmacion:
            return

        try:
            ProductoController.eliminar(producto_id)
            self.refresh_table()
            self.limpiar_formulario()
            messagebox.showinfo("Producto eliminado", "Producto eliminado correctamente.")
        except Exception as exc:  # pragma: no cover
            messagebox.showerror("Error", f"No se pudo eliminar el producto: {exc}")

    def refresh_table(self) -> None:
        """Repuebla la tabla aplicando el término de búsqueda actual."""
        for row in self.tabla.get_children():
            self.tabla.delete(row)

        termino = self.busqueda_var.get().strip().casefold()
        for producto in ProductoController.buscar(termino):
            self.tabla.insert(
                "",
                "end",
                values=(
                    producto["id"],
                    producto["nombre"],
                    producto["marca"] or "",
                    producto["categoria_nombre"] or "",
                    f"${producto['precio_venta']:.2f}",
                    "Ver detalle",
                ),
            )

    def _clic_detalle(self, event) -> None:
        """Abre el detalle cuando se pulsa la celda de acción de la tabla."""
        region = self.tabla.identify_region(event.x, event.y)
        if region != "cell":
            return
        columna = self.tabla.identify_column(event.x)
        if columna == "#6":
            self.ver_detalle()

    def ver_detalle(self) -> None:
        """Muestra una ventana con los datos y atributos del producto seleccionado."""
        selected = self.tabla.selection()
        if not selected:
            messagebox.showwarning(
                "Sin selección",
                "Selecciona un producto para ver su detalle.",
            )
            return

        producto_id = int(self.tabla.item(selected[0], "values")[0])
        try:
            producto = ProductoController.obtener(producto_id)
        except ErrorAplicacion as exc:
            messagebox.showerror(
                "Producto no encontrado",
                str(exc),
            )
            return

        color_seccion = COLORES_MODULOS["productos"]
        ventana = tk.Toplevel(self)
        ventana.title(f"Detalle del producto #{producto['id']}")
        ventana.configure(bg=COLORES["fondo"])
        ventana.transient(self.winfo_toplevel())
        ventana.resizable(False, False)
        ventana.grab_set()

        detalle = tk.Frame(ventana, bg=COLORES["superficie"], padx=18, pady=16)
        detalle.pack(fill="both", expand=True)
        tk.Label(
            detalle,
            text=producto["nombre"],
            font=("Segoe UI", 14, "bold"),
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        tk.Label(detalle, text="Proveedor:", bg=COLORES["superficie"]).grid(
            row=1, column=0, sticky="w", pady=3
        )
        tk.Label(detalle, text=producto["marca"] or "", bg=COLORES["superficie"]).grid(
            row=1, column=1, sticky="w", pady=3
        )
        tk.Label(detalle, text="Categoría:", bg=COLORES["superficie"]).grid(
            row=2, column=0, sticky="w", pady=3
        )
        tk.Label(
            detalle,
            text=producto["categoria_nombre"] or "Sin categoría",
            bg=COLORES["superficie"],
        ).grid(row=2, column=1, sticky="w", pady=3)
        tk.Label(detalle, text="Precio sugerido de venta:", bg=COLORES["superficie"]).grid(
            row=3, column=0, sticky="w", pady=3
        )
        tk.Label(
            detalle,
            text=f"${producto['precio_venta']:.2f}",
            bg=COLORES["superficie"],
        ).grid(row=3, column=1, sticky="w", pady=3)

        atributos = (
            producto["atributos_json"]
            if isinstance(producto["atributos_json"], dict)
            else {}
        )
        fila = 4
        if producto["categoria_id"] is not None:
            for atributo in CategoriaController.listar_atributos(
                producto["categoria_id"]
            ):
                tk.Label(
                    detalle, text=f"{atributo['etiqueta_amigable']}:", bg=COLORES["superficie"]
                ).grid(row=fila, column=0, sticky="w", pady=3)
                tk.Label(
                    detalle,
                    text=str(
                        atributos.get(atributo["nombre_atributo"], "") or "Sin definir"
                    ),
                    bg=COLORES["superficie"],
                ).grid(row=fila, column=1, sticky="w", pady=3)
                fila += 1
        elif not atributos:
            tk.Label(
                detalle, text="Sin atributos personalizados.", bg=COLORES["superficie"]
            ).grid(row=fila, column=0, columnspan=2, sticky="w", pady=(8, 0))

        crear_boton(
            detalle,
            "Cerrar",
            ventana.destroy,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=5,
        ).grid(row=fila + 1, column=0, columnspan=2, sticky="e", pady=(12, 0))
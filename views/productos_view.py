"""Vista de productos con categorías y atributos dinámicos."""

import tkinter as tk
from tkinter import messagebox, ttk

from comun.errores import ErrorAplicacion, EntidadNoEncontrada
from controllers.producto_controller import ProductoController
from controllers.categoria_controller import CategoriaController
from controllers.proveedor_controller import ProveedorController


class ProductosView(tk.Frame):
    """Gestiona productos, infiere categorías y presenta atributos configurados."""

    def __init__(self, parent):
        """Construye el formulario, los atributos dinámicos y la tabla.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
        super().__init__(parent, bg="white")
        self.controller = ProductoController()
        self.categorias = CategoriaController.listar()
        self.categoria_opciones = {
            f"{categoria['id']} - {categoria['nombre']}": categoria
            for categoria in self.categorias
        }
        self.marcas_disponibles = self._listar_marcas_disponibles()
        self.atributos_form_vars = {}

        tk.Label(self, text="Gestión de productos", font=("Arial", 18, "bold")).pack(pady=(20, 10))

        form = tk.LabelFrame(self, text="Nuevo producto", bg="white", padx=12, pady=8)
        form.pack(fill="x", padx=20, pady=(0, 10))

        tk.Label(form, text="Nombre", bg="white").grid(row=0, column=0, sticky="w", padx=(0, 10), pady=5)
        self.nombre_var = tk.StringVar()
        tk.Entry(form, textvariable=self.nombre_var, width=35).grid(row=0, column=1, sticky="w", pady=5)

        tk.Label(form, text="Categoría", bg="white").grid(row=1, column=0, sticky="w", padx=(0, 10), pady=5)
        self.categoria_var = tk.StringVar()
        self.categoria_combo = ttk.Combobox(
            form,
            textvariable=self.categoria_var,
            state="readonly",
            width=35,
            values=list(self.categoria_opciones),
        )
        self.categoria_combo.grid(row=1, column=1, sticky="w", pady=5)
        self.categoria_combo.bind("<<ComboboxSelected>>", lambda _event: self.redibujar_atributos(form))
        self.nombre_var.trace_add("write", lambda *_args: self.inferir_categoria())

        tk.Label(form, text="Marca *", bg="white").grid(
            row=2, column=0, sticky="w", padx=(0, 10), pady=5
        )
        self.marca_var = tk.StringVar()
        self.marca_combo = ttk.Combobox(
            form,
            textvariable=self.marca_var,
            state="readonly",
            width=35,
            values=self.marcas_disponibles,
        )
        self.marca_combo.grid(row=2, column=1, sticky="w", pady=5)
        tk.Label(
            form,
            text="Precio sugerido de venta",
            bg="white",
        ).grid(row=3, column=0, sticky="w", padx=(0, 10), pady=5)
        self.precio_sugerido_var = tk.StringVar(value="0.00")
        tk.Entry(
            form,
            textvariable=self.precio_sugerido_var,
            width=35,
        ).grid(row=3, column=1, sticky="w", pady=5)
        self.atributos_frame = tk.LabelFrame(form, text="Atributos", bg="white")
        self.atributos_frame.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(8, 0))

        buttons = tk.Frame(self, bg="white")
        buttons.pack(fill="x", padx=20, pady=5)

        ttk.Button(buttons, text="Insertar producto", command=self.insertar_producto).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(buttons, text="Limpiar", command=self.limpiar_formulario).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(buttons, text="Editar seleccionado", command=self.editar_producto).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(buttons, text="Eliminar seleccionado", command=self.eliminar_producto).pack(
            side="left"
        )
        ttk.Button(buttons, text="Ver detalle seleccionado", command=self.ver_detalle).pack(
            side="right"
        )

        busqueda = tk.Frame(self, bg="white")
        busqueda.pack(fill="x", padx=20, pady=(5, 0))
        tk.Label(busqueda, text="Buscar producto (ID, nombre, marca o código):", bg="white").pack(
            side="left"
        )
        self.busqueda_var = tk.StringVar()
        self.busqueda_entry = tk.Entry(busqueda, textvariable=self.busqueda_var, width=30)
        self.busqueda_entry.pack(side="left", padx=8)
        self.busqueda_entry.bind("<Return>", lambda _event: self.refresh_table())
        ttk.Button(busqueda, text="Buscar", command=self.refresh_table).pack(side="left", padx=4)
        ttk.Button(busqueda, text="Limpiar", command=self.limpiar_busqueda).pack(
            side="left", padx=4
        )

        table_container = tk.Frame(self, bg="white")
        table_container.pack(fill="both", expand=True, padx=20, pady=(10, 20))

        self.tabla = ttk.Treeview(
            table_container,
            columns=("id", "nombre", "marca", "categoria", "precio_sugerido", "detalle"),
            show="headings",
        )
        self.tabla.heading("id", text="ID")
        self.tabla.heading("nombre", text="Nombre")
        self.tabla.heading("marca", text="Marca")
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
        elif not self.marcas_disponibles:
            crear = messagebox.askyesno(
                "Marca requerida",
                "No hay marcas ni proveedores registrados. ¿Quieres crear un "
                "proveedor/marca antes de registrar productos?",
            )
            if crear:
                toplevel = self.winfo_toplevel()
                if hasattr(toplevel, "show_proveedores"):
                    toplevel.show_proveedores()

    def limpiar_formulario(self):
        """Limpia nombre, marca, categoría y controles de atributos dinámicos."""
        self.nombre_var.set("")
        self.marca_var.set("")
        self.precio_sugerido_var.set("0.00")
        self.categoria_combo.set("")
        self.redibujar_atributos(None)
        self.actualizar_marcas()

    def actualizar_marcas(self):
        """Actualiza las marcas sugeridas con las marcas ya registradas."""
        self.marcas_disponibles = self._listar_marcas_disponibles()
        if hasattr(self, "marca_combo"):
            self.marca_combo.configure(values=self.marcas_disponibles)

    def _listar_marcas_disponibles(self):
        """Obtiene marcas usadas en productos y nombres de proveedores."""
        marcas = {
            producto["marca"].strip()
            for producto in self.controller.buscar("")
            if producto["marca"] and producto["marca"].strip()
        }
        marcas.update(
            proveedor["nombre"].strip()
            for proveedor in ProveedorController.listar()
            if proveedor["nombre"] and proveedor["nombre"].strip()
        )
        return sorted(marcas, key=str.casefold)

    def inferir_categoria(self):
        """Sugiere una categoría según el nombre actual y actualiza sus atributos."""
        categoria = self.controller.inferir_categoria(self.nombre_var.get())
        if categoria is not None:
            etiqueta = f"{categoria['id']} - {categoria['nombre']}"
            if etiqueta in self.categoria_opciones:
                self.categoria_var.set(etiqueta)
                self.redibujar_atributos(None)

    def redibujar_atributos(self, _parent):
        """Dibuja los campos dinámicos de la categoría seleccionada.

        Args:
            _parent: Parámetro conservado para la llamada del evento de selección.
        """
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
                bg="white",
            ).grid(row=indice, column=0, sticky="w", padx=(0, 8), pady=2)
            ttk.Combobox(
                self.atributos_frame,
                textvariable=variable,
                state="readonly",
                width=30,
                values=atributo["opciones_json"] or [],
            ).grid(row=indice, column=1, sticky="w", pady=2)

    def limpiar_busqueda(self):
        """Limpia el término de búsqueda y refresca la tabla."""
        self.busqueda_var.set("")
        self.refresh_table()

    def insertar_producto(self):
        """Recoge categoría y atributos y solicita crear el producto."""
        nombre = self.nombre_var.get().strip()
        marca = self.marca_var.get().strip()

        if not nombre:
            messagebox.showwarning(
                "Datos incompletos", "El nombre del producto es obligatorio."
            )
            return
        if not marca:
            if not self.marcas_disponibles:
                crear = messagebox.askyesno(
                    "Marca requerida",
                    "No hay marcas disponibles. ¿Quieres crear un proveedor "
                    "para usarlo como marca?",
                )
                if crear:
                    toplevel = self.winfo_toplevel()
                    if hasattr(toplevel, "show_proveedores"):
                        toplevel.show_proveedores()
            else:
                messagebox.showwarning(
                    "Marca requerida",
                    "Selecciona una marca de la lista.",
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
            self.controller.crear(
                nombre=nombre,
                precio_venta=precio_sugerido,
                categoria_id=categoria["id"],
                marca=marca,
                atributos_json=atributos,
            )
            self.refresh_table()
            self.limpiar_formulario()
            messagebox.showinfo("Producto insertado", "Producto creado correctamente.")
        except ErrorAplicacion as exc:
            messagebox.showerror("Error de validación", str(exc))
        except Exception as exc:  # pragma: no cover
            messagebox.showerror("Error", f"No se pudo insertar el producto: {exc}")

    def editar_producto(self):
        """Abre un formulario modal para editar el producto seleccionado."""
        selected = self.tabla.selection()
        if not selected:
            messagebox.showwarning("Sin selección", "Selecciona un producto para editar.")
            return

        producto_id = int(self.tabla.item(selected[0], "values")[0])
        producto = self.controller.obtener(producto_id)
        if producto is None:
            messagebox.showerror("Producto no encontrado", "Actualiza la lista e inténtalo de nuevo.")
            self.refresh_table()
            return

        ventana = tk.Toplevel(self)
        ventana.title("Editar producto")
        ventana.transient(self.winfo_toplevel())
        ventana.resizable(False, False)
        ventana.grab_set()
        form = tk.Frame(ventana, padx=18, pady=16)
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

        tk.Label(form, text="Nombre").grid(row=0, column=0, sticky="w", pady=5, padx=(0, 10))
        tk.Entry(form, textvariable=nombre_var, width=36).grid(row=0, column=1, pady=5)
        tk.Label(form, text="Categoría").grid(row=1, column=0, sticky="w", pady=5, padx=(0, 10))
        categoria_combo.grid(row=1, column=1, pady=5)
        marca_var = tk.StringVar(value=producto["marca"] or "")
        precio_sugerido_var = tk.StringVar(
            value=f"{producto['precio_venta']:.2f}"
        )
        marcas = self._listar_marcas_disponibles()
        tk.Label(form, text="Marca *").grid(row=2, column=0, sticky="w", pady=5, padx=(0, 10))
        ttk.Combobox(
            form,
            textvariable=marca_var,
            state="readonly",
            width=34,
            values=marcas,
        ).grid(row=2, column=1, pady=5)
        tk.Label(form, text="Precio sugerido de venta").grid(
            row=3, column=0, sticky="w", pady=5, padx=(0, 10)
        )
        tk.Entry(
            form,
            textvariable=precio_sugerido_var,
            width=36,
        ).grid(row=3, column=1, pady=5)

        atributos_frame = tk.LabelFrame(form, text="Atributos", padx=8, pady=8)
        atributos_frame.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        atributos_vars = {}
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
                ).grid(
                    row=indice, column=0, sticky="w", padx=(0, 8), pady=2
                )
                ttk.Combobox(
                    atributos_frame,
                    textvariable=variable,
                    state="readonly",
                    width=30,
                    values=atributo["opciones_json"] or [],
                ).grid(row=indice, column=1, sticky="w", pady=2)

        def redibujar_categoria_edicion(_event=None):
            """Recrea los campos dinámicos al cambiar la categoría del producto.

            Args:
                _event: Evento opcional de cambio de categoría.
            """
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
                ).grid(
                    row=indice, column=0, sticky="w", padx=(0, 8), pady=2
                )
                ttk.Combobox(
                    atributos_frame,
                    textvariable=variable,
                    state="readonly",
                    width=30,
                    values=atributo["opciones_json"] or [],
                ).grid(row=indice, column=1, sticky="w", pady=2)

        categoria_combo.bind("<<ComboboxSelected>>", redibujar_categoria_edicion)

        def guardar_cambios():
            """Guarda los datos editados y reemplaza los atributos del producto."""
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
                    "Marca requerida",
                    "Selecciona una marca de la lista.",
                    parent=ventana,
                )
                return
            try:
                actualizado = self.controller.editar(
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
            self.actualizar_marcas()
            messagebox.showinfo("Producto actualizado", "Producto actualizado correctamente.")

        acciones = tk.Frame(form)
        acciones.grid(row=5, column=0, columnspan=2, sticky="e", pady=(12, 0))
        ttk.Button(acciones, text="Cancelar", command=ventana.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(acciones, text="Guardar cambios", command=guardar_cambios).pack(side="right")

    def eliminar_producto(self):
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
            self.controller.eliminar(producto_id)
            self.refresh_table()
            self.limpiar_formulario()
            messagebox.showinfo("Producto eliminado", "Producto eliminado correctamente.")
        except Exception as exc:  # pragma: no cover
            messagebox.showerror("Error", f"No se pudo eliminar el producto: {exc}")

    def refresh_table(self):
        """Repuebla la tabla aplicando el término de búsqueda actual."""
        for row in self.tabla.get_children():
            self.tabla.delete(row)

        termino = self.busqueda_var.get().strip().casefold()
        for producto in self.controller.buscar(termino):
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

    def _clic_detalle(self, event):
        """Abre el detalle cuando se pulsa la celda de acción de la tabla.

        Args:
            event: Evento de clic de Tkinter con las coordenadas de la celda.
        """
        region = self.tabla.identify_region(event.x, event.y)
        if region != "cell":
            return
        columna = self.tabla.identify_column(event.x)
        if columna == "#6":
            self.ver_detalle()

    def ver_detalle(self):
        """Muestra una ventana con los datos y atributos del producto seleccionado."""
        selected = self.tabla.selection()
        if not selected:
            messagebox.showwarning(
                "Sin selección",
                "Selecciona un producto para ver su detalle.",
            )
            return

        producto_id = int(self.tabla.item(selected[0], "values")[0])
        producto = self.controller.obtener(producto_id)
        if producto is None:
            messagebox.showerror(
                "Producto no encontrado",
                "Actualiza la lista e inténtalo de nuevo.",
            )
            return

        ventana = tk.Toplevel(self)
        ventana.title(f"Detalle del producto #{producto['id']}")
        ventana.transient(self.winfo_toplevel())
        ventana.resizable(False, False)
        ventana.grab_set()

        detalle = tk.Frame(ventana, padx=18, pady=16)
        detalle.pack(fill="both", expand=True)
        tk.Label(detalle, text=producto["nombre"], font=("Arial", 14, "bold")).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 10)
        )
        tk.Label(detalle, text="Marca:").grid(row=1, column=0, sticky="w", pady=3)
        tk.Label(detalle, text=producto["marca"] or "").grid(
            row=1, column=1, sticky="w", pady=3
        )
        tk.Label(detalle, text="Categoría:").grid(row=2, column=0, sticky="w", pady=3)
        tk.Label(
            detalle,
            text=producto["categoria_nombre"] or "Sin categoría",
        ).grid(row=2, column=1, sticky="w", pady=3)
        tk.Label(detalle, text="Precio sugerido de venta:").grid(
            row=3, column=0, sticky="w", pady=3
        )
        tk.Label(
            detalle,
            text=f"${producto['precio_venta']:.2f}",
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
                tk.Label(detalle, text=f"{atributo['etiqueta_amigable']}:").grid(
                    row=fila, column=0, sticky="w", pady=3
                )
                tk.Label(
                    detalle,
                    text=str(
                        atributos.get(atributo["nombre_atributo"], "") or "Sin definir"
                    ),
                ).grid(row=fila, column=1, sticky="w", pady=3)
                fila += 1
        elif not atributos:
            tk.Label(detalle, text="Sin atributos personalizados.").grid(
                row=fila, column=0, columnspan=2, sticky="w", pady=(8, 0)
            )

        ttk.Button(detalle, text="Cerrar", command=ventana.destroy).grid(
            row=fila + 1, column=0, columnspan=2, sticky="e", pady=(12, 0)
        )

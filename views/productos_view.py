import tkinter as tk
from tkinter import messagebox, ttk

from controllers.producto_controller import ProductoController
from controllers.proveedor_controller import ProveedorController
from controllers.categoria_controller import CategoriaController
from services.busqueda_services import inferir_categoria_por_nombre


class ProductosView(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="white")
        self.controller = ProductoController()
        self.proveedores = ProveedorController.listar()
        self.proveedor_opciones = {
            f"{proveedor.id} - {proveedor.nombre}": proveedor
            for proveedor in self.proveedores
        }
        self.categorias = CategoriaController.listar()
        self.categoria_opciones = {
            f"{categoria.id} - {categoria.nombre}": categoria
            for categoria in self.categorias
        }
        self.atributos_form_vars = {}

        tk.Label(self, text="Gestión de productos", font=("Arial", 18, "bold")).pack(pady=(20, 10))

        form = tk.LabelFrame(self, text="Nuevo producto", bg="white", padx=12, pady=8)
        form.pack(fill="x", padx=20, pady=(0, 10))

        tk.Label(form, text="Nombre", bg="white").grid(row=0, column=0, sticky="w", padx=(0, 10), pady=5)
        self.nombre_var = tk.StringVar()
        tk.Entry(form, textvariable=self.nombre_var, width=35).grid(row=0, column=1, sticky="w", pady=5)

        tk.Label(form, text="Precio de venta", bg="white").grid(row=1, column=0, sticky="w", padx=(0, 10), pady=5)
        self.precio_var = tk.StringVar()
        tk.Entry(form, textvariable=self.precio_var, width=35).grid(row=1, column=1, sticky="w", pady=5)

        tk.Label(form, text="Proveedor", bg="white").grid(row=2, column=0, sticky="w", padx=(0, 10), pady=5)
        self.proveedor_var = tk.StringVar()
        self.proveedor_combo = ttk.Combobox(
            form,
            textvariable=self.proveedor_var,
            state="readonly",
            width=35,
            values=list(self.proveedor_opciones),
        )
        self.proveedor_combo.grid(row=2, column=1, sticky="w", pady=5)
        tk.Label(form, text="Marca", bg="white").grid(row=3, column=0, sticky="w", padx=(0, 10), pady=5)
        self.marca_var = tk.StringVar()
        tk.Entry(form, textvariable=self.marca_var, width=35).grid(row=3, column=1, sticky="w", pady=5)
        tk.Label(form, text="Precio de compra", bg="white").grid(row=4, column=0, sticky="w", padx=(0, 10), pady=5)
        self.precio_compra_var = tk.StringVar()
        tk.Entry(form, textvariable=self.precio_compra_var, width=35).grid(row=4, column=1, sticky="w", pady=5)
        tk.Label(form, text="Categoría", bg="white").grid(row=5, column=0, sticky="w", padx=(0, 10), pady=5)
        self.categoria_var = tk.StringVar()
        self.categoria_combo = ttk.Combobox(
            form,
            textvariable=self.categoria_var,
            state="readonly",
            width=35,
            values=list(self.categoria_opciones),
        )
        self.categoria_combo.grid(row=5, column=1, sticky="w", pady=5)
        self.categoria_combo.bind("<<ComboboxSelected>>", lambda _event: self.redibujar_atributos(form))
        self.nombre_var.trace_add("write", lambda *_args: self.inferir_categoria())
        self.atributos_frame = tk.LabelFrame(form, text="Atributos", bg="white")
        self.atributos_frame.grid(row=6, column=0, columnspan=2, sticky="ew", pady=(8, 0))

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

        busqueda = tk.Frame(self, bg="white")
        busqueda.pack(fill="x", padx=20, pady=(5, 0))
        tk.Label(busqueda, text="Buscar producto (ID, nombre o proveedor):", bg="white").pack(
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

        self.tabla = ttk.Treeview(table_container, columns=("id", "nombre", "precio", "proveedor"), show="headings")
        self.tabla.heading("id", text="ID")
        self.tabla.heading("nombre", text="Nombre")
        self.tabla.heading("precio", text="Precio")
        self.tabla.heading("proveedor", text="Proveedor")
        self.tabla.column("id", width=60, anchor="center")
        self.tabla.column("nombre", width=190)
        self.tabla.column("precio", width=120, anchor="center")
        self.tabla.column("proveedor", width=120, anchor="center")
        self.tabla.pack(fill="both", expand=True)
        self.tabla.bind("<Double-1>", lambda _event: self.editar_producto())

        self.refresh_table()

    def limpiar_formulario(self):
        self.nombre_var.set("")
        self.precio_var.set("")
        self.proveedor_combo.set("")
        self.marca_var.set("")
        self.precio_compra_var.set("")
        self.categoria_combo.set("")
        self.redibujar_atributos(None)

    def inferir_categoria(self):
        categoria = inferir_categoria_por_nombre(self.nombre_var.get())
        if categoria is not None:
            etiqueta = f"{categoria.id} - {categoria.nombre}"
            if etiqueta in self.categoria_opciones:
                self.categoria_var.set(etiqueta)
                self.redibujar_atributos(None)

    def redibujar_atributos(self, _parent):
        for widget in self.atributos_frame.winfo_children():
            widget.destroy()
        self.atributos_form_vars = {}
        categoria = self.categoria_opciones.get(self.categoria_var.get())
        if categoria is None:
            return
        for indice, atributo in enumerate(
            CategoriaController.listar_atributos(categoria.id)
        ):
            variable = tk.StringVar()
            self.atributos_form_vars[atributo.nombre_atributo] = variable
            tk.Label(
                self.atributos_frame,
                text=atributo.etiqueta_amigable,
                bg="white",
            ).grid(row=indice, column=0, sticky="w", padx=(0, 8), pady=2)
            tk.Entry(
                self.atributos_frame,
                textvariable=variable,
                width=32,
            ).grid(row=indice, column=1, sticky="w", pady=2)

    def limpiar_busqueda(self):
        self.busqueda_var.set("")
        self.refresh_table()

    def insertar_producto(self):
        nombre = self.nombre_var.get().strip()
        precio = self.precio_var.get().strip()
        proveedor = self.proveedor_opciones.get(self.proveedor_var.get())

        if not nombre or not precio or proveedor is None:
            messagebox.showwarning(
                "Datos incompletos", "Nombre, precio y proveedor son obligatorios."
            )
            return

        try:
            categoria = self.categoria_opciones.get(self.categoria_var.get())
            atributos = {
                clave: variable.get().strip()
                for clave, variable in self.atributos_form_vars.items()
                if variable.get().strip()
            }
            self.controller.crear(
                nombre,
                precio,
                proveedor.id,
                marca=self.marca_var.get(),
                categoria_id=categoria.id if categoria else None,
                atributos_json=atributos,
                precio_compra=self.precio_compra_var.get(),
            )
            self.refresh_table()
            self.limpiar_formulario()
            messagebox.showinfo("Producto insertado", "Producto creado correctamente.")
        except ValueError as exc:
            messagebox.showerror("Error de validación", str(exc))
        except Exception as exc:  # pragma: no cover
            messagebox.showerror("Error", f"No se pudo insertar el producto: {exc}")

    def editar_producto(self):
        selected = self.tabla.selection()
        if not selected:
            messagebox.showwarning("Sin selección", "Selecciona un producto para editar.")
            return

        producto_id = int(self.tabla.item(selected[0], "values")[0])
        producto = self.controller.obtener_por_id(producto_id)
        if producto is None:
            messagebox.showerror("Producto no encontrado", "Actualiza la lista e inténtalo de nuevo.")
            self.refresh_table()
            return

        proveedores = ProveedorController.listar()
        opciones = {
            f"{proveedor.id} - {proveedor.nombre}": proveedor
            for proveedor in proveedores
        }
        ventana = tk.Toplevel(self)
        ventana.title("Editar producto")
        ventana.transient(self.winfo_toplevel())
        ventana.resizable(False, False)
        ventana.grab_set()
        form = tk.Frame(ventana, padx=18, pady=16)
        form.pack(fill="both", expand=True)

        nombre_var = tk.StringVar(value=producto.nombre)
        precio_var = tk.StringVar(value=str(producto.precio_venta))
        proveedor_var = tk.StringVar()
        proveedor_combo = ttk.Combobox(
            form,
            textvariable=proveedor_var,
            state="readonly",
            width=34,
            values=list(opciones),
        )
        proveedor_actual = next(
            (etiqueta for etiqueta, proveedor in opciones.items()
             if proveedor.id == producto.proveedor_id),
            "",
        )
        proveedor_var.set(proveedor_actual)

        tk.Label(form, text="Nombre").grid(row=0, column=0, sticky="w", pady=5, padx=(0, 10))
        tk.Entry(form, textvariable=nombre_var, width=36).grid(row=0, column=1, pady=5)
        tk.Label(form, text="Precio de venta").grid(row=1, column=0, sticky="w", pady=5, padx=(0, 10))
        tk.Entry(form, textvariable=precio_var, width=36).grid(row=1, column=1, pady=5)
        tk.Label(form, text="Proveedor").grid(row=2, column=0, sticky="w", pady=5, padx=(0, 10))
        proveedor_combo.grid(row=2, column=1, pady=5)

        def guardar_cambios():
            proveedor_seleccionado = opciones.get(proveedor_var.get())
            if proveedor_seleccionado is None:
                messagebox.showwarning(
                    "Datos incompletos", "Selecciona un proveedor.", parent=ventana
                )
                return
            try:
                actualizado = self.controller.actualizar(
                    producto_id,
                    nombre=nombre_var.get(),
                    precio_venta=precio_var.get(),
                    proveedor_id=proveedor_seleccionado.id,
                )
                if actualizado is None:
                    raise ValueError("El producto ya no existe.")
            except ValueError as exc:
                messagebox.showerror("Error de validación", str(exc), parent=ventana)
                return
            except Exception as exc:  # pragma: no cover
                messagebox.showerror("Error", f"No se pudo actualizar el producto: {exc}", parent=ventana)
                return

            ventana.destroy()
            self.refresh_table()
            messagebox.showinfo("Producto actualizado", "Producto actualizado correctamente.")

        acciones = tk.Frame(form)
        acciones.grid(row=3, column=0, columnspan=2, sticky="e", pady=(12, 0))
        ttk.Button(acciones, text="Cancelar", command=ventana.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(acciones, text="Guardar cambios", command=guardar_cambios).pack(side="right")

    def eliminar_producto(self):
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
        for row in self.tabla.get_children():
            self.tabla.delete(row)

        termino = self.busqueda_var.get().strip().casefold()
        for producto in self.controller.buscar(termino):
            proveedor = producto.proveedor
            self.tabla.insert(
                "",
                "end",
                values=(
                    producto.id,
                    producto.nombre,
                    producto.precio_venta,
                    proveedor.nombre if proveedor else "",
                ),
            )

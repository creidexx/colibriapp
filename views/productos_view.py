import tkinter as tk
from tkinter import messagebox, ttk

from controllers.producto_controller import ProductoController
from controllers.proveedor_controller import ProveedorController


class ProductosView(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="white")
        self.controller = ProductoController()
        self.selected_producto_id = None
        self.proveedores = ProveedorController.listar()
        self.proveedores_por_id = {proveedor.id: proveedor for proveedor in self.proveedores}
        self.indices_proveedor = {
            proveedor.id: indice for indice, proveedor in enumerate(self.proveedores)
        }

        tk.Label(self, text="Gestión de productos", font=("Arial", 18, "bold")).pack(pady=(20, 10))

        form = tk.Frame(self, bg="white")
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
            width=32,
            values=[proveedor.nombre for proveedor in self.proveedores],
        )
        self.proveedor_combo.grid(row=2, column=1, sticky="w", pady=5)

        buttons = tk.Frame(self, bg="white")
        buttons.pack(fill="x", padx=20, pady=5)

        tk.Button(buttons, text="Guardar", command=self.guardar_producto, width=12).pack(side="left", padx=(0, 10))
        tk.Button(buttons, text="Limpiar", command=self.limpiar_formulario, width=12).pack(side="left", padx=(0, 10))
        tk.Button(buttons, text="Eliminar seleccionado", command=self.eliminar_producto, width=18).pack(side="left")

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
        self.tabla.bind("<<TreeviewSelect>>", self.cargar_producto_seleccionado)

        self.refresh_table()

    def limpiar_formulario(self):
        self.selected_producto_id = None
        self.nombre_var.set("")
        self.precio_var.set("")
        self.proveedor_combo.set("")
        self.tabla.selection_remove(self.tabla.selection())

    def guardar_producto(self):
        nombre = self.nombre_var.get().strip()
        precio = self.precio_var.get().strip()
        indice_proveedor = self.proveedor_combo.current()
        proveedor = (
            self.proveedores[indice_proveedor]
            if 0 <= indice_proveedor < len(self.proveedores)
            else None
        )

        if not nombre or not precio or proveedor is None:
            messagebox.showwarning(
                "Datos incompletos", "Nombre, precio y proveedor son obligatorios."
            )
            return

        try:
            if self.selected_producto_id is None:
                self.controller.crear(nombre, precio, proveedor.id)
                messagebox.showinfo("Producto guardado", "Producto creado correctamente.")
            else:
                self.controller.actualizar(
                    self.selected_producto_id,
                    nombre=nombre,
                    precio_venta=precio,
                    proveedor_id=proveedor.id,
                )
                messagebox.showinfo("Producto actualizado", "Producto actualizado correctamente.")
            self.refresh_table()
            self.limpiar_formulario()
        except ValueError as exc:
            messagebox.showerror("Error de validación", str(exc))
        except Exception as exc:  # pragma: no cover
            messagebox.showerror("Error", f"No se pudo guardar el producto: {exc}")

    def cargar_producto_seleccionado(self, event):
        selected = self.tabla.selection()
        if not selected:
            return

        item = self.tabla.item(selected[0])
        self.selected_producto_id = int(item["values"][0])
        self.nombre_var.set(item["values"][1])
        self.precio_var.set(item["values"][2])
        producto = self.controller.obtener_por_id(self.selected_producto_id)
        proveedor = self.proveedores_por_id.get(producto.proveedor_id) if producto else None
        indice = self.indices_proveedor.get(proveedor.id, -1) if proveedor else -1
        self.proveedor_combo.current(indice)

    def eliminar_producto(self):
        if self.selected_producto_id is None:
            messagebox.showwarning("Sin selección", "Selecciona un producto antes de eliminar.")
            return

        confirmacion = messagebox.askyesno(
            "Confirmar eliminación",
            f"¿Deseas eliminar el producto ID {self.selected_producto_id}?",
        )
        if not confirmacion:
            return

        try:
            self.controller.eliminar(self.selected_producto_id)
            self.refresh_table()
            self.limpiar_formulario()
            messagebox.showinfo("Producto eliminado", "Producto eliminado correctamente.")
        except Exception as exc:  # pragma: no cover
            messagebox.showerror("Error", f"No se pudo eliminar el producto: {exc}")

    def refresh_table(self):
        for row in self.tabla.get_children():
            self.tabla.delete(row)

        for producto in self.controller.listar():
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

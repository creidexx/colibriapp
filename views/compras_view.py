import tkinter as tk
from tkinter import messagebox, ttk

from controllers.compra_controller import CompraController
from controllers.producto_controller import ProductoController
from controllers.proveedor_controller import ProveedorController


class ComprasView(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="white")
        self.controller = CompraController()
        self.productos = []
        self.productos_por_id = {}
        self.lineas = {}
        self.siguiente_linea = 0

        tk.Label(self, text="Registro de compras", font=("Arial", 18, "bold")).pack(pady=(15, 8))
        formulario = tk.Frame(self, bg="white")
        formulario.pack(fill="x", padx=20)

        tk.Label(formulario, text="Proveedor", bg="white").grid(row=0, column=0, sticky="w", pady=4)
        self.proveedor_var = tk.StringVar()
        self.proveedor_combo = ttk.Combobox(formulario, textvariable=self.proveedor_var, state="readonly", width=35)
        self.proveedor_combo.grid(row=0, column=1, sticky="w", pady=4)
        self.proveedor_combo.bind("<<ComboboxSelected>>", self.cargar_productos)

        tk.Label(formulario, text="Producto", bg="white").grid(row=1, column=0, sticky="w", pady=4)
        self.producto_var = tk.StringVar()
        self.producto_combo = ttk.Combobox(formulario, textvariable=self.producto_var, state="readonly", width=35)
        self.producto_combo.grid(row=1, column=1, sticky="w", pady=4)

        tk.Label(formulario, text="Cantidad", bg="white").grid(row=2, column=0, sticky="w", pady=4)
        self.cantidad_var = tk.StringVar(value="1")
        tk.Entry(formulario, textvariable=self.cantidad_var, width=12).grid(row=2, column=1, sticky="w", pady=4)
        tk.Label(formulario, text="Costo unitario", bg="white").grid(row=3, column=0, sticky="w", pady=4)
        self.costo_var = tk.StringVar()
        tk.Entry(formulario, textvariable=self.costo_var, width=12).grid(row=3, column=1, sticky="w", pady=4)

        botones = tk.Frame(self, bg="white")
        botones.pack(fill="x", padx=20, pady=8)
        tk.Button(botones, text="Agregar producto", command=self.agregar_linea).pack(side="left", padx=(0, 8))
        tk.Button(botones, text="Quitar seleccionado", command=self.quitar_linea).pack(side="left", padx=(0, 8))
        tk.Button(botones, text="Registrar compra", command=self.registrar).pack(side="left")
        ttk.Button(
            botones, text="Historial de compras", command=self.abrir_historial
        ).pack(side="right")

        self.tabla = ttk.Treeview(
            self, columns=("producto", "cantidad", "costo", "subtotal"), show="headings", height=10
        )
        for columna, titulo in (("producto", "Producto"), ("cantidad", "Cantidad"), ("costo", "Costo unitario"), ("subtotal", "Subtotal")):
            self.tabla.heading(columna, text=titulo)
        self.tabla.column("producto", width=250)
        self.tabla.column("cantidad", width=90, anchor="center")
        self.tabla.column("costo", width=120, anchor="e")
        self.tabla.column("subtotal", width=120, anchor="e")
        self.tabla.pack(fill="both", expand=True, padx=20, pady=8)
        self.total_var = tk.StringVar(value="Total: $0.00")
        tk.Label(self, textvariable=self.total_var, font=("Arial", 12, "bold"), bg="white").pack(anchor="e", padx=20, pady=(0, 12))
        self.cargar_proveedores()

    def cargar_proveedores(self, _event=None):
        proveedores = ProveedorController.listar()
        self.proveedores_por_id = {str(p.id): p for p in proveedores}
        self.proveedor_combo["values"] = [f"{p.id} - {p.nombre}" for p in proveedores]
        if proveedores:
            self.proveedor_combo.current(0)
            self.cargar_productos()

    def cargar_productos(self, _event=None):
        proveedor = self.proveedor_var.get().split(" - ", 1)[0]
        if not proveedor.isdigit():
            self.productos = []
        else:
            self.productos = ProductoController.listar_por_proveedor(int(proveedor))
        self.productos_por_id = {str(p.id): p for p in self.productos}
        self.producto_combo["values"] = [f"{p.id} - {p.nombre}" for p in self.productos]
        if self.productos:
            self.producto_combo.current(0)
        else:
            self.producto_var.set("")

    def agregar_linea(self):
        producto_id = self.producto_var.get().split(" - ", 1)[0]
        if producto_id not in self.productos_por_id:
            messagebox.showwarning("Producto requerido", "Selecciona un producto del proveedor.")
            return
        try:
            cantidad = int(self.cantidad_var.get())
            costo = float(self.costo_var.get())
            if cantidad <= 0 or costo < 0:
                raise ValueError("La cantidad debe ser positiva y el costo no puede ser negativo.")
        except ValueError as exc:
            messagebox.showerror("Datos inválidos", str(exc) or "Cantidad o costo inválidos.")
            return

        producto = self.productos_por_id[producto_id]
        clave = str(self.siguiente_linea)
        self.siguiente_linea += 1
        linea = {"producto_id": producto.id, "cantidad": cantidad, "costo_unitario": round(costo, 2)}
        self.lineas[clave] = linea
        self.tabla.insert(
            "", "end", iid=clave,
            values=(producto.nombre, cantidad, f"${costo:.2f}", f"${cantidad * costo:.2f}"),
        )
        self.actualizar_total()

    def quitar_linea(self):
        for clave in self.tabla.selection():
            self.tabla.delete(clave)
            self.lineas.pop(clave, None)
        self.actualizar_total()

    def actualizar_total(self):
        total = sum(linea["cantidad"] * linea["costo_unitario"] for linea in self.lineas.values())
        self.total_var.set(f"Total: ${total:.2f}")

    def abrir_historial(self):
        from views.compras_historial_window import ComprasHistorialWindow

        ComprasHistorialWindow(self)

    def registrar(self):
        proveedor = self.proveedor_var.get().split(" - ", 1)[0]
        if not proveedor.isdigit() or not self.lineas:
            messagebox.showwarning("Compra incompleta", "Selecciona proveedor y agrega productos.")
            return
        try:
            compra = self.controller.crear(int(proveedor), list(self.lineas.values()))
            messagebox.showinfo("Compra registrada", f"Compra #{compra.id} registrada. Total: ${compra.total:.2f}")
            self.lineas.clear()
            self.tabla.delete(*self.tabla.get_children())
            self.actualizar_total()
        except (ValueError, TypeError) as exc:
            messagebox.showerror("No se pudo registrar", str(exc))
        except Exception as exc:  # pragma: no cover
            messagebox.showerror("Error", f"No se pudo registrar la compra: {exc}")

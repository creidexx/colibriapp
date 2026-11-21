import tkinter as tk
from tkinter import messagebox, ttk

from controllers.compra_controller import CompraController
from controllers.proveedor_controller import ProveedorController


class ComprasHistorialWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.controller = CompraController()
        self.title("Historial de compras")
        self.withdraw()
        self.geometry("1000x640")
        self.minsize(760, 460)
        self.transient(parent.winfo_toplevel())
        self.resizable(True, True)
        self.update_idletasks()
        self._centrar()
        self.bind("<Escape>", lambda _event: self.destroy())

        acciones = tk.Frame(self, padx=16, pady=10)
        acciones.pack(fill="x")
        self.resultados_var = tk.StringVar()
        tk.Label(acciones, textvariable=self.resultados_var).pack(side="left")
        ttk.Button(acciones, text="Actualizar", command=self.actualizar).pack(
            side="right"
        )
        ttk.Button(acciones, text="Cerrar", command=self.destroy).pack(
            side="right", padx=(0, 8)
        )

        self.pestanas = ttk.Notebook(self)
        self.pestanas.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        self._crear_pestana_compras()
        self._crear_pestana_producto()
        self.actualizar()

    def _crear_pestana_compras(self):
        pestana = ttk.Frame(self.pestanas, padding=10)
        self.pestanas.add(pestana, text="Compras")
        filtros = ttk.Frame(pestana)
        filtros.pack(fill="x", pady=(0, 8))

        ttk.Label(filtros, text="Desde (AAAA-MM-DD)").grid(
            row=0, column=0, sticky="w"
        )
        self.desde_var = tk.StringVar()
        ttk.Entry(filtros, textvariable=self.desde_var, width=14).grid(
            row=1, column=0, padx=(0, 10), sticky="w"
        )
        ttk.Label(filtros, text="Hasta (AAAA-MM-DD)").grid(
            row=0, column=1, sticky="w"
        )
        self.hasta_var = tk.StringVar()
        ttk.Entry(filtros, textvariable=self.hasta_var, width=14).grid(
            row=1, column=1, padx=(0, 10), sticky="w"
        )
        ttk.Label(filtros, text="Proveedor").grid(row=0, column=2, sticky="w")
        self.proveedor_var = tk.StringVar(value="Todos")
        self.proveedor_combo = ttk.Combobox(
            filtros, textvariable=self.proveedor_var, state="readonly", width=24
        )
        self.proveedor_combo.grid(row=1, column=2, padx=(0, 10), sticky="w")
        ttk.Label(filtros, text="Campaña / producto / código").grid(
            row=0, column=3, sticky="w"
        )
        self.termino_var = tk.StringVar()
        busqueda = ttk.Entry(filtros, textvariable=self.termino_var, width=30)
        busqueda.grid(row=1, column=3, padx=(0, 10), sticky="ew")
        busqueda.bind("<Return>", lambda _event: self.actualizar())
        ttk.Button(filtros, text="Filtrar", command=self.actualizar).grid(
            row=1, column=4, sticky="ew"
        )
        filtros.columnconfigure(3, weight=1)

        proveedores = ProveedorController.listar()
        self.proveedores_por_id = {
            str(proveedor["id"]): proveedor
            for proveedor in proveedores
        }
        self.proveedor_combo["values"] = ["Todos"] + [
            f"{proveedor['id']} - {proveedor['nombre']}"
            for proveedor in proveedores
        ]

        paneles = ttk.Panedwindow(pestana, orient="vertical")
        paneles.pack(fill="both", expand=True)
        maestro = ttk.Frame(paneles)
        detalle = ttk.Frame(paneles)
        paneles.add(maestro, weight=3)
        paneles.add(detalle, weight=2)

        columnas = (
            "id",
            "fecha",
            "proveedor",
            "referencia",
            "items",
            "total",
        )
        self.tabla = ttk.Treeview(maestro, columns=columnas, show="headings")
        for columna, titulo in zip(
            columnas,
            ("Compra", "Fecha", "Proveedor", "Campaña / referencia", "Unidades", "Total"),
        ):
            self.tabla.heading(columna, text=titulo)
        self.tabla.column("id", width=65, anchor="center")
        self.tabla.column("fecha", width=145)
        self.tabla.column("proveedor", width=160)
        self.tabla.column("referencia", width=190)
        self.tabla.column("items", width=80, anchor="center")
        self.tabla.column("total", width=105, anchor="e")
        self.tabla.pack(fill="both", expand=True)
        self.tabla.bind("<<TreeviewSelect>>", self.mostrar_detalle)
        self.tabla.bind("<Double-1>", self.mostrar_detalle)

        ttk.Label(detalle, text="Detalle de la compra", font=("Arial", 10, "bold")).pack(
            anchor="w", pady=(6, 4)
        )
        columnas_detalle = ("producto", "codigo", "cantidad", "costo", "subtotal")
        self.tabla_detalle = ttk.Treeview(
            detalle, columns=columnas_detalle, show="headings", height=6
        )
        for columna, titulo in zip(
            columnas_detalle,
            ("Producto", "Código de campaña", "Cantidad", "Costo unitario", "Subtotal"),
        ):
            self.tabla_detalle.heading(columna, text=titulo)
        self.tabla_detalle.column("producto", width=220)
        self.tabla_detalle.column("codigo", width=160)
        self.tabla_detalle.column("cantidad", width=80, anchor="center")
        self.tabla_detalle.column("costo", width=120, anchor="e")
        self.tabla_detalle.column("subtotal", width=120, anchor="e")
        self.tabla_detalle.pack(fill="both", expand=True)
        self.total_detalle_var = tk.StringVar()
        ttk.Label(
            detalle, textvariable=self.total_detalle_var, font=("Arial", 10, "bold")
        ).pack(anchor="e", pady=(4, 0))

    def _crear_pestana_producto(self):
        pestana = ttk.Frame(self.pestanas, padding=10)
        self.pestanas.add(pestana, text="Historial por producto")
        ttk.Label(pestana, text="Buscar producto").pack(anchor="w")
        self.producto_var = tk.StringVar()
        self.producto_combo = ttk.Combobox(
            pestana, textvariable=self.producto_var, width=55
        )
        self.producto_combo.pack(anchor="w", fill="x", pady=(2, 10))
        self.producto_combo.bind("<KeyRelease>", self.filtrar_productos)
        self.producto_combo.bind(
            "<<ComboboxSelected>>", self.cargar_historial_producto
        )
        self.productos_por_id = {}
        self.historial_producto = ttk.Treeview(
            pestana,
            columns=("fecha", "proveedor", "referencia", "codigo", "cantidad", "costo"),
            show="headings",
        )
        for columna, titulo in zip(
            ("fecha", "proveedor", "referencia", "codigo", "cantidad", "costo"),
            ("Fecha", "Proveedor", "Campaña / referencia", "Código", "Cantidad", "Costo unitario"),
        ):
            self.historial_producto.heading(columna, text=titulo)
        self.historial_producto.column("fecha", width=150)
        self.historial_producto.column("proveedor", width=160)
        self.historial_producto.column("referencia", width=180)
        self.historial_producto.column("codigo", width=130)
        self.historial_producto.column("cantidad", width=90, anchor="center")
        self.historial_producto.column("costo", width=120, anchor="e")
        self.historial_producto.pack(fill="both", expand=True)

    def mostrar_primero(self):
        self.update_idletasks()
        self._centrar()
        self.deiconify()
        self.lift()
        self.focus_force()
        try:
            self.grab_set()
        except tk.TclError:
            pass

    def actualizar(self):
        proveedor = self.proveedor_var.get()
        proveedor_id = proveedor.split(" - ", 1)[0] if proveedor != "Todos" else None
        try:
            compras = self.controller.listar(
                fecha_desde=self.desde_var.get(),
                fecha_hasta=self.hasta_var.get(),
                proveedor_id=proveedor_id,
                termino=self.termino_var.get(),
            )
        except (ValueError, TypeError) as exc:
            messagebox.showerror("Filtros inválidos", str(exc), parent=self)
            return
        except Exception as exc:
            messagebox.showerror(
                "No se pudo consultar el historial", str(exc), parent=self
            )
            return

        self.tabla.delete(*self.tabla.get_children())
        self.tabla_detalle.delete(*self.tabla_detalle.get_children())
        self.total_detalle_var.set("")
        for compra in compras:
            self.tabla.insert(
                "",
                "end",
                iid=str(compra["id"]),
                values=(
                    compra["id"],
                    compra["fecha"].replace("T", " ")[:16],
                    compra["proveedor"],
                    compra["referencia"],
                    compra["cantidad_unidades"],
                    f'${compra["total"]:.2f}',
                ),
            )
        self.resultados_var.set(f"{len(compras)} compra(s)")

    def mostrar_detalle(self, _event=None):
        seleccion = self.tabla.selection()
        self.tabla_detalle.delete(*self.tabla_detalle.get_children())
        self.total_detalle_var.set("")
        if not seleccion:
            return
        try:
            compra = self.controller.obtener_por_id(int(seleccion[0]))
        except Exception as exc:
            messagebox.showerror(
                "No se pudo consultar la compra", str(exc), parent=self
            )
            return
        if compra is None:
            messagebox.showerror(
                "Compra no encontrada",
                "Actualiza el historial e inténtalo de nuevo.",
                parent=self,
            )
            self.actualizar()
            return

        for linea in compra["detalles"]:
            self.tabla_detalle.insert(
                "",
                "end",
                values=(
                    linea["producto"],
                    linea["codigo_campana_proveedor"],
                    linea["cantidad"],
                    f'${linea["costo_unitario"]:.2f}',
                    f'${linea["subtotal"]:.2f}',
                ),
            )
        self.total_detalle_var.set(f'Total: ${compra["total"]:.2f}')

    def filtrar_productos(self, _event=None):
        texto_actual = self.producto_var.get()
        try:
            productos = self.controller.buscar_productos(None, texto_actual)
        except Exception as exc:
            messagebox.showerror(
                "No se pudo buscar productos", str(exc), parent=self
            )
            return
        self.productos_por_id = {str(item["id"]): item for item in productos}
        self.producto_combo["values"] = [
            f'{item["id"]} - {item["nombre"]}'
            + (f' ({item["marca"]})' if item["marca"] else "")
            for item in productos
        ]
        self.producto_var.set(texto_actual)

    def cargar_historial_producto(self, _event=None):
        producto_id = self.producto_var.get().split(" - ", 1)[0]
        producto = self.productos_por_id.get(producto_id)
        if producto is None:
            return
        try:
            historial = self.controller.historial_producto(producto["id"])
        except Exception as exc:
            messagebox.showerror(
                "No se pudo consultar el historial del producto", str(exc), parent=self
            )
            return
        self.historial_producto.delete(*self.historial_producto.get_children())
        for movimiento in historial:
            self.historial_producto.insert(
                "",
                "end",
                values=(
                    movimiento["fecha"].replace("T", " ")[:16],
                    movimiento["proveedor"],
                    movimiento["referencia"],
                    movimiento["codigo_campana_proveedor"],
                    movimiento["cantidad"],
                    f'${movimiento["costo_unitario"]:.2f}',
                ),
            )

    def _centrar(self):
        padre = self.master.winfo_toplevel()
        px = padre.winfo_rootx()
        py = padre.winfo_rooty()
        pw = padre.winfo_width()
        ph = padre.winfo_height()
        ancho = self.winfo_width()
        alto = self.winfo_height()
        self.geometry(
            f"+{px + max(0, (pw - ancho) // 2)}"
            f"+{py + max(0, (ph - alto) // 2)}"
        )

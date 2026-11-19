import tkinter as tk
from tkinter import messagebox, ttk

from controllers.stock_controller import StockController


class StockDetalleWindow(tk.Toplevel):
    def __init__(self, parent, producto_id):
        super().__init__(parent)
        self.producto_id = producto_id
        self.title("Detalle de inventario")
        self.geometry("700x430")
        self.minsize(580, 350)
        self.transient(parent.winfo_toplevel())

        self.nombre_var = tk.StringVar()
        self.proveedor_var = tk.StringVar()
        self.precio_var = tk.StringVar()
        self.stock_var = tk.StringVar()

        detalle = tk.Frame(self, padx=18, pady=14)
        detalle.pack(fill="x")
        tk.Label(detalle, textvariable=self.nombre_var, font=("Arial", 16, "bold")).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 8)
        )
        tk.Label(detalle, textvariable=self.proveedor_var).grid(
            row=1, column=0, sticky="w", padx=(0, 20)
        )
        tk.Label(detalle, textvariable=self.precio_var).grid(row=1, column=1, sticky="w")
        tk.Label(
            detalle, textvariable=self.stock_var, font=("Arial", 12, "bold")
        ).grid(row=2, column=0, columnspan=2, sticky="w", pady=(8, 0))

        tk.Label(
            self, text="Lotes de inventario", font=("Arial", 11, "bold")
        ).pack(anchor="w", padx=18, pady=(4, 6))
        contenedor = tk.Frame(self)
        contenedor.pack(fill="both", expand=True, padx=18, pady=(0, 10))
        columnas = ("entrada", "fecha", "tipo", "ingresado", "disponible", "motivo")
        self.tabla = ttk.Treeview(contenedor, columns=columnas, show="headings")
        for columna, titulo in zip(
            columnas,
            ("Entrada", "Fecha", "Tipo", "Cantidad ingresada", "Cantidad disponible", "Motivo"),
        ):
            self.tabla.heading(columna, text=titulo)
        self.tabla.column("entrada", width=80, anchor="center")
        self.tabla.column("fecha", width=170)
        self.tabla.column("tipo", width=130)
        self.tabla.column("ingresado", width=150, anchor="center")
        self.tabla.column("disponible", width=160, anchor="center")
        self.tabla.column("motivo", width=180)
        self.tabla.pack(fill="both", expand=True)

        pie = tk.Frame(self, padx=18, pady=10)
        pie.pack(fill="x")
        tk.Label(
            pie,
            text="Registra entradas, salidas y mermas desde el apartado Ajustes de inventario.",
            anchor="w",
        ).pack(side="left", fill="x", expand=True)
        tk.Button(pie, text="Actualizar", command=self.actualizar).pack(side="right")

        self.actualizar()

    def actualizar(self):
        try:
            detalle = StockController.obtener_detalle(self.producto_id)
        except Exception as exc:
            messagebox.showerror(
                "No se pudo consultar el inventario", str(exc), parent=self
            )
            return

        self.nombre_var.set(f"{detalle['nombre']} (ID {detalle['producto_id']})")
        self.proveedor_var.set(f"Proveedor: {detalle['proveedor']}")
        self.precio_var.set(f"Precio de venta: ${detalle['precio_venta']:.2f}")
        self.stock_var.set(f"Existencias disponibles: {detalle['stock']}")
        self.tabla.delete(*self.tabla.get_children())
        for entrada in detalle["entradas"]:
            fecha = entrada["fecha"]
            fecha_texto = fecha.strftime("%Y-%m-%d %H:%M") if fecha else "—"
            self.tabla.insert(
                "",
                "end",
                values=(
                    entrada["entrada_id"],
                    fecha_texto,
                    {
                        "compra": "Compra",
                        "inventario_inicial": "Inventario inicial",
                        "entrada_extra": "Entrada extra",
                    }.get(entrada["tipo"], entrada["tipo"]),
                    entrada["cantidad_ingresada"],
                    entrada["cantidad_restante"],
                    entrada["motivo"] or "",
                ),
            )

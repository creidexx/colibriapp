import tkinter as tk
from tkinter import ttk

from controllers.stock_controller import StockController


class StockView(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="white")
        self.controller = StockController()
        tk.Label(self, text="Inventario y existencias", font=("Arial", 18, "bold")).pack(
            pady=(20, 10)
        )
        tk.Button(self, text="Actualizar", command=self.actualizar).pack(anchor="e", padx=20)

        contenedor = tk.Frame(self, bg="white")
        contenedor.pack(fill="both", expand=True, padx=20, pady=15)
        columnas = ("id", "producto", "proveedor", "precio", "stock")
        self.tabla = ttk.Treeview(contenedor, columns=columnas, show="headings")
        for columna, titulo in zip(
            columnas, ("ID", "Producto", "Proveedor", "Precio de venta", "Existencias")
        ):
            self.tabla.heading(columna, text=titulo)
        self.tabla.column("id", width=55, anchor="center")
        self.tabla.column("producto", width=220)
        self.tabla.column("proveedor", width=180)
        self.tabla.column("precio", width=120, anchor="e")
        self.tabla.column("stock", width=100, anchor="center")
        self.tabla.pack(fill="both", expand=True)
        self.actualizar()

    def actualizar(self):
        for fila in self.tabla.get_children():
            self.tabla.delete(fila)
        for articulo in self.controller.listar():
            self.tabla.insert(
                "", "end",
                values=(
                    articulo["producto_id"], articulo["nombre"], articulo["proveedor"],
                    f"${articulo['precio_venta']:.2f}", articulo["stock"],
                ),
            )

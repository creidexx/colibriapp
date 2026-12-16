"""Vista de existencias con búsqueda y acceso al detalle del inventario."""

import tkinter as tk
from tkinter import ttk

from controllers.stock_controller import StockController


class StockView(tk.Frame):
    """Muestra una lista filtrable de productos y sus existencias."""

    def __init__(self, parent):
        """Construye la vista y carga los productos disponibles.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
        super().__init__(parent, bg="white")
        self.controller = StockController()
        tk.Label(self, text="Inventario y existencias", font=("Arial", 18, "bold")).pack(
            pady=(20, 10)
        )
        busqueda = tk.Frame(self, bg="white")
        busqueda.pack(fill="x", padx=20, pady=(0, 8))
        tk.Label(busqueda, text="Buscar producto (nombre o ID):", bg="white").pack(
            side="left"
        )
        self.busqueda_var = tk.StringVar()
        self.busqueda_entry = tk.Entry(busqueda, textvariable=self.busqueda_var, width=30)
        self.busqueda_entry.pack(side="left", padx=8)
        self.busqueda_entry.bind("<Return>", lambda _event: self.buscar())
        tk.Button(busqueda, text="Buscar", command=self.buscar).pack(side="left", padx=4)
        tk.Button(busqueda, text="Limpiar", command=self.limpiar_busqueda).pack(
            side="left", padx=4
        )
        tk.Button(busqueda, text="Actualizar", command=self.actualizar).pack(
            side="right"
        )
        tk.Button(
            busqueda, text="Movimientos", command=self.abrir_movimientos
        ).pack(side="right", padx=(0, 8))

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
        self.tabla.bind("<Double-1>", self.abrir_detalle_seleccionado)
        acciones = tk.Frame(self, bg="white")
        acciones.pack(fill="x", padx=20, pady=(0, 14))
        self.resultados_var = tk.StringVar()
        tk.Label(acciones, textvariable=self.resultados_var, bg="white").pack(side="left")
        tk.Button(
            acciones,
            text="Ver / gestionar inventario del producto",
            command=self.abrir_detalle_seleccionado,
        ).pack(side="right")
        self.articulos = []
        self.actualizar()

    def actualizar(self):
        """Recarga el inventario desde el controlador y filtra la tabla."""
        self.articulos = self.controller.listar()
        self.buscar()

    def buscar(self):
        """Filtra localmente por identificador, nombre o proveedor."""
        termino = self.busqueda_var.get().strip().casefold()
        for fila in self.tabla.get_children():
            self.tabla.delete(fila)
        resultados = [
            articulo
            for articulo in self.articulos
            if not termino
            or termino in str(articulo["producto_id"]).casefold()
            or termino in articulo["nombre"].casefold()
            or termino in articulo["proveedor"].casefold()
        ]
        for articulo in resultados:
            self.tabla.insert(
                "", "end",
                iid=str(articulo["producto_id"]),
                values=(
                    articulo["producto_id"], articulo["nombre"], articulo["proveedor"],
                    f"${articulo['precio_venta']:.2f}", articulo["stock"],
                ),
            )
        self.resultados_var.set(f"{len(resultados)} producto(s)")
        if len(resultados) == 1:
            self.tabla.selection_set(str(resultados[0]["producto_id"]))

    def limpiar_busqueda(self):
        """Vacía el filtro de inventario."""
        self.busqueda_var.set("")
        self.buscar()

    def abrir_movimientos(self):
        """Abre la ventana de movimientos generales de inventario."""
        from views.stock_movimientos_window import StockMovimientosWindow

        StockMovimientosWindow(self)

    def abrir_detalle_seleccionado(self, _event=None):
        """Abre el detalle del producto seleccionado, si existe selección.

        Args:
            _event: Evento opcional de Tkinter al activar la fila con doble clic.
        """
        seleccion = self.tabla.selection()
        if not seleccion:
            return
        from views.stock_detalle_window import StockDetalleWindow

        StockDetalleWindow(self, int(seleccion[0]))

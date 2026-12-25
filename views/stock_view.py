"""Vista de existencias con búsqueda y acceso al detalle del inventario."""

import tkinter as tk
from tkinter import ttk

from controllers.stock_controller import StockController
from views.theme import (
    COLORES,
    COLORES_MODULOS,
    FUENTE_ETIQUETA,
    crear_boton,
    crear_encabezado_vista,
    estilo_campo_seccion,
)


class StockView(tk.Frame):
    """Muestra una lista filtrable de productos y sus existencias."""

    def __init__(self, parent):
        """Construye la vista y carga los productos disponibles.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
        super().__init__(parent, bg=COLORES["fondo"])
        self._color_seccion = COLORES_MODULOS["stock"]
        self._estilo_entry = estilo_campo_seccion(
            self, self._color_seccion, clase_base="TEntry", prefijo="Stock"
        )
        self._estilo_combo = estilo_campo_seccion(
            self, self._color_seccion, clase_base="TCombobox", prefijo="Stock"
        )
        self.controller = StockController()

        crear_encabezado_vista(
            self,
            titulo="Inventario y existencias",
            subtitulo="Consulta de stock disponible, precios y movimientos",
            color_acento=COLORES_MODULOS["stock"],
        )

        busqueda = tk.Frame(self, bg=COLORES["fondo"])
        busqueda.pack(fill="x", padx=24, pady=(0, 8))
        tk.Label(
            busqueda,
            text="Buscar producto (nombre o ID):",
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
        self.busqueda_entry.bind("<Return>", lambda _event: self.buscar())
        crear_boton(
            busqueda,
            "Buscar",
            self.buscar,
            variante="primario",
            padx=12,
            pady=4,
            color_seccion=self._color_seccion,
        ).pack(side="left", padx=4)
        crear_boton(
            busqueda,
            "Limpiar",
            self.limpiar_busqueda,
            variante="secundario",
            padx=12,
            pady=4,
            color_seccion=self._color_seccion,
        ).pack(side="left", padx=4)
        crear_boton(
            busqueda,
            "Actualizar",
            self.actualizar,
            variante="secundario",
            padx=12,
            pady=4,
            color_seccion=self._color_seccion,
        ).pack(side="right")
        crear_boton(
            busqueda,
            "Movimientos",
            self.abrir_movimientos,
            variante="secundario",
            padx=12,
            pady=4,
            color_seccion=self._color_seccion,
        ).pack(side="right", padx=(0, 8))

        contenedor = tk.Frame(self, bg=COLORES["fondo"])
        contenedor.pack(fill="both", expand=True, padx=24, pady=12)
        columnas = ("id", "producto", "marca", "precio", "stock")
        self.tabla = ttk.Treeview(contenedor, columns=columnas, show="headings")
        for columna, titulo in zip(
            columnas, ("ID", "Producto", "Marca", "Precio de venta", "Existencias")
        ):
            self.tabla.heading(columna, text=titulo)
        self.tabla.column("id", width=55, anchor="center")
        self.tabla.column("producto", width=220)
        self.tabla.column("marca", width=180)
        self.tabla.column("precio", width=120, anchor="e")
        self.tabla.column("stock", width=100, anchor="center")
        self.tabla.pack(fill="both", expand=True)
        self.tabla.bind("<Double-1>", self.abrir_detalle_seleccionado)

        acciones = tk.Frame(self, bg=COLORES["fondo"])
        acciones.pack(fill="x", padx=24, pady=(0, 20))
        self.resultados_var = tk.StringVar()
        tk.Label(
            acciones,
            textvariable=self.resultados_var,
            bg=COLORES["fondo"],
            fg=COLORES["texto_secundario"],
            font=FUENTE_ETIQUETA,
        ).pack(side="left")
        crear_boton(
            acciones,
            "Ver / gestionar inventario del producto",
            self.abrir_detalle_seleccionado,
            variante="primario",
            padx=14,
            pady=5,
            color_seccion=self._color_seccion,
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
            or termino in str(articulo["id"]).casefold()
            or termino in articulo["nombre"].casefold()
            or termino in str(articulo["marca"] or "").casefold()
        ]
        for articulo in resultados:
            self.tabla.insert(
                "",
                "end",
                iid=str(articulo["id"]),
                values=(
                    articulo["id"],
                    articulo["nombre"],
                    articulo["marca"] or "",
                    f"${articulo['precio_venta']:.2f}",
                    articulo["stock"],
                ),
            )
        self.resultados_var.set(f"{len(resultados)} producto(s)")
        if len(resultados) == 1:
            self.tabla.selection_set(str(resultados[0]["id"]))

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
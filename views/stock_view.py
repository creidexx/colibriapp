"""Vista principal de inventario y consulta de existencias."""

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any

from controllers.stock_controller import StockController
from views.stock_detalle_window import StockDetalleWindow
from views.stock_movimientos_window import StockMovimientosWindow
from views.theme import (
    COLORES,
    COLORES_MODULOS,
    estilo_campo_seccion,
)
from views.components import crear_boton, crear_encabezado_vista
from views.theme import COLORES, COLORES_MODULOS, estilo_campo_seccion


class StockView(tk.Frame):
    """Muestra el inventario unificado y permite abrir detalle o movimientos."""

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent, bg=COLORES["fondo"])
        self._color_seccion = COLORES_MODULOS["stock"]
        self._estilo_entry = estilo_campo_seccion(
            self,
            self._color_seccion,
            clase_base="TEntry",
            prefijo="Stock",
        )
        self.articulos: list[dict[str, Any]] = []

        crear_encabezado_vista(
            self,
            titulo="Inventario",
            subtitulo="Existencias actuales, costos y acceso al Kardex de movimientos",
            color_acento=self._color_seccion,
        )

        barra = tk.Frame(self, bg=COLORES["fondo"])
        barra.pack(fill="x", padx=24, pady=(0, 10))

        self.busqueda_var = tk.StringVar()
        entry = ttk.Entry(barra, textvariable=self.busqueda_var, width=32, style=self._estilo_entry)
        entry.pack(side="left", padx=(0, 8))
        entry.bind("<Return>", lambda _e: self.actualizar())

        crear_boton(
            barra,
            "Buscar / Actualizar",
            self.actualizar,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=5,
        ).pack(side="left", padx=(0, 8))
        crear_boton(
            barra,
            "Ver detalle",
            self.abrir_detalle_seleccionado,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=5,
        ).pack(side="left", padx=(0, 8))
        crear_boton(
            barra,
            "Ver movimientos",
            lambda: StockMovimientosWindow(self),
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=5,
        ).pack(side="left")

        contenedor = tk.Frame(
            self,
            bg=COLORES["superficie"],
            highlightthickness=1,
            highlightbackground=COLORES["borde"],
            padx=10,
            pady=10,
        )
        contenedor.pack(fill="both", expand=True, padx=24, pady=(0, 20))

        self.tabla = ttk.Treeview(
            contenedor,
            columns=("id", "producto", "stock", "minimo", "costo"),
            show="headings",
            selectmode="browse",
        )
        for col, text, w, anchor in (
            ("id", "ID", 60, "center"),
            ("producto", "Producto", 280, "w"),
            ("stock", "Stock actual", 100, "center"),
            ("minimo", "Stock mínimo", 100, "center"),
            ("costo", "Costo actual", 110, "e"),
        ):
            self.tabla.heading(col, text=text)
            self.tabla.column(col, width=w, anchor=anchor)
        self.tabla.pack(fill="both", expand=True)
        self.tabla.bind("<Double-1>", self.abrir_detalle_seleccionado)
        self.actualizar()

    def actualizar(self) -> None:
        try:
            self.articulos = list(StockController.listar() or [])
        except Exception as exc:
            messagebox.showerror("Error", f"No se pudo cargar el inventario: {exc}")
            return
        termino = self.busqueda_var.get().strip().lower()
        self.tabla.delete(*self.tabla.get_children())
        for item in self.articulos:
            nombre = str(item.get("nombre") or "")
            if termino and termino not in nombre.lower():
                continue
            costo = float(item.get("costo_actual") or 0.0)
            self.tabla.insert(
                "",
                "end",
                iid=str(item.get("id", "")),
                values=(
                    item.get("id", ""),
                    nombre,
                    item.get("stock_actual", 0),
                    item.get("stock_minimo", 0),
                    f"${costo:.2f}",
                ),
            )

    def abrir_detalle_seleccionado(self, _event: object | None = None) -> None:
        sel = self.tabla.selection()
        if not sel:
            messagebox.showwarning("Sin selección", "Selecciona un producto para ver su detalle.")
            return
        StockDetalleWindow(self, int(sel[0]))
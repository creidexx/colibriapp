"""Ventana de movimientos de inventario (Kardex)."""

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any

from controllers.stock_controller import StockController
from views.theme import (
    COLORES,
    COLORES_MODULOS
)

from views.components import crear_boton, crear_encabezado_vista
from views.theme import COLORES, COLORES_MODULOS


class StockMovimientosWindow(tk.Toplevel):
    """Muestra el historial unificado de movimientos de inventario."""

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent)
        self._color_seccion = COLORES_MODULOS["stock"]
        self.title("Movimientos de inventario")
        self.geometry("920x520")
        self.configure(bg=COLORES["fondo"])
        self.entradas: list[dict[str, Any]] = []

        crear_encabezado_vista(
            self,
            titulo="Movimientos de inventario",
            subtitulo="Kardex unificado de compras, ventas, anulaciones y ajustes",
            color_acento=self._color_seccion,
        )

        barra = tk.Frame(self, bg=COLORES["fondo"])
        barra.pack(fill="x", padx=24, pady=(0, 8))
        crear_boton(
            barra,
            "Actualizar",
            self.actualizar,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=5,
        ).pack(side="left")
        crear_boton(
            barra,
            "Cerrar",
            self.destroy,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=5,
        ).pack(side="right")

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
            columns=("fecha", "producto", "tipo", "cantidad", "anterior", "nuevo", "motivo"),
            show="headings",
        )
        for col, text, w, anchor in (
            ("fecha", "Fecha", 140, "w"),
            ("producto", "Producto", 200, "w"),
            ("tipo", "Tipo", 130, "center"),
            ("cantidad", "Cantidad", 80, "center"),
            ("anterior", "Stock ant.", 85, "center"),
            ("nuevo", "Stock nuevo", 85, "center"),
            ("motivo", "Motivo / ref.", 170, "w"),
        ):
            self.tabla.heading(col, text=text)
            self.tabla.column(col, width=w, anchor=anchor)
        self.tabla.pack(fill="both", expand=True)
        self.actualizar()

    def actualizar(self) -> None:
        try:
            self.entradas = list(StockController.listar_movimientos() or [])
        except Exception as exc:
            messagebox.showerror("Error", f"No se pudieron cargar los movimientos: {exc}", parent=self)
            return
        self.tabla.delete(*self.tabla.get_children())
        for mov in self.entradas:
            self.tabla.insert(
                "",
                "end",
                values=(
                    str(mov.get("fecha") or "")[:16],
                    mov.get("producto") or f"Producto #{mov.get('producto_id', '')}",
                    mov.get("tipo") or mov.get("tipo_movimiento") or "",
                    mov.get("cantidad", 0),
                    mov.get("stock_anterior", ""),
                    mov.get("stock_nuevo", ""),
                    mov.get("motivo") or mov.get("referencia_origen") or "",
                ),
            )
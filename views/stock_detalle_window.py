"""Ventana de detalle de inventario para un producto específico."""

from datetime import datetime
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any

from controllers.stock_controller import StockController
from views.components import crear_boton, crear_encabezado_vista, crear_tarjeta
from views.theme import COLORES, COLORES_MODULOS, FUENTE_ETIQUETA, TipoAnchor


def _formatear_fecha(valor: str | datetime | None) -> str:
    if valor is None:
        return "—"
    if isinstance(valor, datetime):
        return valor.strftime("%Y-%m-%d %H:%M")
    return str(valor).replace("T", " ")[:16]


class StockDetalleWindow(tk.Toplevel):
    """Presenta el resumen de existencias y movimientos de un producto."""

    def __init__(self, parent: tk.Misc, producto_id: int) -> None:
        super().__init__(parent)
        self._color_seccion = COLORES_MODULOS["stock"]
        self.producto_id = producto_id
        self.title("Detalle de inventario")
        self.geometry("760x480")
        self.configure(bg=COLORES["fondo"])

        crear_encabezado_vista(
            self,
            titulo="Detalle de inventario",
            subtitulo=f"Producto #{producto_id}",
            color_acento=self._color_seccion,
        )

        self.resumen = crear_tarjeta(self, color_acento=self._color_seccion)
        self.resumen.pack(fill="x", padx=24, pady=(0, 10))
        self.lbl_resumen = tk.Label(
            self.resumen,
            text="Cargando...",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
            anchor="w",
        )
        self.lbl_resumen.pack(fill="x", padx=12, pady=10)

        contenedor = tk.Frame(
            self,
            bg=COLORES["superficie"],
            highlightthickness=1,
            highlightbackground=COLORES["borde"],
            padx=10,
            pady=10,
        )
        contenedor.pack(fill="both", expand=True, padx=24, pady=(0, 10))

        self.tabla = ttk.Treeview(
            contenedor,
            columns=("fecha", "tipo", "cantidad", "anterior", "nuevo", "motivo"),
            show="headings",
        )
        columnas: tuple[tuple[str, str, int, TipoAnchor], ...] = (
            ("fecha", "Fecha", 140, "w"),
            ("tipo", "Tipo", 130, "center"),
            ("cantidad", "Cantidad", 80, "center"),
            ("anterior", "Stock ant.", 85, "center"),
            ("nuevo", "Stock nuevo", 85, "center"),
            ("motivo", "Motivo / ref.", 170, "w"),
        )
        for col, text, w, anchor in columnas:
            self.tabla.heading(col, text=text)
            self.tabla.column(col, width=w, anchor=anchor)
        self.tabla.pack(fill="both", expand=True)

        barra = tk.Frame(self, bg=COLORES["fondo"])
        barra.pack(fill="x", padx=24, pady=(0, 16))
        crear_boton(
            barra,
            "Actualizar",
            self.cargar,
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

        self.cargar()

    def cargar(self) -> None:
        try:
            detalle: dict[str, Any] = StockController.obtener_detalle(self.producto_id)
        except Exception as exc:
            messagebox.showerror("Error", f"No se pudo cargar el detalle: {exc}", parent=self)
            return
        nombre = detalle.get("nombre", f"Producto #{self.producto_id}")
        stock = detalle.get("stock_actual", 0)
        minimo = detalle.get("stock_minimo", 0)
        costo = float(detalle.get("costo_actual") or 0.0)
        self.lbl_resumen.configure(
            text=f"{nombre}   |   Stock actual: {stock}   |   Stock mínimo: {minimo}   |   Costo actual: ${costo:.2f}"
        )
        self.tabla.delete(*self.tabla.get_children())
        for mov in detalle.get("movimientos", []):
            self.tabla.insert(
                "",
                "end",
                values=(
                    _formatear_fecha(mov.get("fecha")),
                    mov.get("tipo") or mov.get("tipo_movimiento") or "",
                    mov.get("cantidad", 0),
                    mov.get("stock_anterior", ""),
                    mov.get("stock_nuevo", ""),
                    mov.get("motivo") or mov.get("referencia_origen") or "",
                ),
            )
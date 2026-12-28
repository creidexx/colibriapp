"""Vista de historial maestro-detalle de ventas."""

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any

from controllers.producto_controller import ProductoController
from controllers.venta_controller import VentaController
from views.theme import (
    COLORES,
    COLORES_MODULOS,
    estilo_campo_seccion,
)
from views.components import crear_boton, crear_encabezado_vista
from views.theme import COLORES, COLORES_MODULOS, estilo_campo_seccion

class VentasHistorialView(tk.Frame):
    """Lista las ventas registradas, su detalle y permite anular o devolver líneas."""

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent, bg=COLORES["fondo"])
        self._color_seccion = COLORES_MODULOS["ventas"]
        self._estilo_entry = estilo_campo_seccion(
            self,
            self._color_seccion,
            clase_base="TEntry",
            prefijo="VentasHistorial",
        )
        self.venta_detalle_actual: dict[str, Any] | None = None
        self.productos_por_id: dict[str, dict[str, Any]] = {}

        crear_encabezado_vista(
            self,
            titulo="Historial de ventas",
            subtitulo="Consulta de tickets, detalle de líneas y anulaciones controladas",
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
        ).pack(side="left", padx=(0, 8))
        crear_boton(
            barra,
            "Anular venta seleccionada",
            self.anular_venta_seleccionada,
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
            columns=("id", "fecha", "cliente", "estado", "total"),
            show="headings",
            selectmode="browse",
        )
        for col, text, w, anchor in (
            ("id", "Ticket", 80, "center"),
            ("fecha", "Fecha", 150, "w"),
            ("cliente", "Cliente", 200, "w"),
            ("estado", "Estado", 110, "center"),
            ("total", "Total", 110, "e"),
        ):
            self.tabla.heading(col, text=text)
            self.tabla.column(col, width=w, anchor=anchor)
        self.tabla.pack(fill="both", expand=True)
        self.actualizar()

    def actualizar(self) -> None:
        try:
            self.productos_por_id = {
                str(item["id"]): item for item in (ProductoController.listar() or [])
            }
            ventas = VentaController.listar() or []
        except Exception as exc:
            messagebox.showerror("Error", f"No se pudo cargar el historial de ventas: {exc}")
            return
        self.tabla.delete(*self.tabla.get_children())
        for venta in ventas:
            total = float(venta.get("total") or 0.0)
            self.tabla.insert(
                "",
                "end",
                iid=str(venta.get("id", "")),
                values=(
                    venta.get("id", ""),
                    str(venta.get("fecha") or "")[:16],
                    venta.get("cliente_nombre") or "Venta mostrador",
                    venta.get("estado") or "COMPLETADA",
                    f"${total:.2f}",
                ),
            )

    def anular_venta_seleccionada(self) -> None:
        sel = self.tabla.selection()
        if not sel:
            messagebox.showwarning("Sin selección", "Selecciona una venta para anular.")
            return
        venta_id = int(sel[0])
        if not messagebox.askyesno("Confirmar anulación", f"¿Anular la venta #{venta_id}?"):
            return
        try:
            VentaController.anular(venta_id)
        except Exception as exc:
            messagebox.showerror("No se pudo anular", str(exc))
            return
        self.actualizar()
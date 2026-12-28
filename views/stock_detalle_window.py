"""Ventana de detalle de inventario para un producto específico."""

from __future__ import annotations

from datetime import datetime
import tkinter as tk
from tkinter import messagebox
from typing import Any

from controllers.stock_controller import StockController
from views.components import (
    AccionBoton,
    crear_encabezado_vista,
    crear_etiqueta,
    crear_fila_acciones,
    crear_tabla_datos,
    crear_tarjeta,
    insertar_filas_alternadas,
)
from views.theme import COLORES, COLORES_MODULOS


def _formatear_fecha(valor: str | datetime | None) -> str:
    """Formatea una fecha o marca de tiempo para su lectura en tabla."""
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
        self.transient(parent.winfo_toplevel())

        crear_encabezado_vista(
            self,
            titulo="Detalle de inventario",
            subtitulo=f"Producto #{producto_id}",
            color_acento=self._color_seccion,
            etiqueta_seccion="Inventario",
        )

        self.resumen = crear_tarjeta(self, color_acento=self._color_seccion)
        self.resumen.pack(fill="x", padx=24, pady=(0, 10))
        self.lbl_resumen = crear_etiqueta(self.resumen, "Cargando...", superficie=True)
        self.lbl_resumen.configure(anchor="w")
        self.lbl_resumen.pack(fill="x", padx=12, pady=10)

        cont_tabla, self.tabla = crear_tabla_datos(
            self,
            espec_columnas=(
                ("fecha", "Fecha", 140, "w"),
                ("tipo", "Tipo", 130, "center"),
                ("cantidad", "Cantidad", 80, "center"),
                ("anterior", "Stock ant.", 85, "center"),
                ("nuevo", "Stock nuevo", 85, "center"),
                ("motivo", "Motivo / ref.", 170, "w"),
            ),
            color_seccion=self._color_seccion,
            prefijo_estilo="StockDetalle",
            selectmode="browse",
        )
        cont_tabla.pack(fill="both", expand=True, padx=24, pady=(0, 10))

        acciones: list[AccionBoton] = [
            ("Actualizar", self.cargar, "primario", "left"),
            ("Cerrar", self.destroy, "secundario", "right"),
        ]
        crear_fila_acciones(
            self,
            acciones=acciones,
            color_seccion=self._color_seccion,
            padx=24,
            pady=(0, 16),
            separacion=8,
        )

        self.cargar()

    def cargar(self) -> None:
        """Consulta el detalle de stock y repuebla la tabla de movimientos."""
        try:
            detalle: dict[str, Any] = StockController.obtener_detalle(self.producto_id)
        except Exception as exc:
            messagebox.showerror(
                "Error", f"No se pudo cargar el detalle: {exc}", parent=self
            )
            return

        nombre = detalle.get("nombre", f"Producto #{self.producto_id}")
        stock = detalle.get("stock_actual", 0)
        minimo = detalle.get("stock_minimo", 0)
        costo = float(detalle.get("costo_actual") or 0.0)
        self.lbl_resumen.configure(
            text=(
                f"{nombre}   |   Stock actual: {stock}   |   "
                f"Stock mínimo: {minimo}   |   Costo actual: ${costo:.2f}"
            )
        )

        movimientos = list(detalle.get("movimientos") or [])
        filas = [
            [
                _formatear_fecha(mov.get("fecha")),
                mov.get("tipo") or mov.get("tipo_movimiento") or "",
                mov.get("cantidad", 0),
                mov.get("stock_anterior", ""),
                mov.get("stock_nuevo", ""),
                mov.get("motivo") or mov.get("referencia_origen") or "",
            ]
            for mov in movimientos
        ]
        insertar_filas_alternadas(self.tabla, filas)
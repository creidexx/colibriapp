"""Vista principal de inventario y consulta de existencias."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox
from typing import Any

from controllers.stock_controller import StockController
from views.components import (
    AccionBoton,
    crear_campo_entrada,
    crear_encabezado_vista,
    crear_fila_acciones,
    crear_tabla_datos,
    insertar_filas_alternadas,
    obtener_iid_seleccionado,
)
from views.stock_detalle_window import StockDetalleWindow
from views.stock_movimientos_window import StockMovimientosWindow
from views.theme import COLORES, COLORES_MODULOS


class StockView(tk.Frame):
    """Muestra el inventario unificado y permite abrir detalle o movimientos."""

    _PREFIJO_ESTILO = "Stock"

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent, bg=COLORES["fondo"])
        self._color_seccion = COLORES_MODULOS["stock"]
        self.articulos: list[dict[str, Any]] = []

        crear_encabezado_vista(
            self,
            titulo="Inventario",
            subtitulo="Existencias actuales, costos y acceso al Kardex de movimientos",
            color_acento=self._color_seccion,
            etiqueta_seccion="Inventario",
        )

        barra = tk.Frame(self, bg=COLORES["fondo"])
        barra.pack(fill="x", padx=24, pady=(0, 10))

        self.busqueda_var = tk.StringVar()
        crear_campo_entrada(
            barra,
            textvariable=self.busqueda_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=32,
            al_enter=self.actualizar,
        ).pack(side="left", padx=(0, 8))

        acciones: list[AccionBoton] = [
            ("Buscar / Actualizar", self.actualizar, "primario", "left"),
            ("Ver detalle", self.abrir_detalle_seleccionado, "secundario", "left"),
            ("Ver movimientos", self._abrir_movimientos, "secundario", "left"),
        ]
        crear_fila_acciones(
            barra,
            acciones=acciones,
            color_seccion=self._color_seccion,
            bg=COLORES["fondo"],
            padx=0,
            pady=0,
            separacion=8,
        ).pack(side="left")

        contenedor, self.tabla = crear_tabla_datos(
            self,
            espec_columnas=(
                ("id", "ID", 60, "center"),
                ("producto", "Producto", 280, "w"),
                ("stock", "Stock actual", 100, "center"),
                ("minimo", "Stock mínimo", 100, "center"),
                ("costo", "Costo actual", 110, "e"),
            ),
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            selectmode="browse",
        )
        contenedor.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        self.tabla.bind("<Double-1>", self.abrir_detalle_seleccionado)
        self.actualizar()

    def _abrir_movimientos(self) -> None:
        """Abre la ventana del Kardex de movimientos de inventario."""
        StockMovimientosWindow(self)

    def actualizar(self) -> None:
        """Consulta el inventario y actualiza la tabla según el filtro actual."""
        try:
            self.articulos = list(StockController.listar() or [])
        except Exception as exc:
            messagebox.showerror(
                "Error", f"No se pudo cargar el inventario: {exc}", parent=self
            )
            return

        termino = self.busqueda_var.get().strip().lower()
        filas: list[list[object]] = []
        iids: list[str] = []
        for item in self.articulos:
            nombre = str(item.get("nombre") or "")
            if termino and termino not in nombre.lower():
                continue
            costo = float(item.get("costo_actual") or 0.0)
            filas.append(
                [
                    item.get("id", ""),
                    nombre,
                    item.get("stock_actual", 0),
                    item.get("stock_minimo", 0),
                    f"${costo:.2f}",
                ]
            )
            iids.append(str(item.get("id", "")))

        insertar_filas_alternadas(self.tabla, filas, iids=iids)

    def abrir_detalle_seleccionado(self, _event: object | None = None) -> None:
        """Abre la ventana de detalle para el producto seleccionado."""
        iid = obtener_iid_seleccionado(self.tabla)
        if iid is None:
            messagebox.showwarning(
                "Sin selección",
                "Selecciona un producto para ver su detalle.",
                parent=self,
            )
            return
        StockDetalleWindow(self, int(iid))
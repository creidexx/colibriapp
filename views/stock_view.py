"""Vista principal de inventario y consulta de existencias."""

from __future__ import annotations

import tkinter as tk
from typing import Any

from controllers.stock_controller import StockController
from views.components import (
    AccionBoton,
    crear_campo_entrada,
    crear_encabezado_vista,
    crear_fila_acciones,
    crear_tabla_datos,
    insertar_filas_alternadas,
)
from views.stock_detalle_window import StockDetalleWindow
from views.stock_movimientos_window import StockMovimientosWindow
from views.theme import COLORES, COLORES_MODULOS
from views.ui_helpers import (
    ejecutar_accion,
    formatear_moneda,
    requerir_id_seleccionado,
)


class StockView(tk.Frame):
    """Muestra el inventario unificado y permite abrir detalle o movimientos."""

    _PREFIJO_ESTILO = "Stock"

    def __init__(self, parent: tk.Misc) -> None:
        """Construye el filtro y la tabla de inventario.

        Args:
            parent: Widget Tkinter que contendrá la vista.
        """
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
        ejecutar_accion(
            self,
            StockController.listar,
            mensaje_error_inesperado="No se pudo cargar el inventario.",
            on_exito=self._mostrar_articulos,
        )

    def _mostrar_articulos(self, articulos: list[dict[str, Any]]) -> None:
        """Filtra y presenta los artículos devueltos por el controlador.

        Args:
            articulos: Inventario unificado consultado.
        """
        self.articulos = list(articulos or [])
        termino = self.busqueda_var.get().strip().casefold()
        filas: list[list[object]] = []
        iids: list[str] = []

        for item in self.articulos:
            nombre = str(item.get("nombre") or "")
            item_id = item.get("id")
            if termino and termino not in nombre.casefold() and termino != str(item_id or "").casefold():
                continue
            costo_raw = item.get("costo_actual")
            stock_raw = item.get("stock_actual")
            minimo_raw = item.get("stock_minimo")
            costo = formatear_moneda(0.0 if costo_raw is None else costo_raw)
            filas.append(
                [
                    "" if item_id is None else item_id,
                    nombre,
                    0 if stock_raw is None else stock_raw,
                    0 if minimo_raw is None else minimo_raw,
                    costo,
                ]
            )
            iids.append(str(item_id or ""))

        insertar_filas_alternadas(self.tabla, filas, iids=iids)

    def abrir_detalle_seleccionado(self, _event: object | None = None) -> None:
        """Abre la ventana de detalle para el producto seleccionado."""
        producto_id = requerir_id_seleccionado(
            self,
            self.tabla,
            mensaje="Selecciona un producto para ver su detalle.",
        )
        if producto_id is None:
            return
        StockDetalleWindow(self, producto_id)
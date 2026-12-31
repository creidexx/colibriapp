"""Ventana de movimientos de inventario (Kardex)."""

from __future__ import annotations

import tkinter as tk
from typing import Any

from controllers.stock_controller import StockController
from views.components import (
    AccionBoton,
    crear_encabezado_vista,
    crear_etiqueta,
    crear_fila_acciones,
    crear_tabla_datos,
    insertar_filas_alternadas,
)
from views.theme import COLORES, COLORES_MODULOS
from views.ui_helpers import ejecutar_accion, formatear_fecha, resolver_campo


class StockMovimientosWindow(tk.Toplevel):
    """Muestra el historial unificado de movimientos de inventario."""

    _PREFIJO_ESTILO = "StockMovimientos"

    def __init__(self, parent: tk.Misc) -> None:
        """Construye la tabla de Kardex y carga los movimientos iniciales.

        Args:
            parent: Ventana propietaria del historial.
        """
        super().__init__(parent)
        self._color_seccion: str = COLORES_MODULOS["stock"]
        self.title("Movimientos de inventario")
        self.geometry("920x520")
        self.configure(bg=COLORES["fondo"])
        self.transient(parent.winfo_toplevel())
        self.entradas: list[dict[str, Any]] = []

        crear_encabezado_vista(
            self,
            titulo="Movimientos de inventario",
            subtitulo="Kardex unificado de compras, ventas, anulaciones y ajustes",
            color_acento=self._color_seccion,
            etiqueta_seccion="Inventario",
        )

        self._construir_acciones()
        self._construir_tabla()
        self.actualizar()

    def _construir_acciones(self) -> None:
        """Crea la barra superior de acciones y el contador de registros."""
        acciones: list[AccionBoton] = [
            ("Actualizar", self.actualizar, "primario", "left"),
            ("Cerrar", self.destroy, "secundario", "right"),
        ]
        fila = crear_fila_acciones(
            self,
            acciones=acciones,
            color_seccion=self._color_seccion,
            padx=24,
            pady=(0, 8),
            separacion=8,
        )
        self.contador_var = tk.StringVar(value="0 movimiento(s)")
        etiqueta_contador = crear_etiqueta(fila, "", muta_secundario=True)
        etiqueta_contador.configure(textvariable=self.contador_var)
        etiqueta_contador.pack(side="left", padx=(12, 0))

    def _construir_tabla(self) -> None:
        """Construye la tabla principal del Kardex con scroll."""
        contenedor, self.tabla = crear_tabla_datos(
            self,
            espec_columnas=(
                ("fecha", "Fecha", 140, "w"),
                ("producto", "Producto", 200, "w"),
                ("tipo", "Tipo", 130, "center"),
                ("cantidad", "Cantidad", 80, "center"),
                ("anterior", "Stock ant.", 85, "center"),
                ("nuevo", "Stock nuevo", 85, "center"),
                ("motivo", "Motivo / ref.", 170, "w"),
            ),
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            selectmode="browse",
        )
        contenedor.pack(fill="both", expand=True, padx=24, pady=(0, 20))

    def actualizar(self) -> None:
        """Consulta el Kardex y repuebla la tabla de movimientos."""
        ejecutar_accion(
            self,
            StockController.listar_movimientos,
            mensaje_error_inesperado="No se pudieron cargar los movimientos.",
            on_exito=self._mostrar_movimientos,
        )

    def _mostrar_movimientos(self, movimientos: list[dict[str, Any]]) -> None:
        """Actualiza la tabla con el resultado del controlador.

        Args:
            movimientos: Movimientos del inventario unificado.
        """
        self.entradas = list(movimientos or [])
        filas: list[list[Any]] = []

        for mov in self.entradas:
            producto_nombre = mov.get("producto")
            if not producto_nombre:
                prod_id = mov.get("producto_id")
                producto_nombre = (
                    f"Producto #{prod_id}" if prod_id is not None else ""
                )

            cantidad_raw = mov.get("cantidad")
            stock_ant_raw = mov.get("stock_anterior")
            stock_nuevo_raw = mov.get("stock_nuevo")

            filas.append(
                [
                    formatear_fecha(mov.get("fecha")),
                    producto_nombre,
                    resolver_campo(mov, ("tipo", "tipo_movimiento"), ""),
                    0 if cantidad_raw is None else cantidad_raw,
                    "" if stock_ant_raw is None else stock_ant_raw,
                    "" if stock_nuevo_raw is None else stock_nuevo_raw,
                    resolver_campo(mov, ("motivo", "referencia_origen"), ""),
                ]
            )

        insertar_filas_alternadas(self.tabla, filas)
        self.contador_var.set(f"{len(self.entradas)} movimiento(s)")
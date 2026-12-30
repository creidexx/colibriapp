"""Ventana de detalle de inventario para un producto específico."""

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
    crear_tarjeta,
    insertar_filas_alternadas,
)
from views.theme import COLORES, COLORES_MODULOS
from views.ui_helpers import (
    ejecutar_accion,
    formatear_fecha,
    formatear_moneda,
    resolver_campo,
)


class StockDetalleWindow(tk.Toplevel):
    """Presenta el resumen de existencias y movimientos de un producto."""

    def __init__(self, parent: tk.Misc, producto_id: int) -> None:
        """Inicializa la ventana para el producto indicado.

        Args:
            parent: Ventana propietaria de este detalle.
            producto_id: Identificador del producto consultado.
        """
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
        """Carga los datos actuales de inventario."""
        self.actualizar()

    def actualizar(self) -> None:
        """Consulta el detalle de stock y repuebla la tabla de movimientos."""
        ejecutar_accion(
            self,
            lambda: StockController.obtener_detalle(self.producto_id),
            mensaje_error_inesperado="No se pudo cargar el detalle de inventario.",
            on_exito=lambda detalle: StockDetalleWindow._mostrar_detalle(
                self, detalle
            ),
        )

    def _mostrar_detalle(self, detalle: dict[str, Any]) -> None:
        """Presenta los datos de inventario que devolvió el controlador.

        Args:
            detalle: Resumen de existencias y movimientos del producto.
        """
        nombre = detalle.get("nombre") or f"Producto #{self.producto_id}"
        stock_raw = detalle.get("stock_actual")
        stock = 0 if stock_raw is None else stock_raw
        minimo_raw = detalle.get("stock_minimo")
        minimo = 0 if minimo_raw is None else minimo_raw
        costo_raw = detalle.get("costo_actual")
        costo = formatear_moneda(0.0 if costo_raw is None else costo_raw)

        self.lbl_resumen.configure(
            text=(
                f"{nombre}   |   Stock actual: {stock}   |   "
                f"Stock mínimo: {minimo}   |   Costo actual: {costo}"
            )
        )

        movimientos = list(detalle.get("movimientos") or [])
        filas = [
            [
                formatear_fecha(mov.get("fecha")),
                resolver_campo(mov, ("tipo", "tipo_movimiento"), ""),
                0 if mov.get("cantidad") is None else mov.get("cantidad"),
                "" if mov.get("stock_anterior") is None else mov.get("stock_anterior"),
                "" if mov.get("stock_nuevo") is None else mov.get("stock_nuevo"),
                resolver_campo(mov, ("motivo", "referencia_origen"), ""),
            ]
            for mov in movimientos
        ]
        insertar_filas_alternadas(self.tabla, filas)
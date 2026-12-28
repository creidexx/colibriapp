"""Vista de historial maestro-detalle de ventas."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox
from typing import Any

from controllers.producto_controller import ProductoController
from controllers.venta_controller import VentaController
from views.components import (
    AccionBoton,
    crear_encabezado_vista,
    crear_fila_acciones,
    crear_tabla_datos,
    insertar_filas_alternadas,
)
from views.theme import COLORES, COLORES_MODULOS
from views.ui_helpers import (
    ejecutar_accion,
    formatear_fecha,
    formatear_moneda,
    requerir_id_seleccionado,
)


class VentasHistorialView(tk.Frame):
    """Lista las ventas registradas, su detalle y permite anular o devolver líneas."""

    def __init__(self, parent: tk.Misc) -> None:
        """Construye la tabla del historial y carga las ventas.

        Args:
            parent: Widget Tkinter que contendrá la vista.
        """
        super().__init__(parent, bg=COLORES["fondo"])
        self._color_seccion = COLORES_MODULOS["ventas"]
        self.venta_detalle_actual: dict[str, Any] | None = None
        self.productos_por_id: dict[str, dict[str, Any]] = {}

        crear_encabezado_vista(
            self,
            titulo="Historial de ventas",
            subtitulo="Consulta de tickets, detalle de líneas y anulaciones controladas",
            color_acento=self._color_seccion,
            etiqueta_seccion="Ventas",
        )

        acciones: list[AccionBoton] = [
            ("Actualizar", self.actualizar, "primario", "left"),
            ("Anular venta seleccionada", self.anular_venta_seleccionada, "secundario", "left"),
        ]
        crear_fila_acciones(
            self,
            acciones=acciones,
            color_seccion=self._color_seccion,
            padx=24,
            pady=(0, 8),
            separacion=8,
        )

        contenedor, self.tabla = crear_tabla_datos(
            self,
            espec_columnas=(
                ("id", "Ticket", 80, "center"),
                ("fecha", "Fecha", 150, "w"),
                ("cliente", "Cliente", 200, "w"),
                ("estado", "Estado", 110, "center"),
                ("total", "Total", 110, "e"),
            ),
            color_seccion=self._color_seccion,
            prefijo_estilo="VentasHistorial",
            selectmode="browse",
        )
        contenedor.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        self.actualizar()

    def actualizar(self) -> None:
        """Recarga el catálogo de referencia y la tabla de ventas."""
        ejecutar_accion(
            self,
            self._cargar_datos,
            mensaje_error_inesperado="No se pudo cargar el historial de ventas.",
            on_exito=self._mostrar_ventas,
        )

    def _cargar_datos(
        self,
    ) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
        """Obtiene los datos de referencia y el historial para la vista."""
        productos = {
            str(item["id"]): item for item in (ProductoController.listar() or [])
        }
        ventas = list(VentaController.listar() or [])
        return productos, ventas

    def _mostrar_ventas(
        self,
        datos: tuple[dict[str, dict[str, Any]], list[dict[str, Any]]],
    ) -> None:
        """Actualiza catálogo y tabla únicamente tras consultar correctamente."""
        self.productos_por_id, ventas = datos
        filas = [
            [
                venta.get("id", ""),
                formatear_fecha(venta.get("fecha")),
                venta.get("cliente_nombre") or "Venta mostrador",
                venta.get("estado") or "COMPLETADA",
                formatear_moneda(venta.get("total", 0.0)),
            ]
            for venta in ventas
        ]
        iids = [str(venta.get("id", "")) for venta in ventas]
        insertar_filas_alternadas(self.tabla, filas, iids=iids)

    def anular_venta_seleccionada(self) -> None:
        """Confirma y anula la venta seleccionada en la tabla."""
        venta_id = requerir_id_seleccionado(
            self,
            self.tabla,
            mensaje="Selecciona una venta para anular.",
        )
        if venta_id is None:
            return
        if not messagebox.askyesno(
            "Confirmar anulación",
            f"¿Anular la venta #{venta_id}?",
            parent=self,
        ):
            return
        ejecutar_accion(
            self,
            lambda: VentaController.anular(venta_id),
            titulo_error_validacion="No se pudo anular",
            mensaje_error_inesperado="No se pudo anular la venta.",
            on_exito=lambda _resultado: self.actualizar(),
        )
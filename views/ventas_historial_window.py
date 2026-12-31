"""Vista de historial maestro-detalle de ventas."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any

from controllers.venta_controller import VentaController
from views.components import (
    AccionBoton,
    crear_encabezado_vista,
    crear_etiqueta,
    crear_fila_acciones,
    crear_tabla_datos,
    insertar_filas_alternadas,
)
from views.theme import COLORES, COLORES_MODULOS, FUENTE_TARJETA_TITULO
from views.ui_helpers import (
    ejecutar_accion,
    formatear_fecha,
    formatear_moneda,
    requerir_id_seleccionado,
)


class VentasHistorialView(tk.Frame):
    """Lista las ventas registradas, su detalle de líneas y permite anularlas."""

    _PREFIJO_ESTILO = "VentasHistorial"

    def __init__(self, parent: tk.Misc) -> None:
        """Construye la vista maestro-detalle y carga las ventas.

        Args:
            parent: Widget Tkinter que contendrá la vista.
        """
        super().__init__(parent, bg=COLORES["fondo"])
        self._color_seccion: str = COLORES_MODULOS["ventas"]
        self._ventas_por_id: dict[str, dict[str, Any]] = {}

        crear_encabezado_vista(
            self,
            titulo="Historial de ventas",
            subtitulo="Consulta de tickets, detalle de líneas y anulaciones controladas",
            color_acento=self._color_seccion,
            etiqueta_seccion="Ventas",
        )

        self._construir_acciones()
        self._construir_paneles()
        self.actualizar()

    def _construir_acciones(self) -> None:
        """Crea la barra superior de acciones y contador de tickets."""
        acciones: list[AccionBoton] = [
            ("Actualizar", self.actualizar, "primario", "right"),
            (
                "Anular venta seleccionada",
                self.anular_venta_seleccionada,
                "secundario",
                "right",
            ),
        ]
        fila = crear_fila_acciones(
            self,
            acciones=acciones,
            color_seccion=self._color_seccion,
            padx=24,
            pady=(0, 8),
            separacion=8,
        )
        self.contador_var = tk.StringVar(value="0 ticket(s)")
        etiqueta_contador = crear_etiqueta(fila, "", muta_secundario=True)
        etiqueta_contador.configure(textvariable=self.contador_var)
        etiqueta_contador.pack(side="left")

    def _construir_paneles(self) -> None:
        """Crea el divisor vertical con la tabla de ventas y el detalle del ticket."""
        paneles = ttk.Panedwindow(self, orient="vertical")
        paneles.pack(fill="both", expand=True, padx=24, pady=(0, 20))

        panel_maestro = tk.Frame(paneles, bg=COLORES["fondo"])
        panel_detalle = tk.Frame(paneles, bg=COLORES["fondo"])
        paneles.add(panel_maestro, weight=3)
        paneles.add(panel_detalle, weight=2)

        contenedor_maestro, self.tabla = crear_tabla_datos(
            panel_maestro,
            espec_columnas=(
                ("id", "Ticket", 80, "center"),
                ("fecha", "Fecha", 150, "w"),
                ("cliente", "Cliente", 200, "w"),
                ("estado", "Estado", 115, "center"),
                ("total", "Total", 115, "e"),
            ),
            color_seccion=self._color_seccion,
            prefijo_estilo=f"{self._PREFIJO_ESTILO}Maestro",
            selectmode="browse",
        )
        contenedor_maestro.pack(fill="both", expand=True)
        self.tabla.bind("<<TreeviewSelect>>", self.mostrar_detalle)
        self.tabla.bind("<Double-1>", self.mostrar_detalle)

        cabecera_detalle = tk.Frame(panel_detalle, bg=COLORES["fondo"])
        cabecera_detalle.pack(fill="x", pady=(8, 4))
        tk.Label(
            cabecera_detalle,
            text="Detalle del ticket",
            bg=COLORES["fondo"],
            fg=COLORES["texto"],
            font=FUENTE_TARJETA_TITULO,
        ).pack(side="left")

        self.resumen_ticket_var = tk.StringVar(value="")
        tk.Label(
            cabecera_detalle,
            textvariable=self.resumen_ticket_var,
            bg=COLORES["fondo"],
            fg=COLORES["texto"],
            font=FUENTE_TARJETA_TITULO,
        ).pack(side="right")

        contenedor_detalle, self.tabla_detalle = crear_tabla_datos(
            panel_detalle,
            espec_columnas=(
                ("producto", "Producto", 240, "w"),
                ("cantidad", "Cantidad", 90, "center"),
                ("precio", "Precio unitario", 120, "e"),
                ("subtotal", "Subtotal", 120, "e"),
            ),
            color_seccion=self._color_seccion,
            prefijo_estilo=f"{self._PREFIJO_ESTILO}Detalle",
            altura=5,
            selectmode="browse",
        )
        contenedor_detalle.pack(fill="both", expand=True)

    def actualizar(self) -> None:
        """Recarga la tabla del historial de ventas y limpia el detalle."""
        ejecutar_accion(
            self,
            lambda: list(VentaController.listar() or []),
            mensaje_error_inesperado="No se pudo cargar el historial de ventas.",
            on_exito=self._mostrar_ventas,
        )

    def _mostrar_ventas(self, ventas: list[dict[str, Any]]) -> None:
        """Actualiza la tabla maestra tras consultar correctamente."""
        self._ventas_por_id = {
            str(venta["id"]): venta
            for venta in ventas
            if venta.get("id") is not None
        }
        filas: list[list[Any]] = []
        iids: list[str] = []

        for venta in ventas:
            venta_id = venta.get("id")
            total_raw = venta.get("total")
            total = 0.0 if total_raw is None else float(total_raw)
            filas.append(
                [
                    "" if venta_id is None else venta_id,
                    formatear_fecha(venta.get("fecha")),
                    venta.get("cliente_nombre") or "Venta mostrador",
                    venta.get("estado") or "COMPLETADA",
                    formatear_moneda(total),
                ]
            )
            iids.append("" if venta_id is None else str(venta_id))

        insertar_filas_alternadas(self.tabla, filas, iids=iids)
        self.contador_var.set(f"{len(ventas)} ticket(s)")
        self._limpiar_detalle()

    def _limpiar_detalle(self) -> None:
        """Limpia la tabla de líneas y el resumen del ticket seleccionado."""
        insertar_filas_alternadas(self.tabla_detalle, [])
        self.resumen_ticket_var.set("")

    def mostrar_detalle(self, _event: tk.Event[Any] | None = None) -> None:
        """Muestra las líneas de venta asociadas al ticket seleccionado."""
        self._limpiar_detalle()
        seleccion = self.tabla.selection()
        if not seleccion:
            return

        venta_id_str = seleccion[0]
        venta = self._ventas_por_id.get(venta_id_str)
        if venta is None:
            return

        detalles = list(venta.get("detalles") or venta.get("lineas") or [])
        if not detalles and venta_id_str.isdigit():
            detalle_venta = VentaController.obtener_por_id(int(venta_id_str))
            if isinstance(detalle_venta, dict):
                venta = detalle_venta
                detalles = list(
                    venta.get("detalles") or venta.get("lineas") or []
                )

        filas_detalle: list[list[Any]] = []
        for linea in detalles:
            cantidad_raw = linea.get("cantidad")
            precio_raw = linea.get("precio_unitario")
            subtotal_raw = linea.get("subtotal")

            cantidad = 0 if cantidad_raw is None else int(cantidad_raw)
            precio = 0.0 if precio_raw is None else float(precio_raw)
            subtotal = (
                float(cantidad) * precio
                if subtotal_raw is None
                else float(subtotal_raw)
            )
            producto = (
                linea.get("producto_nombre")
                or linea.get("producto")
                or linea.get("nombre_producto")
                or ""
            )
            filas_detalle.append(
                [
                    producto,
                    cantidad,
                    formatear_moneda(precio),
                    formatear_moneda(subtotal),
                ]
            )

        insertar_filas_alternadas(self.tabla_detalle, filas_detalle)
        total_raw = venta.get("total")
        total = 0.0 if total_raw is None else float(total_raw)
        estado = venta.get("estado") or "COMPLETADA"
        self.resumen_ticket_var.set(f"Estado: {estado}  |  Total: {formatear_moneda(total)}")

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
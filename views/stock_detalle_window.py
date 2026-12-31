"""Ventana de detalle de inventario y trazabilidad por producto."""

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
from views.theme import COLORES, COLORES_MODULOS, FUENTE_TARJETA_TITULO
from views.ui_helpers import (
    ejecutar_accion,
    formatear_fecha,
    formatear_moneda,
    resolver_campo,
)


class StockDetalleWindow(tk.Toplevel):
    """Muestra el resumen de stock/costo y los movimientos de un producto."""

    _PREFIJO_ESTILO = "StockDetalle"

    def __init__(self, parent: tk.Misc, producto_id: int) -> None:
        """Construye la ventana de detalle y carga la información del producto.

        Args:
            parent: Ventana propietaria del detalle.
            producto_id: Identificador del producto a consultar.
        """
        super().__init__(parent)
        self.producto_id: int = int(producto_id)
        self._color_seccion: str = COLORES_MODULOS["stock"]
        self.title(f"Detalle de inventario · Producto #{self.producto_id}")
        self.geometry("940x560")
        self.configure(bg=COLORES["fondo"])
        self.transient(parent.winfo_toplevel())

        crear_encabezado_vista(
            self,
            titulo=f"Detalle de inventario · #{self.producto_id}",
            subtitulo="Existencias actuales, costo unitario y movimientos en Kardex",
            color_acento=self._color_seccion,
            etiqueta_seccion="Inventario",
        )

        self._construir_acciones()
        self._construir_resumen()
        self._construir_tabla_movimientos()
        self.actualizar()

    def _construir_acciones(self) -> None:
        """Crea la fila superior de acciones."""
        acciones: list[AccionBoton] = [
            ("Actualizar", self.actualizar, "primario", "left"),
            ("Cerrar", self.destroy, "secundario", "right"),
        ]
        crear_fila_acciones(
            self,
            acciones=acciones,
            color_seccion=self._color_seccion,
            padx=24,
            pady=(0, 8),
            separacion=8,
        )

    def _construir_resumen(self) -> None:
        """Crea la tarjeta con los indicadores clave del producto."""
        tarjeta = crear_tarjeta(
            self,
            padx=16,
            pady=12,
            color_acento=self._color_seccion,
        )
        tarjeta.pack(fill="x", padx=24, pady=(0, 12))

        self.producto_var = tk.StringVar(value=f"Producto #{self.producto_id}")
        self.stock_var = tk.StringVar(value="Stock actual: 0")
        self.minimo_var = tk.StringVar(value="Stock mínimo: 0")
        self.costo_var = tk.StringVar(value=f"Costo actual: {formatear_moneda(0.0)}")

        fila_superior = tk.Frame(tarjeta, bg=COLORES["superficie"])
        fila_superior.pack(fill="x", pady=(0, 6))
        lbl_nombre = crear_etiqueta(
            fila_superior,
            "",
            superficie=True,
            fuente=FUENTE_TARJETA_TITULO,
        )
        lbl_nombre.configure(textvariable=self.producto_var)
        lbl_nombre.pack(side="left")

        fila_metricas = tk.Frame(tarjeta, bg=COLORES["superficie"])
        fila_metricas.pack(fill="x")

        for var in (self.stock_var, self.minimo_var, self.costo_var):
            etq = crear_etiqueta(
                fila_metricas,
                "",
                superficie=True,
                secundaria=True,
            )
            etq.configure(textvariable=var)
            etq.pack(side="left", padx=(0, 24))

    def _construir_tabla_movimientos(self) -> None:
        """Construye la tabla de movimientos del producto."""
        contenedor, self.tabla = crear_tabla_datos(
            self,
            espec_columnas=(
                ("fecha", "Fecha", 145, "w"),
                ("tipo", "Tipo", 145, "center"),
                ("cantidad", "Cantidad", 90, "center"),
                ("costo", "Costo unit.", 110, "e"),
                ("anterior", "Stock ant.", 90, "center"),
                ("nuevo", "Stock nuevo", 95, "center"),
                ("motivo", "Motivo / ref.", 195, "w"),
            ),
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            selectmode="browse",
        )
        contenedor.pack(fill="both", expand=True, padx=24, pady=(0, 20))

    def actualizar(self) -> None:
        """Consulta el detalle de inventario del producto y actualiza la vista."""
        ejecutar_accion(
            self,
            lambda: StockController.obtener_detalle(self.producto_id),
            mensaje_error_inesperado="No se pudo cargar el detalle de inventario.",
            on_exito=self._mostrar_detalle,
        )

    def _mostrar_detalle(self, detalle: Any) -> None:
        """Puebla el resumen y la tabla de movimientos con el resultado recibido.

        Args:
            detalle: Diccionario con información del producto y sus movimientos.
        """
        if not isinstance(detalle, dict):
            insertar_filas_alternadas(self.tabla, [])
            return

        producto = detalle.get("producto") if isinstance(detalle.get("producto"), dict) else detalle
        nombre = (
            producto.get("nombre")
            or producto.get("producto")
            or f"Producto #{self.producto_id}"
        )
        categoria = producto.get("categoria") or producto.get("categoria_nombre") or ""
        titulo_producto = f"{nombre}  ·  {categoria}" if categoria else str(nombre)

        stock_raw = resolver_campo(producto, ("stock_actual", "stock"), 0)
        minimo_raw = resolver_campo(producto, ("stock_minimo", "minimo"), 0)
        costo_raw = resolver_campo(producto, ("costo_actual", "costo"), 0.0)

        stock_actual = 0 if stock_raw is None else stock_raw
        stock_minimo = 0 if minimo_raw is None else minimo_raw
        costo_actual = 0.0 if costo_raw is None else float(costo_raw)

        self.producto_var.set(titulo_producto)
        self.stock_var.set(f"Stock actual: {stock_actual}")
        self.minimo_var.set(f"Stock mínimo: {stock_minimo}")
        self.costo_var.set(f"Costo actual: {formatear_moneda(costo_actual)}")

        movimientos = list(
            detalle.get("movimientos")
            or detalle.get("historial")
            or []
        )
        filas: list[list[Any]] = []
        for mov in movimientos:
            cant_raw = mov.get("cantidad")
            costo_mov_raw = mov.get("costo_unitario")
            ant_raw = mov.get("stock_anterior")
            nuevo_raw = mov.get("stock_nuevo")

            filas.append(
                [
                    formatear_fecha(mov.get("fecha")),
                    resolver_campo(mov, ("tipo", "tipo_movimiento"), ""),
                    0 if cant_raw is None else cant_raw,
                    "" if costo_mov_raw is None else formatear_moneda(float(costo_mov_raw)),
                    "" if ant_raw is None else ant_raw,
                    "" if nuevo_raw is None else nuevo_raw,
                    resolver_campo(mov, ("motivo", "referencia_origen"), ""),
                ]
            )

        insertar_filas_alternadas(self.tabla, filas)
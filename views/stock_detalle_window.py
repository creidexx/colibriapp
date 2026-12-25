"""Ventana de consulta del detalle y los movimientos de un producto."""

import tkinter as tk
from tkinter import messagebox, ttk

from controllers.stock_controller import StockController
from views.theme import (
    COLORES,
    COLORES_MODULOS,
    FUENTE_ETIQUETA,
    crear_boton,
    crear_encabezado_vista,
    estilo_campo_seccion,
)


class StockDetalleWindow(tk.Toplevel):
    """Muestra datos de existencias y el historial de movimientos de un producto."""

    def __init__(self, parent: tk.Misc, producto_id: int) -> None:
        """Construye la ventana y carga el detalle inicial.

        Args:
            parent: Widget Tkinter propietario de la ventana.
            producto_id: Identificador del producto que se consulta.
        """
        super().__init__(parent)
        self._color_seccion = COLORES_MODULOS["stock"]
        self._estilo_entry = estilo_campo_seccion(
            self, self._color_seccion, clase_base="TEntry", prefijo="Stock"
        )
        self._estilo_combo = estilo_campo_seccion(
            self, self._color_seccion, clase_base="TCombobox", prefijo="Stock"
        )
        self.producto_id = producto_id
        self.title("Detalle de inventario")
        self.configure(bg=COLORES["fondo"])
        self.geometry("720x460")
        self.minsize(580, 360)
        self.transient(parent.winfo_toplevel())

        crear_encabezado_vista(
            self,
            titulo="Detalle de inventario",
            subtitulo="Existencias actuales y trazabilidad de movimientos",
            color_acento=COLORES_MODULOS["stock"],
            bg=COLORES["fondo"],
        )

        self.nombre_var = tk.StringVar()
        self.proveedor_var = tk.StringVar()
        self.precio_var = tk.StringVar()
        self.stock_var = tk.StringVar()

        detalle = tk.Frame(
            self,
            bg=COLORES["superficie"],
            highlightthickness=1,
            highlightbackground=COLORES["borde"],
            padx=18,
            pady=14,
        )
        detalle.pack(fill="x", padx=24, pady=(0, 8))
        tk.Label(
            detalle,
            textvariable=self.nombre_var,
            font=("Segoe UI", 14, "bold"),
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))
        tk.Label(
            detalle,
            textvariable=self.proveedor_var,
            bg=COLORES["superficie"],
            fg=COLORES["texto_secundario"],
            font=FUENTE_ETIQUETA,
        ).grid(row=1, column=0, sticky="w", padx=(0, 20))
        tk.Label(
            detalle,
            textvariable=self.precio_var,
            bg=COLORES["superficie"],
            fg=COLORES["texto_secundario"],
            font=FUENTE_ETIQUETA,
        ).grid(row=1, column=1, sticky="w")
        tk.Label(
            detalle,
            textvariable=self.stock_var,
            font=("Segoe UI", 11, "bold"),
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
        ).grid(row=2, column=0, columnspan=2, sticky="w", pady=(8, 0))

        tk.Label(
            self,
            text="Movimientos de inventario",
            font=("Segoe UI", 11, "bold"),
            bg=COLORES["fondo"],
            fg=COLORES["texto"],
        ).pack(anchor="w", padx=24, pady=(4, 6))

        contenedor = tk.Frame(self, bg=COLORES["fondo"])
        contenedor.pack(fill="both", expand=True, padx=24, pady=(0, 8))
        columnas = (
            "movimiento",
            "fecha",
            "tipo",
            "impacto",
            "stock_anterior",
            "stock_nuevo",
            "documento",
            "motivo",
        )
        self.tabla = ttk.Treeview(contenedor, columns=columnas, show="headings")
        for columna, titulo in zip(
            columnas,
            (
                "Movimiento",
                "Fecha",
                "Tipo",
                "Impacto",
                "Stock anterior",
                "Stock nuevo",
                "Documento",
                "Motivo",
            ),
        ):
            self.tabla.heading(columna, text=titulo)
        self.tabla.column("movimiento", width=100, anchor="center")
        self.tabla.column("fecha", width=170)
        self.tabla.column("tipo", width=130)
        self.tabla.column("impacto", width=90, anchor="center")
        self.tabla.column("stock_anterior", width=100, anchor="center")
        self.tabla.column("stock_nuevo", width=100, anchor="center")
        self.tabla.column("documento", width=140)
        self.tabla.column("motivo", width=180)
        self.tabla.pack(fill="both", expand=True)

        pie = tk.Frame(self, bg=COLORES["fondo"], padx=24, pady=12)
        pie.pack(fill="x")
        tk.Label(
            pie,
            text="Registra entradas, salidas y mermas desde Ajustes de inventario.",
            anchor="w",
            bg=COLORES["fondo"],
            fg=COLORES["texto_secundario"],
            font=FUENTE_ETIQUETA,
        ).pack(side="left", fill="x", expand=True)
        crear_boton(
            pie,
            "Actualizar",
            self.actualizar,
            variante="secundario",
            padx=12,
            pady=4,
            color_seccion=self._color_seccion,
        ).pack(side="right")

        self.actualizar()

    def actualizar(self) -> None:
        """Consulta el controlador y actualiza datos y filas de movimientos."""
        try:
            detalle = StockController.obtener_detalle(self.producto_id)
        except Exception as exc:
            messagebox.showerror(
                "No se pudo consultar el inventario", str(exc), parent=self
            )
            return

        self.nombre_var.set(f"{detalle['nombre']} (ID {detalle['id']})")
        self.proveedor_var.set(f"Proveedor: {detalle['proveedor']}")
        self.precio_var.set(f"Precio de venta: ${detalle['precio_venta']:.2f}")
        self.stock_var.set(f"Existencias disponibles: {detalle['stock']}")
        self.tabla.delete(*self.tabla.get_children())
        for movimiento in detalle["movimientos"]:
            fecha = movimiento["fecha"]
            fecha_texto = (
                fecha.replace("T", " ")[:16]
                if isinstance(fecha, str)
                else fecha.strftime("%Y-%m-%d %H:%M") if fecha else "—"
            )
            self.tabla.insert(
                "",
                "end",
                values=(
                    movimiento["id"],
                    fecha_texto,
                    {
                        "COMPRA": "Compra",
                        "VENTA": "Venta",
                        "ANULACION_VENTA": "Anulación de venta",
                        "AJUSTE_ENTRADA": "Ajuste de entrada",
                        "AJUSTE_SALIDA": "Ajuste de salida",
                    }.get(movimiento["tipo"], movimiento["tipo"]),
                    f'{movimiento["cantidad"]:+}',
                    movimiento["stock_anterior"],
                    movimiento["stock_nuevo"],
                    movimiento["documento"],
                    movimiento["motivo"] or "",
                ),
            )
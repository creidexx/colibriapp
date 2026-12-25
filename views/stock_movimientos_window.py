"""Ventana de búsqueda y consulta de movimientos de inventario."""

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


class StockMovimientosWindow(tk.Toplevel):
    """Presenta movimientos, búsqueda local y acciones de actualización."""

    TIPOS = {
        "COMPRA": "Compra",
        "VENTA": "Venta",
        "ANULACION_VENTA": "Anulación de venta",
        "AJUSTE_ENTRADA": "Ajuste de entrada",
        "AJUSTE_SALIDA": "Ajuste de salida",
    }

    def __init__(self, parent):
        """Construye la ventana y carga los movimientos.

        Args:
            parent: Widget Tkinter propietario de la ventana.
        """
        super().__init__(parent)
        self._color_seccion = COLORES_MODULOS["stock"]
        self._estilo_entry = estilo_campo_seccion(
            self, self._color_seccion, clase_base="TEntry", prefijo="Stock"
        )
        self._estilo_combo = estilo_campo_seccion(
            self, self._color_seccion, clase_base="TCombobox", prefijo="Stock"
        )
        self.title("Movimientos de inventario")
        self.configure(bg=COLORES["fondo"])
        self.geometry("900x480")
        self.minsize(680, 350)
        self.transient(parent.winfo_toplevel())
        self.entradas = []

        crear_encabezado_vista(
            self,
            titulo="Movimientos de inventario",
            subtitulo="Consulta y filtrado del Kardex general de existencias",
            color_acento=COLORES_MODULOS["stock"],
            bg=COLORES["fondo"],
        )

        acciones = tk.Frame(self, bg=COLORES["fondo"], padx=24, pady=8)
        acciones.pack(fill="x")
        tk.Label(
            acciones,
            text="Buscar por movimiento, producto o motivo:",
            bg=COLORES["fondo"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).pack(side="left")
        self.busqueda_var = tk.StringVar()
        entrada_busqueda = ttk.Entry(
            acciones,
            textvariable=self.busqueda_var,
            width=28,
            style=self._estilo_entry,
        )
        entrada_busqueda.pack(side="left", padx=8)
        entrada_busqueda.bind("<Return>", lambda _event: self.buscar())
        crear_boton(
            acciones,
            "Buscar",
            self.buscar,
            variante="primario",
            padx=12,
            pady=4,
            color_seccion=self._color_seccion,
        ).pack(side="left", padx=(0, 4))
        crear_boton(
            acciones,
            "Limpiar",
            self.limpiar_busqueda,
            variante="secundario",
            padx=12,
            pady=4,
            color_seccion=self._color_seccion,
        ).pack(side="left")
        crear_boton(
            acciones,
            "Actualizar",
            self.actualizar,
            variante="secundario",
            padx=12,
            pady=4,
            color_seccion=self._color_seccion,
        ).pack(side="right")

        self.resultados_var = tk.StringVar()
        tk.Label(
            self,
            textvariable=self.resultados_var,
            anchor="w",
            bg=COLORES["fondo"],
            fg=COLORES["texto_secundario"],
            font=FUENTE_ETIQUETA,
        ).pack(fill="x", padx=24, pady=(0, 6))

        contenedor = tk.Frame(self, bg=COLORES["fondo"], padx=24)
        contenedor.pack(fill="both", expand=True, pady=(0, 20))
        columnas = (
            "id",
            "fecha",
            "producto",
            "tipo",
            "cantidad",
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
                "Producto",
                "Tipo",
                "Impacto",
                "Stock anterior",
                "Stock nuevo",
                "Documento",
                "Motivo",
            ),
        ):
            self.tabla.heading(columna, text=titulo)
        self.tabla.column("id", width=105, anchor="center")
        self.tabla.column("fecha", width=145)
        self.tabla.column("producto", width=190)
        self.tabla.column("tipo", width=130)
        self.tabla.column("cantidad", width=85, anchor="center")
        self.tabla.column("stock_anterior", width=100, anchor="center")
        self.tabla.column("stock_nuevo", width=100, anchor="center")
        self.tabla.column("documento", width=120)
        self.tabla.column("motivo", width=180)
        contenedor.rowconfigure(0, weight=1)
        contenedor.columnconfigure(0, weight=1)
        self.tabla.grid(row=0, column=0, sticky="nsew")
        desplazamiento = ttk.Scrollbar(
            contenedor, orient="horizontal", command=self.tabla.xview
        )
        desplazamiento.grid(row=1, column=0, sticky="ew")
        self.tabla.configure(xscrollcommand=desplazamiento.set)

        self.actualizar()

    def actualizar(self):
        """Recarga los movimientos desde el controlador y aplica la búsqueda."""
        try:
            self.entradas = StockController.listar_movimientos()
        except Exception as exc:
            messagebox.showerror(
                "No se pudieron consultar los movimientos", str(exc), parent=self
            )
            return
        self.buscar()

    def buscar(self):
        """Filtra los movimientos cargados y actualiza la tabla y el contador."""
        termino = self.busqueda_var.get().strip().casefold()
        self.tabla.delete(*self.tabla.get_children())
        resultados = [
            entrada
            for entrada in self.entradas
            if not termino
            or any(
                termino in str(valor or "").casefold()
                for valor in (
                    entrada["id"],
                    entrada["producto_id"],
                    entrada["producto"],
                    entrada["tipo"],
                    entrada["documento"],
                    entrada["motivo"],
                )
            )
        ]
        for entrada in resultados:
            fecha = (
                entrada["fecha"].replace("T", " ")[:16]
                if isinstance(entrada["fecha"], str)
                else entrada["fecha"].strftime("%Y-%m-%d %H:%M")
                if entrada["fecha"]
                else ""
            )
            self.tabla.insert(
                "",
                "end",
                iid=entrada["id"],
                values=(
                    entrada["id"],
                    fecha,
                    f"{entrada['producto_id']} - {entrada['producto']}",
                    self.TIPOS.get(entrada["tipo"], entrada["tipo"]),
                    f"{entrada['cantidad']:+}",
                    entrada["stock_anterior"],
                    entrada["stock_nuevo"],
                    entrada["documento"],
                    entrada["motivo"],
                ),
            )
        self.resultados_var.set(f"{len(resultados)} movimiento(s)")

    def limpiar_busqueda(self):
        """Vacía el término de búsqueda y vuelve a mostrar los movimientos."""
        self.busqueda_var.set("")
        self.buscar()
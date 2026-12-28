"""Vista de control económico con pestañas de compras y ventas."""

import tkinter as tk
from tkinter import ttk

from views.compras_historial_window import ComprasHistorialView
from views.components import crear_encabezado_vista
from views.theme import COLORES, COLORES_MODULOS
from views.ventas_historial_window import VentasHistorialView


class ControlEconomicoView(tk.Frame):
    """Contiene los historiales de compras y ventas en pestañas."""

    def __init__(self, parent: tk.Misc) -> None:
        """Crea las pestañas de historial dentro del panel padre.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
        super().__init__(parent, bg=COLORES["fondo"])
        crear_encabezado_vista(
            self,
            titulo="Control económico",
            subtitulo="Seguimiento de compras y ventas",
            color_acento=COLORES_MODULOS["economia"],
            etiqueta_seccion="Economía",
        )

        self.pestanas = ttk.Notebook(self)
        self.pestanas.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        self.compras_view = ComprasHistorialView(self.pestanas)
        self.ventas_view = VentasHistorialView(self.pestanas)
        self.pestanas.add(self.compras_view, text="Compras")
        self.pestanas.add(self.ventas_view, text="Ventas")
        self.pestanas.bind("<<NotebookTabChanged>>", self._al_cambiar_pestana)

    def _al_cambiar_pestana(self, _event: tk.Event) -> None:
        """Actualiza la pestaña activa si expone método de refresco."""
        indice = self.pestanas.index(self.pestanas.select())
        vista_activa = self.compras_view if indice == 0 else self.ventas_view
        for nombre_metodo in ("actualizar", "refrescar", "refresh_table"):
            metodo = getattr(vista_activa, nombre_metodo, None)
            if callable(metodo):
                metodo()
                break

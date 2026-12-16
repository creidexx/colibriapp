"""Vista de control económico con pestañas de compras y ventas."""

import tkinter as tk
from tkinter import ttk

from views.compras_historial_window import ComprasHistorialView
from views.ventas_historial_window import VentasHistorialView


class ControlEconomicoView(tk.Frame):
    """Contiene los historiales de compras y ventas en pestañas."""

    def __init__(self, parent):
        """Crea las pestañas de historial dentro del panel padre.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
        super().__init__(parent, bg="white")
        tk.Label(
            self, text="Control económico", font=("Arial", 18, "bold"), bg="white"
        ).pack(pady=(15, 8))

        self.pestanas = ttk.Notebook(self)
        self.pestanas.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        self.compras_view = ComprasHistorialView(self.pestanas)
        self.ventas_view = VentasHistorialView(self.pestanas)
        self.pestanas.add(self.compras_view, text="Compras")
        self.pestanas.add(self.ventas_view, text="Ventas")

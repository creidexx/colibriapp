"""Vista inicial de bienvenida de COLIBRIAPP."""

import tkinter as tk

class BienvenidaView(tk.Frame):
    """Presenta un mensaje de bienvenida en el panel recibido."""

    def __init__(self, parent):
        """Construye el contenido de bienvenida.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
        super().__init__(parent, bg="white")
        tk.Label(self, text="Bienvenido a COLIBRIAPP", font=("Arial", 20)).pack(pady=50)

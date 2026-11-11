import tkinter as tk

class ProveedoresView(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="white")
        tk.Label(self, text="Gestión de Proveedores", font=("Arial", 16)).pack(pady=20)
        # Aquí puedes agregar más widgets para gestionar proveedores (formularios, tablas, etc.)
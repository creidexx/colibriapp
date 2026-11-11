import tkinter as tk

class ProductosView(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="white")
        tk.Label(self, text="Vista de Productos", font=("Arial", 20)).pack(pady=50)
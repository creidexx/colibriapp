import tkinter as tk

class ClientesView(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="white")
        tk.Label(self, text="Vista de Clientes", font=("Arial", 20)).pack(pady=50)
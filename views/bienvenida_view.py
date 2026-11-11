# views/bienvenida_view.py
import tkinter as tk

class BienvenidaView(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="white")
        tk.Label(self, text="Bienvenido a COLIBRIAPP", font=("Arial", 20)).pack(pady=50)

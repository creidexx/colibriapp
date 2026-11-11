import tkinter as tk
from views.bienvenida_view import BienvenidaView
from views.clientes_view import ClientesView
from views.productos_view import ProductosView
from views.proveedores_view import ProveedoresView

class MainView(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("COLIBRIAPP")
        self.geometry("800x600")

        # Navbar lateral
        navbar = tk.Frame(self, bg="lightgray", width=200)
        navbar.pack(side="left", fill="y")

        # Frame central
        self.content = tk.Frame(self, bg="white")
        self.content.pack(side="right", expand=True, fill="both")

        # Botones de navegación
        tk.Button(navbar, text="Bienvenida", command=self.show_bienvenida).pack(fill="x")
        tk.Button(navbar, text="Clientes", command=self.show_clientes).pack(fill="x")
        tk.Button(navbar, text="Productos", command=self.show_productos).pack(fill="x")
        tk.Button(navbar, text="Proveedores", command=self.show_proveedores).pack(fill="x")

        # Vista inicial
        self.show_bienvenida()

    def clear_content(self):
        for widget in self.content.winfo_children():
            widget.destroy()

    def show_bienvenida(self):
        self.clear_content()
        BienvenidaView(self.content).pack(expand=True, fill="both")

    def show_clientes(self):
        self.clear_content()
        ClientesView(self.content).pack(expand=True, fill="both")

    def show_productos(self):
        self.clear_content()
        ProductosView(self.content).pack(expand=True, fill="both")

    def show_proveedores(self):
        self.clear_content()
        ProveedoresView(self.content).pack(expand=True, fill="both")


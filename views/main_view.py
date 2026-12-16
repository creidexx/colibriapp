"""Ventana principal y navegación entre las vistas de la aplicación."""

import tkinter as tk

from views.bienvenida_view import BienvenidaView
from views.clientes_view import ClientesView
from views.compras_view import ComprasView
from views.control_economico_view import ControlEconomicoView
from views.productos_view import ProductosView
from views.proveedores_view import ProveedoresView
from views.stock_view import StockView
from views.entradas_extra_view import EntradasExtraView
from views.ventas_view import VentasView
from views.categorias_config_view import CategoriasConfigView
from views.busqueda_inteligente_view import BusquedaInteligenteView


class MainView(tk.Tk):
    """Construye la ventana raíz y las opciones de navegación."""

    def __init__(self):
        """Inicializa la ventana, la barra lateral y la vista de bienvenida."""
        super().__init__()
        self.title("COLIBRIAPP")
        self.geometry("1000x700")
        navbar = tk.Frame(self, bg="lightgray", width=200)
        navbar.pack(side="left", fill="y")
        self.content = tk.Frame(self, bg="white")
        self.content.pack(side="right", expand=True, fill="both")

        for titulo, comando in (
            ("Bienvenida", self.show_bienvenida),
            ("Clientes", self.show_clientes),
            ("Productos", self.show_productos),
            ("Categorías", self.show_categorias),
            ("Buscador", self.show_buscador),
            ("Proveedores", self.show_proveedores),
            ("Inventario", self.show_stock),
            ("Ajustes de inventario", self.show_entradas_extra),
            ("Compras", self.show_compras),
            ("Control económico", self.show_control_economico),
            ("Ventas / POS", self.show_ventas),
        ):
            tk.Button(navbar, text=titulo, command=comando).pack(fill="x")
        self.show_bienvenida()

    def clear_content(self):
        """Destruye los widgets actuales del panel de contenido."""
        for widget in self.content.winfo_children():
            widget.destroy()

    def _mostrar(self, vista):
        """Reemplaza el contenido actual por una instancia de la vista indicada.

        Args:
            vista: Clase de vista Tkinter que recibe ``self.content`` como padre.
        """
        self.clear_content()
        vista(self.content).pack(expand=True, fill="both")

    def show_bienvenida(self):
        """Muestra la vista de bienvenida."""
        self._mostrar(BienvenidaView)

    def show_clientes(self):
        """Muestra la gestión de clientes."""
        self._mostrar(ClientesView)

    def show_productos(self):
        """Muestra la gestión de productos."""
        self._mostrar(ProductosView)

    def show_categorias(self):
        """Muestra la configuración de categorías y atributos."""
        self._mostrar(CategoriasConfigView)

    def show_buscador(self):
        """Muestra el buscador inteligente de productos."""
        self._mostrar(BusquedaInteligenteView)

    def show_proveedores(self):
        """Muestra la gestión de proveedores."""
        self._mostrar(ProveedoresView)

    def show_stock(self):
        """Muestra el inventario de existencias."""
        self._mostrar(StockView)

    def show_entradas_extra(self):
        """Muestra los ajustes manuales de inventario."""
        self._mostrar(EntradasExtraView)

    def show_compras(self):
        """Muestra el registro de compras."""
        self._mostrar(ComprasView)

    def show_control_economico(self):
        """Muestra el control económico con historiales."""
        self._mostrar(ControlEconomicoView)

    def show_ventas(self):
        """Muestra el punto de venta."""
        self._mostrar(VentasView)

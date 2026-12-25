"""Ventana principal y navegación entre las vistas de la aplicación."""

import tkinter as tk

from views.bienvenida_view import BienvenidaView
from views.busqueda_inteligente_view import BusquedaInteligenteView
from views.categorias_config_view import CategoriasConfigView
from views.clientes_view import ClientesView
from views.compras_view import ComprasView
from views.control_economico_view import ControlEconomicoView
from views.entradas_extra_view import EntradasExtraView
from views.productos_view import ProductosView
from views.proveedores_view import ProveedoresView
from views.stock_view import StockView
from views.theme import COLORES, FUENTE_ETIQUETA, configurar_tema, crear_boton
from views.ventas_view import VentasView


class MainView(tk.Tk):
    """Construye la ventana raíz sin barra lateral azul."""

    def __init__(self) -> None:
        """Inicializa la ventana, el encabezado superior y la vista de bienvenida."""
        super().__init__()
        self.title("COLIBRIAPP")
        self.geometry("1180x760")
        self.minsize(980, 620)
        configurar_tema(self)
        self.configure(bg=COLORES["fondo"])

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        header = tk.Frame(
            self,
            bg=COLORES["superficie"],
            height=62,
            highlightthickness=1,
            highlightbackground=COLORES["borde"],
        )
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)

        self.page_title = tk.Label(
            header,
            text="Inicio",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=("Segoe UI", 15, "bold"),
        )
        self.page_title.pack(side="left", padx=20)

        self.back_button = crear_boton(
            header,
            "Volver al panel",
            self.show_bienvenida,
            variante="secundario",
            padx=12,
            pady=6,
        )

        tk.Label(
            header,
            text="Sistema operativo",
            bg=COLORES["superficie"],
            fg=COLORES["exito"],
            font=FUENTE_ETIQUETA,
        ).pack(side="right", padx=20)

        self.bind("<Escape>", lambda _event: self.show_bienvenida())

        self.content = tk.Frame(self, bg=COLORES["fondo"])
        self.content.grid(row=1, column=0, sticky="nsew")
        self.show_bienvenida()

    def _actualizar_cabecera(self, titulo: str, es_inicio: bool) -> None:
        """Actualiza el título de la vista activa y la visibilidad del botón volver."""
        self.page_title.configure(text=titulo)
        if es_inicio:
            self.back_button.pack_forget()
        elif not self.back_button.winfo_ismapped():
            self.back_button.pack(side="left", padx=(0, 20))

    def clear_content(self) -> None:
        """Destruye los widgets actuales del panel de contenido."""
        for widget in self.content.winfo_children():
            widget.destroy()

    def _mostrar(self, vista: type[tk.Frame], titulo: str, es_inicio: bool = False) -> None:
        """Reemplaza el contenido actual por una instancia de la vista indicada."""
        self._actualizar_cabecera(titulo, es_inicio)
        self.clear_content()
        vista(self.content).pack(expand=True, fill="both")

    def show_bienvenida(self) -> None:
        """Muestra la vista de bienvenida."""
        self._mostrar(BienvenidaView, "Inicio", es_inicio=True)

    def show_clientes(self) -> None:
        """Muestra la gestión de clientes."""
        self._mostrar(ClientesView, "Clientes")

    def show_productos(self) -> None:
        """Muestra la gestión de productos."""
        self._mostrar(ProductosView, "Productos")

    def show_categorias(self) -> None:
        """Muestra la configuración de categorías y atributos."""
        self._mostrar(CategoriasConfigView, "Categorías")

    def show_buscador(self) -> None:
        """Muestra el buscador inteligente de productos."""
        self._mostrar(BusquedaInteligenteView, "Buscador")

    def show_proveedores(self) -> None:
        """Muestra la gestión de proveedores."""
        self._mostrar(ProveedoresView, "Proveedores")

    def show_stock(self) -> None:
        """Muestra el inventario de existencias."""
        self._mostrar(StockView, "Inventario")

    def show_entradas_extra(self) -> None:
        """Muestra los ajustes manuales de inventario."""
        self._mostrar(EntradasExtraView, "Ajustes de inventario")

    def show_compras(self) -> None:
        """Muestra el registro de compras."""
        self._mostrar(ComprasView, "Compras")

    def show_control_economico(self) -> None:
        """Muestra el control económico con historiales."""
        self._mostrar(ControlEconomicoView, "Control económico")

    def show_ventas(self) -> None:
        """Muestra el punto de venta."""
        self._mostrar(VentasView, "Ventas / POS")
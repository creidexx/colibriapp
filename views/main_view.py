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
from views.theme import COLORES, FUENTE_ETIQUETA, FUENTE_SUBTITULO, configurar_tema


MENU_SECTIONS = (
    (
        "GENERAL",
        (
            ("Inicio", "show_bienvenida"),
        ),
    ),
    (
        "OPERACIONES",
        (
            ("Ventas / POS", "show_ventas"),
            ("Compras", "show_compras"),
        ),
    ),
    (
        "CATÁLOGO",
        (
            ("Productos", "show_productos"),
            ("Categorías", "show_categorias"),
            ("Buscador", "show_buscador"),
        ),
    ),
    (
        "CONTACTOS",
        (
            ("Clientes", "show_clientes"),
            ("Proveedores", "show_proveedores"),
        ),
    ),
    (
        "GESTIÓN",
        (
            ("Inventario", "show_stock"),
            ("Ajustes de inventario", "show_entradas_extra"),
            ("Control económico", "show_control_economico"),
        ),
    ),
)


class MainView(tk.Tk):
    """Construye la ventana raíz y la navegación profesional principal."""

    def __init__(self):
        """Inicializa la ventana, la barra lateral y la vista de bienvenida."""
        super().__init__()
        self.title("COLIBRIAPP")
        self.geometry("1180x760")
        self.minsize(980, 620)
        configurar_tema(self)
        self.configure(bg=COLORES["fondo"])

        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        self.navbar = tk.Frame(
            self,
            bg=COLORES["primario"],
            width=220,
        )
        self.navbar.grid(row=0, column=0, sticky="ns")
        self.navbar.grid_propagate(False)

        brand = tk.Frame(self.navbar, bg=COLORES["primario"])
        brand.pack(fill="x", padx=16, pady=(18, 14))
        tk.Label(
            brand,
            text="COLIBRI",
            bg=COLORES["primario"],
            fg=COLORES["superficie"],
            font=("Segoe UI", 18, "bold"),
        ).pack(anchor="w")
        tk.Label(
            brand,
            text="ERP / PERFUMERÍA",
            bg=COLORES["primario"],
            fg="#C8D6E6",
            font=FUENTE_ETIQUETA,
        ).pack(anchor="w", pady=(2, 0))

        self.nav_buttons = {}
        for section, items in MENU_SECTIONS:
            tk.Label(
                self.navbar,
                text=section,
                bg=COLORES["primario"],
                fg="#AFC0D3",
                font=("Segoe UI", 8, "bold"),
            ).pack(anchor="w", padx=16, pady=(10, 4))
            for title, callback_name in items:
                button = tk.Button(
                    self.navbar,
                    text=title,
                    command=lambda name=callback_name: getattr(self, name)(),
                    bg=COLORES["primario"],
                    fg=COLORES["superficie"],
                    activebackground=COLORES["primario_hover"],
                    activeforeground=COLORES["superficie"],
                    relief="flat",
                    anchor="w",
                    padx=14,
                    pady=8,
                    font=FUENTE_SUBTITULO,
                    borderwidth=0,
                    cursor="hand2",
                )
                button.pack(fill="x", padx=8, pady=1)
                self.nav_buttons[callback_name] = button

        shell = tk.Frame(self, bg=COLORES["fondo"])
        shell.grid(row=0, column=1, sticky="nsew")
        shell.rowconfigure(1, weight=1)
        shell.columnconfigure(0, weight=1)

        header = tk.Frame(
            shell,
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
        self.back_button = tk.Button(
            header,
            text="Volver al panel",
            command=self.show_bienvenida,
            bg=COLORES["superficie_alternativa"],
            fg=COLORES["primario"],
            activebackground=COLORES["borde"],
            activeforeground=COLORES["primario"],
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
        )
        tk.Label(
            header,
            text="Sistema operativo",
            bg=COLORES["superficie"],
            fg=COLORES["exito"],
            font=FUENTE_ETIQUETA,
        ).pack(side="right", padx=20)
        self.bind("<Escape>", lambda _event: self.show_bienvenida())

        self.content = tk.Frame(shell, bg=COLORES["fondo"])
        self.content.grid(row=1, column=0, sticky="nsew")
        self.show_bienvenida()

    def _activar_navegacion(self, callback_name):
        """Marca visualmente la sección activa y devuelve su título.

        Args:
            callback_name: Nombre del método asociado al módulo activo.

        Returns:
            str: Título visible de la sección.
        """
        titulo = "Inicio"
        for section, items in MENU_SECTIONS:
            for item_title, item_callback in items:
                button = self.nav_buttons.get(item_callback)
                if button is None:
                    continue
                if item_callback == callback_name:
                    button.configure(
                        bg="#2F648F",
                        fg=COLORES["superficie"],
                    )
                    titulo = item_title
                else:
                    button.configure(
                        bg=COLORES["primario"],
                        fg=COLORES["superficie"],
                    )
        self.page_title.configure(text=titulo)
        if callback_name == "show_bienvenida":
            self.back_button.pack_forget()
        elif not self.back_button.winfo_ismapped():
            self.back_button.pack(side="left", padx=(0, 20))
        return titulo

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
        self._activar_navegacion("show_bienvenida")
        self._mostrar(BienvenidaView)

    def show_clientes(self):
        """Muestra la gestión de clientes."""
        self._activar_navegacion("show_clientes")
        self._mostrar(ClientesView)

    def show_productos(self):
        """Muestra la gestión de productos."""
        self._activar_navegacion("show_productos")
        self._mostrar(ProductosView)

    def show_categorias(self):
        """Muestra la configuración de categorías y atributos."""
        self._activar_navegacion("show_categorias")
        self._mostrar(CategoriasConfigView)

    def show_buscador(self):
        """Muestra el buscador inteligente de productos."""
        self._activar_navegacion("show_buscador")
        self._mostrar(BusquedaInteligenteView)

    def show_proveedores(self):
        """Muestra la gestión de proveedores."""
        self._activar_navegacion("show_proveedores")
        self._mostrar(ProveedoresView)

    def show_stock(self):
        """Muestra el inventario de existencias."""
        self._activar_navegacion("show_stock")
        self._mostrar(StockView)

    def show_entradas_extra(self):
        """Muestra los ajustes manuales de inventario."""
        self._activar_navegacion("show_entradas_extra")
        self._mostrar(EntradasExtraView)

    def show_compras(self):
        """Muestra el registro de compras."""
        self._activar_navegacion("show_compras")
        self._mostrar(ComprasView)

    def show_control_economico(self):
        """Muestra el control económico con historiales."""
        self._activar_navegacion("show_control_economico")
        self._mostrar(ControlEconomicoView)

    def show_ventas(self):
        """Muestra el punto de venta."""
        self._activar_navegacion("show_ventas")
        self._mostrar(VentasView)

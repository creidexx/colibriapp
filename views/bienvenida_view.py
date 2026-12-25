"""Vista inicial de bienvenida de COLIBRIAPP."""

import tkinter as tk

from views.theme import (
    COLORES,
    FUENTE_SUBTITULO,
    FUENTE_TITULO,
)


class BienvenidaView(tk.Frame):
    """Presenta el resumen operativo y accesos principales."""

    APPS = (
        ("Ventas / POS", "Caja y cobros", "VENTAS", "show_ventas", "#1F4E78"),
        ("Compras", "Recepción y costos", "COMPRAS", "show_compras", "#2F6B57"),
        ("Productos", "Catálogo general", "PRODUCTOS", "show_productos", "#7A5C9E"),
        ("Categorías", "Atributos configurables", "CATEGORÍAS", "show_categorias", "#A56A28"),
        ("Buscador", "Búsqueda inteligente", "BUSCAR", "show_buscador", "#4D6FB5"),
        ("Clientes", "Agenda comercial", "CLIENTES", "show_clientes", "#397B70"),
        ("Proveedores", "Cuenta de suministro", "PROVEEDORES", "show_proveedores", "#8A5A44"),
        ("Inventario", "Existencias actuales", "STOCK", "show_stock", "#3D7A9B"),
        ("Ajustes", "Movimientos manuales", "AJUSTES", "show_entradas_extra", "#6F7891"),
        ("Economía", "Compras y ventas", "CONTROL", "show_control_economico", "#936B25"),
    )

    def __init__(self, parent):
        """Construye el contenido de bienvenida.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
        super().__init__(parent, bg=COLORES["fondo"])
        self.columnconfigure(0, weight=1)

        encabezado = tk.Frame(self, bg=COLORES["fondo"])
        encabezado.pack(fill="x", padx=28, pady=(18, 14))
        tk.Label(
            encabezado,
            text="Panel principal",
            bg=COLORES["fondo"],
            fg=COLORES["texto"],
            font=FUENTE_TITULO,
        ).pack(anchor="w")
        tk.Label(
            encabezado,
            text="Selecciona una aplicación para comenzar",
            bg=COLORES["fondo"],
            fg=COLORES["texto_secundario"],
            font=FUENTE_SUBTITULO,
        ).pack(anchor="w", pady=(4, 0))

        tablero = tk.Frame(self, bg=COLORES["fondo"])
        tablero.pack(fill="both", expand=True, padx=28, pady=(0, 18))
        for column in range(4):
            tablero.columnconfigure(column, weight=1, uniform="apps")
        for row in range(3):
            tablero.rowconfigure(row, weight=1, uniform="apps")

        for index, app in enumerate(self.APPS):
            titulo, descripcion, insignia, callback_name, color = app
            row, column = divmod(index, 4)
            self._crear_app(
                tablero,
                row,
                column,
                titulo,
                descripcion,
                insignia,
                callback_name,
                color,
            )

    def _crear_app(
        self,
        parent,
        row,
        column,
        titulo,
        descripcion,
        insignia,
        callback_name,
        color,
    ):
        """Crea una aplicación del tablero con acceso directo.

        Args:
            parent: Contenedor de la cuadrícula.
            row: Fila de la aplicación.
            column: Columna de la aplicación.
            titulo: Nombre visible del módulo.
            descripcion: Descripción breve.
            insignia: Texto corto mostrado en el icono.
            callback_name: Método de navegación a ejecutar.
            color: Color principal de la aplicación.
        """
        tarjeta = tk.Frame(
            parent,
            bg=COLORES["superficie"],
            highlightthickness=1,
            highlightbackground=COLORES["borde"],
        )
        tarjeta.grid(row=row, column=column, sticky="nsew", padx=7, pady=7)

        icono = tk.Label(
            tarjeta,
            text=insignia,
            bg=color,
            fg=COLORES["superficie"],
            font=("Segoe UI", 9, "bold"),
            width=12,
            height=3,
        )
        icono.place(relx=0.5, rely=0.08, anchor="n")
        tk.Label(
            tarjeta,
            text=titulo,
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=("Segoe UI", 11, "bold"),
        ).place(relx=0.5, rely=0.58, anchor="n")
        tk.Label(
            tarjeta,
            text=descripcion,
            bg=COLORES["superficie"],
            fg=COLORES["texto_secundario"],
            font=("Segoe UI", 8),
        ).place(relx=0.5, rely=0.78, anchor="n")
        tk.Button(
            tarjeta,
            text="Abrir",
            command=lambda: getattr(parent.winfo_toplevel(), callback_name)(),
            bg=COLORES["primario"],
            fg=COLORES["superficie"],
            activebackground=COLORES["primario_hover"],
            activeforeground=COLORES["superficie"],
            relief="flat",
            cursor="hand2",
            padx=10,
            pady=4,
        ).place(relx=0.5, rely=0.92, anchor="n")

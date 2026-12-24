"""Vista inicial de bienvenida de COLIBRIAPP."""

import tkinter as tk
from tkinter import ttk

from views.theme import (
    COLORES,
    FUENTE_SUBTITULO,
    FUENTE_TITULO,
)


class BienvenidaView(tk.Frame):
    """Presenta el resumen operativo y accesos principales."""

    def __init__(self, parent):
        """Construye el contenido de bienvenida.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
        super().__init__(parent, bg=COLORES["fondo"])
        self.columnconfigure(0, weight=1)

        encabezado = tk.Frame(self, bg=COLORES["fondo"])
        encabezado.pack(fill="x", padx=28, pady=(24, 18))
        tk.Label(
            encabezado,
            text="Bienvenido a COLIBRIAPP",
            bg=COLORES["fondo"],
            fg=COLORES["texto"],
            font=FUENTE_TITULO,
        ).pack(anchor="w")
        tk.Label(
            encabezado,
            text="Centro operativo para ventas, compras e inventario",
            bg=COLORES["fondo"],
            fg=COLORES["texto_secundario"],
            font=FUENTE_SUBTITULO,
        ).pack(anchor="w", pady=(4, 0))

        cards = tk.Frame(self, bg=COLORES["fondo"])
        cards.pack(fill="x", padx=28)
        for column in range(3):
            cards.columnconfigure(column, weight=1)

        self._crear_tarjeta(
            cards,
            0,
            "Operación",
            "Ventas y cobros",
            "Registrar una venta",
            "show_ventas",
        )
        self._crear_tarjeta(
            cards,
            1,
            "Compras",
            "Abastecimiento",
            "Registrar una compra",
            "show_compras",
        )
        self._crear_tarjeta(
            cards,
            2,
            "Inventario",
            "Control de stock",
            "Consultar existencias",
            "show_stock",
        )

        informacion = tk.Frame(
            self,
            bg=COLORES["superficie"],
            highlightthickness=1,
            highlightbackground=COLORES["borde"],
        )
        informacion.pack(fill="x", padx=28, pady=(24, 0))
        tk.Label(
            informacion,
            text="Acciones recomendadas",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=("Segoe UI", 12, "bold"),
        ).pack(anchor="w", padx=18, pady=(14, 8))
        ttk.Separator(informacion).pack(fill="x", padx=18)
        tk.Label(
            informacion,
            text="1. Registra productos y proveedores.",
            bg=COLORES["superficie"],
            fg=COLORES["texto_secundario"],
            anchor="w",
        ).pack(fill="x", padx=18, pady=(10, 2))
        tk.Label(
            informacion,
            text="2. Carga compras para actualizar existencias.",
            bg=COLORES["superficie"],
            fg=COLORES["texto_secundario"],
            anchor="w",
        ).pack(fill="x", padx=18, pady=2)
        tk.Label(
            informacion,
            text="3. Usa el POS para cobrar ventas y revisar el carrito.",
            bg=COLORES["superficie"],
            fg=COLORES["texto_secundario"],
            anchor="w",
        ).pack(fill="x", padx=18, pady=(2, 14))

    def _crear_tarjeta(self, parent, column, etiqueta, titulo, accion, callback_name):
        """Crea una tarjeta operativa con acceso directo a un módulo.

        Args:
            parent: Contenedor de las tarjetas.
            column: Columna donde se colocará la tarjeta.
            etiqueta: Categoría visual resumida.
            titulo: Nombre destacado de la tarjeta.
            accion: Texto del botón de acceso.
            callback_name: Método de navegación a invocar.
        """
        tarjeta = tk.Frame(
            parent,
            bg=COLORES["superficie"],
            highlightthickness=1,
            highlightbackground=COLORES["borde"],
        )
        tarjeta.grid(row=0, column=column, sticky="nsew", padx=(0, 12 if column < 2 else 0))
        tk.Label(
            tarjeta,
            text=etiqueta.upper(),
            bg=COLORES["superficie"],
            fg=COLORES["acento"],
            font=("Segoe UI", 8, "bold"),
        ).pack(anchor="w", padx=16, pady=(14, 5))
        tk.Label(
            tarjeta,
            text=titulo,
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=("Segoe UI", 14, "bold"),
        ).pack(anchor="w", padx=16)
        tk.Button(
            tarjeta,
            text=accion,
            command=lambda: getattr(parent.winfo_toplevel(), callback_name)(),
            bg=COLORES["primario"],
            fg=COLORES["superficie"],
            activebackground=COLORES["primario_hover"],
            activeforeground=COLORES["superficie"],
            relief="flat",
            padx=12,
            pady=7,
            cursor="hand2",
        ).pack(anchor="w", padx=16, pady=(16, 16))

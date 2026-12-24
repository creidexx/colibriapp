"""Tema visual compartido para las vistas Tkinter de COLIBRIAPP."""

from tkinter import ttk


COLORES = {
    "fondo": "#F4F7FB",
    "superficie": "#FFFFFF",
    "superficie_alternativa": "#EAF0F6",
    "borde": "#D8E0EA",
    "texto": "#182230",
    "texto_secundario": "#64748B",
    "primario": "#1F4E78",
    "primario_hover": "#173D60",
    "acento": "#D8A13B",
    "peligro": "#B42318",
    "exito": "#207A44",
}

FUENTE_TITULO = ("Segoe UI", 20, "bold")
FUENTE_SUBTITULO = ("Segoe UI", 11)
FUENTE_CUERPO = ("Segoe UI", 10)
FUENTE_ETIQUETA = ("Segoe UI", 9)


def configurar_tema(root):
    """Configura estilos ttk coherentes para toda la aplicación.

    Args:
        root: Ventana raíz o contenedor Tk que posee el tema.

    Returns:
        ttk.Style: Instancia de estilo configurada.
    """
    estilo = ttk.Style(root)
    estilo.theme_use("clam")

    estilo.configure(
        ".",
        background=COLORES["fondo"],
        foreground=COLORES["texto"],
        font=FUENTE_CUERPO,
    )
    estilo.configure("TFrame", background=COLORES["fondo"])
    estilo.configure("Surface.TFrame", background=COLORES["superficie"])
    estilo.configure(
        "TLabel",
        background=COLORES["fondo"],
        foreground=COLORES["texto"],
        font=FUENTE_CUERPO,
    )
    estilo.configure(
        "TEntry",
        fieldbackground=COLORES["superficie"],
        bordercolor=COLORES["borde"],
        padding=6,
    )
    estilo.configure(
        "TCombobox",
        fieldbackground=COLORES["superficie"],
        bordercolor=COLORES["borde"],
        padding=6,
    )
    estilo.configure(
        "TNotebook",
        background=COLORES["fondo"],
        borderwidth=0,
    )
    estilo.configure(
        "TNotebook.Tab",
        background=COLORES["superficie_alternativa"],
        foreground=COLORES["texto_secundario"],
        padding=(12, 8),
        font=FUENTE_CUERPO,
    )
    estilo.map(
        "TNotebook.Tab",
        background=[("selected", COLORES["superficie"])],
        foreground=[("selected", COLORES["primario"])],
    )
    estilo.configure(
        "Treeview",
        background=COLORES["superficie"],
        fieldbackground=COLORES["superficie"],
        foreground=COLORES["texto"],
        bordercolor=COLORES["borde"],
        rowheight=28,
        font=FUENTE_CUERPO,
    )
    estilo.configure(
        "Treeview.Heading",
        background=COLORES["superficie_alternativa"],
        foreground=COLORES["texto"],
        bordercolor=COLORES["borde"],
        relief="flat",
        padding=(8, 7),
        font=("Segoe UI", 9, "bold"),
    )
    estilo.map(
        "Treeview",
        background=[("selected", "#DCE8F4")],
        foreground=[("selected", COLORES["texto"])],
    )
    return estilo

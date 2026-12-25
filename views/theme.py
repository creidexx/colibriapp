"""Tema visual compartido y helpers de widgets para las vistas Tkinter de COLIBRIAPP."""

from collections.abc import Callable
import tkinter as tk
from tkinter import ttk
from typing import Literal


TipoAnchor = Literal["nw", "n", "ne", "w", "center", "e", "sw", "s", "se"]
TipoFuente = tuple[str, int] | tuple[str, int, str]

COLORES: dict[str, str] = {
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

COLORES_MODULOS: dict[str, str] = {
    "ventas": "#1F4E78",
    "compras": "#2F6B57",
    "productos": "#7A5C9E",
    "categorias": "#A56A28",
    "buscador": "#4D6FB5",
    "clientes": "#397B70",
    "proveedores": "#8A5A44",
    "stock": "#3D7A9B",
    "economia": "#936B25",
}

FUENTE_TITULO: tuple[str, int, str] = ("Segoe UI", 20, "bold")
FUENTE_SUBTITULO: tuple[str, int] = ("Segoe UI", 11)
FUENTE_CUERPO: tuple[str, int] = ("Segoe UI", 10)
FUENTE_ETIQUETA: tuple[str, int] = ("Segoe UI", 9)
FUENTE_BOTON: tuple[str, int, str] = ("Segoe UI", 9, "bold")
FUENTE_TARJETA_TITULO: tuple[str, int, str] = ("Segoe UI", 11, "bold")
FUENTE_INSIGNIA: tuple[str, int, str] = ("Segoe UI", 8, "bold")

ESPACIADO: dict[str, int] = {
    "margen_vista": 24,
    "hueco_grid": 6,
    "padding_tarjeta": 14,
    "hueco_chip": 8,
}

def _hex_a_rgb(hex_color: str) -> tuple[int, int, int]:
    """Convierte un color hexadecimal (#RRGGBB) a tupla RGB."""
    limpio = hex_color.strip().lstrip("#")
    if len(limpio) != 6:
        raise ValueError(f"Color hexadecimal inválido: {hex_color!r}")
    return (
        int(limpio[0:2], 16),
        int(limpio[2:4], 16),
        int(limpio[4:6], 16),
    )


def _rgb_a_hex(r: int, g: int, b: int) -> str:
    """Convierte una tupla RGB a cadena hexadecimal #RRGGBB."""
    return f"#{max(0, min(255, r)):02X}{max(0, min(255, g)):02X}{max(0, min(255, b)):02X}"


def mezclar_color(color_base: str, color_fondo: str, peso_base: float) -> str:
    """Mezcla dos colores hexadecimales para simular un tinte suave."""
    r1, g1, b1 = _hex_a_rgb(color_base)
    r2, g2, b2 = _hex_a_rgb(color_fondo)
    factor = max(0.0, min(1.0, peso_base))
    return _rgb_a_hex(
        round(r1 * factor + r2 * (1.0 - factor)),
        round(g1 * factor + g2 * (1.0 - factor)),
        round(b1 * factor + b2 * (1.0 - factor)),
    )


def crear_tarjeta(
    parent: tk.Misc,
    *,
    padx: int = 12,
    pady: int = 12,
    con_borde: bool = True,
    mano: bool = False,
    color_acento: str | None = None,
) -> tk.Frame:
    """Crea un contenedor tipo ficha/tarjeta con tinte opcional suave y profesional."""
    bg = (
        mezclar_color(color_acento, COLORES["superficie"], 0.08)
        if color_acento
        else COLORES["superficie"]
    )
    borde = (
        mezclar_color(color_acento, COLORES["superficie"], 0.28)
        if color_acento
        else COLORES["borde"]
    )
    return tk.Frame(
        parent,
        bg=bg,
        highlightthickness=1 if con_borde else 0,
        highlightbackground=borde,
        padx=padx,
        pady=pady,
        cursor="hand2" if mano else "",
    )

def configurar_tema(root: tk.Misc) -> ttk.Style:
    """Configura estilos ttk coherentes para toda la aplicación.

    Args:
        root: Ventana raíz o contenedor Tk que posee el tema.

    Returns:
        ttk.Style: Instancia de estilo configurada.
    """
    estilo = ttk.Style(root)
    estilo.theme_use("clam")

    superficie = COLORES["superficie"]
    fondo = COLORES["fondo"]
    borde = COLORES["borde"]
    texto = COLORES["texto"]
    texto_sec = COLORES["texto_secundario"]
    primario = COLORES["primario"]
    borde_suave_foco = mezclar_color(primario, superficie, 0.42)
    seleccion_tenue = mezclar_color(primario, superficie, 0.14)
    flecha_activa = mezclar_color(primario, superficie, 0.65)

    estilo.configure(
        ".",
        background=fondo,
        foreground=texto,
        font=FUENTE_CUERPO,
    )
    estilo.configure("TFrame", background=fondo)
    estilo.configure("Surface.TFrame", background=superficie)
    estilo.configure(
        "TLabel",
        background=fondo,
        foreground=texto,
        font=FUENTE_CUERPO,
    )

    estilo.configure(
        "TEntry",
        fieldbackground=superficie,
        background=superficie,
        foreground=texto,
        selectbackground=seleccion_tenue,
        selectforeground=texto,
        bordercolor=borde,
        lightcolor=superficie,
        darkcolor=superficie,
        insertcolor=texto,
        padding=(8, 5),
        relief="solid",
    )
    estilo.map(
        "TEntry",
        fieldbackground=[
            ("disabled", fondo),
            ("focus", seleccion_tenue),
            ("hover", seleccion_tenue),
            ("readonly", superficie),
        ],
        foreground=[("disabled", texto_sec)],
        bordercolor=[
            ("focus", borde_suave_foco),
            ("hover", mezclar_color(primario, superficie, 0.25)),
        ],
    )

    estilo.configure(
        "TCombobox",
        fieldbackground=superficie,
        background=superficie,
        foreground=texto,
        selectbackground=seleccion_tenue,
        selectforeground=texto,
        bordercolor=borde,
        lightcolor=superficie,
        darkcolor=superficie,
        arrowcolor=texto_sec,
        arrowsize=13,
        insertcolor=texto,
        padding=(8, 5),
        relief="solid",
    )
    estilo.map(
        "TCombobox",
        fieldbackground=[
            ("disabled", fondo),
            ("focus", seleccion_tenue),
            ("hover", seleccion_tenue),
            ("readonly", superficie),
        ],
        background=[
            ("readonly", superficie),
            ("active", seleccion_tenue),
        ],
        foreground=[
            ("readonly", texto),
            ("disabled", texto_sec),
        ],
        selectbackground=[
            ("readonly", seleccion_tenue),
        ],
        selectforeground=[
            ("readonly", texto),
        ],
        bordercolor=[
            ("focus", borde_suave_foco),
            ("hover", mezclar_color(primario, superficie, 0.25)),
            ("readonly", borde),
        ],
        arrowcolor=[
            ("focus", flecha_activa),
            ("hover", flecha_activa),
            ("disabled", texto_sec),
        ],
    )

    root.option_add("*TCombobox*Listbox.background", superficie)
    root.option_add("*TCombobox*Listbox.foreground", texto)
    root.option_add("*TCombobox*Listbox.selectBackground", seleccion_tenue)
    root.option_add("*TCombobox*Listbox.selectForeground", texto)
    root.option_add("*TCombobox*Listbox.font", FUENTE_CUERPO)

    estilo.configure(
        "TNotebook",
        background=fondo,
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
        background=[("selected", superficie)],
        foreground=[("selected", primario)],
    )
    estilo.configure(
        "Treeview",
        background=superficie,
        fieldbackground=superficie,
        foreground=texto,
        bordercolor=borde,
        rowheight=28,
        font=FUENTE_CUERPO,
    )
    estilo.configure(
        "Treeview.Heading",
        background=COLORES["superficie_alternativa"],
        foreground=texto,
        bordercolor=borde,
        relief="flat",
        padding=(8, 7),
        font=("Segoe UI", 9, "bold"),
    )
    estilo.map(
        "Treeview",
        background=[("selected", "#DCE8F4")],
        foreground=[("selected", texto)],
    )
    return estilo

TipoVarianteBoton = Literal["primario", "secundario", "plano"]


def crear_boton(
    parent: tk.Misc,
    texto: str,
    comando: Callable[[], None],
    *,
    variante: TipoVarianteBoton = "primario",
    color_seccion: str | None = None,
    anchor: TipoAnchor = "center",
    padx: int = 14,
    pady: int = 6,
    fuente: TipoFuente = FUENTE_BOTON,
) -> tk.Button:
    """Crea un botón Tkinter estilizado y coherente con el tema y el color de la sección.

    Args:
        parent: Contenedor padre Tkinter.
        texto: Texto visible dentro del botón.
        comando: Función sin argumentos a ejecutar al hacer clic.
        variante: Estilo visual del botón: ``'primario'``, ``'secundario'`` o ``'plano'``.
        color_seccion: Color hexadecimal del módulo/sección (por ejemplo,
            ``COLORES_MODULOS['stock']`` o ``COLORES_MODULOS['ventas']``). Si es
            ``None``, usa ``COLORES['primario']``.
        anchor: Alineación interna del texto dentro del botón.
        padx: Relleno horizontal interno en píxeles.
        pady: Relleno vertical interno en píxeles.
        fuente: Tipografía aplicada al botón.

    Returns:
        tk.Button: Botón configurado con el estilo visual del proyecto.
    """
    acento = color_seccion or COLORES["primario"]
    superficie = COLORES["superficie"]
    fondo = COLORES["fondo"]

    if variante == "secundario":
        bg = mezclar_color(acento, superficie, 0.12)
        fg = acento
        active_bg = mezclar_color(acento, superficie, 0.22)
        active_fg = acento
        borde = mezclar_color(acento, superficie, 0.35)
        grosor_borde = 1
    elif variante == "plano":
        bg = fondo
        fg = COLORES["texto"]
        active_bg = mezclar_color(acento, fondo, 0.14)
        active_fg = acento
        borde = fondo
        grosor_borde = 0
    else:
        bg = acento
        fg = superficie
        active_bg = mezclar_color(acento, "#000000", 0.15)
        active_fg = superficie
        borde = acento
        grosor_borde = 0

    return tk.Button(
        parent,
        text=texto,
        command=comando,
        bg=bg,
        fg=fg,
        activebackground=active_bg,
        activeforeground=active_fg,
        relief="flat",
        borderwidth=0,
        highlightbackground=borde,
        highlightcolor=borde,
        highlightthickness=grosor_borde,
        anchor=anchor,
        cursor="hand2",
        font=fuente,
        padx=padx,
        pady=pady,
    )




class Desplegable(tk.Frame):
    """Bloque colapsable reutilizable con cabecera y contenido adaptable."""

    def __init__(self, parent: tk.Misc, titulo: str, expandido: bool = True) -> None:
        """Inicializa el bloque desplegable.

        Args:
            parent: Contenedor padre.
            titulo: Texto de la cabecera colapsable.
            expandido: Estado inicial del bloque.
        """
        super().__init__(
            parent,
            bg=COLORES["superficie"],
            highlightthickness=1,
            highlightbackground=COLORES["borde"],
        )
        self.columnconfigure(0, weight=1)
        self._expandido = expandido
        self._titulo_base = titulo

        self._btn = tk.Button(
            self,
            text=self._texto_cabecera(),
            command=self.toggle,
            anchor="w",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            activebackground=COLORES["fondo"],
            activeforeground=COLORES["texto"],
            relief="flat",
            borderwidth=0,
            cursor="hand2",
            font=("Segoe UI", 9, "bold"),
            padx=10,
            pady=7,
        )
        self._btn.grid(row=0, column=0, sticky="ew")

        self.contenido = tk.Frame(self, bg=COLORES["superficie"], padx=8, pady=6)
        self.contenido.columnconfigure(0, weight=1)
        if expandido:
            self.contenido.grid(row=1, column=0, sticky="ew")

    def _texto_cabecera(self) -> str:
        """Construye la cabecera con la flecha del estado actual."""
        flecha = "▼" if self._expandido else "▶"
        return f"{flecha}  {self._titulo_base}"

    def toggle(self) -> None:
        """Alterna entre expandir y contraer el contenido interno."""
        self._expandido = not self._expandido
        self._btn.config(text=self._texto_cabecera())
        if self._expandido:
            self.contenido.grid(row=1, column=0, sticky="ew")
        else:
            self.contenido.grid_remove()

def crear_chip_acceso(
    parent: tk.Misc,
    texto: str,
    color_acento: str,
    comando: Callable[[], None],
) -> tk.Frame:
    """Crea una ficha/chip compacta con tinte suave del color del módulo y borde sutil."""
    fondo_suave = mezclar_color(color_acento, COLORES["superficie"], 0.13)
    fondo_hover = mezclar_color(color_acento, COLORES["superficie"], 0.24)
    borde_suave = mezclar_color(color_acento, COLORES["superficie"], 0.35)
    texto_oscuro = mezclar_color(color_acento, "#000000", 0.78)

    chip = tk.Frame(
        parent,
        bg=fondo_suave,
        highlightthickness=1,
        highlightbackground=borde_suave,
        cursor="hand2",
    )

    btn = tk.Button(
        chip,
        text=texto,
        command=comando,
        bg=fondo_suave,
        fg=texto_oscuro,
        activebackground=fondo_hover,
        activeforeground=texto_oscuro,
        relief="flat",
        borderwidth=0,
        cursor="hand2",
        font=("Segoe UI", 8, "bold"),
        padx=10,
        pady=4,
    )
    btn.pack()

    def _on_enter(_event: tk.Event) -> None:
        """Aplica el tinte de hover al chip y a su botón."""
        chip.configure(bg=fondo_hover, highlightbackground=color_acento)
        btn.configure(bg=fondo_hover)

    def _on_leave(_event: tk.Event) -> None:
        """Restaura el fondo y borde originales del chip."""
        chip.configure(bg=fondo_suave, highlightbackground=borde_suave)
        btn.configure(bg=fondo_suave)

    for widget in (chip, btn):
        widget.bind("<Enter>", _on_enter)
        widget.bind("<Leave>", _on_leave)

    return chip


def crear_encabezado_vista(
    parent: tk.Misc,
    titulo: str,
    subtitulo: str | None = None,
    *,
    color_acento: str | None = None,
    bg: str | None = None,
    padx: int | None = None,
    pady: tuple[int, int] = (14, 10),
) -> tk.Frame:
    """Crea un encabezado de vista limpio y armonizado con el color del módulo."""
    fondo = bg if bg is not None else COLORES["fondo"]
    margen_x = padx if padx is not None else ESPACIADO["margen_vista"]
    acento = color_acento or COLORES["primario"]

    encabezado = tk.Frame(parent, bg=fondo)
    encabezado.pack(fill="x", padx=margen_x, pady=pady)
    encabezado.columnconfigure(1, weight=1)

    # Barra vertical sutil del color de la sección
    barra = tk.Frame(encabezado, bg=acento, width=4)
    barra.grid(row=0, column=0, rowspan=2 if subtitulo else 1, sticky="ns", padx=(0, 12), pady=2)

    fila_superior = tk.Frame(encabezado, bg=fondo)
    fila_superior.grid(row=0, column=1, sticky="ew")

    tk.Label(
        fila_superior,
        text=titulo,
        bg=fondo,
        fg=COLORES["texto"],
        font=FUENTE_TITULO,
    ).pack(side="left")

    # Pequeña insignia suave con el tono del módulo
    bg_pill = mezclar_color(acento, fondo, 0.12)
    borde_pill = mezclar_color(acento, fondo, 0.30)
    fg_pill = mezclar_color(acento, "#000000", 0.35)

    pill = tk.Frame(
        fila_superior,
        bg=bg_pill,
        highlightthickness=1,
        highlightbackground=borde_pill,
        padx=8,
        pady=2,
    )
    pill.pack(side="left", padx=(10, 0), pady=(6, 0))
    tk.Label(
        pill,
        text=titulo.upper(),
        bg=bg_pill,
        fg=fg_pill,
        font=FUENTE_ETIQUETA,
    ).pack()

    if subtitulo:
        tk.Label(
            encabezado,
            text=subtitulo,
            bg=fondo,
            fg=COLORES["texto_secundario"],
            font=FUENTE_SUBTITULO,
        ).grid(row=1, column=1, sticky="w", pady=(2, 0))

    return encabezado

_ESTILOS_MODULO_REGISTRADOS: set[str] = set()


def estilo_campo_seccion(
    root: tk.Misc,
    color_seccion: str | None,
    *,
    clase_base: Literal["TCombobox", "TEntry"] = "TCombobox",
    prefijo: str | None = None,
) -> str:
    """Registra una sola vez y devuelve un estilo ttk con acento de sección.

    Args:
        root: Ventana raíz o contenedor Tk que posee el tema.
        color_seccion: Color hexadecimal del módulo.
        clase_base: Tipo ttk del campo al que se aplicará el estilo.
        prefijo: Prefijo legible y único para nombrar el estilo.

    Returns:
        str: Nombre del estilo ttk listo para pasar a ``style=``.

    Raises:
        ValueError: Si ``color_seccion`` no es un color hexadecimal válido.
    """
    if not color_seccion:
        return clase_base

    nombre_estilo = f"{prefijo or color_seccion.lstrip('#')}.{clase_base}"
    if nombre_estilo in _ESTILOS_MODULO_REGISTRADOS:
        return nombre_estilo

    estilo = ttk.Style(root)
    superficie = COLORES["superficie"]
    fondo = COLORES["fondo"]
    borde = COLORES["borde"]
    texto = COLORES["texto"]
    texto_sec = COLORES["texto_secundario"]

    borde_foco = mezclar_color(color_seccion, superficie, 0.42)
    borde_hover = mezclar_color(color_seccion, superficie, 0.25)
    seleccion_tenue = mezclar_color(color_seccion, superficie, 0.14)
    flecha_activa = mezclar_color(color_seccion, superficie, 0.65)

    if clase_base == "TCombobox":
        estilo.configure(
            nombre_estilo,
            fieldbackground=superficie,
            background=superficie,
            foreground=texto,
            selectbackground=seleccion_tenue,
            selectforeground=texto,
            bordercolor=borde,
            lightcolor=superficie,
            darkcolor=superficie,
            arrowcolor=texto_sec,
            arrowsize=13,
            insertcolor=texto,
            padding=(8, 5),
            relief="solid",
        )
        estilo.map(
            nombre_estilo,
            fieldbackground=[
                ("disabled", fondo),
                ("focus", seleccion_tenue),
                ("hover", seleccion_tenue),
                ("readonly", superficie),
            ],
            background=[
                ("readonly", superficie),
                ("active", seleccion_tenue),
            ],
            foreground=[
                ("readonly", texto),
                ("disabled", texto_sec),
            ],
            selectbackground=[("readonly", seleccion_tenue)],
            selectforeground=[("readonly", texto)],
            bordercolor=[
                ("focus", borde_foco),
                ("hover", borde_hover),
                ("readonly", borde),
            ],
            arrowcolor=[
                ("focus", flecha_activa),
                ("hover", flecha_activa),
                ("disabled", texto_sec),
            ],
        )
    else:
        estilo.configure(
            nombre_estilo,
            fieldbackground=superficie,
            background=superficie,
            foreground=texto,
            selectbackground=seleccion_tenue,
            selectforeground=texto,
            bordercolor=borde,
            lightcolor=superficie,
            darkcolor=superficie,
            insertcolor=texto,
            padding=(8, 5),
            relief="solid",
        )
        estilo.map(
            nombre_estilo,
            fieldbackground=[
                ("disabled", fondo),
                ("focus", seleccion_tenue),
                ("hover", seleccion_tenue),
                ("readonly", superficie),
            ],
            foreground=[("disabled", texto_sec)],
            bordercolor=[
                ("focus", borde_foco),
                ("hover", borde_hover),
            ],
        )

    _ESTILOS_MODULO_REGISTRADOS.add(nombre_estilo)
    return nombre_estilo
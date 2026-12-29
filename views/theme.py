"""Tema visual compartido y configuración de estilos ttk para COLIBRIAPP.

Responsabilidad única:
    Definir tokens de diseño (colores, tipografías y espaciados), utilidades
    puras de color y el registro/configuración de estilos ``ttk`` base y por
    sección. No instancia widgets ni contiene lógica de negocio.
"""

import tkinter as tk
from tkinter import ttk
from typing import Literal

TipoAnchor = Literal["nw", "n", "ne", "w", "center", "e", "sw", "s", "se"]
TipoFuente = tuple[str, int] | tuple[str, int, str]
TipoVarianteBoton = Literal["primario", "secundario", "plano"]
ClaseCampoTtk = Literal["TCombobox", "TEntry"]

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
FUENTE_ICONO_MODULO: tuple[str, int, str] = ("Segoe UI Symbol", 24, "bold")

ESPACIADO: dict[str, int] = {
    "margen_vista": 24,
    "hueco_grid": 6,
    "padding_tarjeta": 14,
    "hueco_chip": 8,
}

_ESTILOS_MODULO_REGISTRADOS: set[str] = set()
_ESTILOS_TABLA_REGISTRADOS: set[str] = set()


def obtener_color_modulo(modulo: str | None) -> str:
    """Devuelve el color hexadecimal asociado a un módulo o el primario por defecto.

    Args:
        modulo: Clave del módulo (por ejemplo, ``"clientes"`` o ``"ventas"``).

    Returns:
        Color hexadecimal ``#RRGGBB`` correspondiente al módulo o
        ``COLORES["primario"]`` si no existe o es ``None``.
    """
    if not modulo:
        return COLORES["primario"]
    return COLORES_MODULOS.get(modulo.strip().lower(), COLORES["primario"])


def _hex_a_rgb(hex_color: str) -> tuple[int, int, int]:
    """Convierte un color hexadecimal ``#RRGGBB`` a tupla RGB.

    Args:
        hex_color: Cadena hexadecimal de 6 dígitos con o sin ``#``.

    Returns:
        Tupla ``(r, g, b)`` con valores entre 0 y 255.

    Raises:
        ValueError: Si la cadena no tiene exactamente 6 dígitos hexadecimales.
    """
    limpio = hex_color.strip().lstrip("#")
    if len(limpio) != 6:
        raise ValueError(f"Color hexadecimal inválido: {hex_color!r}")
    return (
        int(limpio[0:2], 16),
        int(limpio[2:4], 16),
        int(limpio[4:6], 16),
    )


def _rgb_a_hex(r: int, g: int, b: int) -> str:
    """Convierte una tupla RGB a cadena hexadecimal ``#RRGGBB``."""
    return (
        f"#{max(0, min(255, r)):02X}"
        f"{max(0, min(255, g)):02X}"
        f"{max(0, min(255, b)):02X}"
    )


def mezclar_color(color_base: str, color_fondo: str, peso_base: float) -> str:
    """Mezcla dos colores hexadecimales para simular un tinte suave.

    Args:
        color_base: Color principal en formato ``#RRGGBB``.
        color_fondo: Color de fondo en formato ``#RRGGBB``.
        peso_base: Proporción del color principal entre ``0.0`` y ``1.0``.

    Returns:
        Color hexadecimal resultante ``#RRGGBB``.
    """
    r1, g1, b1 = _hex_a_rgb(color_base)
    r2, g2, b2 = _hex_a_rgb(color_fondo)
    factor = max(0.0, min(1.0, peso_base))
    return _rgb_a_hex(
        round(r1 * factor + r2 * (1.0 - factor)),
        round(g1 * factor + g2 * (1.0 - factor)),
        round(b1 * factor + b2 * (1.0 - factor)),
    )


def configurar_tema(root: tk.Misc) -> ttk.Style:
    """Configura los estilos base ``ttk`` coherentes para toda la aplicación.

    Args:
        root: Ventana raíz o contenedor Tk propietario del tema.

    Returns:
        Instancia ``ttk.Style`` configurada con el tema ``"clam"``.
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
    borde_suave_hover = mezclar_color(primario, superficie, 0.25)
    seleccion_tenue = mezclar_color(primario, superficie, 0.14)
    flecha_activa = mezclar_color(primario, superficie, 0.65)

    estilo.configure(".", background=fondo, foreground=texto, font=FUENTE_CUERPO)
    estilo.configure("TFrame", background=fondo)
    estilo.configure("Surface.TFrame", background=superficie)
    estilo.configure("TLabel", background=fondo, foreground=texto, font=FUENTE_CUERPO)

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
            ("disabled", COLORES["superficie_alternativa"]),
            ("focus", seleccion_tenue),
            ("hover", seleccion_tenue),
            ("readonly", fondo),
        ],
        foreground=[
            ("disabled", texto_sec),
            ("readonly", texto),
        ],
        bordercolor=[
            ("disabled", borde),
            ("focus", borde_suave_foco),
            ("hover", borde_suave_hover),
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
            ("disabled", COLORES["superficie_alternativa"]),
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
            ("disabled", borde),
            ("focus", borde_suave_foco),
            ("hover", borde_suave_hover),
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

    estilo.configure("TNotebook", background=fondo, borderwidth=0)
    estilo.configure(
        "TNotebook.Tab",
        background=COLORES["superficie_alternativa"],
        foreground=texto_sec,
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
        font=FUENTE_BOTON,
    )
    estilo.map(
        "Treeview",
        background=[("selected", "#DCE8F4")],
        foreground=[("selected", texto)],
    )
    return estilo


def estilo_campo_seccion(
    root: tk.Misc,
    color_seccion: str | None,
    *,
    clase_base: ClaseCampoTtk = "TCombobox",
    prefijo: str | None = None,
) -> str:
    """Registra una sola vez y devuelve un estilo ``ttk`` con acento de sección.

    Args:
        root: Ventana raíz o contenedor Tk propietario del estilo.
        color_seccion: Color hexadecimal del módulo; si es ``None``, devuelve
            ``clase_base``.
        clase_base: Clase ``ttk`` base (``"TCombobox"`` o ``"TEntry"``).
        prefijo: Prefijo legible y único para nombrar el estilo personalizado.

    Returns:
        Nombre del estilo ``ttk`` listo para asignar en ``style=``.
    """
    if not color_seccion:
        return clase_base

    prefijo_limpio = (prefijo or "").strip() or color_seccion.strip().lstrip("#")
    nombre_estilo = f"{prefijo_limpio}.{clase_base}"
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
                ("disabled", COLORES["superficie_alternativa"]),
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
                ("disabled", borde),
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
                ("disabled", COLORES["superficie_alternativa"]),
                ("focus", seleccion_tenue),
                ("hover", seleccion_tenue),
                ("readonly", fondo),
            ],
            foreground=[
                ("disabled", texto_sec),
                ("readonly", texto),
            ],
            bordercolor=[
                ("disabled", borde),
                ("focus", borde_foco),
                ("hover", borde_hover),
            ],
        )

    _ESTILOS_MODULO_REGISTRADOS.add(nombre_estilo)
    return nombre_estilo


def estilo_tabla_seccion(
    root: tk.Misc,
    color_seccion: str | None,
    prefijo: str,
) -> str:
    """Registra una sola vez y devuelve un estilo ``Treeview`` por sección.

    Args:
        root: Ventana raíz o contenedor Tk propietario del estilo.
        color_seccion: Color hexadecimal del módulo; si es ``None``, devuelve
            ``"Treeview"``.
        prefijo: Prefijo único por módulo para nombrar el estilo personalizado.

    Returns:
        Nombre del estilo ``ttk.Treeview`` listo para asignar a ``style=``.

    Raises:
        ValueError: Si ``color_seccion`` viene informado pero ``prefijo`` está vacío.
    """
    if not color_seccion:
        return "Treeview"

    prefijo_limpio = prefijo.strip()
    if not prefijo_limpio:
        raise ValueError("prefijo no puede estar vacío.")

    nombre = f"{prefijo_limpio}.Treeview"
    if nombre in _ESTILOS_TABLA_REGISTRADOS:
        return nombre

    estilo = ttk.Style(root)
    seleccion = mezclar_color(color_seccion, COLORES["superficie"], 0.16)
    texto_sel = mezclar_color(color_seccion, COLORES["texto"], 0.55)

    estilo.configure(
        nombre,
        background=COLORES["superficie"],
        fieldbackground=COLORES["superficie"],
        foreground=COLORES["texto"],
        bordercolor=COLORES["borde"],
        rowheight=28,
        font=estilo.lookup("Treeview", "font"),
    )
    estilo.map(
        nombre,
        background=[("selected", seleccion)],
        foreground=[("selected", texto_sel)],
    )
    _ESTILOS_TABLA_REGISTRADOS.add(nombre)
    return nombre
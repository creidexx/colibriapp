"""Componentes visuales reutilizables para las vistas Tkinter de COLIBRIAPP.

Responsabilidad única:
    Construir y manipular widgets reutilizables consumiendo los tokens y estilos
    definidos en ``views.theme``. No define paletas, no configura estilos ``ttk``
    ni contiene lógica de negocio ni acceso a datos.
"""

from collections.abc import Callable, Mapping, Sequence
import tkinter as tk
from tkinter import ttk
from typing import Literal

from views.theme import (
    COLORES,
    ESPACIADO,
    FUENTE_BOTON,
    FUENTE_ETIQUETA,
    FUENTE_INSIGNIA,
    FUENTE_SUBTITULO,
    FUENTE_TITULO,
    TipoAnchor,
    TipoFuente,
    TipoVarianteBoton,
    estilo_campo_seccion,
    estilo_tabla_seccion,
    mezclar_color,
)

LadoAccion = Literal["left", "right"]
EstadoWidget = Literal["normal", "disabled"]
ModoSeleccionTreeview = Literal["browse", "extended", "none"]
EspecificacionColumna = tuple[str, str, int, TipoAnchor]
AccionBoton = tuple[str, Callable[[], None], TipoVarianteBoton, LadoAccion]
TipoPadding = int | tuple[int, int]

_VARIANTES_BOTON_VALIDAS: frozenset[TipoVarianteBoton] = frozenset(
    {"primario", "secundario", "plano"}
)
_ESTADOS_WIDGET_VALIDOS: frozenset[EstadoWidget] = frozenset({"normal", "disabled"})


def _validar_entero_no_negativo(valor: int, nombre_campo: str) -> None:
    """Valida que un parámetro entero de layout sea ``>= 0`` y no sea ``bool``."""
    if isinstance(valor, bool) or not isinstance(valor, int) or valor < 0:
        raise ValueError(f"{nombre_campo} debe ser un entero mayor o igual a 0.")


def _validar_entero_positivo(valor: int, nombre_campo: str) -> None:
    """Valida que un parámetro entero de tamaño sea ``> 0`` y no sea ``bool``."""
    if isinstance(valor, bool) or not isinstance(valor, int) or valor <= 0:
        raise ValueError(f"{nombre_campo} debe ser un entero positivo.")


def _validar_padding(padding: TipoPadding, nombre_campo: str) -> None:
    """Valida padding entero o tupla de dos enteros no negativos."""
    if isinstance(padding, tuple):
        if len(padding) != 2:
            raise ValueError(
                f"{nombre_campo} como tupla debe tener exactamente 2 elementos."
            )
        _validar_entero_no_negativo(padding[0], f"{nombre_campo}[0]")
        _validar_entero_no_negativo(padding[1], f"{nombre_campo}[1]")
        return
    _validar_entero_no_negativo(padding, nombre_campo)


def crear_etiqueta(
    parent: tk.Misc,
    texto: str,
    *,
    superficie: bool = False,
    secundaria: bool = False,
    fuente: TipoFuente = FUENTE_ETIQUETA,
) -> tk.Label:
    """Crea una ``tk.Label`` coherente con la paleta y tipografía del tema.

    Args:
        parent: Contenedor padre Tkinter.
        texto: Texto visible de la etiqueta.
        superficie: Si es ``True``, usa ``COLORES["superficie"]`` como fondo.
        secundaria: Si es ``True``, usa ``COLORES["texto_secundario"]``.
        fuente: Tipografía aplicada a la etiqueta.

    Returns:
        Instancia ``tk.Label`` configurada.
    """
    bg = COLORES["superficie"] if superficie else COLORES["fondo"]
    fg = COLORES["texto_secundario"] if secundaria else COLORES["texto"]
    return tk.Label(parent, text=texto, bg=bg, fg=fg, font=fuente)


def crear_seccion_formulario(
    parent: tk.Misc,
    titulo: str,
    *,
    color_seccion: str | None = None,
    padx: int = 14,
    pady: int = 10,
) -> tk.LabelFrame:
    """Crea un bloque ``tk.LabelFrame`` estándar para formularios o filtros.

    Args:
        parent: Contenedor padre Tkinter.
        titulo: Título visible del bloque.
        color_seccion: Color hexadecimal opcional para matizar el borde.
        padx: Relleno horizontal interno.
        pady: Relleno vertical interno.

    Returns:
        Instancia ``tk.LabelFrame`` estilizada.
    """
    _validar_entero_no_negativo(padx, "padx")
    _validar_entero_no_negativo(pady, "pady")
    borde = (
        mezclar_color(color_seccion, COLORES["borde"], 0.25)
        if color_seccion
        else COLORES["borde"]
    )
    return tk.LabelFrame(
        parent,
        text=titulo,
        bg=COLORES["superficie"],
        fg=COLORES["texto"],
        font=FUENTE_ETIQUETA,
        highlightthickness=1,
        highlightbackground=borde,
        padx=padx,
        pady=pady,
    )


def crear_boton(
    parent: tk.Misc,
    texto: str,
    comando: Callable[[], None],
    *,
    variante: TipoVarianteBoton = "primario",
    color_seccion: str | None = None,
    estado: EstadoWidget = "normal",
    anchor: TipoAnchor = "center",
    padx: int = 14,
    pady: int = 6,
    fuente: TipoFuente = FUENTE_BOTON,
) -> tk.Button:
    """Crea un botón Tkinter estilizado y coherente con el tema y la sección.

    Args:
        parent: Contenedor padre Tkinter.
        texto: Texto visible dentro del botón.
        comando: Callback sin argumentos ejecutado al hacer clic.
        variante: Estilo visual (``"primario"``, ``"secundario"`` o ``"plano"``).
        color_seccion: Color hexadecimal del módulo; si es ``None``, usa primario.
        estado: Estado inicial del botón (``"normal"`` o ``"disabled"``).
        anchor: Alineación interna del texto.
        padx: Relleno horizontal interno en píxeles.
        pady: Relleno vertical interno en píxeles.
        fuente: Tipografía aplicada al botón.

    Returns:
        Instancia ``tk.Button`` configurada.

    Raises:
        ValueError: Si ``variante`` o ``estado`` no son válidos.
    """
    if variante not in _VARIANTES_BOTON_VALIDAS:
        raise ValueError(f"Variante de botón no válida: {variante!r}.")
    if estado not in _ESTADOS_WIDGET_VALIDOS:
        raise ValueError(f"Estado de botón no válido: {estado!r}.")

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
        state=estado,
        bg=bg,
        fg=fg,
        disabledforeground=COLORES["texto_secundario"],
        activebackground=active_bg,
        activeforeground=active_fg,
        relief="flat",
        borderwidth=0,
        highlightbackground=borde,
        highlightcolor=borde,
        highlightthickness=grosor_borde,
        anchor=anchor,
        cursor="hand2" if estado == "normal" else "",
        font=fuente,
        padx=padx,
        pady=pady,
    )


def cambiar_estado_botones(
    botones: Sequence[tk.Button],
    habilitado: bool,
) -> None:
    """Habilita o deshabilita en bloque una secuencia de botones ``tk.Button``.

    Args:
        botones: Botones cuyo estado se desea actualizar.
        habilitado: ``True`` para ``"normal"`` con cursor de mano; ``False`` para
            ``"disabled"``.
    """
    nuevo_estado: EstadoWidget = "normal" if habilitado else "disabled"
    nuevo_cursor = "hand2" if habilitado else ""
    for boton in botones:
        boton.configure(state=nuevo_estado, cursor=nuevo_cursor)


def crear_tarjeta(
    parent: tk.Misc,
    *,
    padx: int = 12,
    pady: int = 12,
    con_borde: bool = True,
    mano: bool = False,
    color_acento: str | None = None,
) -> tk.Frame:
    """Crea un contenedor tipo ficha/tarjeta con tinte opcional suave.

    Args:
        parent: Contenedor padre Tkinter.
        padx: Relleno horizontal interno.
        pady: Relleno vertical interno.
        con_borde: Si es ``True``, muestra borde de 1 píxel.
        mano: Si es ``True``, usa cursor ``"hand2"``.
        color_acento: Color hexadecimal opcional para tintar fondo y borde.

    Returns:
        Instancia ``tk.Frame`` estilizada como tarjeta.
    """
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


class Desplegable(tk.Frame):
    """Bloque colapsable reutilizable con cabecera y contenido adaptable."""

    def __init__(self, parent: tk.Misc, titulo: str, expandido: bool = True) -> None:
        """Inicializa el bloque colapsable.

        Args:
            parent: Contenedor padre Tkinter.
            titulo: Texto de la cabecera.
            expandido: Si es ``True``, inicia con el contenido visible.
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
            font=FUENTE_BOTON,
            padx=10,
            pady=7,
        )
        self._btn.grid(row=0, column=0, sticky="ew")

        self.contenido = tk.Frame(self, bg=COLORES["superficie"], padx=8, pady=6)
        self.contenido.columnconfigure(0, weight=1)
        if expandido:
            self.contenido.grid(row=1, column=0, sticky="ew")

    def _texto_cabecera(self) -> str:
        """Construye el texto de la cabecera según el estado actual."""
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
    *,
    icono: str | None = None,
) -> tk.Frame:
    """Crea un chip compacto con estados hover, presionado y foco opcionalmente precedido por icono.

    Args:
        parent: Contenedor padre Tkinter.
        texto: Etiqueta visible del acceso rápido.
        color_acento: Color hexadecimal base usado en tinte, borde y hover.
        comando: Callback sin argumentos ejecutado al activar el chip.
        icono: Símbolo Unicode opcional que precede a la etiqueta.

    Returns:
        Contenedor Tkinter del chip.

    Raises:
        TypeError: Si ``icono`` no es una cadena o ``None``.
        ValueError: Si ``texto`` está vacío o ``icono`` contiene solo espacios.
    """
    if not isinstance(texto, str) or not texto.strip():
        raise ValueError("texto no puede estar vacío.")
    if icono is not None and not isinstance(icono, str):
        raise TypeError("icono debe ser una cadena o None.")

    icono_limpio = icono.strip() if icono is not None else ""
    if icono is not None and not icono_limpio:
        raise ValueError("icono no puede estar vacío.")

    superficie = COLORES["superficie"]
    fondo_suave = mezclar_color(color_acento, superficie, 0.12)
    fondo_hover = mezclar_color(color_acento, superficie, 0.22)
    fondo_activo = mezclar_color(color_acento, superficie, 0.34)
    borde_suave = mezclar_color(color_acento, superficie, 0.35)
    borde_foco = mezclar_color(color_acento, COLORES["texto"], 0.25)
    texto_nitido = mezclar_color(color_acento, "#000000", 0.35)

    texto_limpio = texto.strip()
    texto_chip = f"{icono_limpio}  {texto_limpio}" if icono_limpio else texto_limpio
    estado_hover = {"activo": False}

    chip = tk.Frame(
        parent,
        bg=fondo_suave,
        highlightthickness=1,
        highlightbackground=borde_suave,
        cursor="hand2",
    )

    btn = tk.Button(
        chip,
        text=texto_chip,
        command=comando,
        bg=fondo_suave,
        fg=texto_nitido,
        activebackground=fondo_activo,
        activeforeground=texto_nitido,
        relief="flat",
        borderwidth=0,
        highlightthickness=0,
        takefocus=True,
        cursor="hand2",
        font=FUENTE_ETIQUETA,
        padx=10,
        pady=4,
    )
    btn.pack(fill="both", expand=True)

    def _aplicar_colores(bg_actual: str, borde_actual: str) -> None:
        chip.configure(bg=bg_actual, highlightbackground=borde_actual)
        btn.configure(bg=bg_actual)

    def _on_enter(_event: tk.Event[tk.Misc]) -> None:
        estado_hover["activo"] = True
        _aplicar_colores(fondo_hover, color_acento)

    def _on_leave(_event: tk.Event[tk.Misc]) -> None:
        estado_hover["activo"] = False
        _aplicar_colores(fondo_suave, borde_suave)

    def _on_press(_event: tk.Event[tk.Misc]) -> None:
        _aplicar_colores(fondo_activo, color_acento)

    def _on_release(_event: tk.Event[tk.Misc]) -> None:
        if estado_hover["activo"]:
            _aplicar_colores(fondo_hover, color_acento)
        else:
            _aplicar_colores(fondo_suave, borde_suave)

    def _on_focus_in(_event: tk.Event[tk.Misc]) -> None:
        if not estado_hover["activo"]:
            _aplicar_colores(fondo_suave, borde_foco)

    def _on_focus_out(_event: tk.Event[tk.Misc]) -> None:
        if not estado_hover["activo"]:
            _aplicar_colores(fondo_suave, borde_suave)

    for widget in (chip, btn):
        widget.bind("<Enter>", _on_enter, add="+")
        widget.bind("<Leave>", _on_leave, add="+")
        widget.bind("<ButtonPress-1>", _on_press, add="+")
        widget.bind("<ButtonRelease-1>", _on_release, add="+")

    btn.bind("<FocusIn>", _on_focus_in, add="+")
    btn.bind("<FocusOut>", _on_focus_out, add="+")

    return chip


def crear_encabezado_vista(
    parent: tk.Misc,
    titulo: str,
    subtitulo: str | None = None,
    *,
    color_acento: str | None = None,
    etiqueta_seccion: str | None = None,
    mostrar_insignia: bool = True,
    bg: str | None = None,
    padx: int | None = None,
    pady: tuple[int, int] = (14, 10),
) -> tk.Frame:
    """Crea un encabezado de vista limpio y armonizado con el color de la sección.

    Args:
        parent: Contenedor padre Tkinter.
        titulo: Título principal de la vista.
        subtitulo: Descripción breve opcional bajo el título.
        color_acento: Color hexadecimal de la sección; si es ``None``, usa primario.
        etiqueta_seccion: Texto corto opcional para la insignia; si se omite, usa
            ``titulo``.
        mostrar_insignia: Si es ``True``, muestra la insignia junto al título.
        bg: Color de fondo opcional del encabezado.
        padx: Margen horizontal externo opcional.
        pady: Margen vertical externo ``(arriba, abajo)``.

    Returns:
        Instancia ``tk.Frame`` que representa el encabezado.
    """
    fondo = bg if bg is not None else COLORES["fondo"]
    margen_x = padx if padx is not None else ESPACIADO["margen_vista"]
    acento = color_acento or COLORES["primario"]

    encabezado = tk.Frame(parent, bg=fondo)
    encabezado.pack(fill="x", padx=margen_x, pady=pady)
    encabezado.columnconfigure(1, weight=1)

    barra = tk.Frame(encabezado, bg=acento, width=4)
    barra.grid(
        row=0,
        column=0,
        rowspan=2 if subtitulo else 1,
        sticky="ns",
        padx=(0, 12),
        pady=2,
    )

    fila_superior = tk.Frame(encabezado, bg=fondo)
    fila_superior.grid(row=0, column=1, sticky="ew")

    tk.Label(
        fila_superior,
        text=titulo,
        bg=fondo,
        fg=COLORES["texto"],
        font=FUENTE_TITULO,
    ).pack(side="left")

    if mostrar_insignia:
        texto_insignia = (
            etiqueta_seccion.strip()
            if etiqueta_seccion and etiqueta_seccion.strip()
            else titulo
        ).upper()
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
            text=texto_insignia,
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


def crear_campo_entrada(
    parent: tk.Misc,
    textvariable: tk.StringVar | None = None,
    *,
    color_seccion: str | None = None,
    prefijo_estilo: str = "Modulo",
    ancho: int = 24,
    estado: str = "normal",
    al_enter: Callable[[], None] | None = None,
) -> ttk.Entry:
    """Crea un campo de texto ``ttk.Entry`` con estilo de sección opcional.

    Args:
        parent: Contenedor padre Tkinter.
        textvariable: Variable opcional enlazada al campo.
        color_seccion: Color hexadecimal opcional del módulo.
        prefijo_estilo: Prefijo para registrar el estilo ``ttk.Entry``.
        ancho: Ancho en caracteres del campo.
        estado: Estado del widget (``"normal"``, ``"readonly"`` o ``"disabled"``).
        al_enter: Callback opcional sin argumentos al pulsar ``<Return>``.

    Returns:
        Instancia ``ttk.Entry`` configurada.
    """
    _validar_entero_positivo(ancho, "ancho")
    estilo = estilo_campo_seccion(
        parent,
        color_seccion,
        clase_base="TEntry",
        prefijo=prefijo_estilo,
    )
    if textvariable is not None:
        entrada = ttk.Entry(
            parent,
            textvariable=textvariable,
            width=ancho,
            state=estado,
            style=estilo,
        )
    else:
        entrada = ttk.Entry(
            parent,
            width=ancho,
            state=estado,
            style=estilo,
        )
    if al_enter is not None:
        entrada.bind("<Return>", lambda _event: al_enter())
    return entrada


def crear_combobox(
    parent: tk.Misc,
    valores: Sequence[str] = (),
    textvariable: tk.StringVar | None = None,
    *,
    color_seccion: str | None = None,
    prefijo_estilo: str = "Modulo",
    ancho: int = 24,
    solo_lectura: bool = True,
    al_seleccionar: Callable[[], None] | None = None,
) -> ttk.Combobox:
    """Crea un desplegable ``ttk.Combobox`` con estilo de sección opcional.

    Args:
        parent: Contenedor padre Tkinter.
        valores: Opciones iniciales mostradas en la lista.
        textvariable: Variable opcional enlazada a la selección.
        color_seccion: Color hexadecimal opcional del módulo.
        prefijo_estilo: Prefijo para registrar el estilo ``ttk.Combobox``.
        ancho: Ancho en caracteres del campo.
        solo_lectura: Si es ``True``, impide escribir texto libre.
        al_seleccionar: Callback opcional sin argumentos al elegir una opción.

    Returns:
        Instancia ``ttk.Combobox`` configurada.
    """
    _validar_entero_positivo(ancho, "ancho")
    estilo = estilo_campo_seccion(
        parent,
        color_seccion,
        clase_base="TCombobox",
        prefijo=prefijo_estilo,
    )
    estado_combo = "readonly" if solo_lectura else "normal"
    if textvariable is not None:
        combo = ttk.Combobox(
            parent,
            values=list(valores),
            textvariable=textvariable,
            width=ancho,
            state=estado_combo,
            style=estilo,
        )
    else:
        combo = ttk.Combobox(
            parent,
            values=list(valores),
            width=ancho,
            state=estado_combo,
            style=estilo,
        )
    if al_seleccionar is not None:
        combo.bind("<<ComboboxSelected>>", lambda _event: al_seleccionar())
    return combo


def crear_tabla_datos(
    parent: tk.Misc,
    espec_columnas: Sequence[EspecificacionColumna],
    *,
    color_seccion: str | None = None,
    prefijo_estilo: str = "Modulo",
    altura: int | None = None,
    selectmode: ModoSeleccionTreeview = "extended",
    con_scroll_y: bool = True,
    con_scroll_x: bool = False,
    tags_adicionales: Mapping[str, Mapping[str, str]] | None = None,
) -> tuple[tk.Frame, ttk.Treeview]:
    """Crea un contenedor con ``Treeview`` estilizado por sección y barras opcionales.

    Args:
        parent: Contenedor padre Tkinter.
        espec_columnas: Secuencia no vacía de ``(clave, titulo, ancho, anchor)``.
        color_seccion: Color hexadecimal del módulo para selección y filas alternas.
        prefijo_estilo: Prefijo del estilo ``Treeview`` por sección.
        altura: Cantidad de filas visibles; si es ``None``, usa el valor por defecto.
        selectmode: Modo de selección del ``Treeview``.
        con_scroll_y: Si es ``True``, agrega barra de desplazamiento vertical.
        con_scroll_x: Si es ``True``, agrega barra de desplazamiento horizontal.
        tags_adicionales: Mapa opcional ``{nombre_tag: {opcion_tag: valor}}``.

    Returns:
        Tupla ``(contenedor, tabla)`` lista para ubicar con ``pack`` o ``grid``.

    Raises:
        ValueError: Si ``espec_columnas`` está vacía, alguna columna es inválida o
            ``altura`` no es un entero positivo.
    """
    if not espec_columnas:
        raise ValueError("espec_columnas debe contener al menos una columna.")
    if altura is not None:
        _validar_entero_positivo(altura, "altura")

    contenedor = tk.Frame(parent, bg=COLORES["fondo"])
    contenedor.columnconfigure(0, weight=1)
    contenedor.rowconfigure(0, weight=1)

    claves: list[str] = []
    for clave, _titulo, ancho, _ancla in espec_columnas:
        clave_limpia = clave.strip()
        if not clave_limpia:
            raise ValueError("Cada columna debe tener una clave no vacía.")
        _validar_entero_positivo(ancho, f"ancho de '{clave_limpia}'")
        claves.append(clave_limpia)

    estilo_tv = estilo_tabla_seccion(parent, color_seccion, prefijo_estilo)

    if altura is not None:
        tabla = ttk.Treeview(
            contenedor,
            columns=claves,
            show="headings",
            style=estilo_tv,
            selectmode=selectmode,
            height=altura,
        )
    else:
        tabla = ttk.Treeview(
            contenedor,
            columns=claves,
            show="headings",
            style=estilo_tv,
            selectmode=selectmode,
        )

    for (_clave, titulo, ancho, ancla), clave_limpia in zip(espec_columnas, claves):
        tabla.heading(clave_limpia, text=titulo)
        tabla.column(clave_limpia, width=ancho, anchor=ancla)

    tabla.grid(row=0, column=0, sticky="nsew")
    tinte_impar = mezclar_color(
        color_seccion or COLORES["primario"],
        COLORES["superficie"],
        0.05,
    )
    tabla.tag_configure("impar", background=tinte_impar)
    tabla.tag_configure("par", background=COLORES["superficie"])

    if tags_adicionales:
        for nombre_tag, opciones in tags_adicionales.items():
            tag_limpio = nombre_tag.strip()
            if not tag_limpio:
                continue
            fg_tag = opciones.get("foreground")
            bg_tag = opciones.get("background")
            font_tag = opciones.get("font")
            if fg_tag is not None:
                tabla.tag_configure(tag_limpio, foreground=fg_tag)
            if bg_tag is not None:
                tabla.tag_configure(tag_limpio, background=bg_tag)
            if font_tag is not None:
                tabla.tag_configure(tag_limpio, font=font_tag)

    if con_scroll_y:
        scroll_y = ttk.Scrollbar(contenedor, orient="vertical", command=tabla.yview)
        tabla.configure(yscrollcommand=scroll_y.set)
        scroll_y.grid(row=0, column=1, sticky="ns")

    if con_scroll_x:
        scroll_x = ttk.Scrollbar(contenedor, orient="horizontal", command=tabla.xview)
        tabla.configure(xscrollcommand=scroll_x.set)
        scroll_x.grid(row=1, column=0, sticky="ew")

    return contenedor, tabla


def limpiar_tabla(tabla: ttk.Treeview) -> None:
    """Elimina todas las filas visibles de una tabla ``ttk.Treeview``.

    Args:
        tabla: Instancia ``ttk.Treeview`` a vaciar.
    """
    hijos = tabla.get_children()
    if hijos:
        tabla.delete(*hijos)


def insertar_filas_alternadas(
    tabla: ttk.Treeview,
    filas: Sequence[Sequence[object]],
    *,
    iids: Sequence[str] | None = None,
    tags_fila: Sequence[Sequence[str] | str] | None = None,
) -> None:
    """Limpia una tabla e inserta filas aplicando alternancia ``par`` / ``impar``.

    Args:
        tabla: Instancia ``ttk.Treeview`` destino.
        filas: Secuencia de filas de valores; una secuencia vacía limpia la tabla.
        iids: Identificadores opcionales por fila.
        tags_fila: Tags extra opcionales por fila.

    Raises:
        ValueError: Si ``iids`` o ``tags_fila`` no coinciden en longitud con
            ``filas``, o si algún ``iid`` está vacío.
    """
    if iids is not None:
        if len(iids) != len(filas):
            raise ValueError(
                "La cantidad de identificadores (iids) debe coincidir con filas."
            )
        for iid in iids:
            if not isinstance(iid, str) or not iid.strip():
                raise ValueError("Cada iid en iids debe ser una cadena no vacía.")

    if tags_fila is not None and len(tags_fila) != len(filas):
        raise ValueError("La cantidad de tags_fila debe coincidir con filas.")

    limpiar_tabla(tabla)
    for indice, valores in enumerate(filas):
        tag_base = "par" if indice % 2 == 0 else "impar"
        tags_lista: list[str] = [tag_base]
        if tags_fila is not None:
            extra = tags_fila[indice]
            if isinstance(extra, str):
                if extra.strip():
                    tags_lista.append(extra.strip())
            else:
                for t in extra:
                    if t.strip():
                        tags_lista.append(t.strip())

        valores_lista = list(valores)
        if iids is not None:
            tabla.insert(
                "",
                "end",
                iid=iids[indice],
                values=valores_lista,
                tags=tuple(tags_lista),
            )
        else:
            tabla.insert("", "end", values=valores_lista, tags=tuple(tags_lista))


def obtener_iid_seleccionado(tabla: ttk.Treeview) -> str | None:
    """Devuelve el ``iid`` de la primera fila seleccionada o ``None``.

    Args:
        tabla: Instancia ``ttk.Treeview`` consultada.

    Returns:
        Identificador de fila seleccionado o ``None`` si no hay selección.
    """
    seleccion = tabla.selection()
    if not seleccion:
        return None
    iid = str(seleccion[0]).strip()
    return iid if iid else None


def obtener_iids_seleccionados(tabla: ttk.Treeview) -> list[str]:
    """Devuelve la lista de ``iid`` seleccionados en el orden actual.

    Args:
        tabla: Instancia ``ttk.Treeview`` consultada.

    Returns:
        Lista de identificadores de fila seleccionados.
    """
    resultado: list[str] = []
    for item_id in tabla.selection():
        limpio = str(item_id).strip()
        if limpio:
            resultado.append(limpio)
    return resultado


def obtener_valores_seleccionados(tabla: ttk.Treeview) -> list[object] | None:
    """Devuelve los valores de la primera fila seleccionada o ``None``.

    Args:
        tabla: Instancia ``ttk.Treeview`` consultada.

    Returns:
        Lista de valores de la fila seleccionada o ``None``.
    """
    iid = obtener_iid_seleccionado(tabla)
    if iid is None:
        return None
    item = tabla.item(iid)
    valores = item.get("values")
    if isinstance(valores, (list, tuple)):
        return list(valores)
    return None


def crear_barra_busqueda(
    parent: tk.Misc,
    etiqueta: str,
    al_buscar: Callable[[], None],
    al_limpiar: Callable[[], None],
    *,
    color_seccion: str | None = None,
    prefijo_estilo: str = "Modulo",
    ancho_entrada: int = 32,
    con_marco_tarjeta: bool = False,
    texto_buscar: str = "Buscar",
    texto_limpiar: str = "Limpiar",
    padx: TipoPadding = 24,
    pady: TipoPadding = (0, 8),
) -> tuple[tk.Frame, tk.StringVar, ttk.Entry]:
    """Crea una barra de búsqueda estándar con ``<Return>`` y botones de acción.

    Args:
        parent: Contenedor padre Tkinter.
        etiqueta: Texto descriptivo mostrado antes del campo.
        al_buscar: Callback sin argumentos al pulsar buscar o ``<Return>``.
        al_limpiar: Callback sin argumentos al pulsar limpiar.
        color_seccion: Color hexadecimal del módulo.
        prefijo_estilo: Prefijo para el estilo ``ttk.Entry``.
        ancho_entrada: Ancho en caracteres del campo de texto.
        con_marco_tarjeta: Si es ``True``, envuelve la barra en una tarjeta.
        texto_buscar: Etiqueta del botón principal.
        texto_limpiar: Etiqueta del botón secundario.
        padx: Margen horizontal externo.
        pady: Margen vertical externo.

    Returns:
        Tupla ``(contenedor, variable_texto, widget_entry)``.
    """
    _validar_entero_positivo(ancho_entrada, "ancho_entrada")
    _validar_padding(padx, "padx")
    _validar_padding(pady, "pady")

    bg_barra = COLORES["superficie"] if con_marco_tarjeta else COLORES["fondo"]
    borde_barra = (
        mezclar_color(color_seccion, COLORES["borde"], 0.25)
        if color_seccion
        else COLORES["borde"]
    )

    if con_marco_tarjeta:
        barra = tk.Frame(
            parent,
            bg=bg_barra,
            highlightthickness=1,
            highlightbackground=borde_barra,
            padx=12,
            pady=8,
        )
    else:
        barra = tk.Frame(parent, bg=bg_barra)

    barra.pack(fill="x", padx=padx, pady=pady)

    crear_etiqueta(barra, etiqueta, superficie=con_marco_tarjeta).pack(side="left")

    texto_var = tk.StringVar()
    entrada = crear_campo_entrada(
        barra,
        texto_var,
        color_seccion=color_seccion,
        prefijo_estilo=prefijo_estilo,
        ancho=ancho_entrada,
        al_enter=al_buscar,
    )
    entrada.pack(side="left", padx=8)

    crear_boton(
        barra,
        texto_buscar,
        al_buscar,
        variante="primario",
        color_seccion=color_seccion,
        padx=10,
        pady=4,
    ).pack(side="left", padx=4)

    crear_boton(
        barra,
        texto_limpiar,
        al_limpiar,
        variante="secundario",
        color_seccion=color_seccion,
        padx=10,
        pady=4,
    ).pack(side="left", padx=4)

    return barra, texto_var, entrada


def crear_fila_acciones(
    parent: tk.Misc,
    acciones: Sequence[AccionBoton],
    *,
    color_seccion: str | None = None,
    bg: str | None = None,
    padx: TipoPadding = 24,
    pady: TipoPadding = (4, 6),
    separacion: int = 8,
) -> tk.Frame:
    """Crea una fila horizontal de botones estilizados con el color de la sección.

    Args:
        parent: Contenedor padre Tkinter.
        acciones: Secuencia de ``(texto, comando, variante, lado)``.
        color_seccion: Color hexadecimal del módulo.
        bg: Color de fondo del contenedor; si es ``None``, usa ``COLORES["fondo"]``.
        padx: Margen horizontal externo de la fila.
        pady: Margen vertical externo de la fila.
        separacion: Espacio en píxeles entre botones consecutivos.

    Returns:
        Instancia ``tk.Frame`` que contiene los botones creados.

    Raises:
        ValueError: Si ``lado`` no es válido.
    """
    _validar_padding(padx, "padx")
    _validar_padding(pady, "pady")
    _validar_entero_no_negativo(separacion, "separacion")

    fondo = bg if bg is not None else COLORES["fondo"]
    fila = tk.Frame(parent, bg=fondo)
    fila.pack(fill="x", padx=padx, pady=pady)

    for texto, comando, variante, lado in acciones:
        if lado not in ("left", "right"):
            raise ValueError(f"Lado de botón no válido: {lado!r}.")
        boton = crear_boton(
            fila,
            texto,
            comando,
            variante=variante,
            color_seccion=color_seccion,
            padx=11,
            pady=5,
        )
        pad_x = (0, separacion) if lado == "left" else (separacion, 0)
        boton.pack(side=lado, padx=pad_x)

    return fila


def crear_ventana_modal(
    parent: tk.Misc,
    titulo: str,
    *,
    color_seccion: str | None = None,
    redimensionable: bool = False,
    modal: bool = True,
    geometria: str | None = None,
    enfocar: tk.Misc | None = None,
    al_cerrar: Callable[[], None] | None = None,
) -> tk.Toplevel:
    """Crea y configura una ventana ``Toplevel`` coherente con el tema de la app.

    Args:
        parent: Widget o vista propietaria de la ventana.
        titulo: Título de la ventana.
        color_seccion: Color hexadecimal opcional para la franja superior.
        redimensionable: Indica si se puede cambiar ancho o alto.
        modal: Si es ``True``, aplica ``grab_set()`` sobre la ventana padre.
        geometria: Cadena opcional ``"ANCHOxALTO"``.
        enfocar: Widget opcional que recibirá el foco tras abrirse la ventana.
        al_cerrar: Callback opcional ejecutado en ``WM_DELETE_WINDOW``.

    Returns:
        Instancia ``tk.Toplevel`` configurada.
    """
    ventana = tk.Toplevel(parent)
    ventana.title(titulo)
    ventana.configure(bg=COLORES["fondo"])
    ventana.transient(parent.winfo_toplevel())
    ventana.resizable(redimensionable, redimensionable)
    if color_seccion:
        tk.Frame(ventana, bg=color_seccion, height=4).pack(fill="x", side="top")
    if geometria and geometria.strip():
        ventana.geometry(geometria.strip())
    if al_cerrar is not None:
        ventana.protocol("WM_DELETE_WINDOW", al_cerrar)
    if modal:
        ventana.grab_set()
    if enfocar is not None:
        ventana.after_idle(enfocar.focus_set)
    return ventana
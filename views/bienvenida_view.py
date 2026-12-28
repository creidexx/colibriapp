"""Vista inicial de bienvenida de COLIBRIAPP."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
import tkinter as tk

from views.components import (
    Desplegable,
    crear_boton,
    crear_chip_acceso,
    crear_etiqueta,
    crear_tarjeta,
)
from views.theme import (
    COLORES,
    COLORES_MODULOS,
    ESPACIADO,
    FUENTE_ETIQUETA,
    FUENTE_INSIGNIA,
    FUENTE_SUBTITULO,
    FUENTE_TARJETA_TITULO,
    FUENTE_TITULO,
    mezclar_color,
)


@dataclass(frozen=True)
class _ConfigApp:
    """Describe una aplicación y sus destinos de navegación en el tablero."""

    titulo: str
    insignia: str
    callback_principal: str
    clave_color: str
    descripcion: str | None = None
    callback_secundario: str | None = None
    etiqueta_1: str = "Abrir"
    etiqueta_2: str = "Secundario"


class BienvenidaView(tk.Frame):
    """Presenta el resumen operativo y accesos principales."""

    APPS: tuple[_ConfigApp, ...] = (
        _ConfigApp("Ventas / POS", "VENTAS", "show_ventas", "ventas", "Caja y cobros"),
        _ConfigApp("Compras", "COMPRAS", "show_compras", "compras", "Recepción y costos"),
        _ConfigApp("Productos", "PRODUCTOS", "show_productos", "productos", "Catálogo general"),
        _ConfigApp(
            "Categorías",
            "CATEGORÍAS",
            "show_categorias",
            "categorias",
            "Atributos configurables",
        ),
        _ConfigApp("Buscador", "BUSCAR", "show_buscador", "buscador", "Búsqueda inteligente"),
        _ConfigApp("Clientes", "CLIENTES", "show_clientes", "clientes"),
        _ConfigApp("Proveedores", "PROVEEDORES", "show_proveedores", "proveedores"),
        _ConfigApp(
            "Inventario y Ajustes",
            "STOCK",
            "show_stock",
            "stock",
            descripcion="Stock y movimientos",
            callback_secundario="show_entradas_extra",
            etiqueta_1="Inventario (Stock)",
            etiqueta_2="Ajustes",
        ),
        _ConfigApp(
            "Economía",
            "CONTROL",
            "show_control_economico",
            "economia",
            descripcion="Compras y ventas",
        ),
    )

    _COLUMNAS_CHIPS: int = 5
    _COLUMNAS_TABLERO: int = 4

    def __init__(self, parent: tk.Misc) -> None:
        """Construye el contenido de bienvenida."""
        super().__init__(parent, bg=COLORES["fondo"])
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        margen = ESPACIADO["margen_vista"]
        encabezado = tk.Frame(self, bg=COLORES["fondo"])
        encabezado.grid(row=0, column=0, sticky="ew", padx=margen, pady=(14, 8))
        encabezado.columnconfigure(0, weight=1)

        crear_etiqueta(
            encabezado,
            "Panel principal",
            fuente=FUENTE_TITULO,
        ).grid(row=0, column=0, sticky="w")
        crear_etiqueta(
            encabezado,
            "Selecciona una aplicación para comenzar",
            secundaria=True,
            fuente=FUENTE_SUBTITULO,
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))
        crear_boton(
            encabezado,
            "Buscar actualizaciones",
            lambda: self._navegar("comprobar_actualizacion_manual"),
            variante="secundario",
            padx=12,
            pady=6,
            fuente=FUENTE_ETIQUETA,
        ).grid(row=0, column=1, rowspan=2, sticky="e", padx=(16, 0))

        self._construir_accesos_rapidos()
        self._construir_tablero()

    @staticmethod
    def _color_de(clave_color: str) -> str:
        """Obtiene el color de módulo o el color primario como reserva."""
        return COLORES_MODULOS.get(clave_color, COLORES["primario"])

    def _navegar(self, callback_name: str) -> None:
        """Ejecuta el método de navegación correspondiente en la ventana raíz."""
        handler = getattr(self.winfo_toplevel(), callback_name, None)
        if callable(handler):
            handler()

    def _crear_comando(self, callback_name: str) -> Callable[[], None]:
        """Devuelve un callback sin argumentos para botones y chips."""
        return lambda: self._navegar(callback_name)

    def _crear_evento_clic(self, callback_name: str) -> Callable[[tk.Event], str]:
        """Devuelve un manejador de clic para navegación."""

        def _manejador(_event: tk.Event) -> str:
            """Navega al módulo y detiene la propagación del clic."""
            self._navegar(callback_name)
            return "break"

        return _manejador

    def _construir_accesos_rapidos(self) -> None:
        """Construye una sección desplegable con chips compactos por módulo."""
        margen = ESPACIADO["margen_vista"]
        hueco = ESPACIADO["hueco_chip"]

        bloque = Desplegable(self, "Accesos rápidos", expandido=False)
        bloque.grid(row=1, column=0, sticky="ew", padx=margen, pady=(0, 8))

        contenedor = tk.Frame(bloque.contenido, bg=COLORES["superficie"])
        contenedor.pack(fill="x", pady=2)

        accesos: list[tuple[str, str, str]] = []
        for app in self.APPS:
            color = self._color_de(app.clave_color)
            accesos.append((app.titulo, color, app.callback_principal))
            if app.callback_secundario:
                accesos.append((app.etiqueta_2, color, app.callback_secundario))

        for idx, (texto_chip, color, callback_name) in enumerate(accesos):
            fila, col = divmod(idx, self._COLUMNAS_CHIPS)
            chip = crear_chip_acceso(
                contenedor,
                texto_chip,
                color,
                self._crear_comando(callback_name),
            )
            chip.grid(row=fila, column=col, padx=(0, hueco), pady=4, sticky="w")

    def _construir_tablero(self) -> None:
        """Construye la cuadrícula principal de tarjetas de aplicaciones."""
        margen = ESPACIADO["margen_vista"]
        tablero = tk.Frame(self, bg=COLORES["fondo"])
        tablero.grid(row=2, column=0, sticky="nsew", padx=margen, pady=(0, 16))

        cols = self._COLUMNAS_TABLERO
        rows = (len(self.APPS) + cols - 1) // cols
        for col in range(cols):
            tablero.columnconfigure(col, weight=1, uniform="apps_col")
        for r in range(rows):
            tablero.rowconfigure(r, weight=1, uniform="apps_row")

        for index, app in enumerate(self.APPS):
            row, column = divmod(index, cols)
            self._crear_app(tablero, row, column, app)

    @staticmethod
    def _enrutar_hover_tarjeta(
        widgets: Sequence[tk.Frame | tk.Label],
        tarjeta: tk.Frame,
        widgets_fondo: Sequence[tk.Frame | tk.Label],
        color: str,
        bg_reposo: str,
        bg_hover: str,
    ) -> None:
        """Asocia hover y clic en tarjetas de un solo destino sin repetir callbacks."""
        borde_reposo = mezclar_color(color, COLORES["superficie"], 0.28)
        borde_hover = mezclar_color(color, COLORES["superficie"], 0.55)

        def _on_enter(_event: tk.Event) -> None:
            tarjeta.configure(bg=bg_hover, highlightbackground=borde_hover)
            for w in widgets_fondo:
                w.configure(bg=bg_hover)

        def _on_leave(_event: tk.Event) -> None:
            tarjeta.configure(bg=bg_reposo, highlightbackground=borde_reposo)
            for w in widgets_fondo:
                w.configure(bg=bg_reposo)

        for widget in widgets:
            widget.bind("<Enter>", _on_enter)
            widget.bind("<Leave>", _on_leave)

    def _crear_app(
        self,
        parent: tk.Misc,
        row: int,
        column: int,
        app: _ConfigApp,
    ) -> None:
        """Crea una tarjeta con tinte suave; si tiene dos destinos, muestra dos botones."""
        color = self._color_de(app.clave_color)
        superficie = COLORES["superficie"]
        bg_reposo = mezclar_color(color, superficie, 0.08)
        bg_hover = mezclar_color(color, superficie, 0.16)
        hueco = ESPACIADO["hueco_grid"]
        padding_int = max(10, ESPACIADO["padding_tarjeta"] - 2)

        tarjeta = crear_tarjeta(
            parent,
            padx=padding_int,
            pady=padding_int,
            mano=True,
            color_acento=color,
        )
        tarjeta.grid(row=row, column=column, sticky="nsew", padx=hueco, pady=hueco)

        lbl_insignia = tk.Label(
            tarjeta,
            text=app.insignia,
            bg=color,
            fg=superficie,
            font=FUENTE_INSIGNIA,
            padx=12,
            pady=4,
            cursor="hand2",
        )
        lbl_insignia.pack(pady=(2, 6))

        lbl_titulo = tk.Label(
            tarjeta,
            text=app.titulo,
            bg=bg_reposo,
            fg=COLORES["texto"],
            font=FUENTE_TARJETA_TITULO,
            wraplength=190,
            justify="center",
            cursor="hand2",
        )
        lbl_titulo.pack(pady=(1, 3))

        widgets_fondo: list[tk.Frame | tk.Label] = [tarjeta, lbl_titulo]

        if app.descripcion:
            lbl_desc = tk.Label(
                tarjeta,
                text=app.descripcion,
                bg=bg_reposo,
                fg=COLORES["texto_secundario"],
                font=FUENTE_ETIQUETA,
                wraplength=200,
                justify="center",
                cursor="hand2",
            )
            lbl_desc.pack(pady=(0, 4))
            widgets_fondo.append(lbl_desc)

        if app.callback_secundario:
            fila_botones = tk.Frame(tarjeta, bg=bg_reposo)
            fila_botones.pack(pady=(4, 0))
            widgets_fondo.append(fila_botones)

            crear_boton(
                fila_botones,
                app.etiqueta_1,
                self._crear_comando(app.callback_principal),
                variante="secundario",
                color_seccion=color,
                padx=10,
                pady=4,
                fuente=FUENTE_ETIQUETA,
            ).pack(side="left", padx=(0, 4))

            crear_boton(
                fila_botones,
                app.etiqueta_2,
                self._crear_comando(app.callback_secundario),
                variante="secundario",
                color_seccion=color,
                padx=10,
                pady=4,
                fuente=FUENTE_ETIQUETA,
            ).pack(side="left", padx=(4, 0))
        else:
            manejador_clic = self._crear_evento_clic(app.callback_principal)
            interactivos: list[tk.Frame | tk.Label] = [
                tarjeta,
                lbl_insignia,
                *widgets_fondo,
            ]
            for widget in interactivos:
                widget.bind("<Button-1>", manejador_clic)
            self._enrutar_hover_tarjeta(
                interactivos,
                tarjeta,
                widgets_fondo,
                color=color,
                bg_reposo=bg_reposo,
                bg_hover=bg_hover,
            )
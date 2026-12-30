"""Vista inicial de bienvenida de COLIBRIAPP."""

from collections.abc import Callable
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
    FUENTE_ICONO_MODULO,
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
    icono: str = "•"
    icono_secundario: str | None = None


class BienvenidaView(tk.Frame):
    """Presenta el resumen operativo y accesos principales."""

    APPS: tuple[_ConfigApp, ...] = (
        _ConfigApp(
            "Ventas / POS",
            "VENTAS",
            "show_ventas",
            "ventas",
            "Caja y cobros",
            icono="▸",
        ),
        _ConfigApp(
            "Compras",
            "COMPRAS",
            "show_compras",
            "compras",
            "Recepción y costos",
            icono="▤",
        ),
        _ConfigApp(
            "Productos",
            "PRODUCTOS",
            "show_productos",
            "productos",
            "Catálogo general",
            icono="▣",
        ),
        _ConfigApp(
            "Categorías",
            "CATEGORÍAS",
            "show_categorias",
            "categorias",
            "Atributos configurables",
            icono="❖",
        ),
        _ConfigApp(
            "Buscador",
            "BUSCAR",
            "show_buscador",
            "buscador",
            "Búsqueda inteligente",
            icono="◉",
        ),
        _ConfigApp(
            "Clientes",
            "CLIENTES",
            "show_clientes",
            "clientes",
            "Agenda comercial",
            icono="●",
        ),
        _ConfigApp(
            "Proveedores",
            "PROVEEDORES",
            "show_proveedores",
            "proveedores",
            "Cuenta de suministro",
            icono="◈",
        ),
        _ConfigApp(
            "Inventario y Ajustes",
            "STOCK",
            "show_stock",
            "stock",
            descripcion="Stock y movimientos",
            callback_secundario="show_entradas_extra",
            etiqueta_1="Inventario (Stock)",
            etiqueta_2="Ajustes",
            icono="▦",
            icono_secundario="≡",
        ),
        _ConfigApp(
            "Economía",
            "CONTROL",
            "show_control_economico",
            "economia",
            descripcion="Compras y ventas",
            icono="▲",
        ),
    )

    _COLUMNAS_CHIPS: int = 5
    _COLUMNAS_TABLERO: int = 3

    def __init__(
        self,
        parent: tk.Misc,
        *,
        on_navegar: Callable[[str], None] | None = None,
    ) -> None:
        """Construye el contenido de bienvenida."""
        super().__init__(parent, bg=COLORES["fondo"])
        self._on_navegar_externo = on_navegar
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
            self._crear_comando("comprobar_actualizacion_manual"),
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
        """Ejecuta el destino de navegación en el callback inyectado o en la raíz."""
        if self._on_navegar_externo is not None:
            self._on_navegar_externo(callback_name)
            return
        handler = getattr(self.winfo_toplevel(), callback_name, None)
        if callable(handler):
            handler()

    def _crear_comando(self, callback_name: str) -> Callable[[], None]:
        """Devuelve un callback sin argumentos para botones y chips."""
        return lambda: self._navegar(callback_name)

    def _construir_accesos_rapidos(self) -> None:
        """Construye chips compactos repartidos en cinco columnas."""
        margen = ESPACIADO["margen_vista"]

        bloque = Desplegable(self, "Accesos rápidos", expandido=False)
        bloque.grid(row=1, column=0, sticky="ew", padx=margen, pady=(0, 12))

        contenedor = tk.Frame(bloque.contenido, bg=COLORES["superficie"])
        contenedor.pack(fill="x", padx=4, pady=2)
        for columna in range(self._COLUMNAS_CHIPS):
            contenedor.columnconfigure(
                columna,
                weight=1,
                uniform="accesos_col",
            )

        accesos: list[tuple[str, str, str, str | None]] = []
        for app in self.APPS:
            color = self._color_de(app.clave_color)
            accesos.append(
                (app.titulo, color, app.callback_principal, app.icono)
            )
            if app.callback_secundario:
                accesos.append(
                    (
                        app.etiqueta_2,
                        color,
                        app.callback_secundario,
                        app.icono_secundario,
                    )
                )

        for idx, (texto_chip, color, callback_name, icono) in enumerate(accesos):
            fila, columna = divmod(idx, self._COLUMNAS_CHIPS)
            chip = crear_chip_acceso(
                contenedor,
                texto_chip,
                color,
                self._crear_comando(callback_name),
                icono=icono,
            )
            chip.grid(
                row=fila,
                column=columna,
                padx=(0 if columna == 0 else 5, 0 if columna == self._COLUMNAS_CHIPS - 1 else 5),
                pady=4,
                sticky="ew",
            )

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

    def _crear_app(
        self,
        parent: tk.Misc,
        row: int,
        column: int,
        app: _ConfigApp,
    ) -> None:
        """Crea una tarjeta de módulo con icono y acción principal visible."""
        color = self._color_de(app.clave_color)
        superficie = COLORES["superficie"]
        bg_reposo = mezclar_color(color, superficie, 0.08)
        hueco = ESPACIADO["hueco_grid"]

        tarjeta = crear_tarjeta(
            parent,
            padx=12,
            pady=10,
            color_acento=color,
        )
        tarjeta.grid(row=row, column=column, sticky="nsew", padx=hueco, pady=hueco)

        lbl_insignia = tk.Label(
            tarjeta,
            text=app.insignia,
            bg=color,
            fg=superficie,
            font=FUENTE_INSIGNIA,
            padx=10,
            pady=3,
        )
        lbl_insignia.pack(anchor="w", pady=(0, 6))

        cuerpo = tk.Frame(tarjeta, bg=bg_reposo)
        cuerpo.pack(fill="both", expand=True, pady=(0, 6))

        icono = tk.Canvas(
            cuerpo,
            width=40,
            height=40,
            bg=bg_reposo,
            highlightthickness=0,
            borderwidth=0,
            takefocus=False,
        )
        icono.create_oval(
            1,
            1,
            39,
            39,
            fill=mezclar_color(color, superficie, 0.15),
            outline="",
        )
        icono.create_text(
            20,
            20,
            text=app.icono,
            fill=color,
            font=FUENTE_ICONO_MODULO,
            anchor="center",
        )
        icono.pack(side="left", padx=(0, 8), pady=1)

        texto = tk.Frame(cuerpo, bg=bg_reposo)
        texto.pack(side="left", fill="both", expand=True, pady=(2, 0))

        lbl_titulo = tk.Label(
            texto,
            text=app.titulo,
            bg=bg_reposo,
            fg=COLORES["texto"],
            font=FUENTE_TARJETA_TITULO,
            wraplength=220,
            justify="left",
            anchor="w",
        )
        lbl_titulo.pack(anchor="w", fill="x")

        lbl_desc = tk.Label(
            texto,
            text=app.descripcion or "",
            bg=bg_reposo,
            fg=COLORES["texto_secundario"],
            font=FUENTE_ETIQUETA,
            wraplength=220,
            justify="left",
            anchor="w",
        )
        lbl_desc.pack(anchor="w", fill="x", pady=(2, 0))

        def _ajustar_wrap(_event: tk.Event[tk.Misc]) -> None:
            ancho_disp = max(120, texto.winfo_width() - 8)
            lbl_titulo.configure(wraplength=ancho_disp)
            lbl_desc.configure(wraplength=ancho_disp)

        texto.bind("<Configure>", _ajustar_wrap)

        if app.callback_secundario:
            fila_botones = tk.Frame(tarjeta, bg=bg_reposo)
            fila_botones.pack(side="bottom", fill="x", pady=(2, 0))
            fila_botones.columnconfigure((0, 1), weight=1, uniform="modulo_acciones")

            crear_boton(
                fila_botones,
                app.etiqueta_1,
                self._crear_comando(app.callback_principal),
                variante="secundario",
                color_seccion=color,
                padx=4,
                pady=3,
                fuente=FUENTE_ETIQUETA,
            ).grid(row=0, column=0, sticky="ew", padx=(0, 5))

            crear_boton(
                fila_botones,
                app.etiqueta_2,
                self._crear_comando(app.callback_secundario),
                variante="secundario",
                color_seccion=color,
                padx=4,
                pady=3,
                fuente=FUENTE_ETIQUETA,
            ).grid(row=0, column=1, sticky="ew", padx=(5, 0))
        else:
            crear_boton(
                tarjeta,
                "Abrir  →",
                self._crear_comando(app.callback_principal),
                variante="primario",
                color_seccion=color,
                padx=10,
                pady=5,
                fuente=FUENTE_ETIQUETA,
            ).pack(side="bottom", fill="x")
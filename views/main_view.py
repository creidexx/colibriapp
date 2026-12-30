"""Ventana principal de COLIBRIAPP."""

from __future__ import annotations

from dataclasses import dataclass
import logging
from pathlib import Path
import queue
import subprocess
import threading
import tkinter as tk
from tkinter import messagebox

from comun.errores import ErrorColibri
from comun.version import __version__
from consistencia.database import engine, session
from services.actualizador import ReleaseInfo, buscar_actualizacion
from views.actualizacion_dialog import ActualizacionDialog
from views.bienvenida_view import BienvenidaView
from views.busqueda_inteligente_view import BusquedaInteligenteView
from views.categorias_config_view import CategoriasConfigView
from views.clientes_view import ClientesView
from views.compras_view import ComprasView
from views.components import crear_boton, crear_etiqueta, crear_tarjeta
from views.control_economico_view import ControlEconomicoView
from views.entradas_extra_view import EntradasExtraView
from views.productos_view import ProductosView
from views.proveedores_view import ProveedoresView
from views.stock_view import StockView
from views.theme import (
    COLORES,
    FUENTE_ETIQUETA,
    FUENTE_SUBTITULO,
    FUENTE_TITULO,
    configurar_tema,
    mezclar_color,
)
from views.ventas_view import VentasView

_logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ResultadoComprobacion:
    """Resultado de una consulta de actualización hacia el hilo de UI."""

    release: ReleaseInfo | None
    error: str | None
    manual: bool


class MainView(tk.Tk):
    """Construye la ventana raíz y el encabezado de navegación principal."""

    _ALTO_HEADER: int = 64
    _PADX_LATERAL: int = 24
    _INTERVALO_COLA_MS: int = 100
    _DELAY_ACTUALIZACION_MS: int = 1500
    _RUTAS_VISTAS: tuple[tuple[str, type[tk.Frame], str, bool], ...] = (
        ("show_bienvenida", BienvenidaView, "Panel principal", True),
        ("show_clientes", ClientesView, "Clientes", False),
        ("show_productos", ProductosView, "Productos", False),
        ("show_categorias", CategoriasConfigView, "Categorías y atributos", False),
        ("show_buscador", BusquedaInteligenteView, "Buscador", False),
        ("show_proveedores", ProveedoresView, "Proveedores", False),
        ("show_stock", StockView, "Inventario", False),
        ("show_entradas_extra", EntradasExtraView, "Ajustes de inventario", False),
        ("show_compras", ComprasView, "Compras", False),
        ("show_control_economico", ControlEconomicoView, "Economía", False),
        ("show_ventas", VentasView, "Ventas / POS", False),
    )

    def __init__(self) -> None:
        """Inicializa la ventana, el encabezado superior y la vista activa."""
        super().__init__()
        self.title(f"COLIBRIAPP {__version__}")
        self.geometry("1180x760")
        self.minsize(980, 620)
        configurar_tema(self)
        self.configure(bg=COLORES["fondo"])

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self._eventos_actualizacion: queue.Queue[ResultadoComprobacion] = queue.Queue()
        self._comprobacion_programada = False
        self._comprobando_actualizacion = False
        self._dialogo_actualizacion: ActualizacionDialog | None = None

        self._construir_encabezado()

        self.content = tk.Frame(self, bg=COLORES["fondo"])
        self.content.grid(row=1, column=0, sticky="nsew")

        self.bind("<Escape>", lambda _event: self.show_bienvenida())
        self.protocol("WM_DELETE_WINDOW", self._cerrar_aplicacion)

        self.show_bienvenida()
        self.after(
            self._DELAY_ACTUALIZACION_MS,
            lambda: self._iniciar_comprobacion_actualizacion(manual=False),
        )

    def _construir_encabezado(self) -> None:
        """Crea la barra superior con título, botón de retorno y estado del sistema."""
        header = tk.Frame(
            self,
            bg=COLORES["superficie"],
            height=self._ALTO_HEADER,
            highlightthickness=1,
            highlightbackground=COLORES["borde"],
        )
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)
        header.columnconfigure(0, weight=1)
        header.rowconfigure(0, weight=1)

        bloque_izquierdo = tk.Frame(header, bg=COLORES["superficie"])
        bloque_izquierdo.grid(row=0, column=0, sticky="w", padx=self._PADX_LATERAL)

        self.page_title = crear_etiqueta(
            bloque_izquierdo,
            "Inicio",
            superficie=True,
            fuente=FUENTE_TITULO,
        )
        self.page_title.pack(side="left")

        self._separador_nav = crear_etiqueta(
            bloque_izquierdo,
            "/",
            superficie=True,
            secundaria=True,
            fuente=FUENTE_SUBTITULO,
        )

        self.back_button = crear_boton(
            bloque_izquierdo,
            "← Panel principal",
            self.show_bienvenida,
            variante="plano",
            padx=10,
            pady=4,
            fuente=FUENTE_ETIQUETA,
        )

        self.boton_actualizaciones = crear_boton(
            header,
            "Buscar actualizaciones",
            self.comprobar_actualizacion_manual,
            variante="secundario",
            padx=10,
            pady=4,
            fuente=FUENTE_ETIQUETA,
        )
        self.boton_actualizaciones.grid(row=0, column=1, sticky="e", padx=(0, 12))

        bg_estado = mezclar_color(COLORES["exito"], COLORES["superficie"], 0.12)
        borde_estado = mezclar_color(COLORES["exito"], COLORES["superficie"], 0.30)

        estado_frame = tk.Frame(
            header,
            bg=bg_estado,
            highlightthickness=1,
            highlightbackground=borde_estado,
            padx=10,
            pady=4,
        )
        estado_frame.grid(row=0, column=2, sticky="e", padx=self._PADX_LATERAL)

        tk.Label(
            estado_frame,
            text=f"●  Sistema operativo · v{__version__}",
            bg=bg_estado,
            fg=COLORES["exito"],
            font=FUENTE_ETIQUETA,
        ).pack()

    def _actualizar_cabecera(self, titulo: str, *, es_inicio: bool) -> None:
        """Actualiza el título de la vista activa y muestra/oculta el retorno."""
        self.page_title.configure(text=titulo)
        if es_inicio:
            self._separador_nav.pack_forget()
            self.back_button.pack_forget()
            return
        if not self._separador_nav.winfo_ismapped():
            self._separador_nav.pack(side="left", padx=(12, 10))
        if not self.back_button.winfo_ismapped():
            self.back_button.pack(side="left")

    def clear_content(self) -> None:
        """Elimina los widgets de la vista actual antes de montar la siguiente."""
        for widget in self.content.winfo_children():
            widget.destroy()

    def comprobar_actualizacion_manual(self) -> None:
        """Dispara una comprobación de actualización solicitada por el usuario."""
        if (
            self._dialogo_actualizacion is not None
            and self._dialogo_actualizacion.winfo_exists()
        ):
            self._dialogo_actualizacion.lift()
            self._dialogo_actualizacion.focus_force()
            return
        if self._comprobando_actualizacion:
            return
        self._iniciar_comprobacion_actualizacion(manual=True)

    def _iniciar_comprobacion_actualizacion(self, *, manual: bool) -> None:
        """Consulta GitHub en un hilo secundario sin retrasar la interfaz."""
        if not self.winfo_exists() or self._comprobando_actualizacion:
            return
        self._comprobando_actualizacion = True
        self.boton_actualizaciones.configure(
            text="Buscando…",
            state="disabled",
            cursor="",
        )

        def consultar() -> None:
            """Consulta la versión publicada y entrega el resultado a Tk."""
            try:
                resultado = buscar_actualizacion()
                self._eventos_actualizacion.put(
                    ResultadoComprobacion(release=resultado, error=None, manual=manual)
                )
            except ErrorColibri as exc:
                _logger.warning("Error de dominio al comprobar actualizaciones: %s", exc)
                self._eventos_actualizacion.put(
                    ResultadoComprobacion(
                        release=None, error=exc.mensaje, manual=manual
                    )
                )
            except Exception as exc:
                _logger.exception("Error inesperado al comprobar actualizaciones.")
                self._eventos_actualizacion.put(
                    ResultadoComprobacion(release=None, error=str(exc), manual=manual)
                )

        threading.Thread(
            target=consultar,
            name="colibri-comprobar-actualizacion",
            daemon=True,
        ).start()
        self._programar_procesamiento_actualizacion()

    def _programar_procesamiento_actualizacion(self) -> None:
        """Programa la lectura no bloqueante de la cola de actualizaciones."""
        if not self.winfo_exists() or self._comprobacion_programada:
            return
        self._comprobacion_programada = True
        self.after(self._INTERVALO_COLA_MS, self._procesar_resultado_actualizacion)

    def _procesar_resultado_actualizacion(self) -> None:
        """Presenta una actualización cuando el trabajador termina la consulta."""
        self._comprobacion_programada = False
        if not self.winfo_exists():
            return
        try:
            resultado = self._eventos_actualizacion.get_nowait()
        except queue.Empty:
            self._programar_procesamiento_actualizacion()
            return

        self._comprobando_actualizacion = False
        self.boton_actualizaciones.configure(
            text="Buscar actualizaciones",
            state="normal",
            cursor="hand2",
        )

        if resultado.release is not None and (
            self._dialogo_actualizacion is None
            or not self._dialogo_actualizacion.winfo_exists()
        ):
            self._dialogo_actualizacion = ActualizacionDialog(
                self, resultado.release, self._instalar_actualizacion
            )
            return

        if not resultado.manual:
            return

        if resultado.error is not None:
            messagebox.showwarning(
                "Comprobar actualizaciones",
                f"No se pudo consultar GitHub: {resultado.error}",
                parent=self,
            )
            return

        messagebox.showinfo(
            "Actualizaciones",
            f"Ya tienes la versión más reciente instalada (v{__version__}).",
            parent=self,
        )

    def _cerrar_conexion_bd(self) -> None:
        """Cierra la sesión y libera el motor de base de datos."""
        try:
            session.close()
        finally:
            engine.dispose()

    def _instalar_actualizacion(self, archivo: Path) -> None:
        """Libera la base, inicia el instalador y cierra la aplicación."""
        self._cerrar_conexion_bd()
        subprocess.Popen([str(archivo)], close_fds=True)
        if self.winfo_exists():
            self.destroy()

    def _cerrar_aplicacion(self) -> None:
        """Cierra la sesión y libera el motor antes de destruir la ventana."""
        try:
            self._cerrar_conexion_bd()
        finally:
            if self.winfo_exists():
                self.destroy()

    def _mostrar(
        self,
        vista_cls: type[tk.Frame],
        titulo: str,
        *,
        es_inicio: bool = False,
    ) -> None:
        """Monta la vista solicitada o presenta un error recuperable."""
        self.clear_content()
        self._actualizar_cabecera(titulo, es_inicio=es_inicio)
        try:
            vista = vista_cls(self.content)
            vista.pack(expand=True, fill="both")
        except Exception as exc:
            _logger.exception("Error al cargar la vista '%s'", titulo)
            self.clear_content()
            color_error = COLORES.get("alerta", COLORES["primario"])
            error_frame = crear_tarjeta(
                self.content,
                padx=24,
                pady=20,
                color_acento=color_error,
            )
            error_frame.pack(expand=True, fill="both", padx=24, pady=24)
            crear_etiqueta(
                error_frame,
                f"No se pudo cargar «{titulo}».",
                superficie=True,
                fuente=FUENTE_TITULO,
            ).pack(anchor="w")
            crear_etiqueta(
                error_frame,
                f"{type(exc).__name__}: {exc}",
                superficie=True,
                secundaria=True,
            ).pack(anchor="w", pady=(8, 16))
            crear_boton(
                error_frame,
                "Reintentar",
                lambda: self._mostrar(vista_cls, titulo, es_inicio=es_inicio),
                variante="primario",
                color_seccion=color_error,
            ).pack(anchor="w")

    def show_bienvenida(self) -> None:
        """Muestra el panel principal de bienvenida."""
        self._mostrar(BienvenidaView, "Panel principal", es_inicio=True)

    def show_clientes(self) -> None:
        """Muestra la vista de clientes."""
        self._mostrar(ClientesView, "Clientes")

    def show_productos(self) -> None:
        """Muestra la vista de productos."""
        self._mostrar(ProductosView, "Productos")

    def show_categorias(self) -> None:
        """Muestra la configuración de categorías y atributos."""
        self._mostrar(CategoriasConfigView, "Categorías y atributos")

    def show_buscador(self) -> None:
        """Muestra el buscador inteligente."""
        self._mostrar(BusquedaInteligenteView, "Buscador")

    def show_proveedores(self) -> None:
        """Muestra la vista de proveedores y asesores."""
        self._mostrar(ProveedoresView, "Proveedores")

    def show_stock(self) -> None:
        """Muestra la vista de inventario / stock."""
        self._mostrar(StockView, "Inventario")

    def show_entradas_extra(self) -> None:
        """Muestra la vista de ajustes de inventario."""
        self._mostrar(EntradasExtraView, "Ajustes de inventario")

    def show_compras(self) -> None:
        """Muestra la vista de compras."""
        self._mostrar(ComprasView, "Compras")

    def show_control_economico(self) -> None:
        """Muestra la vista de economía / control económico."""
        self._mostrar(ControlEconomicoView, "Economía")

    def show_ventas(self) -> None:
        """Muestra la vista de ventas / POS."""
        self._mostrar(VentasView, "Ventas / POS")

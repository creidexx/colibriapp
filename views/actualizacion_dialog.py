"""Diálogo para informar y aplicar actualizaciones disponibles."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import logging
from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from comun.errores import ErrorColibri
from comun.version import __version__
from services.actualizador import (
    ReleaseInfo,
    descargar_asset,
    extraer_ejecutable_zip,
)
from views.components import (
    crear_boton,
    crear_etiqueta,
    crear_seccion_formulario,
    crear_tarjeta,
)
from views.theme import (
    COLORES,
    FUENTE_CUERPO,
    FUENTE_SUBTITULO,
    FUENTE_TARJETA_TITULO,
    FUENTE_TITULO,
)

_logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ProgresoDescarga:
    """Bytes recibidos y longitud total conocida del asset."""

    recibidos: int
    total: int | None


@dataclass(frozen=True)
class DescargaCompleta:
    """Ruta del instalador preparado para abrir."""

    archivo: Path


@dataclass(frozen=True)
class DescargaFallida:
    """Mensaje del error ocurrido durante la descarga."""

    mensaje: str


EventoDescarga = ProgresoDescarga | DescargaCompleta | DescargaFallida

# (texto_estado, texto_boton, boton_habilitado, cerrar_habilitado)
_ESTADOS_UI: dict[str, tuple[str, str, bool, bool]] = {
    "sin_instalador": (
        "No hay un instalador .exe o .zip adjunto a este release.",
        "Sin instalador",
        False,
        True,
    ),
    "listo": (
        "Listo para descargar la actualización.",
        "Descargar actualización",
        True,
        True,
    ),
    "descargando": (
        "Conectando con GitHub…",
        "Descargando…",
        False,
        False,
    ),
    "instalable": (
        "Descarga completa. Listo para instalar.",
        "Instalar y reiniciar",
        True,
        True,
    ),
    "error": (
        "No se pudo completar la descarga.",
        "Reintentar descarga",
        True,
        True,
    ),
}


class ActualizacionDialog(tk.Toplevel):
    """Presenta notas del release, progreso de descarga e inicio del instalador."""

    _INTERVALO_COLA_MS: int = 100
    _ANCHO_INICIAL: int = 640
    _ALTO_INICIAL: int = 520
    _ANCHO_MINIMO: int = 500
    _ALTO_MINIMO: int = 400

    def __init__(
        self,
        master: tk.Misc | None,
        release: ReleaseInfo,
        al_instalar: Callable[[Path], None],
    ) -> None:
        """Construye el diálogo asociado a un release disponible.

        Args:
            master: Ventana principal de COLIBRIAPP.
            release: Datos del release que se ofrece.
            al_instalar: Callback que inicia el instalador y cierra la aplicación.
        """
        super().__init__(master)
        self._release = release
        self._al_instalar = al_instalar
        self._eventos: queue.Queue[EventoDescarga] = queue.Queue()
        self._descargando = False
        self._archivo_descargado: Path | None = None
        self._after_id: str | None = None

        self.title(f"Actualización disponible · {release.tag_name}")
        self.minsize(self._ANCHO_MINIMO, self._ALTO_MINIMO)
        self.configure(bg=COLORES["fondo"])
        self._posicionar_respecto_a_master(master)

        if master is not None:
            self.transient(master.winfo_toplevel())
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self._cerrar)
        self.bind("<Destroy>", self._al_destruir, add="+")

        self._construir_ui()
        estado_inicial = "listo" if release.url_asset else "sin_instalador"
        self._aplicar_estado(estado_inicial)
        self.focus_force()

    def _construir_ui(self) -> None:
        """Construye la cabecera, notas de versión, barra de progreso y botones."""
        contenedor = tk.Frame(self, bg=COLORES["fondo"], padx=22, pady=18)
        contenedor.pack(fill="both", expand=True)

        tarjeta_cabecera = crear_tarjeta(contenedor, padx=16, pady=12)
        tarjeta_cabecera.pack(fill="x")

        crear_etiqueta(
            tarjeta_cabecera,
            f"Nueva versión disponible: {self._release.tag_name}",
            superficie=True,
            fuente=FUENTE_TITULO,
        ).pack(anchor="w")

        crear_etiqueta(
            tarjeta_cabecera,
            f"Versión instalada: {__version__}",
            superficie=True,
            secundaria=True,
            fuente=FUENTE_SUBTITULO,
        ).pack(anchor="w", pady=(2, 0))

        seccion_notas = crear_seccion_formulario(
            contenedor,
            titulo="Notas de la versión",
            padx=12,
            pady=10,
        )
        seccion_notas.pack(fill="both", expand=True, pady=(12, 12))

        marco_notas = tk.Frame(
            seccion_notas,
            bg=COLORES["superficie"],
        )
        marco_notas.pack(fill="both", expand=True)

        texto_notas = tk.Text(
            marco_notas,
            wrap="word",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_CUERPO,
            relief="flat",
            borderwidth=0,
            padx=8,
            pady=6,
        )
        barra = ttk.Scrollbar(
            marco_notas,
            orient="vertical",
            command=texto_notas.yview,
        )
        texto_notas.configure(yscrollcommand=barra.set)
        texto_notas.insert(
            "1.0",
            self._release.notas or "Este release no incluye notas de versión.",
        )
        texto_notas.configure(state="disabled")
        texto_notas.pack(side="left", fill="both", expand=True)
        barra.pack(side="right", fill="y")

        tarjeta_progreso = crear_tarjeta(contenedor, padx=16, pady=12)
        tarjeta_progreso.pack(fill="x", pady=(0, 14))

        self._estado = crear_etiqueta(
            tarjeta_progreso,
            "",
            superficie=True,
            fuente=FUENTE_TARJETA_TITULO,
        )
        self._estado.pack(anchor="w", pady=(0, 8))

        self._progreso = ttk.Progressbar(
            tarjeta_progreso,
            mode="determinate",
            maximum=100,
        )
        self._progreso.pack(fill="x")

        botones = tk.Frame(contenedor, bg=COLORES["fondo"])
        botones.pack(fill="x")

        self._boton_descarga = crear_boton(
            botones,
            "Descargar actualización",
            self._al_pulsar_accion,
            variante="primario",
            padx=16,
            pady=7,
        )
        self._boton_descarga.pack(side="right")

        self._boton_cerrar = crear_boton(
            botones,
            "Más tarde",
            self._cerrar,
            variante="secundario",
            padx=14,
            pady=7,
        )
        self._boton_cerrar.pack(side="right", padx=(0, 10))

    def _aplicar_estado(self, estado: str) -> None:
        """Aplica textos y estados de habilitación según la fase actual."""
        texto_estado, texto_boton, btn_habilitado, cerrar_habilitado = (
            _ESTADOS_UI.get(estado, _ESTADOS_UI["listo"])
        )
        self._estado.configure(text=texto_estado)
        self._boton_descarga.configure(
            text=texto_boton,
            state="normal" if btn_habilitado else "disabled",
            cursor="hand2" if btn_habilitado else "",
        )
        self._boton_cerrar.configure(
            state="normal" if cerrar_habilitado else "disabled"
        )

    def _al_pulsar_accion(self) -> None:
        """Inicia la descarga o lanza el instalador si ya está descargado."""
        if self._descargando:
            return
        if self._archivo_descargado is not None and self._archivo_descargado.exists():
            self._iniciar_instalador()
            return
        self._descargar()

    def _posicionar_respecto_a_master(self, master: tk.Misc | None) -> None:
        """Centra el diálogo sobre la ventana principal sin exceder la pantalla."""
        self.update_idletasks()
        ancho_pantalla = max(self._ANCHO_MINIMO, self.winfo_screenwidth() - 80)
        alto_pantalla = max(self._ALTO_MINIMO, self.winfo_screenheight() - 80)
        ancho = min(self._ANCHO_INICIAL, ancho_pantalla)
        alto = min(self._ALTO_INICIAL, alto_pantalla)

        if master is None:
            self.geometry(f"{ancho}x{alto}")
            return

        raiz = master.winfo_toplevel()
        raiz.update_idletasks()
        mw, mh = raiz.winfo_width(), raiz.winfo_height()
        if mw <= 1 or mh <= 1:
            self.geometry(f"{ancho}x{alto}")
            return

        pos_x = raiz.winfo_rootx() + max(0, (mw - ancho) // 2)
        pos_y = raiz.winfo_rooty() + max(0, (mh - alto) // 2)
        self.geometry(f"{ancho}x{alto}+{pos_x}+{pos_y}")

    def _programar_cola(self) -> None:
        """Programa la lectura periódica de eventos de descarga sin duplicar timers."""
        if self._after_id is not None or not self.winfo_exists():
            return
        self._after_id = self.after(self._INTERVALO_COLA_MS, self._procesar_eventos)

    def _cancelar_cola(self) -> None:
        """Cancela el temporizador `after` pendiente si existe."""
        if self._after_id is None:
            return
        try:
            self.after_cancel(self._after_id)
        except tk.TclError:
            _logger.debug("El temporizador de descarga ya estaba cancelado.")
        self._after_id = None

    def _al_destruir(self, event: tk.Event[tk.Misc]) -> None:
        """Limpia temporizadores cuando se destruye el diálogo."""
        if event.widget is self:
            self._cancelar_cola()

    def _descargar(self) -> None:
        """Inicia la descarga fuera del hilo de interfaz."""
        if self._descargando or not self._release.url_asset:
            return
        self._archivo_descargado = None
        self._descargando = True
        self._progreso.stop()
        self._progreso.configure(mode="determinate", maximum=100, value=0)
        self._aplicar_estado("descargando")

        threading.Thread(
            target=self._descargar_en_segundo_plano,
            name="colibri-actualizacion",
            daemon=True,
        ).start()
        self._programar_cola()

    def _descargar_en_segundo_plano(self) -> None:
        """Descarga el archivo y envía eventos tipados a la ventana."""
        try:
            archivo = descargar_asset(
                self._release,
                lambda recibidos, total: self._eventos.put(
                    ProgresoDescarga(recibidos, total)
                ),
            )
            if archivo.suffix.lower() == ".zip":
                archivo_zip = archivo
                try:
                    archivo = extraer_ejecutable_zip(archivo_zip)
                finally:
                    archivo_zip.unlink(missing_ok=True)
            self._eventos.put(DescargaCompleta(archivo))
        except ErrorColibri as exc:
            self._eventos.put(DescargaFallida(exc.mensaje))
        except Exception as exc:
            _logger.exception("Error inesperado descargando la actualización.")
            self._eventos.put(DescargaFallida(str(exc)))

    def _manejar_progreso(self, evento: ProgresoDescarga) -> None:
        """Actualiza barra y texto según haya tamaño total conocido o no."""
        if evento.total and evento.total > 0:
            self._progreso.configure(
                mode="determinate",
                maximum=evento.total,
                value=min(evento.recibidos, evento.total),
            )
            porcentaje = min(100, evento.recibidos * 100 // evento.total)
            self._estado.configure(text=f"Descargando actualización… {porcentaje}%")
            return

        if str(self._progreso.cget("mode")) != "indeterminate":
            self._progreso.configure(mode="indeterminate")
            self._progreso.start(12)
        self._estado.configure(
            text=f"Descargando actualización… {evento.recibidos:,} bytes"
        )

    def _manejar_completa(self, evento: DescargaCompleta) -> None:
        """Habilita la instalación cuando el instalador está listo."""
        self._descargando = False
        self._archivo_descargado = evento.archivo
        self._progreso.stop()
        self._progreso.configure(mode="determinate", maximum=100, value=100)
        self._aplicar_estado("instalable")

    def _manejar_fallida(self, evento: DescargaFallida) -> None:
        """Restablece el estado de descarga y notifica el error."""
        self._descargando = False
        self._progreso.stop()
        self._progreso.configure(mode="determinate", maximum=100, value=0)
        self._aplicar_estado("error")
        messagebox.showerror(
            "Error de actualización",
            evento.mensaje or "Ocurrió un error al descargar la actualización.",
            parent=self,
        )

    def _procesar_eventos(self) -> None:
        """Actualiza el progreso o presenta el resultado de la descarga."""
        self._after_id = None
        if not self.winfo_exists():
            return

        while True:
            try:
                evento = self._eventos.get_nowait()
            except queue.Empty:
                break

            if not self.winfo_exists():
                return

            match evento:
                case ProgresoDescarga():
                    self._manejar_progreso(evento)
                case DescargaCompleta():
                    self._manejar_completa(evento)
                case DescargaFallida():
                    self._manejar_fallida(evento)

        if self._descargando and self.winfo_exists():
            self._programar_cola()

    def _iniciar_instalador(self) -> None:
        """Inicia el instalador descargado y solicita el cierre limpio de la app."""
        if self._archivo_descargado is None:
            return
        try:
            self._al_instalar(self._archivo_descargado)
        except OSError as exc:
            _logger.exception("No se pudo iniciar el instalador de COLIBRIAPP.")
            messagebox.showerror("No se pudo instalar", str(exc), parent=self)

    def _cerrar(self) -> None:
        """Impide cerrar el diálogo mientras se escribe el archivo descargado."""
        if self._descargando:
            messagebox.showinfo(
                "Descarga en curso",
                "Espera a que termine la descarga antes de cerrar esta ventana.",
                parent=self,
            )
            return
        self._cancelar_cola()
        self.destroy()
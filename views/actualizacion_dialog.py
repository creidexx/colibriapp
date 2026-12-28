"""Diálogo para informar y aplicar actualizaciones disponibles."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Callable

from comun.version import __version__
from services.actualizador import (
    ReleaseInfo,
    descargar_asset,
    extraer_ejecutable_zip,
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


class ActualizacionDialog(tk.Toplevel):
    """Presenta notas del release, progreso de descarga e inicio del instalador."""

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
        self.title(f"Actualización {release.tag_name}")
        self.geometry("560x440")
        self.minsize(460, 360)
        self.transient()
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self._cerrar)

        contenido = ttk.Frame(self, padding=18)
        contenido.pack(fill="both", expand=True)
        ttk.Label(
            contenido,
            text=f"Está disponible COLIBRIAPP {release.tag_name}",
            font=("Segoe UI", 14, "bold"),
        ).pack(anchor="w")
        ttk.Label(
            contenido,
            text=f"Versión instalada: {__version__}",
        ).pack(anchor="w", pady=(4, 0))
        ttk.Label(contenido, text="Notas de la versión:").pack(anchor="w", pady=(14, 4))

        marco_notas = ttk.Frame(contenido)
        marco_notas.pack(fill="both", expand=True)
        texto_notas = tk.Text(marco_notas, wrap="word", height=12, state="normal")
        barra = ttk.Scrollbar(
            marco_notas,
            orient="vertical",
            command=texto_notas.yview,
        )
        texto_notas.configure(yscrollcommand=barra.set)
        texto_notas.insert("1.0", release.notas or "Este release no incluye notas.")
        texto_notas.configure(state="disabled")
        texto_notas.pack(side="left", fill="both", expand=True)
        barra.pack(side="right", fill="y")

        self._estado = ttk.Label(contenido, text="")
        self._estado.pack(fill="x", pady=(12, 4))
        self._progreso = ttk.Progressbar(contenido, mode="determinate", maximum=100)
        self._progreso.pack(fill="x", pady=(0, 12))
        botones = ttk.Frame(contenido)
        botones.pack(fill="x")
        self._boton_descarga = ttk.Button(
            botones,
            text="Descargar actualización",
            command=self._descargar,
        )
        self._boton_descarga.pack(side="right")
        ttk.Button(botones, text="Más tarde", command=self._cerrar).pack(
            side="right", padx=(0, 8)
        )
        if not release.url_asset:
            self._boton_descarga.configure(state="disabled")
            self._estado.configure(
                text="No hay un instalador .exe o .zip adjunto a este release."
            )

    def _descargar(self) -> None:
        """Inicia la descarga fuera del hilo de interfaz."""
        if self._descargando or not self._release.url_asset:
            return
        self._descargando = True
        self._boton_descarga.configure(state="disabled")
        self._estado.configure(text="Conectando con GitHub…")
        trabajador = threading.Thread(
            target=self._descargar_en_segundo_plano,
            name="colibri-actualizacion",
            daemon=True,
        )
        trabajador.start()
        self.after(100, self._procesar_eventos)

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
        except Exception as exc:
            _logger.exception("No se pudo descargar la actualización de COLIBRIAPP.")
            self._eventos.put(DescargaFallida(str(exc)))

    def _procesar_eventos(self) -> None:
        """Actualiza el progreso o presenta el resultado de la descarga."""
        while not self._eventos.empty():
            evento = self._eventos.get()
            if isinstance(evento, ProgresoDescarga):
                if evento.total:
                    self._progreso.configure(
                        maximum=evento.total,
                        value=evento.recibidos,
                    )
                    self._estado.configure(
                        text=f"Descargando… {evento.recibidos * 100 // evento.total}%"
                    )
                else:
                    self._progreso.configure(mode="indeterminate")
                    self._progreso.start(12)
                    self._estado.configure(
                        text=f"Descargando… {evento.recibidos:,} bytes"
                    )
            elif isinstance(evento, DescargaCompleta):
                self._descargando = False
                self._archivo_descargado = evento.archivo
                self._progreso.stop()
                self._progreso.configure(mode="determinate", value=100)
                self._estado.configure(text="Descarga completa.")
                self._boton_descarga.configure(
                    text="Instalar y reiniciar",
                    state="normal",
                    command=self._iniciar_instalador,
                )
            elif isinstance(evento, DescargaFallida):
                self._descargando = False
                self._progreso.stop()
                self._progreso.configure(mode="determinate", value=0)
                self._estado.configure(text="No se pudo completar la descarga.")
                self._boton_descarga.configure(state="normal")
                messagebox.showerror(
                    "Error de actualización",
                    evento.mensaje or "Ocurrió un error al descargar la actualización.",
                    parent=self,
                )
        if self._descargando and self.winfo_exists():
            self.after(100, self._procesar_eventos)

    def _iniciar_instalador(self) -> None:
        """Inicia el instalador descargado y solicita el cierre limpio de la app."""
        if self._archivo_descargado is None:
            return
        try:
            self._al_instalar(self._archivo_descargado)
        except OSError as exc:
            _logger.exception("No se pudo iniciar el instalador de COLIBRIAPP.")
            messagebox.showerror("No se pudo instalar", str(exc), parent=self)
            return

    def _cerrar(self) -> None:
        """Impide cerrar el diálogo mientras se escribe el archivo descargado."""
        if self._descargando:
            messagebox.showinfo(
                "Descarga en curso",
                "Espera a que termine la descarga antes de cerrar esta ventana.",
                parent=self,
            )
            return
        self.destroy()

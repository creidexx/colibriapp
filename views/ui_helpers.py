"""Utilidades compartidas de presentación y entrada para vistas Tkinter."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from datetime import date, datetime
import logging
import math
import re
import tkinter as tk
from tkinter import messagebox, ttk
from typing import TypeVar

from comun.errores import ErrorColibri

_logger = logging.getLogger(__name__)
_T = TypeVar("_T")
_PATRON_ENTERO = re.compile(r"^[+-]?\d+$")


def buscar_por_id(
    elementos: Iterable[Mapping[str, object]],
    identificador: object,
    *,
    campo_id: str = "id",
) -> Mapping[str, object] | None:
    """Busca un registro por ID sin descartar identificadores válidos como cero.

    Args:
        elementos: Registros consultados por la vista.
        identificador: Identificador que se desea localizar.
        campo_id: Nombre de la clave que contiene el ID.

    Returns:
        Registro coincidente o ``None`` cuando no se encuentra.
    """
    identificador_texto = str(identificador)
    return next(
        (
            elemento
            for elemento in elementos
            if campo_id in elemento
            and elemento[campo_id] is not None
            and str(elemento[campo_id]) == identificador_texto
        ),
        None,
    )


def extraer_id_etiqueta(etiqueta: str) -> str:
    """Extrae el ID del prefijo ``id - descripción`` de un selector.

    Args:
        etiqueta: Texto seleccionado en un selector.

    Returns:
        Prefijo sin espacios externos.

    Raises:
        ValueError: Si el texto no contiene un ID separado por `` - ``.
    """
    identificador, separador, _descripcion = etiqueta.partition(" - ")
    if not separador or not identificador.strip():
        raise ValueError("La opción seleccionada no contiene un ID válido.")
    return identificador.strip()


def resolver_campo(
    registro: Mapping[str, object],
    alternativas: Sequence[str],
    predeterminado: _T | None = None,
) -> object | _T | None:
    """Devuelve la primera clave presente cuyo valor no sea ``None``.

    Args:
        registro: Datos presentados por el controlador.
        alternativas: Claves candidatas ordenadas por prioridad.
        predeterminado: Valor usado si ninguna clave aporta un dato.

    Returns:
        Valor encontrado, incluido ``0``, ``False``, ``""`` o ``{}``, o default.
    """
    for clave in alternativas:
        if clave in registro and registro[clave] is not None:
            return registro[clave]
    return predeterminado


def parsear_entero(valor: object, nombre_campo: str = "valor") -> int:
    """Convierte un entero sin aceptar booleanos ni coerciones fraccionarias.

    Args:
        valor: Entero o cadena con formato entero.
        nombre_campo: Nombre visible del dato inválido.

    Returns:
        Valor entero validado.

    Raises:
        ValueError: Si el valor no es un entero estricto.
    """
    if isinstance(valor, bool):
        raise ValueError(f"{nombre_campo} debe ser un número entero.")
    if isinstance(valor, int):
        return valor
    if isinstance(valor, str):
        texto = valor.strip()
        if _PATRON_ENTERO.fullmatch(texto):
            return int(texto)
    raise ValueError(f"{nombre_campo} debe ser un número entero.")


def parsear_float_finito(valor: object, nombre_campo: str = "valor") -> float:
    """Convierte un número finito y rechaza booleanos, vacíos, NaN e infinitos.

    Args:
        valor: Número o cadena que se desea convertir.
        nombre_campo: Nombre visible del dato inválido.

    Returns:
        Número decimal finito.

    Raises:
        ValueError: Si el valor no puede convertirse o no es finito.
    """
    if isinstance(valor, bool) or not isinstance(valor, (int, float, str)):
        raise ValueError(f"{nombre_campo} debe ser un número finito.")

    entrada: int | float | str = valor
    if isinstance(valor, str):
        entrada = valor.strip()
        if not entrada:
            raise ValueError(f"{nombre_campo} debe ser un número finito.")

    try:
        numero = float(entrada)
    except ValueError as exc:
        raise ValueError(f"{nombre_campo} debe ser un número finito.") from exc

    if not math.isfinite(numero):
        raise ValueError(f"{nombre_campo} debe ser un número finito.")
    return numero


def leer_campo(
    registro: Mapping[str, object],
    clave: str,
    predeterminado: _T,
) -> object | _T:
    """Lee una clave conservando valores válidos como ``0`` y ``False``.

    Args:
        registro: Datos provenientes de un controlador.
        clave: Clave solicitada.
        predeterminado: Valor para claves ausentes o con ``None``.

    Returns:
        Valor presente no nulo o valor predeterminado.
    """
    valor = registro.get(clave)
    return predeterminado if valor is None else valor


def formatear_fecha(valor: object, *, formato: str = "%Y-%m-%d %H:%M") -> str:
    """Formatea fechas habituales de controladores sin fallar con ``None``.

    Args:
        valor: Fecha, fecha-hora o cadena de fecha.
        formato: Formato strftime para valores date/datetime.

    Returns:
        Fecha formateada o guion largo si el valor está vacío.
    """
    if valor is None or valor == "":
        return "—"
    if isinstance(valor, (date, datetime)):
        return valor.strftime(formato)
    return str(valor).replace("T", " ")[:16]


def formatear_moneda(
    valor: object,
    *,
    simbolo: str = "$",
    decimales: int = 2,
) -> str:
    """Formatea un importe decimal finito con la cantidad de decimales indicada.

    Args:
        valor: Importe numérico recibido de la vista/controlador.
        simbolo: Símbolo que precede al valor.
        decimales: Cantidad de posiciones decimales mostradas (no negativa).

    Returns:
        Importe formateado.

    Raises:
        ValueError: Si ``decimales`` es negativo o el importe no es numérico finito.
    """
    if isinstance(decimales, bool) or decimales < 0:
        raise ValueError("La cantidad de decimales debe ser un entero no negativo.")
    importe = 0.0 if valor is None else parsear_float_finito(valor, "El importe")
    return f"{simbolo}{importe:,.{decimales}f}"


def requerir_id_seleccionado(
    padre: tk.Misc,
    tabla: ttk.Treeview,
    *,
    mensaje: str,
    titulo: str = "Sin selección",
) -> int | None:
    """Exige una fila seleccionada y devuelve su ID entero.

    Args:
        padre: Ventana propietaria del aviso.
        tabla: Tabla que contiene la selección.
        mensaje: Instrucción mostrada cuando no existe selección.
        titulo: Título del aviso.

    Returns:
        ID de la fila o ``None`` si no hay selección o el ID es inválido.
    """
    seleccion = tabla.selection()
    if not seleccion:
        messagebox.showwarning(titulo, mensaje, parent=padre)
        return None
    try:
        return parsear_entero(seleccion[0], "El identificador")
    except ValueError:
        messagebox.showwarning(
            titulo,
            "La selección no contiene un identificador válido.",
            parent=padre,
        )
        return None


def _registrar_fallo(
    exc: Exception,
    on_error: Callable[[Exception], None] | None,
) -> bool:
    """Ejecuta el callback opcional de error y devuelve ``False``."""
    if on_error is not None:
        on_error(exc)
    return False


def ejecutar_accion(
    padre: tk.Misc,
    accion: Callable[[], _T],
    *,
    titulo_error_validacion: str = "Datos inválidos",
    mensaje_error_inesperado: str = "No se pudo completar la operación.",
    on_exito: Callable[[_T], None] | None = None,
    on_error: Callable[[Exception], None] | None = None,
) -> bool:
    """Ejecuta una operación de vista y presenta errores sin ocultar fallos.

    Args:
        padre: Ventana propietaria del diálogo.
        accion: Operación de controlador que se ejecutará.
        titulo_error_validacion: Título para errores esperados de dominio/entrada.
        mensaje_error_inesperado: Texto base para fallos técnicos inesperados.
        on_exito: Callback que solo se invoca si la operación termina bien.
        on_error: Callback opcional para cualquier error que capture el helper.

    Returns:
        ``True`` si la operación tuvo éxito; de lo contrario ``False``.
    """
    try:
        resultado = accion()
    except (ErrorColibri, ValueError, TypeError) as exc:
        messagebox.showerror(titulo_error_validacion, str(exc), parent=padre)
        return _registrar_fallo(exc, on_error)
    except Exception as exc:
        _logger.exception("%s: error inesperado.", mensaje_error_inesperado)
        messagebox.showerror(
            "Error inesperado",
            f"{mensaje_error_inesperado}\n{exc}",
            parent=padre,
        )
        return _registrar_fallo(exc, on_error)

    if on_exito is not None:
        on_exito(resultado)
    return True
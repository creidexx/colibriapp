"""Normalización y validación estricta de valores en límites de datos."""

from collections.abc import Mapping
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from enum import Enum
from math import isfinite
from typing import Final, Literal, TypeAlias

from comun.errores import DatoObligatorioError, ErrorValidacion


class _SinCambio(Enum):
    """Marca que un campo no se incluyó en una actualización parcial."""

    OMITIDO = "omitido"


SIN_CAMBIO: Final[Literal[_SinCambio.OMITIDO]] = _SinCambio.OMITIDO
TipoActualizable: TypeAlias = Literal[_SinCambio.OMITIDO]
TipoNumeroEntrada: TypeAlias = int | float | Decimal | str

_TIPOS_NUMERO: tuple[type[object], ...] = (int, float, Decimal, str)
_CENTAVOS = Decimal("0.01")


def _a_decimal_finito(
    valor: object,
    campo: str,
    minimo: Decimal | None = None,
) -> Decimal:
    """Convierte un candidato numérico a ``Decimal`` finito y valida su mínimo.

    Args:
        valor: Valor candidato a convertir a ``Decimal``.
        campo: Nombre del campo para el mensaje de error.
        minimo: Límite inferior inclusivo opcional.

    Returns:
        Instancia ``Decimal`` finita que cumple el límite mínimo.

    Raises:
        ErrorValidacion: Si el valor no es numérico, no es finito o es menor al mínimo.
    """
    if isinstance(valor, bool) or not isinstance(valor, _TIPOS_NUMERO):
        raise ErrorValidacion(f"El campo {campo} debe ser numérico.")

    texto = valor.strip() if isinstance(valor, str) else str(valor)
    if not texto:
        raise ErrorValidacion(f"El campo {campo} debe ser numérico.")

    try:
        numero = Decimal(texto)
    except InvalidOperation as exc:
        raise ErrorValidacion(f"El campo {campo} debe ser numérico.") from exc

    if not numero.is_finite():
        raise ErrorValidacion(f"El campo {campo} debe ser un número finito.")

    if minimo is not None and numero < minimo:
        raise ErrorValidacion(
            f"El campo {campo} debe ser mayor o igual a {minimo}."
        )
    return numero


def normalizar_texto_obligatorio(valor: object, campo: str) -> str:
    """Valida texto obligatorio y elimina espacios externos.

    Args:
        valor: Valor recibido para el campo obligatorio.
        campo: Nombre del campo para los mensajes de error.

    Returns:
        Texto limpio sin espacios al inicio ni al final.

    Raises:
        ErrorValidacion: Si ``valor`` no es ``str``.
        DatoObligatorioError: Si ``valor`` queda vacío tras recortar espacios.
    """
    if not isinstance(valor, str):
        raise ErrorValidacion(f"El campo {campo} debe ser texto.")
    texto = valor.strip()
    if not texto:
        raise DatoObligatorioError(f"El campo {campo} es obligatorio.")
    return texto


def normalizar_texto_opcional(valor: object, campo: str) -> str | None:
    """Recorta texto opcional y convierte vacíos o ``None`` en ``None``.

    Args:
        valor: Valor opcional recibido.
        campo: Nombre del campo para el mensaje de error si el tipo no es válido.

    Returns:
        Texto recortado o ``None`` si es ``None`` o queda vacío.

    Raises:
        ErrorValidacion: Si ``valor`` no es ``None`` ni ``str``.
    """
    if valor is None:
        return None
    if not isinstance(valor, str):
        raise ErrorValidacion(f"El campo {campo} debe ser texto o None.")
    return valor.strip() or None


def normalizar_entero(
    valor: object,
    campo: str,
    minimo: int | None = None,
) -> int:
    """Convierte enteros o cadenas enteras sin truncar fracciones ni booleanos.

    Args:
        valor: Valor entero o cadena con representación entera.
        campo: Nombre del campo para los mensajes de error.
        minimo: Valor entero mínimo permitido (inclusivo), si aplica.

    Returns:
        Número entero validado.

    Raises:
        ErrorValidacion: Si no es un entero válido o es menor que ``minimo``.
    """
    if isinstance(valor, bool) or not isinstance(valor, (int, str)):
        raise ErrorValidacion(f"El campo {campo} debe ser un número entero.")

    if isinstance(valor, int):
        entero = valor
    else:
        texto = valor.strip()
        if not texto:
            raise ErrorValidacion(f"El campo {campo} debe ser un número entero.")
        try:
            entero = int(texto)
        except ValueError as exc:
            raise ErrorValidacion(
                f"El campo {campo} debe ser un número entero."
            ) from exc

    if minimo is not None and entero < minimo:
        raise ErrorValidacion(
            f"El campo {campo} debe ser mayor o igual a {minimo}."
        )
    return entero


def normalizar_numero_finito(
    valor: object,
    campo: str,
    minimo: float | None = None,
) -> float:
    """Convierte un número admitido a ``float`` finito y valida su mínimo.

    Args:
        valor: Número o cadena numérica a validar.
        campo: Nombre del campo para los mensajes de error.
        minimo: Valor mínimo permitido (inclusivo), si aplica.

    Returns:
        Número ``float`` finito validado.

    Raises:
        ErrorValidacion: Si el valor es inválido, no es finito o incumple el mínimo.
    """
    limite = (
        _a_decimal_finito(minimo, f"mínimo de {campo}")
        if minimo is not None
        else None
    )
    numero = float(_a_decimal_finito(valor, campo, minimo=limite))
    if not isfinite(numero):
        raise ErrorValidacion(f"El campo {campo} debe ser un número finito.")
    return numero


def normalizar_monto(
    valor: object,
    campo: str,
    minimo: Decimal | int | str | None = Decimal("0"),
) -> Decimal:
    """Convierte un monto a ``Decimal`` finito redondeado a dos decimales.

    Args:
        valor: Monto numérico o cadena numérica.
        campo: Nombre del campo para los mensajes de error.
        minimo: Límite inferior permitido (por defecto ``0``).

    Returns:
        Monto ``Decimal`` cuantizado a dos decimales con ``ROUND_HALF_UP``.

    Raises:
        ErrorValidacion: Si el monto es inválido, no es finito o es menor al mínimo.
    """
    limite = (
        _a_decimal_finito(minimo, f"mínimo de {campo}")
        if minimo is not None
        else None
    )
    monto = _a_decimal_finito(valor, campo, minimo=limite)
    return monto.quantize(_CENTAVOS, rounding=ROUND_HALF_UP)


def normalizar_booleano(valor: object, campo: str) -> bool:
    """Valida un booleano sin convertir cadenas no vacías en ``True``.

    Args:
        valor: Valor booleano a verificar.
        campo: Nombre del campo para el mensaje de error.

    Returns:
        Valor booleano confirmado.

    Raises:
        ErrorValidacion: Si ``valor`` no es instancia de ``bool``.
    """
    if not isinstance(valor, bool):
        raise ErrorValidacion(f"El campo {campo} debe ser booleano.")
    return valor


def normalizar_diccionario(
    valor: object,
    campo: str,
) -> dict[str, object]:
    """Copia un mapa JSON, convirtiendo ``None`` en un diccionario vacío.

    Args:
        valor: Diccionario o ``None`` a validar.
        campo: Nombre del campo para los mensajes de error.

    Returns:
        Copia superficial del diccionario validado o ``{}`` si ``valor`` es ``None``.

    Raises:
        ErrorValidacion: Si no es ``None`` ni un ``Mapping`` con claves ``str`` y
            valores serializables como JSON.
    """
    if valor is None:
        return {}
    if not isinstance(valor, Mapping) or not all(
        isinstance(clave, str) for clave in valor
    ):
        raise ErrorValidacion(
            f"El campo {campo} debe ser un diccionario con claves de texto."
        )
    copia = dict(valor)
    if not _contiene_solo_valores_json(copia, set()):
        raise ErrorValidacion(
            f"El campo {campo} debe contener únicamente valores JSON válidos."
        )
    return copia


def _contiene_solo_valores_json(valor: object, visitando: set[int]) -> bool:
    """Comprueba recursivamente que un valor sea serializable como JSON."""
    if valor is None or isinstance(valor, (str, bool, int)):
        return True
    if isinstance(valor, float):
        return isfinite(valor)
    if not isinstance(valor, (dict, list, tuple)):
        return False

    identidad = id(valor)
    if identidad in visitando:
        return False

    visitando.add(identidad)
    elementos = valor.items() if isinstance(valor, dict) else valor
    valido = all(
        (isinstance(item[0], str) and _contiene_solo_valores_json(item[1], visitando))
        if isinstance(valor, dict)
        else _contiene_solo_valores_json(item, visitando)
        for item in elementos
    )
    visitando.remove(identidad)
    return valido
"""Normalización y validación estricta de valores en límites de datos."""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from enum import Enum
from math import isfinite
from typing import Final, Literal, Mapping, TypeAlias

from comun.errores import DatoObligatorioError, ErrorValidacion


class _SinCambio(Enum):
    """Marca que un campo no se incluyó en una actualización parcial."""

    OMITIDO = "omitido"


SIN_CAMBIO: Final[Literal[_SinCambio.OMITIDO]] = _SinCambio.OMITIDO
TipoActualizable: TypeAlias = Literal[_SinCambio.OMITIDO]
TipoNumeroEntrada: TypeAlias = int | float | Decimal | str

_TIPOS_NUMERO_VALIDOS: tuple[type[object], ...] = (int, float, Decimal, str)


def _preparar_numero_entrada(valor: object, campo: str) -> str:
    """Valida que el valor sea un candidato numérico no booleano ni vacío."""
    if isinstance(valor, bool) or not isinstance(valor, _TIPOS_NUMERO_VALIDOS):
        raise ErrorValidacion(f"El campo {campo} debe ser numérico.")
    texto = valor.strip() if isinstance(valor, str) else str(valor)
    if not texto:
        raise ErrorValidacion(f"El campo {campo} debe ser numérico.")
    return texto


def normalizar_texto_obligatorio(valor: object, campo: str) -> str:
    """Valida texto obligatorio y elimina espacios externos.

    Args:
        valor: Valor recibido en el límite de entrada.
        campo: Nombre del campo para el mensaje de validación.

    Returns:
        El texto recortado y no vacío.

    Raises:
        ErrorValidacion: Si el valor no es de tipo texto.
        DatoObligatorioError: Si el texto está vacío o solo contiene espacios.
    """
    if not isinstance(valor, str):
        raise ErrorValidacion(f"El campo {campo} debe ser texto.")
    texto = valor.strip()
    if not texto:
        raise DatoObligatorioError(f"El campo {campo} es obligatorio.")
    return texto


def normalizar_texto_opcional(valor: object, campo: str) -> str | None:
    """Recorta texto opcional y conserva ``None`` como ausencia explícita.

    Args:
        valor: Valor recibido en el límite de entrada.
        campo: Nombre del campo para el mensaje de validación.

    Returns:
        Texto recortado o ``None`` si se recibió ``None`` o texto vacío.

    Raises:
        ErrorValidacion: Si el valor no es texto ni ``None``.
    """
    if valor is None:
        return None
    if not isinstance(valor, str):
        raise ErrorValidacion(f"El campo {campo} debe ser texto o None.")
    texto = valor.strip()
    return texto or None


def normalizar_entero(
    valor: object,
    campo: str,
    minimo: int | None = None,
) -> int:
    """Convierte enteros o cadenas enteras sin truncar fracciones ni booleanos.

    Args:
        valor: Entero o representación textual del entero.
        campo: Nombre del campo para el mensaje de validación.
        minimo: Límite inferior inclusivo opcional.

    Returns:
        El valor entero validado.

    Raises:
        ErrorValidacion: Si el valor no es entero o incumple el mínimo.
    """
    if isinstance(valor, bool):
        raise ErrorValidacion(f"El campo {campo} debe ser un número entero.")
    if isinstance(valor, int):
        entero = valor
    elif isinstance(valor, str) and valor.strip():
        try:
            entero = int(valor.strip())
        except ValueError as exc:
            raise ErrorValidacion(
                f"El campo {campo} debe ser un número entero."
            ) from exc
    else:
        raise ErrorValidacion(f"El campo {campo} debe ser un número entero.")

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
    """Convierte un número admitido a ``float`` y rechaza valores no finitos.

    Args:
        valor: Número o representación textual numérica.
        campo: Nombre del campo para el mensaje de validación.
        minimo: Límite inferior inclusivo opcional.

    Returns:
        El número finito convertido a ``float``.

    Raises:
        ErrorValidacion: Si el valor no es numérico, finito o incumple el mínimo.
    """
    texto = _preparar_numero_entrada(valor, campo)
    try:
        numero = float(texto)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ErrorValidacion(f"El campo {campo} debe ser numérico.") from exc

    if not isfinite(numero):
        raise ErrorValidacion(f"El campo {campo} debe ser un número finito.")
    if minimo is not None and numero < minimo:
        raise ErrorValidacion(
            f"El campo {campo} debe ser mayor o igual a {minimo}."
        )
    return numero


def normalizar_monto(
    valor: object,
    campo: str,
    minimo: Decimal | int | str | None = Decimal("0"),
) -> Decimal:
    """Convierte un monto a decimal finito y lo redondea a centavos.

    Args:
        valor: Número o representación textual numérica.
        campo: Nombre del campo para el mensaje de validación.
        minimo: Límite inferior inclusivo opcional aplicado al monto.

    Returns:
        El monto decimal, finito y redondeado a dos posiciones.

    Raises:
        ErrorValidacion: Si el valor no es numérico, finito o incumple el mínimo.
    """
    texto = _preparar_numero_entrada(valor, campo)
    try:
        monto = Decimal(texto)
    except InvalidOperation as exc:
        raise ErrorValidacion(f"El campo {campo} debe ser un monto válido.") from exc

    if not monto.is_finite():
        raise ErrorValidacion(f"El campo {campo} debe ser un número finito.")

    if minimo is not None:
        limite = Decimal(str(_preparar_numero_entrada(minimo, f"mínimo de {campo}")))
        if not limite.is_finite():
            raise ErrorValidacion(f"El límite mínimo de {campo} debe ser finito.")
        if monto < limite:
            raise ErrorValidacion(
                f"El campo {campo} debe ser mayor o igual a {limite}."
            )

    return monto.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def normalizar_booleano(valor: object, campo: str) -> bool:
    """Valida un booleano sin convertir cadenas no vacías en ``True``.

    Args:
        valor: Valor que debe ser booleano.
        campo: Nombre del campo para el mensaje de validación.

    Returns:
        El booleano recibido.

    Raises:
        ErrorValidacion: Si el valor no es de tipo ``bool``.
    """
    if not isinstance(valor, bool):
        raise ErrorValidacion(f"El campo {campo} debe ser booleano.")
    return valor


def normalizar_diccionario(
    valor: object,
    campo: str,
) -> dict[str, object]:
    """Copia un mapa JSON, convirtiendo ``None`` en un mapa vacío.

    Args:
        valor: Diccionario de entrada o ``None``.
        campo: Nombre del campo para el mensaje de validación.

    Returns:
        Copia mutable con claves de texto y valores serializables como JSON.

    Raises:
        ErrorValidacion: Si el valor no es un mapa JSON con claves textuales.
    """
    if valor is None:
        return {}
    if not isinstance(valor, Mapping) or any(
        not isinstance(clave, str) for clave in valor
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
    """Comprueba recursivamente que un valor sea serializable como JSON.

    Args:
        valor: Valor que se inspecciona.
        visitando: Identificadores de contenedores del recorrido actual.

    Returns:
        ``True`` si el valor es JSON válido y no contiene referencias cíclicas.
    """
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

    if isinstance(valor, dict):
        valido = all(
            isinstance(clave, str)
            and _contiene_solo_valores_json(contenido, visitando)
            for clave, contenido in valor.items()
        )
    else:
        valido = all(
            _contiene_solo_valores_json(contenido, visitando)
            for contenido in valor
        )

    visitando.remove(identidad)
    return valido
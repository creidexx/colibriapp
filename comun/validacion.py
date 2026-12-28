"""Adaptadores pequeños para validar DTOs y reportar errores de aplicación."""

from typing import TypeVar

from pydantic import BaseModel, ValidationError
from pydantic_core import ErrorDetails

from comun.errores import DatoObligatorioError, ErrorValidacion

ModeloEntrada = TypeVar("ModeloEntrada", bound=BaseModel)

_MENSAJES_FIJOS: dict[str, str] = {
    "missing": "es obligatorio.",
    "extra_forbidden": "no es un campo permitido.",
    "model_type": "debe ser un objeto de datos.",
    "int_parsing": "debe ser un número entero.",
    "int_type": "debe ser un número entero.",
    "float_parsing": "debe ser numérico.",
    "float_type": "debe ser numérico.",
    "bool_parsing": "debe ser verdadero o falso.",
    "bool_type": "debe ser verdadero o falso.",
}

_PREFIJO_VALUE_ERROR = "Value error, "


def _mensaje_pydantic(error: ErrorDetails) -> str:
    """Traduce errores de validación de Pydantic a mensajes claros de aplicación.

    Args:
        error: Diccionario de detalle de error emitido por ``pydantic_core``.

    Returns:
        Mensaje legible en español que describe el problema del campo.
    """
    tipo = error["type"]
    if tipo in _MENSAJES_FIJOS:
        return _MENSAJES_FIJOS[tipo]

    contexto = error.get("ctx") or {}
    if tipo == "greater_than_equal" and "ge" in contexto:
        return f"debe ser mayor o igual a {contexto['ge']}."
    if tipo == "greater_than" and "gt" in contexto:
        return f"debe ser mayor que {contexto['gt']}."
    if tipo == "less_than_equal" and "le" in contexto:
        return f"debe ser menor o igual a {contexto['le']}."
    if tipo == "less_than" and "lt" in contexto:
        return f"debe ser menor que {contexto['lt']}."
    if tipo == "string_too_long" and "max_length" in contexto:
        return f"supera la longitud máxima de {contexto['max_length']} caracteres."
    if tipo == "string_too_short" and "min_length" in contexto:
        return f"debe tener al menos {contexto['min_length']} caracteres."

    mensaje = str(error.get("msg", "dato inválido.")).removeprefix(_PREFIJO_VALUE_ERROR)
    return mensaje


def validar_entrada(
    modelo: type[ModeloEntrada],
    datos: object,
) -> ModeloEntrada:
    """Valida datos contra un modelo Pydantic y lanza errores de aplicación claros.

    Args:
        modelo: Clase de modelo Pydantic que define el contrato de entrada.
        datos: Estructura o valor recibido en el límite de la aplicación.

    Returns:
        Instancia validada del modelo solicitado.

    Raises:
        DatoObligatorioError: Si todos los errores reportados corresponden a campos
            faltantes obligatorios.
        ErrorValidacion: Si los datos no cumplen con el contrato del modelo.
    """
    try:
        return modelo.model_validate(datos)
    except ValidationError as exc:
        errores = exc.errors()
        mensajes = [
            f"{'.'.join(str(parte) for parte in error['loc']) or 'datos'}: {_mensaje_pydantic(error)}"
            for error in errores
        ]
        resumen = "; ".join(mensajes)
        if errores and all(error["type"] == "missing" for error in errores):
            raise DatoObligatorioError(resumen) from exc
        raise ErrorValidacion(resumen) from exc
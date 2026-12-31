"""Adaptadores pequeños para validar DTOs y reportar errores de aplicación."""

from decimal import Decimal
from typing import TypeVar

from pydantic import BaseModel, ValidationError
from pydantic_core import ErrorDetails

from comun.errores import DatoObligatorioError, ErrorValidacion

ModeloEntrada = TypeVar("ModeloEntrada", bound=BaseModel)

_MENSAJES_FIJOS: dict[str, str] = {
    "missing": "es obligatorio y no puede estar vacío.",
    "extra_forbidden": "no es un campo permitido.",
    "model_type": "debe ser un objeto de datos.",
    "int_parsing": "debe ser un número entero.",
    "int_type": "debe ser un número entero.",
    "float_parsing": "debe ser numérico.",
    "float_type": "debe ser numérico.",
    "decimal_parsing": "debe ser numérico.",
    "decimal_type": "debe ser numérico.",
    "bool_parsing": "debe ser verdadero o falso.",
    "bool_type": "debe ser verdadero o falso.",
    "json_invalid": "debe contener un JSON válido.",
    "enum": "tiene un valor no permitido.",
    "literal_error": "tiene un valor no permitido.",
    "string_pattern_mismatch": "no cumple el formato requerido.",
}

_FORMATOS_CONTEXTO: dict[str, tuple[str, str]] = {
    "greater_than_equal": ("ge", "debe ser mayor o igual a {}."),
    "greater_than": ("gt", "debe ser mayor que {}."),
    "less_than_equal": ("le", "debe ser menor o igual a {}."),
    "less_than": ("lt", "debe ser menor que {}."),
    "string_too_long": ("max_length", "supera el máximo de {} caracteres."),
    "string_too_short": ("min_length", "debe tener al menos {} caracteres."),
}

_PREFIJO_VALUE_ERROR = "Value error, "


def _formatear_limite(valor_ctx: object) -> str:
    """Formatea límites numéricos (incluyendo ``Decimal``) sin perder precisión."""
    if isinstance(valor_ctx, Decimal):
        return format(valor_ctx, "f")
    return str(valor_ctx)


def _mensaje_pydantic(error: ErrorDetails) -> str:
    """Traduce errores de validación de Pydantic a mensajes claros de aplicación."""
    tipo = error["type"]
    if tipo in _MENSAJES_FIJOS:
        return _MENSAJES_FIJOS[tipo]

    contexto = error.get("ctx") or {}
    if tipo in _FORMATOS_CONTEXTO:
        clave_ctx, plantilla = _FORMATOS_CONTEXTO[tipo]
        valor_ctx = contexto.get(clave_ctx)
        if valor_ctx is not None:
            return plantilla.format(_formatear_limite(valor_ctx))

    mensaje_raw = str(error.get("msg", "dato inválido."))
    if mensaje_raw.startswith(_PREFIJO_VALUE_ERROR):
        return mensaje_raw.removeprefix(_PREFIJO_VALUE_ERROR)
    return mensaje_raw


def _error_obligatorio_explicito(errores: list[ErrorDetails]) -> DatoObligatorioError | None:
    """Devuelve el ``DatoObligatorioError`` original si algún error lo encapsula."""
    for error in errores:
        ctx = error.get("ctx") or {}
        err_original = ctx.get("error")
        if isinstance(err_original, DatoObligatorioError):
            return err_original
    return None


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
        DatoObligatorioError: Si todos los errores son faltantes o el modelo
            rechaza un campo obligatorio como ``None``.
        ErrorValidacion: Si los datos incumplen el contrato del modelo.
    """
    try:
        return modelo.model_validate(datos)
    except ValidationError as exc:
        errores = exc.errors()
        error_obligatorio = _error_obligatorio_explicito(errores)
        if error_obligatorio is not None:
            raise error_obligatorio from exc

        mensajes = [
            f"{'.'.join(str(parte) for parte in error['loc']) or 'datos'}: {_mensaje_pydantic(error)}"
            for error in errores
        ]
        resumen = "; ".join(mensajes)
        if all(error["type"] == "missing" for error in errores):
            raise DatoObligatorioError(resumen) from exc
        raise ErrorValidacion(resumen) from exc
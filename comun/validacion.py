"""Adaptadores pequeños para validar DTOs y reportar errores de aplicación."""

from typing import TypeVar

from pydantic import BaseModel, ValidationError
from pydantic_core import ErrorDetails

from comun.errores import DatoObligatorioError, ErrorValidacion


ModeloEntrada = TypeVar("ModeloEntrada", bound=BaseModel)


def _mensaje_pydantic(error: ErrorDetails) -> str:
    """Traduce los errores comunes de Pydantic a mensajes de interfaz."""
    tipo = error["type"]
    contexto = error.get("ctx") or {}
    if tipo == "missing":
        return "es obligatorio."
    if tipo == "extra_forbidden":
        return "no es un campo permitido."
    if tipo == "model_type":
        return "debe ser un objeto de datos."
    if tipo == "greater_than_equal":
        return f"debe ser mayor o igual a {contexto.get('ge')}."
    if tipo == "greater_than":
        return f"debe ser mayor que {contexto.get('gt')}."
    if tipo in {"int_parsing", "int_type"}:
        return "debe ser un número entero."
    if tipo in {"float_parsing", "float_type"}:
        return "debe ser numérico."
    if tipo == "string_too_long":
        return f"supera la longitud máxima de {contexto.get('max_length')} caracteres."

    mensaje = error["msg"]
    prefijo = "Value error, "
    return mensaje.removeprefix(prefijo)


def validar_entrada(
    modelo: type[ModeloEntrada],
    datos: object,
) -> ModeloEntrada:
    """Valida datos con un modelo Pydantic y devuelve errores de entrada claros.

    Args:
        modelo: Modelo Pydantic que define el contrato de entrada.
        datos: Objeto recibido en el límite de la aplicación.

    Returns:
        Instancia validada del modelo solicitado.

    Raises:
        ErrorValidacion: Si los datos no satisfacen el contrato del modelo.
    """
    try:
        return modelo.model_validate(datos)
    except ValidationError as exc:
        mensajes = []
        for error in exc.errors():
            campo = ".".join(str(parte) for parte in error["loc"]) or "datos"
            mensajes.append(f"{campo}: {_mensaje_pydantic(error)}")
        if exc.errors() and all(
            error["type"] == "missing" for error in exc.errors()
        ):
            raise DatoObligatorioError("; ".join(mensajes)) from exc
        raise ErrorValidacion("; ".join(mensajes)) from exc

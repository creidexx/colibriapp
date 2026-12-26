"""Interfaz de excepciones de dominio para la capa de servicios."""

from comun.errores import (
    DatoObligatorioError,
    DatosInvalidosError,
    ErrorColibri,
    OperacionNoPermitidaError,
    RegistroNoEncontradoError,
    StockInsuficienteError,
)

__all__ = [
    "ErrorColibri",
    "DatosInvalidosError",
    "DatoObligatorioError",
    "RegistroNoEncontradoError",
    "StockInsuficienteError",
    "OperacionNoPermitidaError",
]

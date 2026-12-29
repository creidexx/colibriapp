"""Interfaz de excepciones de dominio para la capa de servicios."""

from comun.errores import (
    # 1. Errores básicos
    DatoObligatorioError,
    DatosInvalidosError,
    EntidadNoEncontrada,
    ErrorAplicacion,
    ErrorColibri,
    ErrorValidacion,
    FormatoInvalidoError,
    RegistroNoEncontradoError,
    TipoDatoInvalidoError,
    # 2. Errores de negocio
    OperacionNoPermitidaError,
    ReglaNegocioError,
    RegistroDuplicadoError,
    SinAsesorActivoError,
    StockInsuficienteError,
    VentaYaAnuladaError,
)


class ActualizacionError(OperacionNoPermitidaError):
    """Indica un fallo controlado al consultar, descargar o extraer actualizaciones."""

    codigo: str = "ERROR_ACTUALIZACION"


__all__ = [
    # 1. Errores básicos
    "ErrorColibri",
    "ErrorAplicacion",
    "DatosInvalidosError",
    "ErrorValidacion",
    "DatoObligatorioError",
    "TipoDatoInvalidoError",
    "FormatoInvalidoError",
    "RegistroNoEncontradoError",
    "EntidadNoEncontrada",
    # 2. Errores de negocio
    "OperacionNoPermitidaError",
    "StockInsuficienteError",
    "RegistroDuplicadoError",
    "SinAsesorActivoError",
    "VentaYaAnuladaError",
    "ReglaNegocioError",
    "ActualizacionError",
]
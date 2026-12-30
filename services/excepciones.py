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
    ActualizacionError,
    AtributoInmutableError,
    CantidadDevolucionExcedidaError,
    DetalleNoPerteneceError,
    EntidadConDependenciasError,
    OperacionNoPermitidaError,
    ProductoProveedorMismatchError,
    ReglaNegocioError,
    RegistroDuplicadoError,
    SinAsesorActivoError,
    StockInsuficienteError,
    ValorInventarioInconsistenteError,
    VentaYaAnuladaError,
)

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
    "ReglaNegocioError",
    "StockInsuficienteError",
    "RegistroDuplicadoError",
    "SinAsesorActivoError",
    "VentaYaAnuladaError",
    "EntidadConDependenciasError",
    "CantidadDevolucionExcedidaError",
    "DetalleNoPerteneceError",
    "ProductoProveedorMismatchError",
    "ValorInventarioInconsistenteError",
    "AtributoInmutableError",
    "ActualizacionError"
]
"""Excepciones de aplicación compartidas entre capas."""


class ErrorAplicacion(ValueError):
    """Error esperado de validación o regla de negocio."""


class ErrorValidacion(ErrorAplicacion):
    """Indica que los datos de entrada no cumplen su contrato."""


class ReglaNegocioError(ErrorAplicacion):
    """Indica que una operación viola una regla del dominio."""


class EntidadNoEncontrada(ErrorAplicacion):
    """Indica que no existe una entidad requerida para la operación."""

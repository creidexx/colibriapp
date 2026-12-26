"""Excepciones de dominio compartidas entre las capas de la aplicación."""


class ErrorColibri(Exception):
    """Error esperado del dominio, separado de fallos técnicos inesperados.

    Args:
        mensaje: Descripción legible del error.
    """

    codigo = "ERROR_COLIBRI"

    def __init__(self, mensaje: str) -> None:
        """Inicializa el error con un mensaje y el código de su clase.

        Args:
            mensaje: Descripción legible del error.
        """
        self.mensaje = mensaje
        super().__init__(mensaje)


class DatosInvalidosError(ErrorColibri, ValueError):
    """Indica que un dato no cumple el formato o rango requerido."""

    codigo = "DATOS_INVALIDOS"


class RegistroNoEncontradoError(ErrorColibri, ValueError):
    """Indica que no existe una entidad requerida."""

    codigo = "REGISTRO_NO_ENCONTRADO"


class StockInsuficienteError(ErrorColibri, ValueError):
    """Indica que las existencias no cubren la salida solicitada."""

    codigo = "STOCK_INSUFICIENTE"


class OperacionNoPermitidaError(ErrorColibri, ValueError):
    """Indica que la operación viola una regla del flujo del negocio."""

    codigo = "OPERACION_NO_PERMITIDA"


class ErrorValidacion(DatosInvalidosError):
    """Compatibilidad: indica datos inválidos en contratos existentes."""


class DatoObligatorioError(ErrorValidacion):
    """Indica que falta un dato requerido."""

    codigo = "DATO_OBLIGATORIO"


class ReglaNegocioError(OperacionNoPermitidaError):
    """Compatibilidad: indica una regla de negocio incumplida."""


class EntidadNoEncontrada(RegistroNoEncontradoError):
    """Compatibilidad: indica que no existe la entidad solicitada."""


ErrorAplicacion = ErrorColibri

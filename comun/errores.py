class ErrorColibri(Exception):
    """Error esperado del dominio, separado de fallos técnicos inesperados."""

    codigo: str = "ERROR_COLIBRI"

    def __init__(self, mensaje: str, codigo: str | None = None) -> None:
        self.mensaje: str = mensaje
        if codigo is not None:
            self.codigo = codigo
        super().__init__(mensaje)


class DatosInvalidosError(ErrorColibri, ValueError):
    """Indica que un dato no cumple el formato o rango requerido."""

    codigo: str = "DATOS_INVALIDOS"


class ErrorValidacion(DatosInvalidosError):
    """Compatibilidad: indica datos inválidos en contratos existentes."""


class DatoObligatorioError(ErrorValidacion):
    """Indica que falta un dato requerido o queda vacío tras limpiar."""

    codigo: str = "DATO_OBLIGATORIO"

    def __init__(self, campo: str) -> None:
        self.campo = campo
        super().__init__(f"El campo '{campo}' es obligatorio y no puede estar vacío.")


class RegistroNoEncontradoError(ErrorColibri, ValueError):
    """Indica que no existe una entidad requerida."""

    codigo: str = "REGISTRO_NO_ENCONTRADO"

    def __init__(self, entidad: str, identificador: int | str) -> None:
        self.entidad = entidad
        self.identificador = identificador
        super().__init__(f"No se encontró {entidad} con identificador '{identificador}'.")


class EntidadNoEncontrada(RegistroNoEncontradoError):
    """Compatibilidad: indica que no existe la entidad solicitada."""


class StockInsuficienteError(ErrorColibri, ValueError):
    """Indica que las existencias no cubren la salida solicitada."""

    codigo: str = "STOCK_INSUFICIENTE"

    def __init__(self, producto: str, disponible: int, solicitado: int) -> None:
        self.producto = producto
        self.disponible = disponible
        self.solicitado = solicitado
        super().__init__(
            f"Stock insuficiente para '{producto}': disponible {disponible}, solicitado {solicitado}."
        )


class OperacionNoPermitidaError(ErrorColibri, ValueError):
    """Indica que la operación viola una regla del flujo del negocio."""

    codigo: str = "OPERACION_NO_PERMITIDA"


class ReglaNegocioError(OperacionNoPermitidaError):
    """Indica una regla de negocio incumplida en el flujo del dominio."""

    codigo: str = "REGLA_NEGOCIO"

    def __init__(self, mensaje: str, codigo: str | None = None) -> None:
        super().__init__(mensaje, codigo=codigo or self.codigo)
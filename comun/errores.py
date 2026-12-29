"""Excepciones de dominio compartidas entre las capas de la aplicación."""


# =============================================================================
# 1. ERRORES BÁSICOS (entrada, formato, obligatoriedad y existencia)
# =============================================================================


class ErrorColibri(Exception):
    """Error esperado del dominio, separado de fallos técnicos inesperados."""

    codigo: str = "ERROR_COLIBRI"

    def __init__(self, mensaje: str, codigo: str | None = None) -> None:
        self.mensaje: str = mensaje
        if codigo is not None:
            self.codigo = codigo
        super().__init__(mensaje)


class DatosInvalidosError(ErrorColibri, ValueError):
    """Indica que un dato no cumple el formato, tipo o rango requerido."""

    codigo: str = "DATOS_INVALIDOS"


class ErrorValidacion(DatosInvalidosError):
    """Compatibilidad: indica datos inválidos en contratos existentes."""


class DatoObligatorioError(ErrorValidacion):
    """Indica que falta un dato obligatorio o queda vacío tras limpiar."""

    codigo: str = "DATO_OBLIGATORIO"

    def __init__(self, campo: str) -> None:
        self.campo: str = campo
        super().__init__(
            f"El campo '{campo}' es obligatorio y no puede estar vacío.",
            codigo=self.codigo,
        )


class TipoDatoInvalidoError(ErrorValidacion):
    """Indica que un campo no tiene el tipo esperado."""

    codigo: str = "TIPO_DATO_INVALIDO"

    def __init__(self, campo: str, tipo_esperado: str) -> None:
        self.campo: str = campo
        self.tipo_esperado: str = tipo_esperado
        super().__init__(
            f"El campo '{campo}' debe ser de tipo {tipo_esperado}.",
            codigo=self.codigo,
        )


class FormatoInvalidoError(ErrorValidacion):
    """Indica que un valor no cumple el formato esperado."""

    codigo: str = "FORMATO_INVALIDO"

    def __init__(self, campo: str, detalle: str | None = None) -> None:
        self.campo: str = campo
        self.detalle: str | None = detalle
        mensaje = (
            f"Formato inválido para '{campo}': {detalle}."
            if detalle
            else f"Formato inválido para '{campo}'."
        )
        super().__init__(mensaje, codigo=self.codigo)


class RegistroNoEncontradoError(ErrorColibri, ValueError):
    """Indica que no existe una entidad requerida."""

    codigo: str = "REGISTRO_NO_ENCONTRADO"

    def __init__(self, entidad: str, identificador: int | str) -> None:
        self.entidad: str = entidad
        self.identificador: int | str = identificador
        super().__init__(
            f"No se encontró {entidad} con identificador '{identificador}'.",
            codigo=self.codigo,
        )


class EntidadNoEncontrada(RegistroNoEncontradoError):
    """Compatibilidad: indica que no existe la entidad solicitada."""


# =============================================================================
# 2. ERRORES DE NEGOCIO (flujos, stock, duplicados y reglas operativas)
# =============================================================================


class OperacionNoPermitidaError(ErrorColibri, ValueError):
    """Indica que la operación viola una regla del flujo o estado del negocio."""

    codigo: str = "OPERACION_NO_PERMITIDA"


class StockInsuficienteError(OperacionNoPermitidaError):
    """Indica que las existencias no cubren la salida o venta solicitada."""

    codigo: str = "STOCK_INSUFICIENTE"

    def __init__(self, producto: str, disponible: int, solicitado: int) -> None:
        self.producto: str = producto
        self.disponible: int = disponible
        self.solicitado: int = solicitado
        super().__init__(
            f"Stock insuficiente para '{producto}': disponible {disponible}, solicitado {solicitado}.",
            codigo=self.codigo,
        )


class RegistroDuplicadoError(OperacionNoPermitidaError):
    """Indica que ya existe un registro equivalente en el ámbito indicado."""

    codigo: str = "REGISTRO_DUPLICADO"

    def __init__(
        self,
        entidad: str,
        valor: str,
        ambito: str | None = None,
    ) -> None:
        self.entidad: str = entidad
        self.valor: str = valor
        self.ambito: str | None = ambito
        lugar = f" en {ambito}" if ambito else ""
        super().__init__(
            f"Ya existe {entidad} con '{valor}'{lugar}.",
            codigo=self.codigo,
        )


class SinAsesorActivoError(OperacionNoPermitidaError):
    """Indica que un proveedor quedaría sin al menos un asesor activo."""

    codigo: str = "SIN_ASESOR_ACTIVO"

    def __init__(self) -> None:
        super().__init__(
            "El proveedor debe tener al menos un asesor activo.",
            codigo=self.codigo,
        )


class VentaYaAnuladaError(OperacionNoPermitidaError):
    """Indica que se intenta operar sobre una venta ya anulada."""

    codigo: str = "VENTA_YA_ANULADA"

    def __init__(self, venta_id: int | str) -> None:
        self.venta_id: int | str = venta_id
        super().__init__(
            f"La venta #{venta_id} ya se encuentra anulada.",
            codigo=self.codigo,
        )


class ReglaNegocioError(OperacionNoPermitidaError):
    """Indica una regla de negocio incumplida en el flujo del dominio."""

    codigo: str = "REGLA_NEGOCIO"

    def __init__(self, mensaje: str, codigo: str | None = None) -> None:
        super().__init__(mensaje, codigo=codigo or self.codigo)


ErrorAplicacion = ErrorColibri
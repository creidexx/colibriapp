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
    """Indica que las existencias no cubren la salida, devolución o venta solicitada."""

    codigo: str = "STOCK_INSUFICIENTE"

    def __init__(self, producto: str, disponible: int, solicitado: int) -> None:
        self.producto: str = producto
        self.disponible: int = disponible
        self.solicitado: int = solicitado
        super().__init__(
            f"Stock insuficiente para '{producto}': "
            f"disponible {disponible}, solicitado {solicitado}.",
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


class EntidadConDependenciasError(OperacionNoPermitidaError):
    """Impide eliminar o anular una entidad que tiene registros asociados."""

    codigo: str = "ENTIDAD_CON_DEPENDENCIAS"

    def __init__(self, entidad: str, motivo: str) -> None:
        self.entidad: str = entidad
        self.motivo: str = motivo
        super().__init__(
            f"No se puede completar la operación en {entidad}: {motivo}.",
            codigo=self.codigo,
        )


class CantidadDevolucionExcedidaError(OperacionNoPermitidaError):
    """Se lanza cuando se intenta devolver más unidades de las disponibles."""

    codigo: str = "CANTIDAD_DEVOLUCION_EXCEDIDA"

    def __init__(
        self,
        detalle_id: int,
        disponible: int,
        solicitado: int,
    ) -> None:
        self.detalle_id: int = detalle_id
        self.disponible: int = disponible
        self.solicitado: int = solicitado
        super().__init__(
            f"Solo quedan {disponible} unidad(es) disponibles para devolver "
            f"del detalle #{detalle_id} (solicitado: {solicitado}).",
            codigo=self.codigo,
        )


class DetalleNoPerteneceError(OperacionNoPermitidaError):
    """Se lanza cuando un detalle no corresponde a la compra o venta indicada."""

    codigo: str = "DETALLE_NO_PERTENECE"

    def __init__(
        self,
        entidad_detalle: str,
        detalle_id: int,
        entidad_padre: str,
        padre_id: int,
    ) -> None:
        self.entidad_detalle: str = entidad_detalle
        self.detalle_id: int = detalle_id
        self.entidad_padre: str = entidad_padre
        self.padre_id: int = padre_id
        super().__init__(
            f"El {entidad_detalle} #{detalle_id} no pertenece a "
            f"{entidad_padre} #{padre_id}.",
            codigo=self.codigo,
        )


class ProductoProveedorMismatchError(OperacionNoPermitidaError):
    """Impide comprar un producto cuya marca no coincide con el proveedor."""

    codigo: str = "PRODUCTO_NO_PERTENECE_PROVEEDOR"

    def __init__(self, producto: str, proveedor: str) -> None:
        self.producto: str = producto
        self.proveedor: str = proveedor
        super().__init__(
            f"El producto '{producto}' no pertenece al proveedor '{proveedor}'.",
            codigo=self.codigo,
        )


class ValorInventarioInconsistenteError(OperacionNoPermitidaError):
    """Impide una devolución de compra cuyo costo excede el valor del inventario."""

    codigo: str = "VALOR_INVENTARIO_INCONSISTENTE"

    def __init__(self, producto: str) -> None:
        self.producto: str = producto
        super().__init__(
            f"La devolución de '{producto}' excede el valor del inventario "
            "según su costo promedio actual.",
            codigo=self.codigo,
        )


class AtributoInmutableError(OperacionNoPermitidaError):
    """Impide cambiar la clave interna de un atributo ya creado."""

    codigo: str = "ATRIBUTO_INMUTABLE"

    def __init__(self, campo: str) -> None:
        self.campo: str = campo
        super().__init__(
            f"No se puede cambiar '{campo}' para conservar los datos existentes "
            "de los productos.",
            codigo=self.codigo,
        )


class ActualizacionError(OperacionNoPermitidaError):
    """Indica un fallo controlado al consultar, descargar o extraer actualizaciones."""

    codigo: str = "ERROR_ACTUALIZACION"


class ReglaNegocioError(OperacionNoPermitidaError):
    """Indica una regla de negocio incumplida en el flujo del dominio."""

    codigo: str = "REGLA_NEGOCIO"

    def __init__(self, mensaje: str, codigo: str | None = None) -> None:
        super().__init__(mensaje, codigo=codigo or self.codigo)
        
ErrorAplicacion = ErrorColibri

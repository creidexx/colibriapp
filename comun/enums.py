"""Enumeraciones con valores cerrados compartidas por el dominio."""

from enum import Enum


class TipoDatoAtributo(str, Enum):
    """Tipos admitidos para los atributos configurables de una categoría."""

    SELECCION = "seleccion"


class EstadoVenta(str, Enum):
    """Estados válidos en el ciclo de vida de una venta."""

    COMPLETADA = "COMPLETADA"
    ANULADA = "ANULADA"


class TipoMovimientoInventario(str, Enum):
    """Tipos de movimiento auditados en el Kardex unificado de inventario."""

    COMPRA = "COMPRA"
    DEVOLUCION_COMPRA = "DEVOLUCION_COMPRA"
    VENTA = "VENTA"
    ANULACION_VENTA = "ANULACION_VENTA"
    AJUSTE_ENTRADA = "AJUSTE_ENTRADA"
    AJUSTE_SALIDA = "AJUSTE_SALIDA"


class TipoCompensacionCompra(str, Enum):
    """Formas de compensación admitidas en devoluciones de compra."""

    REEMBOLSO = "REEMBOLSO"
    NOTA_CREDITO = "NOTA_CREDITO"

    @classmethod
    def desde_entrada(cls, valor: str | None) -> "TipoCompensacionCompra | None":
        """Normaliza una etiqueta o código de compensación hacia el enum."""
        if valor is None:
            return None
        limpio = str(valor).strip().upper()
        if not limpio:
            return None
        alias = {
            "REEMBOLSO": cls.REEMBOLSO,
            "NOTA DE CREDITO": cls.NOTA_CREDITO,
            "NOTA DE CRÉDITO": cls.NOTA_CREDITO,
            "NOTA_CREDITO": cls.NOTA_CREDITO,
        }
        return alias.get(limpio)


class ModoCalculoCosto(str, Enum):
    """Modos válidos para recalcular el costo del producto tras una compra."""

    PONDERADO = "ponderado"
    ULTIMO = "ultimo"

    @classmethod
    def desde_entrada(cls, valor: str | None) -> "ModoCalculoCosto | None":
        """Normaliza y valida el modo de cálculo de costo."""
        if valor is None:
            return None
        limpio = str(valor).strip().lower()
        if not limpio:
            return None
        try:
            return cls(limpio)
        except ValueError:
            return None
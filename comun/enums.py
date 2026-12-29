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
    VENTA = "VENTA"
    ANULACION_VENTA = "ANULACION_VENTA"
    AJUSTE_ENTRADA = "AJUSTE_ENTRADA"
    AJUSTE_SALIDA = "AJUSTE_SALIDA"
"""Enumeraciones con valores cerrados compartidas por el dominio."""

from enum import Enum



from collections.abc import Mapping
from enum import Enum


class _EnumEntradaMixin(Enum):
    """Utilidad compartida para resolver entradas textuales o miembros de enum."""

    @classmethod
    def _resolver_con_alias(
        cls,
        valor: object,
        alias: Mapping[str, object],
        *,
        casefold_mode: str = "upper",
    ):
        """Resuelve un valor hacia el enum usando coincidencia exacta o alias."""
        if valor is None:
            return None
        if isinstance(valor, cls):
            return valor
        if not isinstance(valor, str):
            return None

        limpio = valor.strip()
        if not limpio:
            return None

        clave = limpio.casefold() if casefold_mode == "casefold" else limpio.upper()
        if clave in alias:
            return alias[clave]

        for miembro in cls:
            candidato = (
                str(miembro.value).casefold()
                if casefold_mode == "casefold"
                else str(miembro.value).upper()
            )
            if candidato == clave:
                return miembro
        return None


class TipoDatoAtributo(str, _EnumEntradaMixin):
    """Tipos admitidos para los atributos configurables de una categoría."""

    SELECCION = "seleccion"

    @classmethod
    def desde_entrada(cls, valor: object) -> "TipoDatoAtributo | None":
        """Normaliza una entrada hacia ``TipoDatoAtributo`` o devuelve ``None``."""
        return cls._resolver_con_alias(valor, {}, casefold_mode="casefold")


class EstadoVenta(str, _EnumEntradaMixin):
    """Estados válidos en el ciclo de vida de una venta."""

    COMPLETADA = "COMPLETADA"
    ANULADA = "ANULADA"
    DEVOLUCION_PARCIAL = "DEVOLUCION_PARCIAL"
    DEVUELTA = "DEVUELTA"

    @classmethod
    def desde_entrada(cls, valor: object) -> "EstadoVenta | None":
        """Normaliza una entrada hacia ``EstadoVenta`` o devuelve ``None``."""
        alias = {
            "DEVOLUCION PARCIAL": cls.DEVOLUCION_PARCIAL,
            "DEVOLUCIÓN PARCIAL": cls.DEVOLUCION_PARCIAL,
        }
        return cls._resolver_con_alias(valor, alias)


class TipoMovimientoInventario(str, _EnumEntradaMixin):
    """Tipos de movimiento auditados en el Kardex unificado de inventario."""

    COMPRA = "COMPRA"
    DEVOLUCION_COMPRA = "DEVOLUCION_COMPRA"
    VENTA = "VENTA"
    ANULACION_VENTA = "ANULACION_VENTA"
    DEVOLUCION_VENTA = "DEVOLUCION_VENTA"
    AJUSTE_ENTRADA = "AJUSTE_ENTRADA"
    AJUSTE_SALIDA = "AJUSTE_SALIDA"

    @classmethod
    def desde_entrada(cls, valor: object) -> "TipoMovimientoInventario | None":
        """Normaliza una entrada hacia ``TipoMovimientoInventario`` o ``None``."""
        alias = {
            "DEVOLUCION DE COMPRA": cls.DEVOLUCION_COMPRA,
            "DEVOLUCIÓN DE COMPRA": cls.DEVOLUCION_COMPRA,
            "ANULACION DE VENTA": cls.ANULACION_VENTA,
            "ANULACIÓN DE VENTA": cls.ANULACION_VENTA,
            "DEVOLUCION DE VENTA": cls.DEVOLUCION_VENTA,
            "DEVOLUCIÓN DE VENTA": cls.DEVOLUCION_VENTA,
            "ENTRADA_EXTRA": cls.AJUSTE_ENTRADA,
            "INVENTARIO_INICIAL": cls.AJUSTE_ENTRADA,
        }
        return cls._resolver_con_alias(valor, alias)


class TipoCompensacionCompra(str, _EnumEntradaMixin):
    """Formas de compensación admitidas en devoluciones de compra."""

    REEMBOLSO = "REEMBOLSO"
    NOTA_CREDITO = "NOTA_CREDITO"

    @classmethod
    def desde_entrada(cls, valor: object) -> "TipoCompensacionCompra | None":
        """Normaliza una etiqueta o código de compensación hacia el enum."""
        alias = {
            "REEMBOLSO": cls.REEMBOLSO,
            "NOTA DE CREDITO": cls.NOTA_CREDITO,
            "NOTA DE CRÉDITO": cls.NOTA_CREDITO,
            "NOTA_CREDITO": cls.NOTA_CREDITO,
        }
        return cls._resolver_con_alias(valor, alias)


class ModoCalculoCosto(str, _EnumEntradaMixin):
    """Modos válidos para recalcular el costo del producto tras una compra."""

    PONDERADO = "ponderado"
    ULTIMO = "ultimo"

    @classmethod
    def desde_entrada(cls, valor: object) -> "ModoCalculoCosto | None":
        """Normaliza y valida el modo de cálculo de costo."""
        return cls._resolver_con_alias(valor, {}, casefold_mode="casefold")
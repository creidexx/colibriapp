"""Enumeraciones con valores cerrados compartidas por el dominio."""

from enum import Enum


class TipoDatoAtributo(str, Enum):
    """Tipos admitidos para los atributos configurables de una categoría."""

    TEXTO = "texto"
    NUMERO = "numero"
    SELECCION = "seleccion"

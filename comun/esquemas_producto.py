"""Contratos validados para crear y editar productos."""

from collections.abc import Callable
from typing import Annotated, Any, TypeVar

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    model_validator,
)

from comun.normalizacion import (
    normalizar_booleano,
    normalizar_diccionario,
    normalizar_entero,
    normalizar_numero_finito,
    normalizar_texto_obligatorio,
    normalizar_texto_opcional,
)

T = TypeVar("T")

_CAMPOS_NO_NULOS_ACTUALIZACION: tuple[str, ...] = (
    "nombre",
    "precio_venta",
    "categoria_id",
    "marca",
    "stock_minimo",
    "activo",
)
_CAMPOS_TEXTO_OBLIGATORIO: tuple[str, ...] = ("nombre", "marca")


def _opcional(valor: object, convertidor: Callable[[object], T]) -> T | None:
    """Conserva ``None`` y aplica ``convertidor`` solo cuando hay valor."""
    return None if valor is None else convertidor(valor)


def _entero(valor: object) -> int:
    """Valida un entero sin aceptar booleanos ni truncar fracciones."""
    return normalizar_entero(valor, "entero")


def _entero_opcional(valor: object) -> int | None:
    """Valida un entero opcional conservando ``None`` como valor explícito."""
    return _opcional(valor, _entero)


def _numero(valor: object) -> float:
    """Valida un número finito sin aceptar booleanos."""
    return normalizar_numero_finito(valor, "numero")


def _numero_opcional(valor: object) -> float | None:
    """Valida un número opcional conservando ``None`` como valor explícito."""
    return _opcional(valor, _numero)


def _booleano(valor: object) -> bool:
    """Valida un booleano sin aceptar conversiones implícitas."""
    return normalizar_booleano(valor, "activo")


def _atributos(valor: object) -> dict[str, object]:
    """Copia los atributos JSON y convierte ``None`` en un diccionario vacío."""
    return normalizar_diccionario(valor, "atributos_json")


Entero = Annotated[int, BeforeValidator(_entero)]
EnteroOpcional = Annotated[int | None, BeforeValidator(_entero_opcional)]
Numero = Annotated[float, BeforeValidator(_numero)]
NumeroOpcional = Annotated[float | None, BeforeValidator(_numero_opcional)]
Booleano = Annotated[bool, BeforeValidator(_booleano)]
Atributos = Annotated[dict[str, Any], BeforeValidator(_atributos)]


class ProductoCreacionEntrada(BaseModel):
    """Define los campos permitidos y sus restricciones al crear productos."""

    model_config = ConfigDict(extra="forbid")

    nombre: str = Field(max_length=150)
    precio_venta: Numero = Field(ge=0, allow_inf_nan=False)
    categoria_id: Entero = Field(gt=0)
    marca: str = Field(max_length=100)
    codigo_barras: str | None = Field(default=None, max_length=80)
    costo_actual: NumeroOpcional = Field(default=None, ge=0, allow_inf_nan=False)
    stock_actual: Entero = Field(default=0, ge=0)
    stock_minimo: Entero = Field(default=1, ge=0)
    atributos_json: Atributos = Field(default_factory=dict)
    activo: Booleano = True

    @model_validator(mode="before")
    @classmethod
    def normalizar_textos(cls, datos: object) -> object:
        """Normaliza campos textuales antes de validar el modelo."""
        if not isinstance(datos, dict):
            return datos
        copia = dict(datos)
        for campo in _CAMPOS_TEXTO_OBLIGATORIO:
            if campo in copia:
                copia[campo] = normalizar_texto_obligatorio(copia[campo], campo)
        if "codigo_barras" in copia:
            copia["codigo_barras"] = normalizar_texto_opcional(
                copia["codigo_barras"], "codigo_barras"
            )
        return copia


class ProductoActualizacionEntrada(BaseModel):
    """Define un parche de producto y conserva cuáles campos se enviaron."""

    model_config = ConfigDict(extra="forbid")

    nombre: str | None = Field(default=None, max_length=150)
    precio_venta: NumeroOpcional = Field(default=None, ge=0, allow_inf_nan=False)
    categoria_id: EnteroOpcional = Field(default=None, gt=0)
    marca: str | None = Field(default=None, max_length=100)
    codigo_barras: str | None = Field(default=None, max_length=80)
    stock_minimo: EnteroOpcional = Field(default=None, ge=0)
    nuevos_atributos_json: Atributos | None = None
    reemplazar_atributos: Booleano = False
    activo: Booleano | None = None

    @model_validator(mode="before")
    @classmethod
    def normalizar_y_rechazar_nulos_invalidos(cls, datos: object) -> object:
        """Normaliza textos y rechaza ``None`` en campos que no admiten borrado."""
        if not isinstance(datos, dict):
            return datos
        copia = dict(datos)
        for campo in _CAMPOS_NO_NULOS_ACTUALIZACION:
            if campo in copia and copia[campo] is None:
                raise ValueError(f"El campo {campo} no admite None.")
        for campo in _CAMPOS_TEXTO_OBLIGATORIO:
            if campo in copia:
                copia[campo] = normalizar_texto_obligatorio(copia[campo], campo)
        if "codigo_barras" in copia:
            copia["codigo_barras"] = normalizar_texto_opcional(
                copia["codigo_barras"], "codigo_barras"
            )
        if "nuevos_atributos_json" in copia and copia["nuevos_atributos_json"] is None:
            copia["nuevos_atributos_json"] = {}
        return copia

    @property
    def campos_enviados(self) -> set[str]:
        """Devuelve los campos presentes en la solicitud, incluso si son ``None``."""
        return self.model_fields_set
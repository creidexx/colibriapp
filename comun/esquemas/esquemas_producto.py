"""Contratos validados para crear y editar productos."""

from collections.abc import Callable
from decimal import Decimal
from typing import Annotated, Any, TypeVar

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    model_validator,
)

from comun.errores import DatoObligatorioError, ErrorValidacion
from comun.normalizacion import (
    normalizar_booleano,
    normalizar_diccionario,
    normalizar_entero,
    normalizar_monto,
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


def _validar_opcional(
    valor: object,
    validador: Callable[[object, str], T],
    campo: str,
) -> T | None:
    """Conserva ``None`` y delega a ``validador`` con el nombre real del campo."""
    if valor is None:
        return None
    return validador(valor, campo)


def _entero_campo(valor: object, campo: str) -> int:
    """Valida un entero sin aceptar booleanos ni truncar fracciones."""
    return normalizar_entero(valor, campo)


def _monto_campo(valor: object, campo: str) -> Decimal:
    """Valida un monto no negativo y lo normaliza a ``Decimal`` de dos decimales."""
    return normalizar_monto(valor, campo, minimo=Decimal("0"))


def _booleano_campo(valor: object, campo: str) -> bool:
    """Valida un booleano sin aceptar conversiones implícitas."""
    return normalizar_booleano(valor, campo)


def _atributos_campo(valor: object, campo: str) -> dict[str, Any]:
    """Normaliza ``None`` a ``{}`` y valida un diccionario JSON serializable."""
    return normalizar_diccionario(valor, campo)


def _entero_no_negativo(valor: object) -> int:
    return _entero_campo(valor, "entero")


def _entero_opcional_no_negativo(valor: object) -> int | None:
    return _validar_opcional(valor, _entero_campo, "entero")


def _monto_no_negativo(valor: object) -> Decimal:
    return _monto_campo(valor, "monto")


def _monto_opcional_no_negativo(valor: object) -> Decimal | None:
    return _validar_opcional(valor, _monto_campo, "monto")


def _booleano_estricto(valor: object) -> bool:
    return _booleano_campo(valor, "booleano")


def _atributos_json(valor: object) -> dict[str, Any]:
    return _atributos_campo(valor, "atributos_json")


Entero = Annotated[int, BeforeValidator(_entero_no_negativo)]
EnteroOpcional = Annotated[int | None, BeforeValidator(_entero_opcional_no_negativo)]
Monto = Annotated[Decimal, BeforeValidator(_monto_no_negativo)]
MontoOpcional = Annotated[Decimal | None, BeforeValidator(_monto_opcional_no_negativo)]
Booleano = Annotated[bool, BeforeValidator(_booleano_estricto)]
Atributos = Annotated[dict[str, Any], BeforeValidator(_atributos_json)]


class _ContratoBase(BaseModel):
    """Configuración base compartida por los contratos de entrada."""

    model_config = ConfigDict(extra="forbid")


class ProductoCreacionEntrada(_ContratoBase):
    """Define los campos permitidos y sus restricciones al crear productos."""

    nombre: str = Field(max_length=150)
    precio_venta: Monto = Field(ge=Decimal("0"))
    categoria_id: Entero = Field(gt=0)
    marca: str = Field(max_length=100)
    codigo_barras: str | None = Field(default=None, max_length=80)
    costo_actual: MontoOpcional = Field(default=None, ge=Decimal("0"))
    stock_actual: Entero = Field(default=0, ge=0)
    stock_minimo: Entero = Field(default=1, ge=0)
    atributos_json: Atributos = Field(default_factory=dict)
    activo: Booleano = True

    @model_validator(mode="before")
    @classmethod
    def normalizar_campos(cls, datos: object) -> object:
        """Normaliza textos y campos tipados antes de validar el modelo."""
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
        if "precio_venta" in copia and copia["precio_venta"] is not None:
            copia["precio_venta"] = _monto_campo(copia["precio_venta"], "precio_venta")
        if "costo_actual" in copia and copia["costo_actual"] is not None:
            copia["costo_actual"] = _monto_campo(copia["costo_actual"], "costo_actual")
        if "categoria_id" in copia and copia["categoria_id"] is not None:
            copia["categoria_id"] = _entero_campo(copia["categoria_id"], "categoria_id")
        if "stock_actual" in copia and copia["stock_actual"] is not None:
            copia["stock_actual"] = _entero_campo(copia["stock_actual"], "stock_actual")
        if "stock_minimo" in copia and copia["stock_minimo"] is not None:
            copia["stock_minimo"] = _entero_campo(copia["stock_minimo"], "stock_minimo")
        if "activo" in copia and copia["activo"] is not None:
            copia["activo"] = _booleano_campo(copia["activo"], "activo")
        if "atributos_json" in copia:
            copia["atributos_json"] = _atributos_campo(
                copia["atributos_json"], "atributos_json"
            )
        return copia


class ProductoActualizacionEntrada(_ContratoBase):
    """Define un parche de producto y conserva cuáles campos se enviaron."""

    nombre: str | None = Field(default=None, max_length=150)
    precio_venta: MontoOpcional = Field(default=None, ge=Decimal("0"))
    categoria_id: EnteroOpcional = Field(default=None, gt=0)
    marca: str | None = Field(default=None, max_length=100)
    codigo_barras: str | None = Field(default=None, max_length=80)
    stock_minimo: EnteroOpcional = Field(default=None, ge=0)
    nuevos_atributos_json: Atributos | None = None
    reemplazar_atributos: Booleano = False
    activo: Booleano | None = None

    @model_validator(mode="before")
    @classmethod
    def normalizar_y_validar_parche(cls, datos: object) -> object:
        """Normaliza campos enviados y rechaza ``None`` en campos no nulos."""
        if not isinstance(datos, dict):
            return datos

        copia = dict(datos)
        for campo in _CAMPOS_NO_NULOS_ACTUALIZACION:
            if campo in copia and copia[campo] is None:
                raise DatoObligatorioError(campo)

        for campo in _CAMPOS_TEXTO_OBLIGATORIO:
            if campo in copia:
                copia[campo] = normalizar_texto_obligatorio(copia[campo], campo)
        if "codigo_barras" in copia:
            copia["codigo_barras"] = normalizar_texto_opcional(
                copia["codigo_barras"], "codigo_barras"
            )
        if "precio_venta" in copia and copia["precio_venta"] is not None:
            copia["precio_venta"] = _monto_campo(copia["precio_venta"], "precio_venta")
        if "categoria_id" in copia and copia["categoria_id"] is not None:
            copia["categoria_id"] = _entero_campo(copia["categoria_id"], "categoria_id")
        if "stock_minimo" in copia and copia["stock_minimo"] is not None:
            copia["stock_minimo"] = _entero_campo(copia["stock_minimo"], "stock_minimo")
        if "reemplazar_atributos" in copia and copia["reemplazar_atributos"] is not None:
            copia["reemplazar_atributos"] = _booleano_campo(
                copia["reemplazar_atributos"], "reemplazar_atributos"
            )
        if "activo" in copia and copia["activo"] is not None:
            copia["activo"] = _booleano_campo(copia["activo"], "activo")
        if "nuevos_atributos_json" in copia:
            if copia["nuevos_atributos_json"] is None:
                copia["nuevos_atributos_json"] = {}
            else:
                copia["nuevos_atributos_json"] = _atributos_campo(
                    copia["nuevos_atributos_json"], "nuevos_atributos_json"
                )
        return copia

    @property
    def campos_enviados(self) -> set[str]:
        """Devuelve los campos presentes en la solicitud, incluso si son ``None``."""
        return self.model_fields_set
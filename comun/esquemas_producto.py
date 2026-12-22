"""Contratos validados para crear y editar productos."""

from typing import Annotated, Any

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


def _entero(valor: object) -> int:
    """Valida un entero sin aceptar booleanos ni truncar fracciones."""
    return normalizar_entero(valor, "valor")


def _entero_opcional(valor: object) -> int | None:
    """Valida un entero opcional conservando None como valor explícito."""
    if valor is None:
        return None
    return _entero(valor)


def _numero(valor: object) -> float:
    """Valida un número finito sin aceptar booleanos."""
    return normalizar_numero_finito(valor, "valor")


def _numero_opcional(valor: object) -> float | None:
    """Valida un número opcional conservando None como valor explícito."""
    if valor is None:
        return None
    return _numero(valor)


def _booleano(valor: object) -> bool:
    """Valida un booleano sin aceptar conversiones implícitas."""
    return normalizar_booleano(valor, "activo")


def _atributos(valor: object) -> dict[str, object]:
    """Copia los atributos JSON y convierte None en un diccionario vacío."""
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
        """Normaliza nombre y textos opcionales antes de validar el modelo."""
        if not isinstance(datos, dict):
            return datos
        datos = dict(datos)
        if "nombre" in datos:
            datos["nombre"] = normalizar_texto_obligatorio(
                datos["nombre"], "nombre"
            )
        if "marca" in datos:
            datos["marca"] = normalizar_texto_obligatorio(
                datos["marca"], "marca"
            )
        for campo in ("codigo_barras",):
            if campo in datos:
                datos[campo] = normalizar_texto_opcional(datos[campo], campo)
        return datos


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
        """Normaliza textos y rechaza null en campos que no admiten borrado."""
        if not isinstance(datos, dict):
            return datos
        datos = dict(datos)
        for campo in (
            "nombre",
            "precio_venta",
            "categoria_id",
            "stock_minimo",
            "activo",
        ):
            if campo in datos and datos[campo] is None:
                raise ValueError(f"El campo {campo} no admite None.")
        for campo in ("marca",):
            if campo in datos and datos[campo] is not None:
                datos[campo] = normalizar_texto_obligatorio(
                    datos[campo], campo
                )
            elif campo in datos:
                raise ValueError("El campo marca no admite None.")
        if "nombre" in datos:
            datos["nombre"] = normalizar_texto_obligatorio(
                datos["nombre"], "nombre"
            )
        for campo in ("marca", "codigo_barras"):
            if campo in datos:
                datos[campo] = normalizar_texto_opcional(datos[campo], campo)
        if (
            "nuevos_atributos_json" in datos
            and datos["nuevos_atributos_json"] is None
        ):
            datos["nuevos_atributos_json"] = {}
        return datos

    @property
    def campos_enviados(self) -> set[str]:
        """Devuelve los campos presentes en la solicitud, incluso si son None."""
        return self.model_fields_set

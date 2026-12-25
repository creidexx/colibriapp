"""Frontera común para errores y resultados de los controladores."""

from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from functools import wraps
import math
from typing import Any, Callable, TypeVar, cast

from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from comun.errores import ErrorAplicacion, ErrorValidacion, ReglaNegocioError

F = TypeVar("F", bound=Callable[..., Any])


def _serializar_valor(valor: Any) -> Any:
    """Convierte valores de respuesta a estructuras serializables como JSON.

    Args:
        valor: Valor de salida producido por un servicio.

    Returns:
        Un valor primitivo, una lista o un diccionario serializable.

    Raises:
        TypeError: Si el servicio devuelve una entidad u objeto no serializable.
    """
    if isinstance(valor, (date, datetime)):
        return valor.isoformat()
    if isinstance(valor, Decimal):
        return _serializar_valor(float(valor))
    if isinstance(valor, Enum):
        return _serializar_valor(valor.value)
    if isinstance(valor, float) and not math.isfinite(valor):
        raise TypeError("El controlador no puede devolver un número no finito.")
    if valor is None or isinstance(valor, (str, int, float, bool)):
        return valor
    if isinstance(valor, dict):
        return {
            _serializar_valor(clave): _serializar_valor(contenido)
            for clave, contenido in valor.items()
        }
    if isinstance(valor, (list, tuple)):
        return [_serializar_valor(elemento) for elemento in valor]
    if getattr(type(valor), "__mapper__", None) is not None:
        raise TypeError(
            f"El controlador no puede devolver una entidad ORM: {type(valor).__name__}."
        )
    raise TypeError(
        f"El controlador no puede serializar el tipo {type(valor).__name__}."
    )


def _traducir_errores(funcion: F) -> F:
    """Normaliza errores conocidos y serializa el resultado de una operación.

    Args:
        funcion: Método estático de un controlador.

    Returns:
        Método envuelto con la traducción de errores y serialización común.
    """
    @wraps(funcion)
    def ejecutar(*args: Any, **kwargs: Any) -> Any:
        """Ejecuta un método de controlador y normaliza salida y excepciones.

        Args:
            *args: Argumentos posicionales del método de controlador.
            **kwargs: Argumentos nombrados del método de controlador.

        Returns:
            Resultado convertido a tipos serializables como JSON.

        Raises:
            ErrorAplicacion: Si ocurre un error conocido de dominio o persistencia.
            TypeError: Si el resultado contiene un tipo no serializable.
        """
        try:
            resultado = funcion(*args, **kwargs)
        except ErrorAplicacion:
            raise
        except IntegrityError as exc:
            raise ReglaNegocioError(
                "La operación viola una restricción de integridad."
            ) from exc
        except SQLAlchemyError as exc:
            raise ErrorAplicacion(
                "No se pudo completar la operación en la base de datos."
            ) from exc
        except ValueError as exc:
            raise ErrorValidacion(str(exc)) from exc
        return _serializar_valor(resultado)

    return cast(F, ejecutar)


def frontera_controlador(controlador: type) -> type:
    """Aplica traducción de errores y serialización a la API estática pública.

    Args:
        controlador: Clase adaptadora cuyos métodos públicos son estáticos.

    Returns:
        La misma clase con sus métodos públicos protegidos por la frontera.
    """
    for nombre, descriptor in tuple(vars(controlador).items()):
        if nombre.startswith("_") or not isinstance(descriptor, staticmethod):
            continue
        setattr(
            controlador,
            nombre,
            staticmethod(_traducir_errores(descriptor.__func__)),
        )
    return controlador

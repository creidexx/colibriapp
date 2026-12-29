"""Validación, serialización y consulta de clientes."""

import re
import unicodedata

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from comun.errores import (
    DatoObligatorioError,
    EntidadNoEncontrada,
    ErrorValidacion,
)
from comun.normalizacion import normalizar_entero
from consistencia.database import session
from consistencia.models import Cliente
from cruds.crud_cliente import (
    crear_cliente as crud_crear_cliente,
    editar_cliente as crud_editar_cliente,
    eliminar_cliente as crud_eliminar_cliente,
    listar_clientes as crud_listar_clientes,
    obtener_cliente as crud_obtener_cliente,
)
from cruds.crud_ventas import listar_ventas as crud_listar_ventas


def _get_db(db_session: Session | None = None) -> Session:
    """Selecciona la sesión ORM recibida o la sesión compartida.

    Args:
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La sesión recibida o la sesión SQLAlchemy compartida.
    """
    return db_session if db_session is not None else session


def _validar_obligatorio(valor: str | None, campo: str) -> str:
    """Valida y recorta un valor de texto obligatorio.

    Args:
        valor: Valor que se valida o normaliza.
        campo: Nombre del campo usado al construir el mensaje de validación.

    Returns:
        El texto obligatorio después de quitar espacios externos.

    Raises:
        DatoObligatorioError: Si el valor es nulo o vacío.
        ErrorValidacion: Si el valor no es texto.
    """
    if valor is None or (isinstance(valor, str) and not valor.strip()):
        raise DatoObligatorioError(f"El campo {campo} es obligatorio.")
    if not isinstance(valor, str):
        raise ErrorValidacion(f"El campo {campo} debe ser texto.")
    return valor.strip()


def _validar_telefono(valor: str | None) -> str:
    """Valida un teléfono con separadores habituales y entre 7 y 15 dígitos.

    Args:
        valor: Número de teléfono ingresado.

    Returns:
        Teléfono recortado, conservando su formato de presentación.

    Raises:
        ErrorValidacion: Si el teléfono está vacío, mal formado o fuera de rango.
    """
    telefono = _validar_obligatorio(valor, "teléfono")
    digitos = re.sub(r"\D", "", telefono)
    if (
        not re.fullmatch(r"\+?[0-9\s().-]+", telefono)
        or not 7 <= len(digitos) <= 15
    ):
        raise ErrorValidacion(
            "El teléfono debe tener entre 7 y 15 dígitos y usar un formato válido."
        )
    return telefono


def _nombre_normalizado(nombre: str) -> str:
    """Normaliza un nombre de cliente para comparaciones sin distinción de mayúsculas.

    Args:
        nombre: Nombre que se crea, valida o asigna.

    Returns:
        El nombre en NFC y con comparación sin distinción de mayúsculas.
    """
    return unicodedata.normalize("NFC", nombre.strip()).casefold()


def _validar_nombre_unico(
    nombre: str,
    db_session: Session,
    cliente_id_excluido: int | None = None,
) -> None:
    """Comprueba que el nombre de cliente no esté duplicado.

    Args:
        nombre: Nombre que se crea, valida o asigna.
        db_session: Sesión SQLAlchemy usada para consultar clientes.
        cliente_id_excluido: Identificador de cliente que se excluye al comprobar unicidad.

    Raises:
        ErrorValidacion: Cuando el nombre ya está registrado.
    """
    nombre_normalizado = _nombre_normalizado(nombre)
    existe = any(
        cliente.id != cliente_id_excluido
        and _nombre_normalizado(cliente.nombre) == nombre_normalizado
        for cliente in crud_listar_clientes(db_session=db_session)
    )
    if existe:
        raise ErrorValidacion(
            "Ya existe un cliente con ese nombre. "
            "Cada cliente debe tener un nombre diferente."
        )


def serializar_cliente(cliente) -> dict:
    """Convierte un cliente ORM en un diccionario de datos.

    Args:
        cliente: Cliente ORM que se convierte a datos planos.

    Returns:
        Un diccionario con id, nombre y teléfono del cliente.
    """
    return {
        "id": cliente.id,
        "nombre": cliente.nombre,
        "telefono": cliente.telefono,
    }


def crear_cliente(
    nombre: str | None,
    telefono: str | None,
    db_session: Session | None = None,
) -> dict:
    """Valida unicidad y crea un cliente serializado.

    Args:
        nombre: Nombre que se crea, valida o asigna.
        telefono: Teléfono de contacto.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Diccionario serializado con el identificador, nombre y teléfono del cliente.

    Raises:
        ErrorValidacion: Si faltan campos obligatorios o el nombre ya está registrado.
        IntegrityError: Si la escritura incumple una restricción de integridad.
    """
    nombre_limpio = unicodedata.normalize(
        "NFC", _validar_obligatorio(nombre, "nombre")
    )
    telefono_limpio = _validar_telefono(telefono)
    db = _get_db(db_session)
    _validar_nombre_unico(nombre_limpio, db)
    try:
        cliente = crud_crear_cliente(
            nombre=nombre_limpio,
            telefono=telefono_limpio,
            db_session=db,
        )
    except IntegrityError as exc:
        try:
            _validar_nombre_unico(nombre_limpio, db)
        except ValueError as error:
            raise error from exc
        raise
    return serializar_cliente(cliente)


def listar_clientes(db_session: Session | None = None) -> list[dict]:
    """Obtiene y serializa todos los clientes.

    Args:
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Lista de diccionarios serializados de clientes.
    """
    clientes = crud_listar_clientes(db_session=_get_db(db_session))
    return [serializar_cliente(c) for c in clientes]


obtener_clientes = listar_clientes


def obtener_cliente(
    cliente_id: int,
    db_session: Session | None = None,
) -> dict:
    """Obtiene un cliente y falla explícitamente si no existe.

    Args:
        cliente_id: Identificador del cliente asociado o consultado.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Diccionario serializado del cliente.

    Raises:
        EntidadNoEncontrada: Si no existe el cliente solicitado.
    """
    cliente = crud_obtener_cliente(cliente_id, db_session=_get_db(db_session))
    if cliente is None:
        raise EntidadNoEncontrada(f"El cliente con id {cliente_id} no existe.")
    return serializar_cliente(cliente)


def editar_cliente(
    cliente_id: int,
    nombre: str | None = None,
    telefono: str | None = None,
    db_session: Session | None = None,
) -> dict:
    """Valida y actualiza un cliente existente.

    Args:
        cliente_id: Identificador del cliente asociado o consultado.
        nombre: Nombre que se crea, valida o asigna.
        telefono: Teléfono de contacto.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Un diccionario con los datos resultantes de la operación.

    Raises:
        EntidadNoEncontrada: Si el cliente no existe.
        ErrorValidacion: Si los campos no son válidos o el nombre ya está registrado.
        IntegrityError: Si la escritura incumple una restricción de integridad.
    """
    nombre_limpio = (
        unicodedata.normalize("NFC", _validar_obligatorio(nombre, "nombre"))
        if nombre is not None
        else None
    )
    telefono_limpio = (
        _validar_telefono(telefono) if telefono is not None else None
    )

    db = _get_db(db_session)
    if nombre_limpio is not None:
        _validar_nombre_unico(nombre_limpio, db, cliente_id_excluido=cliente_id)
    try:
        cliente = crud_editar_cliente(
            cliente_id=cliente_id,
            nombre=nombre_limpio,
            telefono=telefono_limpio,
            db_session=db,
        )
    except IntegrityError as exc:
        if nombre_limpio is not None:
            try:
                _validar_nombre_unico(
                    nombre_limpio,
                    db,
                    cliente_id_excluido=cliente_id,
                )
            except ValueError as error:
                raise error from exc
        raise
    if cliente is None:
        raise EntidadNoEncontrada(f"El cliente con id {cliente_id} no existe.")
    return serializar_cliente(cliente)


def eliminar_cliente(
    cliente_id: int,
    db_session: Session | None = None,
) -> bool:
    """Elimina un cliente o falla si el identificador no existe.

    Args:
        cliente_id: Identificador del cliente asociado o consultado.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        ``True`` si la operación se realizó.

    Raises:
        EntidadNoEncontrada: Si no existe el cliente solicitado.
    """
    eliminado = crud_eliminar_cliente(
        cliente_id, db_session=_get_db(db_session)
    )
    if not eliminado:
        raise EntidadNoEncontrada(f"El cliente con id {cliente_id} no existe.")
    return True


def buscar_clientes(
    termino: str | None,
    db_session: Session | None = None,
) -> list[dict]:
    """Filtra clientes serializados por nombre o teléfono.

    Args:
        termino: Texto opcional usado para filtrar resultados.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Lista de diccionarios serializados que coinciden con el nombre o teléfono.
    """
    clientes = listar_clientes(db_session=_get_db(db_session))
    if not termino or not str(termino).strip():
        return clientes

    texto = str(termino).strip().lower()
    return [
        c
        for c in clientes
        if texto in str(c.get("nombre") or "").lower()
        or texto in str(c.get("telefono") or "").lower()
    ]


def obtener_historial_compras_cliente(
    cliente_id: int,
    db_session: Session | None = None,
) -> list[dict]:
    """Devuelve las ventas y sus líneas asociadas al cliente.

    Args:
        cliente_id: Identificador del cliente asociado o consultado.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Lista de ventas del cliente con sus productos.

    Raises:
        ErrorValidacion: Si el identificador del cliente no es válido.
        EntidadNoEncontrada: Si el cliente no existe.
    """
    db = _get_db(db_session)
    cid = normalizar_entero(cliente_id, "cliente_id", minimo=1)
    if db.get(Cliente, cid) is None:
        raise EntidadNoEncontrada(f"El cliente con id {cid} no existe.")
    ventas = crud_listar_ventas(
        db_session=db,
        cliente_id=cid,
    )
    historial = []
    for venta in ventas:
        items = []
        for det in getattr(venta, "detalles", []) or []:
            prod_nombre = (
                det.producto.nombre
                if getattr(det, "producto", None) is not None
                else f"Producto #{det.producto_id}"
            )
            items.append(
                {
                    "producto_id": det.producto_id,
                    "producto": prod_nombre,
                    "cantidad": int(det.cantidad_vendida or 0),
                    "precio_unitario": float(det.precio_unitario or 0.0),
                    "subtotal": float(det.subtotal or 0.0),
                }
            )
        historial.append(
            {
                "venta_id": venta.id,
                "fecha": venta.fecha,
                "metodo_pago": venta.metodo_pago,
                "anulada": bool(getattr(venta, "anulada", False)),
                "estado": getattr(venta, "estado", None),
                "total": float(venta.total or 0.0),
                "productos": items,
            }
        )
    return historial
"""Gestión de proveedores y asesores comerciales."""

import unicodedata

from sqlalchemy.orm import Session

from comun.errores import (
    DatoObligatorioError,
    EntidadNoEncontrada,
    ErrorValidacion,
    ReglaNegocioError,
)
from consistencia.database import session
from cruds.crud_asesor import (
    crear_asesor as crud_crear_asesor,
    editar_asesor as crud_editar_asesor,
    eliminar_asesor as crud_eliminar_asesor,
    listar_asesores_por_proveedor as crud_listar_asesores,
    listar_todos_los_asesores as crud_listar_todos_los_asesores,
    obtener_asesor as crud_obtener_asesor,
)
from cruds.crud_proveedor import (
    crear_proveedor as crud_crear_proveedor,
    editar_proveedor as crud_editar_proveedor,
    eliminar_proveedor as crud_eliminar_proveedor,
    listar_proveedores as crud_listar_proveedores,
    obtener_proveedor as crud_obtener_proveedor,
)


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
        ValueError: Cuando los datos no cumplen las validaciones del flujo.
    """
    if valor is None or (isinstance(valor, str) and not valor.strip()):
        raise DatoObligatorioError(f"El campo {campo} es obligatorio.")
    if not isinstance(valor, str):
        raise ErrorValidacion(f"El campo {campo} debe ser texto.")
    return valor.strip()


def _nombre_proveedor_normalizado(nombre: str) -> str:
    """Normaliza el nombre de proveedor para comparar formas Unicode equivalentes."""
    return unicodedata.normalize("NFC", nombre.strip()).casefold()


def _validar_nombre_proveedor_unico(
    nombre: str,
    db_session: Session,
    proveedor_id_excluido: int | None = None,
) -> None:
    """Rechaza nombres de proveedor duplicados, ignorando mayúsculas y espacios.

    Args:
        nombre: Nombre que se va a crear o guardar.
        db_session: Sesión SQLAlchemy usada para consultar proveedores.
        proveedor_id_excluido: Proveedor omitido durante una edición.

    Raises:
        ValueError: Si otro proveedor ya utiliza el nombre.
    """
    nombre_normalizado = _nombre_proveedor_normalizado(nombre)
    existe = any(
        proveedor.id != proveedor_id_excluido
        and _nombre_proveedor_normalizado(proveedor.nombre) == nombre_normalizado
        for proveedor in crud_listar_proveedores(db_session=db_session)
    )
    if existe:
        raise ErrorValidacion("Ya existe un proveedor con ese nombre.")


def _limpiar_opcional(valor: str | None) -> str | None:
    """Recorta un texto opcional y devuelve None si queda vacío.

    Args:
        valor: Valor que se valida o normaliza.

    Returns:
        El texto recortado o None si no contiene caracteres.
    """
    if valor is None:
        return None
    limpio = str(valor).strip()
    return limpio if limpio else None


def serializar_asesor(asesor) -> dict:
    """Convierte un asesor ORM en un diccionario de datos.

    Args:
        asesor: Asesor ORM que se convierte a datos planos.

    Returns:
        Un diccionario con los campos del asesor.
    """
    return {
        "id": asesor.id,
        "id_proveedor": asesor.id_proveedor,
        "nombre_proveedor": asesor.proveedor.nombre,
        "nombre": asesor.nombre,
        "telefono": asesor.telefono,
        "cargo_o_zona": asesor.cargo_o_zona,
        "notas": asesor.notas,
        "activo": bool(asesor.activo),
    }


def serializar_proveedor(proveedor) -> dict:
    """Convierte un proveedor y sus asesores en datos planos.

    Args:
        proveedor: Proveedor ORM utilizado para serializar el registro.

    Returns:
        Un diccionario del proveedor con sus asesores serializados.
    """
    asesores_raw = getattr(proveedor, "asesores", []) or []
    return {
        "id": proveedor.id,
        "nombre": proveedor.nombre,
        "detalle_empresa": proveedor.detalle_empresa,
        "asesores": [serializar_asesor(a) for a in asesores_raw],
    }


def crear_proveedor(
    nombre: str | None,
    detalle_empresa: str | None = None,
    db_session: Session | None = None,
    *,
    nombre_asesor: str | None = None,
    telefono_asesor: str | None = None,
    cargo_o_zona_asesor: str | None = None,
    notas_asesor: str | None = None,
) -> dict:
    """Valida y crea un proveedor junto con su primer asesor.

    Args:
        nombre: Nombre que se crea, valida o asigna.
        detalle_empresa: Valor de entrada utilizado por la operación.
        nombre_asesor: Nombre obligatorio del primer asesor.
        telefono_asesor: Teléfono obligatorio del primer asesor.
        cargo_o_zona_asesor: Cargo o zona opcional del primer asesor.
        notas_asesor: Notas opcionales del primer asesor.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Un diccionario con los datos resultantes de la operación.

    Raises:
        ValueError: Cuando falta el nombre o los datos obligatorios del asesor.
    """
    nombre_limpio = _validar_obligatorio(nombre, "nombre")
    detalle_limpio = _limpiar_opcional(detalle_empresa)
    nombre_asesor_limpio = _validar_obligatorio(nombre_asesor, "nombre del asesor")
    telefono_asesor_limpio = _validar_obligatorio(
        telefono_asesor,
        "teléfono del asesor",
    )
    db = _get_db(db_session)
    _validar_nombre_proveedor_unico(nombre_limpio, db)
    proveedor = crud_crear_proveedor(
        nombre=nombre_limpio,
        detalle_empresa=detalle_limpio,
        nombre_asesor=nombre_asesor_limpio,
        telefono_asesor=telefono_asesor_limpio,
        cargo_o_zona_asesor=_limpiar_opcional(cargo_o_zona_asesor),
        notas_asesor=_limpiar_opcional(notas_asesor),
        db_session=db,
    )
    return serializar_proveedor(proveedor)


def listar_proveedores(db_session: Session | None = None) -> list[dict]:
    """Obtiene y serializa todos los proveedores.

    Args:
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La lista de registros que satisface la consulta.
    """
    proveedores = crud_listar_proveedores(db_session=_get_db(db_session))
    return [serializar_proveedor(p) for p in proveedores]


obtener_proveedores = listar_proveedores


def obtener_proveedor(
    proveedor_id: int,
    db_session: Session | None = None,
) -> dict:
    """Obtiene un proveedor o falla si no existe.

    Args:
        proveedor_id: Identificador opcional del proveedor.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        El proveedor serializado.

    Raises:
        EntidadNoEncontrada: Si no existe el proveedor solicitado.
    """
    proveedor = crud_obtener_proveedor(proveedor_id, db_session=_get_db(db_session))
    if proveedor is None:
        raise EntidadNoEncontrada(f"El proveedor con id {proveedor_id} no existe.")
    return serializar_proveedor(proveedor)


def editar_proveedor(
    proveedor_id: int,
    nombre: str | None = None,
    detalle_empresa: str | None = None,
    db_session: Session | None = None,
    *,
    actualizar_detalle: bool = False,
) -> dict:
    """Valida y actualiza un proveedor existente.

    Args:
        proveedor_id: Identificador opcional del proveedor.
        nombre: Nombre que se crea, valida o asigna.
        detalle_empresa: Valor de entrada utilizado por la operación.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Un diccionario con los datos resultantes de la operación.

    Raises:
        ValueError: Cuando los datos no cumplen las validaciones del flujo.
    """
    nombre_limpio = (
        _validar_obligatorio(nombre, "nombre") if nombre is not None else None
    )
    detalle_limpio = (
        _limpiar_opcional(detalle_empresa)
        if detalle_empresa is not None or actualizar_detalle
        else None
    )
    db = _get_db(db_session)
    if nombre_limpio is not None:
        _validar_nombre_proveedor_unico(
            nombre_limpio,
            db,
            proveedor_id_excluido=proveedor_id,
        )
    proveedor = crud_editar_proveedor(
        proveedor_id=proveedor_id,
        nombre=nombre_limpio,
        detalle_empresa=detalle_limpio,
        actualizar_detalle=actualizar_detalle,
        db_session=db,
    )
    if proveedor is None:
        raise EntidadNoEncontrada(f"El proveedor con id {proveedor_id} no existe.")
    return serializar_proveedor(proveedor)


def eliminar_proveedor(
    proveedor_id: int,
    db_session: Session | None = None,
) -> bool:
    """Elimina un proveedor o falla si no existe.

    Args:
        proveedor_id: Identificador opcional del proveedor.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        ``True`` si la operación se realizó.

    Raises:
        EntidadNoEncontrada: Si no existe el proveedor solicitado.
    """
    eliminado = crud_eliminar_proveedor(proveedor_id, db_session=_get_db(db_session))
    if not eliminado:
        raise EntidadNoEncontrada(f"El proveedor con id {proveedor_id} no existe.")
    return True


def buscar_proveedores(
    termino: str | None,
    db_session: Session | None = None,
) -> list[dict]:
    """Filtra proveedores serializados por nombre o detalle de empresa.

    Args:
        termino: Texto opcional usado para filtrar resultados.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La lista de registros que satisface la consulta.
    """
    proveedores = listar_proveedores(db_session=_get_db(db_session))
    if not termino or not str(termino).strip():
        return proveedores

    texto = str(termino).strip().lower()
    return [
        p
        for p in proveedores
        if texto in str(p.get("nombre") or "").lower()
        or texto in str(p.get("detalle_empresa") or "").lower()
    ]


def crear_asesor(
    id_proveedor: int,
    nombre: str | None,
    telefono: str | None,
    cargo_o_zona: str | None = None,
    notas: str | None = None,
    activo: bool = True,
    db_session: Session | None = None,
) -> dict:
    """Valida el proveedor y crea un asesor serializado.

    Args:
        id_proveedor: Identificador del proveedor asociado.
        nombre: Nombre que se crea, valida o asigna.
        telefono: Teléfono de contacto.
        cargo_o_zona: Cargo o zona de atención opcional del asesor.
        notas: Notas opcionales del asesor.
        activo: Indica si el registro queda activo.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Un diccionario con los datos resultantes de la operación.

    Raises:
        ValueError: Cuando los datos no cumplen las validaciones del flujo.
    """
    db = _get_db(db_session)
    proveedor = crud_obtener_proveedor(id_proveedor, db_session=db)
    if proveedor is None:
        raise EntidadNoEncontrada(f"El proveedor con id {id_proveedor} no existe.")
    nombre_limpio = _validar_obligatorio(nombre, "nombre")
    telefono_limpio = _validar_obligatorio(telefono, "teléfono")
    if not activo and not any(asesor.activo for asesor in proveedor.asesores):
        raise ReglaNegocioError("El proveedor debe tener al menos un asesor activo.")
    asesor = crud_crear_asesor(
        id_proveedor=id_proveedor,
        nombre=nombre_limpio,
        telefono=telefono_limpio,
        cargo_o_zona=_limpiar_opcional(cargo_o_zona),
        notas=_limpiar_opcional(notas),
        activo=bool(activo),
        db_session=db,
    )
    return serializar_asesor(asesor)


def listar_asesores_por_proveedor(
    id_proveedor: int,
    db_session: Session | None = None,
    solo_activos: bool = False,
) -> list[dict]:
    """Obtiene y serializa los asesores de un proveedor.

    Args:
        id_proveedor: Identificador del proveedor asociado.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.
        solo_activos: Si es verdadero, devuelve solo asesores activos.

    Returns:
        La lista de registros que satisface la consulta.
    """
    asesores = crud_listar_asesores(
        id_proveedor,
        solo_activos=solo_activos,
        db_session=_get_db(db_session),
    )
    return [serializar_asesor(a) for a in asesores]


listar_asesores = listar_asesores_por_proveedor


def listar_todos_los_asesores(db_session: Session | None = None) -> list[dict]:
    """Obtiene y serializa los asesores de todos los proveedores.

    Args:
        db_session: Sesión SQLAlchemy opcional.

    Returns:
        Asesores serializados con el nombre de su proveedor.
    """
    asesores = crud_listar_todos_los_asesores(db_session=_get_db(db_session))
    return [serializar_asesor(asesor) for asesor in asesores]


def obtener_asesor(asesor_id: int, db_session: Session | None = None) -> dict:
    """Obtiene un asesor o falla si no existe.

    Args:
        asesor_id: Identificador del asesor.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        El asesor serializado.

    Raises:
        EntidadNoEncontrada: Si no existe el asesor solicitado.
    """
    asesor = crud_obtener_asesor(asesor_id, db_session=_get_db(db_session))
    if asesor is None:
        raise EntidadNoEncontrada(f"El asesor con id {asesor_id} no existe.")
    return serializar_asesor(asesor)


def editar_asesor(
    asesor_id: int,
    nombre: str | None = None,
    telefono: str | None = None,
    cargo_o_zona: str | None = None,
    notas: str | None = None,
    activo: bool | None = None,
    db_session: Session | None = None,
) -> dict:
    """Actualiza los campos proporcionados de un asesor, incluidos opcionales vacíos.

    Args:
        asesor_id: Identificador del asesor.
        nombre: Nombre que se crea, valida o asigna.
        telefono: Teléfono de contacto.
        cargo_o_zona: Cargo o zona de atención opcional del asesor.
        notas: Notas opcionales del asesor.
        activo: Indica si el registro queda activo.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Un diccionario con los datos resultantes de la operación.

    Raises:
        ValueError: Cuando los datos no cumplen las validaciones del flujo.
    """
    nombre_limpio = (
        _validar_obligatorio(nombre, "nombre") if nombre is not None else None
    )
    telefono_limpio = (
        _validar_obligatorio(telefono, "teléfono") if telefono is not None else None
    )
    db = _get_db(db_session)
    asesor_existente = crud_obtener_asesor(asesor_id, db_session=db)
    if asesor_existente is None:
        raise EntidadNoEncontrada(f"El asesor con id {asesor_id} no existe.")
    if activo is False and asesor_existente.activo:
        activos_restantes = sum(
            asesor.activo and asesor.id != asesor_id
            for asesor in crud_listar_asesores(
                asesor_existente.id_proveedor,
                db_session=db,
            )
        )
        if activos_restantes == 0:
            raise ReglaNegocioError("El proveedor debe tener al menos un asesor activo.")
    asesor = crud_editar_asesor(
        asesor_id=asesor_id,
        nombre=nombre_limpio,
        telefono=telefono_limpio,
        cargo_o_zona=_limpiar_opcional(cargo_o_zona) if cargo_o_zona is not None else None,
        notas=_limpiar_opcional(notas) if notas is not None else None,
        activo=bool(activo) if activo is not None else None,
        db_session=_get_db(db_session),
        actualizar_cargo_o_zona=cargo_o_zona is not None,
        actualizar_notas=notas is not None,
    )
    if asesor is None:
        raise EntidadNoEncontrada(f"El asesor con id {asesor_id} no existe.")
    return serializar_asesor(asesor)


actualizar_asesor = editar_asesor


def desactivar_asesor(
    asesor_id: int,
    db_session: Session | None = None,
) -> dict:
    """Marca como inactivo al asesor indicado.

    Args:
        asesor_id: Identificador del asesor.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Un diccionario con los datos resultantes de la operación.
    """
    return editar_asesor(
        asesor_id=asesor_id,
        activo=False,
        db_session=db_session,
    )


def eliminar_asesor(asesor_id: int, db_session: Session | None = None) -> bool:
    """Elimina un asesor si su proveedor conserva un asesor activo.

    Args:
        asesor_id: Identificador del asesor.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        ``True`` si la operación se realizó.

    Raises:
        EntidadNoEncontrada: Si no existe el asesor solicitado.
        ReglaNegocioError: Si su proveedor quedaría sin asesores activos.
    """
    db = _get_db(db_session)
    asesor = crud_obtener_asesor(asesor_id, db_session=db)
    if asesor is None:
        raise EntidadNoEncontrada(f"El asesor con id {asesor_id} no existe.")
    activos_restantes = sum(
        otro.activo and otro.id != asesor_id
        for otro in crud_listar_asesores(asesor.id_proveedor, db_session=db)
    )
    if activos_restantes == 0:
        raise ReglaNegocioError("El proveedor debe tener al menos un asesor activo.")
    eliminado = crud_eliminar_asesor(asesor_id, db_session=db)
    if not eliminado:
        raise EntidadNoEncontrada(f"El asesor con id {asesor_id} no existe.")
    return True

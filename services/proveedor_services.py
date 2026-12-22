"""Gestión de proveedores y asesores comerciales."""

from sqlalchemy.orm import Session

from consistencia.database import session
from cruds.crud_asesor import (
    crear_asesor as crud_crear_asesor,
    editar_asesor as crud_editar_asesor,
    eliminar_asesor as crud_eliminar_asesor,
    listar_asesores_por_proveedor as crud_listar_asesores,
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
    if valor is None or not str(valor).strip():
        raise ValueError(f"El campo {campo} es obligatorio.")
    return str(valor).strip()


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
) -> dict:
    """Valida y crea un proveedor serializado.

    Args:
        nombre: Nombre que se crea, valida o asigna.
        detalle_empresa: Valor de entrada utilizado por la operación.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        Un diccionario con los datos resultantes de la operación.
    """
    nombre_limpio = _validar_obligatorio(nombre, "nombre")
    detalle_limpio = _limpiar_opcional(detalle_empresa)
    proveedor = crud_crear_proveedor(
        nombre=nombre_limpio,
        detalle_empresa=detalle_limpio,
        db_session=_get_db(db_session),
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
) -> dict | None:
    """Obtiene un proveedor por identificador y lo serializa si existe.

    Args:
        proveedor_id: Identificador opcional del proveedor.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        El registro solicitado si existe; None si no se encuentra.
    """
    proveedor = crud_obtener_proveedor(proveedor_id, db_session=_get_db(db_session))
    if proveedor is None:
        return None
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
    proveedor = crud_editar_proveedor(
        proveedor_id=proveedor_id,
        nombre=nombre_limpio,
        detalle_empresa=detalle_limpio,
        actualizar_detalle=actualizar_detalle,
        db_session=_get_db(db_session),
    )
    if proveedor is None:
        raise ValueError(f"El proveedor con id {proveedor_id} no existe.")
    return serializar_proveedor(proveedor)


def eliminar_proveedor(
    proveedor_id: int,
    db_session: Session | None = None,
) -> bool:
    """Elimina un proveedor si existe.

    Args:
        proveedor_id: Identificador opcional del proveedor.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        True si la operación se realizó; False si el registro no existe.
    """
    return crud_eliminar_proveedor(proveedor_id, db_session=_get_db(db_session))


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
    if crud_obtener_proveedor(id_proveedor, db_session=db) is None:
        raise ValueError(f"El proveedor con id {id_proveedor} no existe.")
    nombre_limpio = _validar_obligatorio(nombre, "nombre")
    telefono_limpio = _validar_obligatorio(telefono, "teléfono")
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
) -> list[dict]:
    """Obtiene y serializa los asesores de un proveedor.

    Args:
        id_proveedor: Identificador del proveedor asociado.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        La lista de registros que satisface la consulta.
    """
    asesores = crud_listar_asesores(id_proveedor, db_session=_get_db(db_session))
    return [serializar_asesor(a) for a in asesores]


listar_asesores = listar_asesores_por_proveedor


def obtener_asesor(asesor_id: int, db_session: Session | None = None) -> dict | None:
    """Obtiene un asesor por identificador y lo serializa si existe.

    Args:
        asesor_id: Identificador del asesor.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        El registro solicitado si existe; None si no se encuentra.
    """
    asesor = crud_obtener_asesor(asesor_id, db_session=_get_db(db_session))
    if asesor is None:
        return None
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
        raise ValueError(f"El asesor con id {asesor_id} no existe.")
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
    """Elimina un asesor mediante la capa CRUD.

    Args:
        asesor_id: Identificador del asesor.
        db_session: Sesión SQLAlchemy opcional; si se omite se usa la sesión compartida.

    Returns:
        True si la operación se realizó; False si el registro no existe.
    """
    return crud_eliminar_asesor(asesor_id, db_session=_get_db(db_session))

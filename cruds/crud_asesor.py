from consistencia.database import session
from consistencia.models import Asesor, Proveedor


def crear_asesor(
    id_proveedor,
    nombre,
    telefono,
    cargo_o_zona=None,
    notas=None,
):
    if session.get(Proveedor, id_proveedor) is None:
        raise ValueError("El proveedor seleccionado no existe.")

    asesor = Asesor(
        id_proveedor=id_proveedor,
        nombre=nombre,
        telefono=telefono,
        cargo_o_zona=cargo_o_zona,
        notas=notas,
    )
    try:
        session.add(asesor)
        session.commit()
        return asesor
    except Exception:
        session.rollback()
        raise


def listar_asesores(id_proveedor):
    return (
        session.query(Asesor)
        .filter_by(id_proveedor=id_proveedor)
        .order_by(Asesor.activo.desc(), Asesor.nombre.asc(), Asesor.id.asc())
        .all()
    )


def obtener_asesor_por_id(id_asesor):
    return session.get(Asesor, id_asesor)


def editar_asesor(
    id_asesor,
    nuevo_nombre=None,
    nuevo_telefono=None,
    nuevo_cargo_o_zona=None,
    nuevas_notas=None,
    nuevo_activo=None,
):
    asesor = session.get(Asesor, id_asesor)
    if asesor is None:
        return None

    if nuevo_nombre is not None:
        asesor.nombre = nuevo_nombre
    if nuevo_telefono is not None:
        asesor.telefono = nuevo_telefono
    if nuevo_cargo_o_zona is not None:
        asesor.cargo_o_zona = nuevo_cargo_o_zona
    if nuevas_notas is not None:
        asesor.notas = nuevas_notas
    if nuevo_activo is not None:
        asesor.activo = nuevo_activo

    try:
        session.commit()
        return asesor
    except Exception:
        session.rollback()
        raise


def desactivar_asesor(id_asesor):
    return editar_asesor(id_asesor, nuevo_activo=False) is not None

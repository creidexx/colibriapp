from consistencia.database import session
from consistencia.models import Asesor, Compra, Producto, Proveedor


def crear_proveedor(nombre, detalle_empresa=None):
    proveedor = Proveedor(
        nombre=nombre,
        detalle_empresa=detalle_empresa,
    )
    try:
        session.add(proveedor)
        session.commit()
        return proveedor
    except Exception:
        session.rollback()
        raise


def listar_proveedores():
    return session.query(Proveedor).order_by(
        Proveedor.nombre.asc(),
        Proveedor.id.asc(),
    ).all()


def obtener_proveedor_por_id(id_proveedor):
    return session.get(Proveedor, id_proveedor)


def obtener_proveedor_por_nombre(nombre):
    return session.query(Proveedor).filter_by(nombre=nombre).first()


def editar_proveedor(id_proveedor, nuevo_nombre=None, nuevo_detalle_empresa=None):
    proveedor = session.get(Proveedor, id_proveedor)
    if proveedor is None:
        return None

    if nuevo_nombre is not None:
        proveedor.nombre = nuevo_nombre
    if nuevo_detalle_empresa is not None:
        proveedor.detalle_empresa = nuevo_detalle_empresa
    try:
        session.commit()
        return proveedor
    except Exception:
        session.rollback()
        raise


def eliminar_proveedor(id_proveedor):
    proveedor = obtener_proveedor_por_id(id_proveedor)
    if proveedor is None:
        return False

    tiene_relaciones = (
        session.query(Producto.id).filter_by(proveedor_id=id_proveedor).first()
        or session.query(Compra.id).filter_by(proveedor_id=id_proveedor).first()
        or session.query(Asesor.id).filter_by(id_proveedor=id_proveedor).first()
    )
    if tiene_relaciones:
        raise ValueError(
            "No se puede eliminar un proveedor asociado a productos, compras o asesores."
        )

    try:
        session.delete(proveedor)
        session.commit()
        return True
    except Exception:
        session.rollback()
        raise

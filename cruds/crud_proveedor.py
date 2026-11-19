from sqlalchemy import func

from consistencia.database import session
from consistencia.models import Compra, Producto, Proveedor

# ---------------------------------------------------------------------------
# CRUD Proveedor
# ---------------------------------------------------------------------------

def crear_proveedor(
    nombre, asesor_nombre="", telefono="", whatsapp="", correo_electronico=""
):
    nuevo = Proveedor(
        nombre=nombre,
        asesor_nombre=asesor_nombre,
        telefono=telefono,
        whatsapp=whatsapp,
        correo_electronico=correo_electronico,
    )
    try:
        session.add(nuevo)
        session.commit()
        return nuevo
    except Exception:
        session.rollback()
        raise

def listar_proveedores():
    return session.query(Proveedor).order_by(Proveedor.nombre.asc(), Proveedor.id.asc()).all()

def obtener_proveedor_por_id(id):
    return session.get(Proveedor, id)

def obtener_proveedor_por_nombre(nombre):
    return session.query(Proveedor).filter_by(nombre=nombre).first()

def obtener_proveedor_por_correo(correo):
    return (
        session.query(Proveedor)
        .filter(func.lower(Proveedor.correo_electronico) == correo.casefold())
        .first()
    )

def editar_proveedor(
    id,
    nuevo_nombre=None,
    nuevo_asesor_nombre=None,
    nuevo_telefono=None,
    nuevo_whatsapp=None,
    nuevo_correo_electronico=None,
):
    proveedor = session.get(Proveedor, id)
    if proveedor:
        if nuevo_nombre is not None:
            proveedor.nombre = nuevo_nombre
        if nuevo_asesor_nombre is not None:
            proveedor.asesor_nombre = nuevo_asesor_nombre
        if nuevo_telefono is not None:
            proveedor.telefono = nuevo_telefono
        if nuevo_whatsapp is not None:
            proveedor.whatsapp = nuevo_whatsapp
        if nuevo_correo_electronico is not None:
            proveedor.correo_electronico = nuevo_correo_electronico
        try:
            session.commit()
            return proveedor
        except Exception:
            session.rollback()
            raise
    else:
        return None

def eliminar_proveedor(id):
    proveedor = obtener_proveedor_por_id(id)
    if proveedor:
        tiene_relaciones = (
            session.query(Producto.id).filter_by(proveedor_id=id).first()
            or session.query(Compra.id).filter_by(proveedor_id=id).first()
        )
        if tiene_relaciones:
            raise ValueError("No se puede eliminar un proveedor asociado a productos o compras.")
        try:
            session.delete(proveedor)
            session.commit()
            return True
        except Exception:
            session.rollback()
            raise
    else:
        return False

def imprimir_lista_proveedores():
    proveedores = listar_proveedores()
    for pr in proveedores:
        print(f"ID: {pr.id}, Proveedor: {pr.nombre}, Asesor: {pr.asesor_nombre}, Teléfono: {pr.telefono}, WhatsApp: {pr.whatsapp}")

def proveedor_prueba():
        proveedor_prueba = crear_proveedor("Proveedor Demo", "Asesor Demo", "555-0200", "555-0200")
        print(f"Proveedor creado. ID: {proveedor_prueba.id}, Proveedor: {proveedor_prueba.nombre}, Asesor: {proveedor_prueba.asesor_nombre}")
        print("Lista de proveedores después de crear el nuevo proveedor:")
        imprimir_lista_proveedores()
        proveedor_prueba = obtener_proveedor_por_id(proveedor_prueba.id)
        print(f"Proveedor encontrado por ID: {proveedor_prueba.id}, {proveedor_prueba.nombre}, {proveedor_prueba.asesor_nombre}")
        proveedor_prueba = obtener_proveedor_por_nombre("Proveedor Demo")

        if proveedor_prueba:
            print(f"Proveedor encontrado: {proveedor_prueba.id}, {proveedor_prueba.nombre}, {proveedor_prueba.asesor_nombre}")

            # Editar
            editar_proveedor(proveedor_prueba.id, nuevo_nombre="Proveedor Demo Editado")
            print("Proveedor editado correctamente.")

            # Eliminar
            if eliminar_proveedor(proveedor_prueba.id):
                print("Proveedor eliminado correctamente.")
            else:
                print("No se pudo eliminar el proveedor.")
        else:
            print("Proveedor no encontrado.")
        
        print("Lista de proveedores después de realizar prueba de proveedor")
        imprimir_lista_proveedores()

if __name__ == "__main__":
    
    proveedor_prueba()
    
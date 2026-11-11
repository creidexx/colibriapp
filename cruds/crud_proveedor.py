from consistencia.database import session
from consistencia.models import Compra, Producto, Proveedor

# ---------------------------------------------------------------------------
# CRUD Proveedor
# ---------------------------------------------------------------------------

def crear_proveedor(nombre, correo):
    nuevo = Proveedor(nombre=nombre, correo_electronico=correo)
    session.add(nuevo)
    session.commit()
    return nuevo

def listar_proveedores():
    return session.query(Proveedor).all()

def obtener_proveedor_por_id(id):
    return session.query(Proveedor).get(id)

def obtener_proveedor_por_nombre(nombre):
    return session.query(Proveedor).filter_by(nombre=nombre).first()

def obtener_proveedor_por_correo(correo):
    return session.query(Proveedor).filter_by(correo_electronico=correo).first()

def editar_proveedor(id, nuevo_nombre=None, nuevo_correo=None):
    proveedor = session.query(Proveedor).get(id)
    if proveedor:
        if nuevo_nombre:
            proveedor.nombre = nuevo_nombre
        if nuevo_correo:
            proveedor.correo_electronico = nuevo_correo
        session.commit()
        return proveedor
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
        session.delete(proveedor)
        session.commit()
        return True
    else:
        return False

def imprimir_lista_proveedores():
    proveedores = listar_proveedores()
    for pr in proveedores:
        print(f"ID: {pr.id}, Nombre: {pr.nombre}, Correo: {pr.correo_electronico}") 

def proveedor_prueba():
        proveedor_prueba = crear_proveedor("Proveedor Demo", "demo@example.com")
        print(f"Proveedor creado correctamente. ID: {proveedor_prueba.id}, Nombre: {proveedor_prueba.nombre}, Correo: {proveedor_prueba.correo_electronico} ")
        print("Lista de proveedores después de crear el nuevo proveedor:")
        imprimir_lista_proveedores()
        proveedor_prueba = obtener_proveedor_por_id(proveedor_prueba.id)
        print(f"Proveedor encontrado por ID: {proveedor_prueba.id}, {proveedor_prueba.nombre}, {proveedor_prueba.correo_electronico}")  
        proveedor_prueba = obtener_proveedor_por_nombre("Proveedor Demo")
        print(f"Proveedor encontrado por nombre: {proveedor_prueba.id}, {proveedor_prueba.nombre}, {proveedor_prueba.correo_electronico}")  
        proveedor_prueba = obtener_proveedor_por_correo("demo@example.com")
        print(f"Proveedor encontrado por correo: {proveedor_prueba.id}, {proveedor_prueba.nombre}, {proveedor_prueba.correo_electronico}")

        if proveedor_prueba:
            print(f"Proveedor encontrado: {proveedor_prueba.id}, {proveedor_prueba.nombre}, {proveedor_prueba.correo_electronico}")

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
    
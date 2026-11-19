from sqlalchemy import func

from consistencia.database import session
from consistencia.models import Cliente, Venta

# ---------------------------------------------------------------------------
# CRUD Cliente
# ---------------------------------------------------------------------------

def crear_cliente(nombre, telefono="", whatsapp="", correo_electronico=""):
    nuevo = Cliente(
        nombre=nombre,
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

def listar_clientes():
    return session.query(Cliente).order_by(Cliente.nombre.asc(), Cliente.id.asc()).all()

def obtener_cliente_por_id(id):
    return session.get(Cliente, id)

def obtener_cliente_por_nombre(nombre):
    return session.query(Cliente).filter_by(nombre=nombre).first()

def obtener_cliente_por_correo(correo):
    return (
        session.query(Cliente)
        .filter(func.lower(Cliente.correo_electronico) == correo.casefold())
        .first()
    )

def editar_cliente(
    id,
    nuevo_nombre=None,
    nuevo_telefono=None,
    nuevo_whatsapp=None,
    nuevo_correo_electronico=None,
):
    cliente = session.get(Cliente, id)
    if cliente:
        if nuevo_nombre is not None:
            cliente.nombre = nuevo_nombre
        if nuevo_telefono is not None:
            cliente.telefono = nuevo_telefono
        if nuevo_whatsapp is not None:
            cliente.whatsapp = nuevo_whatsapp
        if nuevo_correo_electronico is not None:
            cliente.correo_electronico = nuevo_correo_electronico
        try:
            session.commit()
            return cliente
        except Exception:
            session.rollback()
            raise
    else:
        return None

def eliminar_cliente(id):
    cliente = session.get(Cliente, id)
    if cliente:
        if session.query(Venta.id).filter_by(cliente_id=id).first():
            raise ValueError("No se puede eliminar un cliente con ventas registradas.")
        try:
            session.delete(cliente)
            session.commit()
            return True
        except Exception:
            session.rollback()
            raise
    else:
        return False

def imprimir_lista_clientes():
    clientes = listar_clientes()
    for cl in clientes:
        print(f"ID: {cl.id}, Nombre: {cl.nombre}, Teléfono: {cl.telefono}, WhatsApp: {cl.whatsapp}")

def cliente_prueba():
    cliente = crear_cliente("Cliente Demo", "555-0100", "555-0100")
    print(f"Cliente creado: ID={cliente.id}, Nombre={cliente.nombre}, Teléfono={cliente.telefono}, WhatsApp={cliente.whatsapp}")

    print("Lista de clientes después de crear:")
    imprimir_lista_clientes()

    cliente = obtener_cliente_por_id(cliente.id)
    print(f"Cliente encontrado por ID: {cliente.id}, {cliente.nombre}, {cliente.telefono}, {cliente.whatsapp}")

    editar_cliente(cliente.id, nuevo_nombre="Cliente Demo Editado", nuevo_telefono="555-0101")
    print("Cliente editado correctamente.")

    if eliminar_cliente(cliente.id):
        print("Cliente eliminado correctamente.")
    else:
        print("No se pudo eliminar el cliente.")

    print("Lista de clientes después de prueba:")
    imprimir_lista_clientes()

if __name__ == "__main__":
    
    cliente_prueba()
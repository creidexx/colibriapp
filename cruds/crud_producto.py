from consistencia.database import session
from consistencia.models import CompraDetalle, Entrada, Producto, Proveedor, VentaDetalle

# ----------------------------------------------------------------------------------------------------
#  CRUD Productos
# ----------------------------------------------------------------------------------------------------

def crear_producto(nombre, precio_venta, proveedor_id):
    if session.get(Proveedor, proveedor_id) is None:
        raise ValueError("El proveedor seleccionado no existe.")
    nuevo = Producto(
        nombre=nombre,
        precio_venta=precio_venta,
        proveedor_id=proveedor_id  # obligatorio
    )
    session.add(nuevo)
    session.commit()
    return nuevo

def listar_productos():
    return session.query(Producto).all()

def obtener_producto_por_id(id):
    return session.query(Producto).get(id)

def obtener_producto_por_nombre(nombre):
    return session.query(Producto).filter_by(nombre=nombre).first()

def obtener_productos_por_proveedor(proveedor_id):
    return session.query(Producto).filter_by(proveedor_id=proveedor_id).all()

def editar_producto(id, nuevo_nombre=None, nuevo_precio_venta=None, nuevo_proveedor_id=None):
    producto = session.query(Producto).get(id)
    if producto:
        if nuevo_proveedor_id is not None and session.get(Proveedor, nuevo_proveedor_id) is None:
            raise ValueError("El proveedor seleccionado no existe.")
        if nuevo_nombre:
            producto.nombre = nuevo_nombre
        if nuevo_precio_venta is not None:
            producto.precio_venta = nuevo_precio_venta
        if nuevo_proveedor_id is not None:
            producto.proveedor_id = nuevo_proveedor_id
        session.commit()
        return producto
    else:
        return None

def eliminar_producto(id):
    producto = session.query(Producto).get(id)
    if producto:
        tiene_historial = any((
            session.query(Entrada.id).filter_by(producto_id=id).first(),
            session.query(CompraDetalle.id).filter_by(producto_id=id).first(),
            session.query(VentaDetalle.id).filter_by(producto_id=id).first(),
        ))
        if tiene_historial:
            raise ValueError("No se puede eliminar un producto con movimientos de inventario o ventas.")
        session.delete(producto)
        session.commit()
        print(f"Producto con ID {id} eliminado correctamente.")
        return True
    else:
        return False

def imprimir_lista_productos():
    productos = listar_productos()
    for pr in productos:
        print(f"ID: {pr.id}, Nombre: {pr.nombre}, Precio venta: {pr.precio_venta}, Proveedor ID: {pr.proveedor_id}")

def producto_prueba():
    producto = crear_producto("Producto Demo", 1000, 1)  # proveedor con ID=1 debe existir
    print(f"Producto creado: ID={producto.id}, Nombre={producto.nombre}, Precio venta={producto.precio_venta}, Proveedor ID={producto.proveedor_id}")
    
    producto = obtener_producto_por_id(producto.id)
    print(f"Producto encontrado por ID: {producto.id}, {producto.nombre}, {producto.precio_venta}, {producto.proveedor_id}")
    
    producto = obtener_producto_por_nombre("Producto Demo")
    print(f"Producto encontrado por nombre: {producto.id}, {producto.nombre}, {producto.precio_venta}, {producto.proveedor_id}")
    
    productos = obtener_productos_por_proveedor(1)
    print("Productos encontrados por proveedor ID 1:")
    for pr in productos:
        print(f"ID={pr.id}, Nombre={pr.nombre}, Precio={pr.precio_venta}, Proveedor={pr.proveedor_id}")

    print("Lista de productos después de crear:")
    imprimir_lista_productos()

    producto = obtener_producto_por_id(producto.id)
    print(f"Producto encontrado por ID: {producto.id}, {producto.nombre}, {producto.precio_venta}, {producto.proveedor_id}")
    
    editar_producto(producto.id, nuevo_nombre="Producto Demo Editado", nuevo_precio_venta=1500, nuevo_proveedor_id=1)
    print("Producto editado correctamente.")

    delete_producto_id = producto.id
    if eliminar_producto(delete_producto_id):
        print("Producto eliminado correctamente.")  
    else:        print("No se pudo eliminar el producto.")
    

    print("Lista de productos después de prueba:")
    imprimir_lista_productos()

if __name__ == "__main__":
    
    producto_prueba()
from consistencia.database import session
from consistencia.models import (
    Categoria,
    CompraDetalle,
    MovimientoInventario,
    Producto,
    Proveedor,
    VentaDetalle,
)

# ----------------------------------------------------------------------------------------------------
#  CRUD Productos
# ----------------------------------------------------------------------------------------------------

def crear_producto(
    nombre,
    precio_venta,
    proveedor_id,
    marca=None,
    costo_actual=None,
    categoria_id=None,
    atributos_json=None,
    db_session=None,
):
    db = db_session or session
    if db.get(Proveedor, proveedor_id) is None:
        raise ValueError("El proveedor seleccionado no existe.")
    if categoria_id is not None and db.get(Categoria, categoria_id) is None:
        raise ValueError("La categoría seleccionada no existe.")
    if atributos_json is not None and not isinstance(atributos_json, dict):
        raise ValueError("Los atributos del producto deben ser un diccionario.")

    nuevo = Producto(
        nombre=nombre,
        precio_venta=precio_venta,
        proveedor_id=proveedor_id,
        marca=marca,
        costo_actual=costo_actual,
        categoria_id=categoria_id,
        atributos_json=atributos_json if atributos_json is not None else {},
    )
    try:
        db.add(nuevo)
        db.commit()
        return nuevo
    except Exception:
        db.rollback()
        raise

def listar_productos(db_session=None):
    db = db_session or session
    return db.query(Producto).all()

def obtener_producto_por_id(id, db_session=None):
    db = db_session or session
    return db.get(Producto, id)

def obtener_producto_por_nombre(nombre, db_session=None):
    db = db_session or session
    return db.query(Producto).filter_by(nombre=nombre).first()

def obtener_productos_por_proveedor(proveedor_id, db_session=None):
    db = db_session or session
    return db.query(Producto).filter_by(proveedor_id=proveedor_id).all()

def editar_producto(
    id,
    nuevo_nombre=None,
    nuevo_precio_venta=None,
    nuevo_proveedor_id=None,
    nueva_marca=None,
    nuevo_costo_actual=None,
    nueva_categoria_id=None,
    nuevos_atributos_json=None,
    db_session=None,
):
    db = db_session or session
    producto = db.get(Producto, id)
    if producto is None:
        return None
    if (
        nuevo_proveedor_id is not None
        and db.get(Proveedor, nuevo_proveedor_id) is None
    ):
        raise ValueError("El proveedor seleccionado no existe.")
    if (
        nueva_categoria_id is not None
        and db.get(Categoria, nueva_categoria_id) is None
    ):
        raise ValueError("La categoría seleccionada no existe.")
    if (
        nuevos_atributos_json is not None
        and not isinstance(nuevos_atributos_json, dict)
    ):
        raise ValueError("Los atributos del producto deben ser un diccionario.")

    try:
        if nuevo_nombre:
            producto.nombre = nuevo_nombre
        if nuevo_precio_venta is not None:
            producto.precio_venta = nuevo_precio_venta
        if nuevo_proveedor_id is not None:
            producto.proveedor_id = nuevo_proveedor_id
        if nueva_marca is not None:
            producto.marca = nueva_marca
        if nuevo_costo_actual is not None:
            producto.costo_actual = nuevo_costo_actual
        if nueva_categoria_id is not None:
            producto.categoria_id = nueva_categoria_id
        if nuevos_atributos_json is not None:
            producto.atributos_json = nuevos_atributos_json
        db.commit()
        return producto
    except Exception:
        db.rollback()
        raise

def eliminar_producto(id, db_session=None):
    db = db_session or session
    producto = db.get(Producto, id)
    if producto:
        tiene_historial = any((
            db.query(MovimientoInventario.id).filter_by(producto_id=id).first(),
            db.query(CompraDetalle.id).filter_by(producto_id=id).first(),
            db.query(VentaDetalle.id).filter_by(producto_id=id).first(),
        ))
        if tiene_historial:
            raise ValueError("No se puede eliminar un producto con movimientos de inventario o ventas.")
        db.delete(producto)
        db.commit()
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
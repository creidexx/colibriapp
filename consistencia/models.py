from sqlalchemy import (
    Column, Integer, String, Float, ForeignKey, DateTime
)
from sqlalchemy.orm import DeclarativeBase, relationship
import datetime


class Base(DeclarativeBase):
    pass


# Catálogo de productos
class Producto(Base):
    __tablename__ = "productos"
    id = Column(Integer, primary_key=True)
    nombre = Column(String, nullable=False)
    precio_venta = Column(Float, nullable=False)
    proveedor_id = Column(Integer, ForeignKey("proveedores.id"), nullable=False)  

    # Relaciones
    proveedor = relationship("Proveedor", back_populates="productos")
    entradas = relationship("Entrada", back_populates="producto")
    ventas_detalle = relationship("VentaDetalle", back_populates="producto")
    compras_detalle = relationship("CompraDetalle", back_populates="producto")

# Entradas de inventario (lotes)
class Entrada(Base):
    __tablename__ = "entradas"
    id = Column(Integer, primary_key=True)
    producto_id = Column(Integer, ForeignKey("productos.id"), nullable=False)
    cantidad_ingresada = Column(Integer, nullable=False)
    cantidad_restante = Column(Integer, nullable=False)
    fecha = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))
    tipo = Column(String, nullable=False, default="compra")
    motivo = Column(String, nullable=True)
    producto = relationship("Producto", back_populates="entradas")

# Clientes
class Cliente(Base):
    __tablename__ = "clientes"
    id = Column(Integer, primary_key=True)
    nombre = Column(String, nullable=False)
    telefono = Column(String, nullable=True)
    whatsapp = Column(String, nullable=True)
    correo_electronico = Column(String, nullable=True, default="")
    ventas = relationship("Venta", back_populates="cliente")

# Proveedores
class Proveedor(Base):
    __tablename__ = "proveedores"
    id = Column(Integer, primary_key=True)
    nombre = Column(String, nullable=False)
    asesor_nombre = Column(String, nullable=True)
    telefono = Column(String, nullable=True)
    whatsapp = Column(String, nullable=True)
    correo_electronico = Column(String, nullable=True, default="")

    compras = relationship("Compra", back_populates="proveedor")
    productos = relationship("Producto", back_populates="proveedor")

# Compras (cabecera)
class Compra(Base):
    __tablename__ = "compras"
    id = Column(Integer, primary_key=True)
    proveedor_id = Column(Integer, ForeignKey("proveedores.id"), nullable=False)
    fecha = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))
    total = Column(Float, default=0.0)

    proveedor = relationship("Proveedor", back_populates="compras")
    detalles = relationship("CompraDetalle", back_populates="compra")

# Detalle de compras (líneas de producto)
class CompraDetalle(Base):
    __tablename__ = "compra_detalles"
    id = Column(Integer, primary_key=True)
    compra_id = Column(Integer, ForeignKey("compras.id"), nullable=False)
    producto_id = Column(Integer, ForeignKey("productos.id"), nullable=False)
    cantidad = Column(Integer, nullable=False)
    costo_unitario = Column(Float, nullable=False)
    subtotal = Column(Float, nullable=False)

    compra = relationship("Compra", back_populates="detalles")
    producto = relationship("Producto", back_populates="compras_detalle")

# Ventas (cabecera)
class Venta(Base):
    __tablename__ = "ventas"
    id = Column(Integer, primary_key=True)
    cliente_id = Column(Integer, ForeignKey("clientes.id"))
    fecha = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))
    total = Column(Float, default=0.0)

    cliente = relationship("Cliente", back_populates="ventas")
    detalles = relationship("VentaDetalle", back_populates="venta")

# Detalle de ventas (líneas de producto)
class VentaDetalle(Base):
    __tablename__ = "venta_detalles"
    id = Column(Integer, primary_key=True)
    venta_id = Column(Integer, ForeignKey("ventas.id"), nullable=False)
    producto_id = Column(Integer, ForeignKey("productos.id"), nullable=False)
    cantidad_vendida = Column(Integer, nullable=False)
    precio_unitario = Column(Float, nullable=False)
    subtotal = Column(Float, nullable=False)

    venta = relationship("Venta", back_populates="detalles")
    producto = relationship("Producto", back_populates="ventas_detalle")

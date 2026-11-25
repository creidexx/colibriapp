from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, relationship
import datetime


class Base(DeclarativeBase):
    pass


class Categoria(Base):
    __tablename__ = "categorias"
    id = Column(Integer, primary_key=True)
    nombre = Column(String, nullable=False, unique=True)

    atributos = relationship("AtributoConfig", back_populates="categoria", cascade="all, delete-orphan")
    productos = relationship("Producto", back_populates="categoria")


class AtributoConfig(Base):
    __tablename__ = "atributos_config"
    id = Column(Integer, primary_key=True)
    categoria_id = Column(Integer, ForeignKey("categorias.id"), nullable=False)
    nombre_atributo = Column(String, nullable=False)
    etiqueta_amigable = Column(String, nullable=False)
    tipo_dato = Column(String, nullable=False, default="texto")
    opciones_json = Column(JSON, nullable=True)

    categoria = relationship("Categoria", back_populates="atributos")


# Catálogo de productos
class Producto(Base):
    __tablename__ = "productos"
    id = Column(Integer, primary_key=True)
    nombre = Column(String, nullable=False)
    marca = Column(String, nullable=True)
    precio_venta = Column(Float, nullable=False, default=0.0)
    costo_actual = Column(Float, nullable=True)
    stock_actual = Column(Integer, nullable=False, default=0, server_default="0")
    proveedor_id = Column(Integer, ForeignKey("proveedores.id"), nullable=False)  
    categoria_id = Column(Integer, ForeignKey("categorias.id"), nullable=True)
    atributos_json = Column(JSON, nullable=False, default=dict)

    # Relaciones
    proveedor = relationship("Proveedor", back_populates="productos")
    categoria = relationship("Categoria", back_populates="productos")
    movimientos_inventario = relationship(
        "MovimientoInventario", back_populates="producto"
    )
    ventas_detalle = relationship("VentaDetalle", back_populates="producto")
    compras_detalle = relationship("CompraDetalle", back_populates="producto")


class MovimientoInventario(Base):
    __tablename__ = "movimientos_inventario"
    __table_args__ = (
        UniqueConstraint("referencia_origen", name="uq_movimientos_referencia_origen"),
    )

    id = Column(Integer, primary_key=True)
    producto_id = Column(Integer, ForeignKey("productos.id"), nullable=False)
    tipo = Column(String, nullable=False)
    cantidad = Column(Integer, nullable=False)
    costo_unitario = Column(Float, nullable=True)
    stock_anterior = Column(Integer, nullable=False)
    stock_nuevo = Column(Integer, nullable=False)
    referencia_origen = Column(String, nullable=True)
    motivo = Column(Text, nullable=True)
    fecha = Column(
        DateTime,
        nullable=False,
        default=lambda: datetime.datetime.now(datetime.timezone.utc),
    )
    producto = relationship("Producto", back_populates="movimientos_inventario")

# Clientes
class Cliente(Base):
    __tablename__ = "clientes"
    id = Column(Integer, primary_key=True)
    nombre = Column(String, nullable=False)
    telefono = Column(String, nullable=False)
    ventas = relationship("Venta", back_populates="cliente")

# Proveedores
class Proveedor(Base):
    __tablename__ = "proveedores"
    id = Column(Integer, primary_key=True)
    nombre = Column(String, nullable=False)
    detalle_empresa = Column(Text, nullable=True)

    compras = relationship("Compra", back_populates="proveedor")
    productos = relationship("Producto", back_populates="proveedor")
    asesores = relationship("Asesor", back_populates="proveedor")


class Asesor(Base):
    __tablename__ = "asesores"
    id = Column(Integer, primary_key=True)
    id_proveedor = Column(Integer, ForeignKey("proveedores.id"), nullable=False)
    nombre = Column(String, nullable=False)
    telefono = Column(String, nullable=False)
    cargo_o_zona = Column(String, nullable=True)
    notas = Column(Text, nullable=True)
    activo = Column(Boolean, nullable=False, default=True, server_default="1")

    proveedor = relationship("Proveedor", back_populates="asesores")

# Compras (cabecera)
class Compra(Base):
    __tablename__ = "compras"
    id = Column(Integer, primary_key=True)
    proveedor_id = Column(
        "id_proveedor", Integer, ForeignKey("proveedores.id"), nullable=True
    )
    proveedor_nombre = Column(String, nullable=True)
    fecha = Column(
        DateTime,
        nullable=False,
        default=lambda: datetime.datetime.now(datetime.timezone.utc),
    )
    referencia_campana = Column(String, nullable=True)
    observaciones = Column(Text, nullable=True)
    total_pagado = Column(Float, nullable=False, default=0.0)

    proveedor = relationship("Proveedor", back_populates="compras")
    detalles = relationship("CompraDetalle", back_populates="compra")

# Detalle de compras (líneas de producto)
class CompraDetalle(Base):
    __tablename__ = "detalle_compras"
    id = Column(Integer, primary_key=True)
    compra_id = Column("id_compra", Integer, ForeignKey("compras.id"), nullable=False)
    producto_id = Column("id_producto", Integer, ForeignKey("productos.id"), nullable=False)
    codigo_campana_proveedor = Column(String, nullable=True)
    cantidad = Column("cantidad_comprada", Integer, nullable=False)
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
    anulada = Column(Boolean, nullable=False, default=False, server_default="0")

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

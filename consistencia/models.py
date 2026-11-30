from datetime import datetime
import json

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship
from sqlalchemy.types import TypeDecorator

from consistencia.database import Base


class JSONEncodedDict(TypeDecorator):
    """Serializa y deserializa diccionarios/listas JSON de forma segura en SQLite."""

    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return "{}"
        if isinstance(value, str):
            return value
        return json.dumps(value, ensure_ascii=False)

    def process_result_value(self, value, dialect):
        if not value:
            return {}
        if isinstance(value, (dict, list)):
            return value
        return json.loads(value)


# ---------------------------------------------------------------------------
# 1. CATÁLOGO DINÁMICO Y PRODUCTOS (STOCK UNIFICADO SIN LOTES)
# ---------------------------------------------------------------------------


class Categoria(Base):
    __tablename__ = "categorias"

    id = Column(Integer, primary_key=True, autoincrement=True)
    nombre = Column(String(100), nullable=False, unique=True)
    descripcion = Column(Text, nullable=True)

    atributos_config = relationship(
        "AtributoConfig",
        back_populates="categoria",
        cascade="all, delete-orphan",
    )
    productos = relationship("Producto", back_populates="categoria")


class AtributoConfig(Base):
    __tablename__ = "atributos_config"

    id = Column(Integer, primary_key=True, autoincrement=True)
    categoria_id = Column(
        Integer,
        ForeignKey("categorias.id", ondelete="CASCADE"),
        nullable=False,
    )
    nombre_atributo = Column(String(50), nullable=False)
    etiqueta_amigable = Column(String(100), nullable=False)
    tipo_dato = Column(String(30), nullable=False, default="texto")
    opciones_json = Column(JSONEncodedDict, nullable=True)

    categoria = relationship("Categoria", back_populates="atributos_config")


class Producto(Base):
    __tablename__ = "productos"

    id = Column(Integer, primary_key=True, autoincrement=True)
    categoria_id = Column(Integer, ForeignKey("categorias.id"), nullable=True)
    nombre = Column(String(150), nullable=False)
    marca = Column(String(100), nullable=True)
    codigo_barras = Column(String(80), nullable=True)
    costo_actual = Column(Float, nullable=True)
    precio_venta = Column(Float, nullable=False, default=0.0)
    stock_actual = Column(Integer, nullable=False, default=0)
    stock_minimo = Column(Integer, nullable=False, default=1)
    atributos_json = Column(JSONEncodedDict, nullable=False, default=dict)
    activo = Column(Boolean, nullable=False, default=True)

    categoria = relationship("Categoria", back_populates="productos")
    detalles_compra = relationship("DetalleCompra", back_populates="producto")
    detalles_venta = relationship("DetalleVenta", back_populates="producto")
    movimientos = relationship("MovimientoInventario", back_populates="producto")


# ---------------------------------------------------------------------------
# 2. PROVEEDORES, ASESORES Y COMPRAS RÁPIDAS (SIN LOTES)
# ---------------------------------------------------------------------------


class Proveedor(Base):
    __tablename__ = "proveedores"

    id = Column(Integer, primary_key=True, autoincrement=True)
    nombre = Column(String(150), nullable=False)
    detalle_empresa = Column(Text, nullable=True)

    asesores = relationship(
        "Asesor",
        back_populates="proveedor",
        cascade="all, delete-orphan",
    )
    compras = relationship("Compra", back_populates="proveedor")


class Asesor(Base):
    __tablename__ = "asesores"

    id = Column(Integer, primary_key=True, autoincrement=True)
    id_proveedor = Column(
        Integer,
        ForeignKey("proveedores.id", ondelete="CASCADE"),
        nullable=False,
    )
    nombre = Column(String(150), nullable=False)
    telefono = Column(String(50), nullable=False)
    cargo_o_zona = Column(String(100), nullable=True)
    notas = Column(Text, nullable=True)
    activo = Column(Boolean, nullable=False, default=True)

    proveedor = relationship("Proveedor", back_populates="asesores")


class Compra(Base):
    __tablename__ = "compras"

    id = Column(Integer, primary_key=True, autoincrement=True)
    fecha = Column(DateTime, nullable=False, default=datetime.now)
    id_proveedor = Column(Integer, ForeignKey("proveedores.id"), nullable=True)
    proveedor_nombre = Column(String(150), nullable=False)
    referencia_campana = Column(String(100), nullable=True)
    total_pagado = Column(Float, nullable=False, default=0.0)
    observaciones = Column(Text, nullable=True)

    proveedor = relationship("Proveedor", back_populates="compras")
    detalles = relationship(
        "DetalleCompra",
        back_populates="compra",
        cascade="all, delete-orphan",
    )


class DetalleCompra(Base):
    __tablename__ = "detalle_compras"

    id = Column(Integer, primary_key=True, autoincrement=True)
    id_compra = Column(
        Integer,
        ForeignKey("compras.id", ondelete="CASCADE"),
        nullable=False,
    )
    id_producto = Column(Integer, ForeignKey("productos.id"), nullable=False)
    codigo_campana_proveedor = Column(String(80), nullable=True)
    cantidad_comprada = Column(Integer, nullable=False)
    costo_unitario = Column(Float, nullable=False)
    subtotal = Column(Float, nullable=False)

    compra = relationship("Compra", back_populates="detalles")
    producto = relationship("Producto", back_populates="detalles_compra")


# ---------------------------------------------------------------------------
# 3. CLIENTES, VENTAS (POS) Y KARDEX UNIFICADO
# ---------------------------------------------------------------------------


class Cliente(Base):
    __tablename__ = "clientes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    nombre = Column(String(150), nullable=False)
    telefono = Column(String(50), nullable=False)

    ventas = relationship("Venta", back_populates="cliente")


class Venta(Base):
    __tablename__ = "ventas"

    id = Column(Integer, primary_key=True, autoincrement=True)
    fecha = Column(DateTime, nullable=False, default=datetime.now)
    cliente_id = Column(Integer, ForeignKey("clientes.id"), nullable=True)
    metodo_pago = Column(String(50), nullable=False, default="Efectivo")
    total = Column(Float, nullable=False, default=0.0)
    anulada = Column(Boolean, nullable=False, default=False)
    estado = Column(String(20), nullable=False, default="COMPLETADA")

    cliente = relationship("Cliente", back_populates="ventas")
    detalles = relationship(
        "DetalleVenta",
        back_populates="venta",
        cascade="all, delete-orphan",
    )


class DetalleVenta(Base):
    __tablename__ = "detalle_ventas"

    id = Column(Integer, primary_key=True, autoincrement=True)
    venta_id = Column(
        Integer,
        ForeignKey("ventas.id", ondelete="CASCADE"),
        nullable=False,
    )
    producto_id = Column(Integer, ForeignKey("productos.id"), nullable=False)
    cantidad_vendida = Column(Integer, nullable=False)
    precio_unitario = Column(Float, nullable=False)
    costo_unitario_referencia = Column(Float, nullable=False, default=0.0)
    subtotal = Column(Float, nullable=False)

    venta = relationship("Venta", back_populates="detalles")
    producto = relationship("Producto", back_populates="detalles_venta")


class MovimientoInventario(Base):
    __tablename__ = "movimientos_inventario"

    id = Column(Integer, primary_key=True, autoincrement=True)
    producto_id = Column(Integer, ForeignKey("productos.id"), nullable=False)
    tipo = Column(String(30), nullable=False)
    cantidad = Column(Integer, nullable=False)
    costo_unitario = Column(Float, nullable=True)
    motivo = Column(Text, nullable=True)
    stock_anterior = Column(Integer, nullable=False)
    stock_nuevo = Column(Integer, nullable=False)
    referencia_origen = Column(String(120), nullable=True)
    id_detalle_compra = Column(
        Integer,
        ForeignKey("detalle_compras.id"),
        nullable=True,
    )
    id_detalle_venta = Column(
        Integer,
        ForeignKey("detalle_ventas.id"),
        nullable=True,
    )
    fecha = Column(DateTime, nullable=False, default=datetime.now)

    producto = relationship("Producto", back_populates="movimientos")
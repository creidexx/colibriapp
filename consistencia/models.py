from datetime import datetime
import json

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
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

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    descripcion: Mapped[str | None] = mapped_column(Text, nullable=True)

    atributos_config: Mapped[list["AtributoConfig"]] = relationship(
        "AtributoConfig",
        back_populates="categoria",
        cascade="all, delete-orphan",
    )
    productos: Mapped[list["Producto"]] = relationship(
        "Producto",
        back_populates="categoria",
    )

class AtributoConfig(Base):
    __tablename__ = "atributos_config"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    categoria_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("categorias.id", ondelete="CASCADE"),
        nullable=False,
    )
    nombre_atributo: Mapped[str] = mapped_column(String(50), nullable=False)
    etiqueta_amigable: Mapped[str] = mapped_column(String(100), nullable=False)
    tipo_dato: Mapped[str] = mapped_column(String(30), nullable=False, default="texto")
    opciones_json: Mapped[list[str] | dict | None] = mapped_column(
        JSONEncodedDict, nullable=True
    )

    categoria = relationship("Categoria", back_populates="atributos_config")


class Producto(Base):
    __tablename__ = "productos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    categoria_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("categorias.id"), nullable=True)
    nombre: Mapped[str] = mapped_column(String(150), nullable=False)
    marca: Mapped[str | None] = mapped_column(String(100), nullable=True)
    codigo_barras: Mapped[str | None] = mapped_column(String(80), nullable=True)
    costo_actual: Mapped[float | None] = mapped_column(Float, nullable=True)
    precio_venta: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    stock_actual: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    stock_minimo: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    atributos_json: Mapped[dict] = mapped_column(JSONEncodedDict, nullable=False, default=dict)
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    categoria = relationship("Categoria", back_populates="productos")
    detalles_compra = relationship("DetalleCompra", back_populates="producto")
    detalles_venta = relationship("DetalleVenta", back_populates="producto")
    movimientos = relationship("MovimientoInventario", back_populates="producto")


# ---------------------------------------------------------------------------
# 2. PROVEEDORES, ASESORES Y COMPRAS RÁPIDAS (SIN LOTES)
# ---------------------------------------------------------------------------


class Proveedor(Base):
    __tablename__ = "proveedores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(String(150), nullable=False)
    detalle_empresa: Mapped[str | None] = mapped_column(Text, nullable=True)

    asesores = relationship(
        "Asesor",
        back_populates="proveedor",
        cascade="all, delete-orphan",
    )
    compras = relationship("Compra", back_populates="proveedor")


class Asesor(Base):
    __tablename__ = "asesores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_proveedor: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("proveedores.id", ondelete="CASCADE"),
        nullable=False,
    )
    nombre: Mapped[str] = mapped_column(String(150), nullable=False)
    telefono: Mapped[str] = mapped_column(String(50), nullable=False)
    cargo_o_zona: Mapped[str | None] = mapped_column(String(100), nullable=True)
    notas: Mapped[str | None] = mapped_column(Text, nullable=True)
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    proveedor = relationship("Proveedor", back_populates="asesores")


class Compra(Base):
    __tablename__ = "compras"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    fecha: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.now)
    id_proveedor: Mapped[int | None] = mapped_column(Integer, ForeignKey("proveedores.id"), nullable=True)
    proveedor_nombre: Mapped[str] = mapped_column(String(150), nullable=False)
    referencia_campana: Mapped[str | None] = mapped_column(String(100), nullable=True)
    total_pagado: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    observaciones: Mapped[str | None] = mapped_column(Text, nullable=True)

    proveedor = relationship("Proveedor", back_populates="compras")
    detalles = relationship(
        "DetalleCompra",
        back_populates="compra",
        cascade="all, delete-orphan",
    )


class DetalleCompra(Base):
    __tablename__ = "detalle_compras"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_compra: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("compras.id", ondelete="CASCADE"),
        nullable=False,
    )
    id_producto: Mapped[int] = mapped_column(Integer, ForeignKey("productos.id"), nullable=False)
    codigo_campana_proveedor: Mapped[str | None] = mapped_column(String(80), nullable=True)
    cantidad_comprada: Mapped[int] = mapped_column(Integer, nullable=False)
    costo_unitario: Mapped[float] = mapped_column(Float, nullable=False)
    subtotal: Mapped[float] = mapped_column(Float, nullable=False)

    compra = relationship("Compra", back_populates="detalles")
    producto = relationship("Producto", back_populates="detalles_compra")


# ---------------------------------------------------------------------------
# 3. CLIENTES, VENTAS (POS) Y KARDEX UNIFICADO
# ---------------------------------------------------------------------------


class Cliente(Base):
    __tablename__ = "clientes"
    __table_args__ = (
        Index(
            "uq_clientes_nombre_normalizado",
            text("lower(trim(nombre))"),
            unique=True,
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(String(150), nullable=False)
    telefono: Mapped[str] = mapped_column(String(50), nullable=False)

    ventas = relationship("Venta", back_populates="cliente")


class Venta(Base):
    __tablename__ = "ventas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    fecha: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.now)
    cliente_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("clientes.id"), nullable=True)
    metodo_pago: Mapped[str] = mapped_column(String(50), nullable=False, default="Efectivo")
    total: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    anulada: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    estado: Mapped[str] = mapped_column(String(20), nullable=False, default="COMPLETADA")

    cliente = relationship("Cliente", back_populates="ventas")
    detalles = relationship(
        "DetalleVenta",
        back_populates="venta",
        cascade="all, delete-orphan",
    )


class DetalleVenta(Base):
    __tablename__ = "detalle_ventas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    venta_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("ventas.id", ondelete="CASCADE"),
        nullable=False,
    )
    producto_id: Mapped[int] = mapped_column(Integer, ForeignKey("productos.id"), nullable=False)
    cantidad_vendida: Mapped[int] = mapped_column(Integer, nullable=False)
    precio_unitario: Mapped[float] = mapped_column(Float, nullable=False)
    costo_unitario_referencia: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    subtotal: Mapped[float] = mapped_column(Float, nullable=False)

    venta = relationship("Venta", back_populates="detalles")
    producto = relationship("Producto", back_populates="detalles_venta")


class MovimientoInventario(Base):
    __tablename__ = "movimientos_inventario"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    producto_id: Mapped[int] = mapped_column(Integer, ForeignKey("productos.id"), nullable=False)
    tipo: Mapped[str] = mapped_column(String(30), nullable=False)
    cantidad: Mapped[int] = mapped_column(Integer, nullable=False)
    costo_unitario: Mapped[float] = mapped_column(Float, nullable=True)
    motivo: Mapped[str] = mapped_column(Text, nullable=True)
    stock_anterior: Mapped[int] = mapped_column(Integer, nullable=False)
    stock_nuevo: Mapped[int] = mapped_column(Integer, nullable=False)
    referencia_origen: Mapped[str] = mapped_column(String(120), nullable=True)
    id_detalle_compra: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("detalle_compras.id"),
        nullable=True,
    )
    id_detalle_venta: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("detalle_ventas.id"),
        nullable=True,
    )
    fecha: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.now)

    producto = relationship("Producto", back_populates="movimientos")
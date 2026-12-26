"""Configura el motor, la sesión compartida y la inicialización del esquema."""

import os
from pathlib import Path
import sqlite3

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATABASE_URL = os.environ.get(
    "COLIBRIAPP_DATABASE_URL",
    "sqlite:///bd/mi_bd.db",
)


@event.listens_for(Engine, "connect")
def _activar_claves_foraneas_sqlite(dbapi_connection, _connection_record) -> None:
    """Activa validación de claves foráneas en cada conexión SQLite.

    Args:
        dbapi_connection: Conexión DB-API recién abierta.
        _connection_record: Registro SQLAlchemy de la conexión.

    Returns:
        None.
    """
    if not isinstance(dbapi_connection, sqlite3.Connection):
        return
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    finally:
        cursor.close()


connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)

class Base(DeclarativeBase):
    """Clase declarativa común para los modelos SQLAlchemy del proyecto."""

    pass


SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
session = SessionLocal()


def _asegurar_directorio_sqlite(url: str) -> None:
    """Crea el directorio padre de una base SQLite persistente si hace falta.

    Args:
        url: URL SQLite del motor; las bases en memoria y rutas sin directorio
            no requieren crear carpetas.

    Returns:
        None.

    Raises:
        OSError: Si no se puede crear el directorio requerido.
    """
    if url.startswith("sqlite:///") and url != "sqlite:///:memory:":
        ruta_archivo = url.replace("sqlite:///", "", 1)
        directorio = Path(ruta_archivo).parent
        if str(directorio) not in ("", "."):
            directorio.mkdir(parents=True, exist_ok=True)


def inicializar_base_datos(target_engine=None) -> None:
    """Registra los modelos y crea en el motor indicado las tablas que falten.

    Args:
        target_engine: Motor SQLAlchemy opcional, útil para inicializar una base
            aislada; si es ``None``, se utiliza el motor configurado del proyecto.

    Returns:
        None.

    Raises:
        OSError: Si no se puede preparar el directorio de la base SQLite
            configurada.
        SQLAlchemyError: Si SQLAlchemy no puede crear las tablas en el motor.

    Note:
        Crea índices faltantes en tablas existentes, pero no reconstruye tablas
        para incorporar restricciones CHECK nuevas a una base ya creada.
    """
    from consistencia import models  # noqa: F401

    eng = target_engine if target_engine is not None else engine
    if eng is engine:
        _asegurar_directorio_sqlite(DATABASE_URL)

    Base.metadata.create_all(eng)
    for tabla in Base.metadata.tables.values():
        for indice in tabla.indexes:
            indice.create(bind=eng, checkfirst=True)


init_db = inicializar_base_datos
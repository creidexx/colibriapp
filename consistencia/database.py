import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.environ.get(
    "COLIBRIAPP_DATABASE_URL",
    "sqlite:///bd/mi_bd.db",
)

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)

Base = declarative_base()
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
session = SessionLocal()


def _asegurar_directorio_sqlite(url: str) -> None:
    if url.startswith("sqlite:///") and url != "sqlite:///:memory:":
        ruta_archivo = url.replace("sqlite:///", "", 1)
        directorio = Path(ruta_archivo).parent
        if str(directorio) not in ("", "."):
            directorio.mkdir(parents=True, exist_ok=True)


def inicializar_base_datos(target_engine=None, run_migrations: bool = True) -> None:
    """Crea tablas faltantes y ejecuta migraciones idempotentes sin importaciones circulares."""
    from consistencia import models  # noqa: F401
    from consistencia.migrations import (
        migrate_catalog_columns,
        migrate_contact_columns,
        migrate_inventory_ledger,
        migrate_purchase_columns,
        migrate_sales_columns,
        migrate_stock_actual,
    )

    eng = target_engine if target_engine is not None else engine
    if eng is engine:
        _asegurar_directorio_sqlite(DATABASE_URL)

    Base.metadata.create_all(eng)

    if run_migrations:
        migrate_contact_columns(eng)
        migrate_catalog_columns(eng)
        migrate_purchase_columns(eng)
        migrate_sales_columns(eng)
        migrate_stock_actual(eng)
        migrate_inventory_ledger(eng)


init_db = inicializar_base_datos
import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from consistencia.migrations import (
    migrate_catalog_columns,
    migrate_client_telephone_not_null,
    migrate_contact_columns,
    migrate_inventory_ledger,
    migrate_purchase_columns,
    migrate_sales_columns,
    migrate_stock_actual,
)
from consistencia.models import Base


DATABASE_URL = os.environ.get(
    "COLIBRIAPP_DATABASE_URL",
    "sqlite:///bd/mi_bd.db",
)
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
session = SessionLocal()


def inicializar_base_datos():
    if DATABASE_URL == "sqlite:///bd/mi_bd.db":
        Path("bd").mkdir(exist_ok=True)
    Base.metadata.create_all(engine)
    migrate_contact_columns(engine)
    migrate_client_telephone_not_null(engine)
    migrate_catalog_columns(engine)
    migrate_purchase_columns(engine)
    migrate_stock_actual(engine)
    migrate_sales_columns(engine)
    migrate_inventory_ledger(engine)

from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from consistencia.migrations import (
    migrate_client_telephone_not_null,
    migrate_contact_columns,
    migrate_purchase_columns,
    migrate_stock_actual,
)
from consistencia.models import Base


Path("bd").mkdir(exist_ok=True)
engine = create_engine("sqlite:///bd/mi_bd.db")
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
Base.metadata.create_all(engine)
migrate_contact_columns(engine)
migrate_client_telephone_not_null(engine)
migrate_purchase_columns(engine)
migrate_stock_actual(engine)
session = SessionLocal()

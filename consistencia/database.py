from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from consistencia.migrations import migrate_contact_columns
from consistencia.models import Base


Path("bd").mkdir(exist_ok=True)
engine = create_engine("sqlite:///bd/mi_bd.db")
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
Base.metadata.create_all(engine)
migrate_contact_columns(engine)
session = SessionLocal()

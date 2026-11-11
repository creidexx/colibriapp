from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from consistencia.models import Base


Path("bd").mkdir(exist_ok=True)
engine = create_engine("sqlite:///bd/mi_bd.db")
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
session = SessionLocal()
Base.metadata.create_all(engine)

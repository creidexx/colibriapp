from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import os
from consistencia.models import Base

# Crear carpeta 'bd' si no existe
if not os.path.exists("bd"):
    os.makedirs("bd")

# Configurar conexión a SQLite dentro de la carpeta 'bd'
engine = create_engine("sqlite:///bd/mi_bd.db")

# Crear sesión
Session = sessionmaker(bind=engine)
session = Session()

# Crear tablas en la BD
Base.metadata.create_all(engine)

print("Base de datos creada en carpeta 'bd/mi_bd.db'")

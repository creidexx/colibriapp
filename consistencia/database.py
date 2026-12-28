"""Configura el motor, la sesión compartida y la inicialización del esquema."""

import os
from pathlib import Path
import sqlite3
import sys
import tempfile

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine, URL
from sqlalchemy.orm import DeclarativeBase, sessionmaker


def obtener_ruta_bd(
    app_name: str = "ColibriApp",
    db_filename: str = "mi_bd.db",
) -> Path:
    """Devuelve la ruta de base local del proyecto o persistente de la app instalada.

    Args:
        app_name: Nombre de la carpeta propia de la aplicación.
        db_filename: Nombre del archivo SQLite.

    Returns:
        Ruta bajo ``bd/`` del proyecto en desarrollo o bajo ``LOCALAPPDATA``
        cuando la aplicación está empaquetada.

    Raises:
        OSError: Si no se puede crear la carpeta de datos.
    """
    if not getattr(sys, "frozen", False):
        carpeta_bd = Path(__file__).resolve().parent.parent / "bd"
        carpeta_bd.mkdir(parents=True, exist_ok=True)
        return carpeta_bd / db_filename

    local_appdata = os.environ.get("LOCALAPPDATA")
    if local_appdata:
        base_dir = Path(local_appdata) / app_name
    else:
        base_dir = Path.home() / f".{app_name.lower()}"
    carpeta_bd = base_dir / "bd"
    carpeta_bd.mkdir(parents=True, exist_ok=True)
    return carpeta_bd / db_filename


def obtener_database_url(
    app_name: str = "ColibriApp",
    db_filename: str = "mi_bd.db",
) -> str:
    """Construye una URL SQLAlchemy SQLite desde la ruta de datos de escritorio.

    Args:
        app_name: Nombre de la carpeta propia de la aplicación.
        db_filename: Nombre del archivo SQLite.

    Returns:
        URL SQLite absoluta y válida para SQLAlchemy.
    """
    ruta_bd = obtener_ruta_bd(app_name=app_name, db_filename=db_filename)
    return URL.create("sqlite", database=str(ruta_bd)).render_as_string(
        hide_password=False
    )


_DATABASE_URL_CONFIGURADA = os.environ.get("COLIBRIAPP_DATABASE_URL")
DATABASE_URL = (
    _DATABASE_URL_CONFIGURADA
    if _DATABASE_URL_CONFIGURADA is not None
    else obtener_database_url()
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


def _rutas_bd_anteriores(db_filename: str = "mi_bd.db") -> list[Path]:
    """Busca ubicaciones relativas usadas por versiones anteriores.

    Args:
        db_filename: Nombre del archivo SQLite anterior.

    Returns:
        Rutas candidatas únicas, sin abrir ni modificar sus archivos.
    """
    candidatos = [
        Path.cwd() / "bd" / db_filename,
        Path(__file__).resolve().parent.parent / "bd" / db_filename,
    ]
    if getattr(sys, "frozen", False):
        candidatos.append(
            Path(sys.executable).resolve().parent / "bd" / db_filename
        )

    rutas_unicas: list[Path] = []
    vistas: set[Path] = set()
    for ruta in candidatos:
        normalizada = ruta.resolve()
        if normalizada not in vistas:
            vistas.add(normalizada)
            rutas_unicas.append(normalizada)
    return rutas_unicas


def _copiar_bd_anterior_si_necesario(
    ruta_destino: Path,
    rutas_origen: list[Path],
) -> None:
    """Copia con SQLite backup la primera base antigua si el destino no existe.

    Args:
        ruta_destino: Ruta nueva bajo AppData.
        rutas_origen: Ubicaciones candidatas de la base previa.

    Returns:
        None.

    Raises:
        OSError: Si falla la creación o sustitución del archivo temporal.
        sqlite3.Error: Si la base anterior no se puede leer o respaldar.
    """
    if ruta_destino.exists():
        return

    destino_resuelto = ruta_destino.resolve()
    origen = next(
        (
            ruta
            for ruta in rutas_origen
            if ruta.is_file() and ruta.resolve() != destino_resuelto
        ),
        None,
    )
    if origen is None:
        return

    ruta_destino.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporal_nombre = tempfile.mkstemp(
        prefix=f".{ruta_destino.stem}-",
        suffix=".db",
        dir=ruta_destino.parent,
    )
    os.close(descriptor)
    temporal = Path(temporal_nombre)
    try:
        conexion_origen = sqlite3.connect(origen)
        conexion_destino = sqlite3.connect(temporal)
        try:
            conexion_origen.backup(conexion_destino)
        finally:
            conexion_destino.close()
            conexion_origen.close()
        os.replace(temporal, ruta_destino)
    finally:
        if temporal.exists():
            temporal.unlink()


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
        En desarrollo utiliza ``bd/mi_bd.db`` dentro del proyecto; en la
        aplicación empaquetada utiliza AppData. Al inicializar la aplicación
        instalada, una base anterior en ``bd/`` puede copiarse una sola vez a
        AppData y el archivo original se conserva.
        ``create_all`` no migra tablas existentes ni añade índices o restricciones
        nuevas a ellas; esos cambios solo se aplican al crear tablas.
    """
    from consistencia import models  # noqa: F401

    eng = target_engine if target_engine is not None else engine
    if eng is engine:
        _asegurar_directorio_sqlite(DATABASE_URL)
        if _DATABASE_URL_CONFIGURADA is None and DATABASE_URL.startswith("sqlite"):
            database_path = eng.url.database
            if database_path is None:
                raise ValueError("La URL SQLite no define una ruta de archivo.")
            ruta_destino = Path(database_path)
            _copiar_bd_anterior_si_necesario(
                ruta_destino,
                _rutas_bd_anteriores(ruta_destino.name),
            )

    Base.metadata.create_all(eng)


init_db = inicializar_base_datos
from sqlalchemy.orm import Session

from consistencia.database import session
from services.categoria_services import (
    editar_atributo_config as srv_editar_atributo,
    editar_categoria as srv_editar_categoria,
    eliminar_atributo_config as srv_eliminar_atributo,
    eliminar_categoria as srv_eliminar_categoria,
    listar_atributos_config as srv_listar_atributos,
    listar_categorias as srv_listar_categorias,
    obtener_categoria as srv_obtener_categoria,
    registrar_atributo_config as srv_registrar_atributo,
    registrar_categoria as srv_registrar_categoria,
)


def _get_db(db_session: Session | None = None) -> Session:
    return db_session if db_session is not None else session


def _serializar_atributo(atributo) -> dict:
    return {
        "id": atributo.id,
        "categoria_id": atributo.categoria_id,
        "nombre_atributo": atributo.nombre_atributo,
        "etiqueta_amigable": atributo.etiqueta_amigable,
        "tipo_dato": atributo.tipo_dato,
        "opciones_json": list(atributo.opciones_json or [])
        if isinstance(atributo.opciones_json, list)
        else atributo.opciones_json,
    }


def _serializar_categoria(categoria, incluir_atributos: bool = True) -> dict:
    data = {
        "id": categoria.id,
        "nombre": categoria.nombre,
        "descripcion": categoria.descripcion,
    }
    if incluir_atributos:
        atributos = getattr(categoria, "atributos_config", []) or []
        data["atributos"] = [_serializar_atributo(a) for a in atributos]
    return data


class CategoriaController:
    @staticmethod
    def crear(
        nombre: str,
        descripcion: str | None = None,
        db_session: Session | None = None,
    ) -> dict:
        categoria = srv_registrar_categoria(
            nombre=nombre,
            descripcion=descripcion,
            db_session=_get_db(db_session),
        )
        return _serializar_categoria(categoria)

    @staticmethod
    def listar(db_session: Session | None = None) -> list[dict]:
        categorias = srv_listar_categorias(db_session=_get_db(db_session))
        return [_serializar_categoria(c) for c in categorias]

    @staticmethod
    def obtener(categoria_id: int, db_session: Session | None = None) -> dict | None:
        categoria = srv_obtener_categoria(categoria_id, db_session=_get_db(db_session))
        if categoria is None:
            return None
        return _serializar_categoria(categoria)

    @staticmethod
    def editar(
        categoria_id: int,
        nombre: str | None = None,
        descripcion: str | None = None,
        db_session: Session | None = None,
    ) -> dict:
        categoria = srv_editar_categoria(
            categoria_id=categoria_id,
            nombre=nombre,
            descripcion=descripcion,
            db_session=_get_db(db_session),
        )
        return _serializar_categoria(categoria)

    @staticmethod
    def eliminar(categoria_id: int, db_session: Session | None = None) -> bool:
        return srv_eliminar_categoria(categoria_id, db_session=_get_db(db_session))

    @staticmethod
    def crear_atributo(
        categoria_id: int,
        nombre_atributo: str,
        etiqueta_amigable: str,
        tipo_dato: str = "texto",
        opciones_json=None,
        db_session: Session | None = None,
    ) -> dict:
        atributo = srv_registrar_atributo(
            categoria_id=categoria_id,
            nombre_atributo=nombre_atributo,
            etiqueta_amigable=etiqueta_amigable,
            tipo_dato=tipo_dato,
            opciones_json=opciones_json,
            db_session=_get_db(db_session),
        )
        return _serializar_atributo(atributo)

    @staticmethod
    def listar_atributos(
        categoria_id: int | None = None,
        db_session: Session | None = None,
    ) -> list[dict]:
        atributos = srv_listar_atributos(
            categoria_id=categoria_id,
            db_session=_get_db(db_session),
        )
        return [_serializar_atributo(a) for a in atributos]

    @staticmethod
    def editar_atributo(
        atributo_id: int,
        nombre_atributo: str | None = None,
        etiqueta_amigable: str | None = None,
        tipo_dato: str | None = None,
        opciones_json=None,
        db_session: Session | None = None,
    ) -> dict:
        atributo = srv_editar_atributo(
            atributo_id=atributo_id,
            nombre_atributo=nombre_atributo,
            etiqueta_amigable=etiqueta_amigable,
            tipo_dato=tipo_dato,
            opciones_json=opciones_json,
            db_session=_get_db(db_session),
        )
        return _serializar_atributo(atributo)

    @staticmethod
    def eliminar_atributo(
        atributo_id: int,
        db_session: Session | None = None,
    ) -> bool:
        return srv_eliminar_atributo(atributo_id, db_session=_get_db(db_session))
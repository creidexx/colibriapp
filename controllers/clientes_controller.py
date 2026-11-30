from sqlalchemy.orm import Session

from consistencia.database import session
from services.cliente_services import (
    buscar_clientes as srv_buscar_clientes,
    crear_cliente as srv_crear_cliente,
    editar_cliente as srv_editar_cliente,
    eliminar_cliente as srv_eliminar_cliente,
    obtener_cliente as srv_obtener_cliente,
    obtener_clientes as srv_obtener_clientes,
    obtener_historial_compras_cliente as srv_historial_compras,
)


def _get_db(db_session: Session | None = None) -> Session:
    return db_session if db_session is not None else session


class ClienteController:
    @staticmethod
    def crear(
        nombre: str | None,
        telefono: str | None,
        db_session: Session | None = None,
    ) -> dict:
        return srv_crear_cliente(
            nombre=nombre,
            telefono=telefono,
            db_session=_get_db(db_session),
        )

    @staticmethod
    def listar(db_session: Session | None = None) -> list[dict]:
        return srv_obtener_clientes(db_session=_get_db(db_session))

    @staticmethod
    def obtener(cliente_id: int, db_session: Session | None = None) -> dict | None:
        return srv_obtener_cliente(cliente_id, db_session=_get_db(db_session))

    @staticmethod
    def actualizar(
        cliente_id: int,
        nombre: str | None = None,
        telefono: str | None = None,
        db_session: Session | None = None,
    ) -> dict:
        return srv_editar_cliente(
            cliente_id=cliente_id,
            nombre=nombre,
            telefono=telefono,
            db_session=_get_db(db_session),
        )

    @staticmethod
    def editar(
        cliente_id: int,
        nombre: str | None = None,
        telefono: str | None = None,
        db_session: Session | None = None,
    ) -> dict:
        return srv_editar_cliente(
            cliente_id=cliente_id,
            nombre=nombre,
            telefono=telefono,
            db_session=_get_db(db_session),
        )

    @staticmethod
    def eliminar(cliente_id: int, db_session: Session | None = None) -> bool:
        return srv_eliminar_cliente(cliente_id, db_session=_get_db(db_session))

    @staticmethod
    def buscar(termino: str | None, db_session: Session | None = None) -> list[dict]:
        return srv_buscar_clientes(termino=termino, db_session=_get_db(db_session))

    @staticmethod
    def historial_compras(
        cliente_id: int,
        db_session: Session | None = None,
    ) -> list[dict]:
        return srv_historial_compras(
            cliente_id=cliente_id,
            db_session=_get_db(db_session),
        )
from sqlalchemy.orm import Session

from consistencia.database import session
from services.proveedor_services import (
    actualizar_asesor as srv_actualizar_asesor,
    buscar_proveedores as srv_buscar_proveedores,
    crear_asesor as srv_crear_asesor,
    crear_proveedor as srv_crear_proveedor,
    desactivar_asesor as srv_desactivar_asesor,
    editar_asesor as srv_editar_asesor,
    editar_proveedor as srv_editar_proveedor,
    eliminar_asesor as srv_eliminar_asesor,
    eliminar_proveedor as srv_eliminar_proveedor,
    listar_asesores as srv_listar_asesores,
    obtener_asesor as srv_obtener_asesor,
    obtener_proveedor as srv_obtener_proveedor,
    obtener_proveedores as srv_obtener_proveedores,
)


def _get_db(db_session: Session | None = None) -> Session:
    return db_session if db_session is not None else session


class ProveedorController:
    @staticmethod
    def crear(
        nombre: str,
        detalle_empresa: str | None = None,
        db_session: Session | None = None,
    ) -> dict:
        return srv_crear_proveedor(
            nombre=nombre,
            detalle_empresa=detalle_empresa,
            db_session=_get_db(db_session),
        )

    @staticmethod
    def listar(db_session: Session | None = None) -> list[dict]:
        return srv_obtener_proveedores(db_session=_get_db(db_session))

    @staticmethod
    def obtener(proveedor_id: int, db_session: Session | None = None) -> dict | None:
        return srv_obtener_proveedor(proveedor_id, db_session=_get_db(db_session))

    @staticmethod
    def editar(
        proveedor_id: int,
        nombre: str | None = None,
        detalle_empresa: str | None = None,
        actualizar_detalle: bool = False,
        db_session: Session | None = None,
    ) -> dict:
        return srv_editar_proveedor(
            proveedor_id=proveedor_id,
            nombre=nombre,
            detalle_empresa=detalle_empresa,
            actualizar_detalle=actualizar_detalle,
            db_session=_get_db(db_session),
        )

    @staticmethod
    def eliminar(proveedor_id: int, db_session: Session | None = None) -> bool:
        return srv_eliminar_proveedor(proveedor_id, db_session=_get_db(db_session))

    @staticmethod
    def buscar(termino: str | None, db_session: Session | None = None) -> list[dict]:
        return srv_buscar_proveedores(termino=termino, db_session=_get_db(db_session))

    @staticmethod
    def crear_asesor(
        id_proveedor: int,
        nombre: str,
        telefono: str,
        cargo_o_zona: str | None = None,
        notas: str | None = None,
        activo: bool = True,
        db_session: Session | None = None,
    ) -> dict:
        return srv_crear_asesor(
            id_proveedor=id_proveedor,
            nombre=nombre,
            telefono=telefono,
            cargo_o_zona=cargo_o_zona,
            notas=notas,
            activo=activo,
            db_session=_get_db(db_session),
        )

    @staticmethod
    def listar_asesores(
        id_proveedor: int,
        solo_activos: bool = False,
        db_session: Session | None = None,
    ) -> list[dict]:
        return srv_listar_asesores(
            id_proveedor=id_proveedor,
            solo_activos=solo_activos,
            db_session=_get_db(db_session),
        )

    @staticmethod
    def obtener_asesor(asesor_id: int, db_session: Session | None = None) -> dict | None:
        return srv_obtener_asesor(asesor_id, db_session=_get_db(db_session))

    @staticmethod
    def editar_asesor(
        asesor_id: int,
        nombre: str | None = None,
        telefono: str | None = None,
        cargo_o_zona: str | None = None,
        notas: str | None = None,
        activo: bool | None = None,
        db_session: Session | None = None,
    ) -> dict:
        return srv_editar_asesor(
            asesor_id=asesor_id,
            nombre=nombre,
            telefono=telefono,
            cargo_o_zona=cargo_o_zona,
            notas=notas,
            activo=activo,
            db_session=_get_db(db_session),
        )

    @staticmethod
    def actualizar_asesor(
        asesor_id: int,
        nombre: str | None = None,
        telefono: str | None = None,
        cargo_o_zona: str | None = None,
        notas: str | None = None,
        activo: bool | None = None,
        db_session: Session | None = None,
    ) -> dict:
        return srv_actualizar_asesor(
            asesor_id=asesor_id,
            nombre=nombre,
            telefono=telefono,
            cargo_o_zona=cargo_o_zona,
            notas=notas,
            activo=activo,
            db_session=_get_db(db_session),
        )

    @staticmethod
    def desactivar_asesor(asesor_id: int, db_session: Session | None = None) -> bool:
        return srv_desactivar_asesor(asesor_id, db_session=_get_db(db_session))

    @staticmethod
    def eliminar_asesor(asesor_id: int, db_session: Session | None = None) -> bool:
        return srv_eliminar_asesor(asesor_id, db_session=_get_db(db_session))
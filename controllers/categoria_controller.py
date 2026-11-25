from services.categoria_services import (
    actualizar_categoria,
    eliminar_categoria_servicio,
    obtener_atributos_categoria,
    obtener_categorias,
    registrar_atributo_config,
    registrar_categoria,
)


class CategoriaController:
    @staticmethod
    def listar(db_session=None):
        return obtener_categorias(db_session=db_session)

    @staticmethod
    def crear(nombre, db_session=None):
        return registrar_categoria(nombre, db_session=db_session)

    @staticmethod
    def actualizar(categoria_id, nombre, db_session=None):
        return actualizar_categoria(categoria_id, nombre, db_session=db_session)

    @staticmethod
    def eliminar(categoria_id, db_session=None):
        return eliminar_categoria_servicio(categoria_id, db_session=db_session)

    @staticmethod
    def listar_atributos(categoria_id, db_session=None):
        return obtener_atributos_categoria(categoria_id, db_session=db_session)

    @staticmethod
    def crear_atributo(
        categoria_id,
        nombre_atributo,
        etiqueta_amigable,
        tipo_dato,
        opciones_json=None,
        db_session=None,
    ):
        return registrar_atributo_config(
            categoria_id,
            nombre_atributo,
            etiqueta_amigable,
            tipo_dato,
            opciones_json=opciones_json,
            db_session=db_session,
        )

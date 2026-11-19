from cruds.crud_categoria import (
    crear_atributo_config,
    crear_categoria,
    editar_categoria,
    eliminar_categoria,
    listar_atributos_config,
    listar_categorias,
)


def registrar_categoria(nombre, db_session=None):
    return crear_categoria(nombre, db_session=db_session)


def obtener_categorias(db_session=None):
    return listar_categorias(db_session=db_session)


def actualizar_categoria(categoria_id, nombre, db_session=None):
    return editar_categoria(categoria_id, nombre, db_session=db_session)


def eliminar_categoria_servicio(categoria_id, db_session=None):
    return eliminar_categoria(categoria_id, db_session=db_session)


def registrar_atributo_config(
    categoria_id,
    nombre_atributo,
    etiqueta_amigable,
    tipo_dato="texto",
    db_session=None,
):
    return crear_atributo_config(
        categoria_id,
        nombre_atributo,
        etiqueta_amigable,
        tipo_dato,
        db_session=db_session,
    )


def obtener_atributos_categoria(categoria_id, db_session=None):
    return listar_atributos_config(categoria_id, db_session=db_session)

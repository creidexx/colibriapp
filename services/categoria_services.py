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
    opciones_json=None,
    db_session=None,
):
    tipo_dato = str(tipo_dato or "texto").strip().lower()
    if tipo_dato in {"seleccion", "opciones"}:
        opciones_json = [
            str(opcion).strip()
            for opcion in (opciones_json or [])
            if str(opcion).strip()
        ]
        if not opciones_json:
            raise ValueError(
                "Indica al menos una opción para los atributos de selección."
            )
    else:
        opciones_json = None
    return crear_atributo_config(
        categoria_id,
        nombre_atributo,
        etiqueta_amigable,
        tipo_dato,
        opciones_json=opciones_json,
        db_session=db_session,
    )


def obtener_atributos_categoria(categoria_id, db_session=None):
    return listar_atributos_config(categoria_id, db_session=db_session)

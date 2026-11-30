from datetime import datetime

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine


def _table_exists(connection, table_name: str) -> bool:
    return table_name in inspect(connection).get_table_names()


def _column_names(connection, table_name: str) -> set[str]:
    if not _table_exists(connection, table_name):
        return set()
    return {col["name"] for col in inspect(connection).get_columns(table_name)}


def _add_column_if_missing(
    connection,
    table_name: str,
    column_name: str,
    column_def: str,
) -> None:
    if column_name not in _column_names(connection, table_name):
        connection.execute(
            text(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_def}")
        )


def _rebuild_table_without_columns(
    connection,
    table_name: str,
    columns_sql: list[str],
    select_expressions: dict[str, str],
    extra_statements: list[str] | None = None,
) -> None:
    """Reconstruye una tabla en SQLite conservando datos y claves foráneas."""
    temp_table = f"_{table_name}_migracion_tmp"
    cols_def = ", ".join(columns_sql)
    target_cols = ", ".join(select_expressions.keys())
    source_exprs = ", ".join(select_expressions.values())

    connection.execute(text("PRAGMA foreign_keys=OFF"))
    connection.execute(text(f"DROP TABLE IF EXISTS {temp_table}"))
    connection.execute(text(f"CREATE TABLE {temp_table} ({cols_def})"))
    connection.execute(
        text(
            f"INSERT INTO {temp_table} ({target_cols}) "
            f"SELECT {source_exprs} FROM {table_name}"
        )
    )
    connection.execute(text(f"DROP TABLE {table_name}"))
    connection.execute(text(f"ALTER TABLE {temp_table} RENAME TO {table_name}"))
    for stmt in extra_statements or []:
        connection.execute(text(stmt))
    connection.execute(text("PRAGMA foreign_keys=ON"))


def migrate_contact_columns(engine: Engine) -> None:
    """Migra clientes, proveedores y asesores (sin email, con detalle_empresa y asesores)."""
    with engine.begin() as connection:
        if _table_exists(connection, "clientes"):
            cols_cliente = _column_names(connection, "clientes")
            if "telefono" not in cols_cliente:
                _add_column_if_missing(connection, "clientes", "telefono", "VARCHAR(50)")
                cols_cliente = _column_names(connection, "clientes")

            if {"whatsapp", "correo_electronico", "email"}.intersection(cols_cliente):
                if "whatsapp" in cols_cliente:
                    tel_expr = (
                        "COALESCE(NULLIF(TRIM(telefono), ''), NULLIF(TRIM(whatsapp), ''))"
                    )
                else:
                    tel_expr = "NULLIF(TRIM(telefono), '')"

                _rebuild_table_without_columns(
                    connection,
                    "clientes",
                    [
                        "id INTEGER PRIMARY KEY AUTOINCREMENT",
                        "nombre VARCHAR(150) NOT NULL",
                        "telefono VARCHAR(50)",
                    ],
                    {
                        "id": "id",
                        "nombre": "nombre",
                        "telefono": tel_expr,
                    },
                )

        if _table_exists(connection, "proveedores"):
            cols_prov = _column_names(connection, "proveedores")
            if "detalle_empresa" not in cols_prov:
                _add_column_if_missing(
                    connection, "proveedores", "detalle_empresa", "TEXT"
                )
                cols_prov = _column_names(connection, "proveedores")

            obsolete_prov = {
                "correo_electronico",
                "email",
                "asesor_nombre",
                "telefono",
                "whatsapp",
                "notas",
            }
            if obsolete_prov.intersection(cols_prov):
                _rebuild_table_without_columns(
                    connection,
                    "proveedores",
                    [
                        "id INTEGER PRIMARY KEY AUTOINCREMENT",
                        "nombre VARCHAR(150) NOT NULL",
                        "detalle_empresa TEXT",
                    ],
                    {
                        "id": "id",
                        "nombre": "nombre",
                        "detalle_empresa": "detalle_empresa",
                    },
                )

        connection.execute(
            text(
                "CREATE TABLE IF NOT EXISTS asesores ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, "
                "id_proveedor INTEGER NOT NULL, "
                "nombre VARCHAR(150) NOT NULL, "
                "telefono VARCHAR(50) NOT NULL, "
                "cargo_o_zona VARCHAR(100), "
                "notas TEXT, "
                "activo BOOLEAN NOT NULL DEFAULT 1, "
                "FOREIGN KEY(id_proveedor) REFERENCES proveedores(id) ON DELETE CASCADE"
                ")"
            )
        )
        cols_asesor = _column_names(connection, "asesores")
        _add_column_if_missing(
            connection, "asesores", "cargo_o_zona", "VARCHAR(100)"
        )
        _add_column_if_missing(connection, "asesores", "notas", "TEXT")
        _add_column_if_missing(
            connection, "asesores", "activo", "BOOLEAN NOT NULL DEFAULT 1"
        )
        if "correo_electronico" in cols_asesor or "email" in cols_asesor:
            _rebuild_table_without_columns(
                connection,
                "asesores",
                [
                    "id INTEGER PRIMARY KEY AUTOINCREMENT",
                    "id_proveedor INTEGER NOT NULL",
                    "nombre VARCHAR(150) NOT NULL",
                    "telefono VARCHAR(50) NOT NULL",
                    "cargo_o_zona VARCHAR(100)",
                    "notas TEXT",
                    "activo BOOLEAN NOT NULL DEFAULT 1",
                    "FOREIGN KEY(id_proveedor) REFERENCES proveedores(id) ON DELETE CASCADE",
                ],
                {
                    "id": "id",
                    "id_proveedor": "id_proveedor",
                    "nombre": "nombre",
                    "telefono": "telefono",
                    "cargo_o_zona": "cargo_o_zona",
                    "notas": "notas",
                    "activo": "COALESCE(activo, 1)",
                },
            )

        if _table_exists(connection, "entradas"):
            _add_column_if_missing(
                connection, "entradas", "tipo", "VARCHAR(30) DEFAULT 'compra'"
            )
            _add_column_if_missing(connection, "entradas", "motivo", "TEXT")
            connection.execute(
                text(
                    "UPDATE entradas SET tipo = 'compra' "
                    "WHERE tipo IS NULL OR TRIM(tipo) = ''"
                )
            )


def migrate_client_telephone_not_null(engine: Engine) -> None:
    """Exige teléfono no vacío en clientes antes de fijar NOT NULL."""
    with engine.begin() as connection:
        if not _table_exists(connection, "clientes"):
            return
        cols_cliente = _column_names(connection, "clientes")
        if "telefono" not in cols_cliente:
            raise ValueError("La tabla clientes no tiene columna teléfono.")

        sin_telefono = connection.execute(
            text(
                "SELECT COUNT(*) FROM clientes "
                "WHERE telefono IS NULL OR TRIM(telefono) = ''"
            )
        ).scalar_one()
        if sin_telefono > 0:
            raise ValueError(
                f"Existen {sin_telefono} clientes sin teléfono; "
                "complete el teléfono antes de aplicar NOT NULL."
            )

        info_cols = inspect(connection).get_columns("clientes")
        tel_col = next(c for c in info_cols if c["name"] == "telefono")
        if not tel_col["nullable"]:
            return

        _rebuild_table_without_columns(
            connection,
            "clientes",
            [
                "id INTEGER PRIMARY KEY AUTOINCREMENT",
                "nombre VARCHAR(150) NOT NULL",
                "telefono VARCHAR(50) NOT NULL",
            ],
            {
                "id": "id",
                "nombre": "nombre",
                "telefono": "TRIM(telefono)",
            },
        )


def migrate_catalog_columns(engine: Engine) -> None:
    """Agrega campos del catálogo dinámico y unifica costo_actual en productos."""
    with engine.begin() as connection:
        connection.execute(
            text(
                "CREATE TABLE IF NOT EXISTS categorias ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, "
                "nombre VARCHAR(100) NOT NULL UNIQUE, "
                "descripcion TEXT"
                ")"
            )
        )
        _add_column_if_missing(connection, "categorias", "descripcion", "TEXT")

        connection.execute(
            text(
                "CREATE TABLE IF NOT EXISTS atributos_config ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, "
                "categoria_id INTEGER NOT NULL, "
                "nombre_atributo VARCHAR(50) NOT NULL, "
                "etiqueta_amigable VARCHAR(100) NOT NULL, "
                "tipo_dato VARCHAR(30) NOT NULL DEFAULT 'texto', "
                "opciones_json TEXT, "
                "FOREIGN KEY(categoria_id) REFERENCES categorias(id) ON DELETE CASCADE"
                ")"
            )
        )
        _add_column_if_missing(connection, "atributos_config", "opciones_json", "TEXT")

        if _table_exists(connection, "productos"):
            cols_prod = _column_names(connection, "productos")
            _add_column_if_missing(connection, "productos", "marca", "VARCHAR(100)")
            _add_column_if_missing(connection, "productos", "codigo_barras", "VARCHAR(80)")
            _add_column_if_missing(connection, "productos", "costo_actual", "FLOAT")
            _add_column_if_missing(connection, "productos", "categoria_id", "INTEGER")
            _add_column_if_missing(
                connection, "productos", "stock_actual", "INTEGER NOT NULL DEFAULT 0"
            )
            _add_column_if_missing(
                connection, "productos", "stock_minimo", "INTEGER NOT NULL DEFAULT 1"
            )
            _add_column_if_missing(
                connection,
                "productos",
                "atributos_json",
                "TEXT NOT NULL DEFAULT '{}'",
            )
            _add_column_if_missing(
                connection, "productos", "activo", "BOOLEAN NOT NULL DEFAULT 1"
            )

            cols_prod = _column_names(connection, "productos")
            if "precio_compra" in cols_prod:
                connection.execute(
                    text(
                        "UPDATE productos SET costo_actual = precio_compra "
                        "WHERE costo_actual IS NULL AND precio_compra IS NOT NULL"
                    )
                )
                cols_prod = _column_names(connection, "productos")

            if "precio_compra" in cols_prod:
                cat_expr = (
                    "COALESCE(categoria_id, id_categoria)"
                    if "id_categoria" in cols_prod
                    else "categoria_id"
                )
                _rebuild_table_without_columns(
                    connection,
                    "productos",
                    [
                        "id INTEGER PRIMARY KEY AUTOINCREMENT",
                        "categoria_id INTEGER",
                        "nombre VARCHAR(150) NOT NULL",
                        "marca VARCHAR(100)",
                        "codigo_barras VARCHAR(80)",
                        "costo_actual FLOAT",
                        "precio_venta FLOAT NOT NULL DEFAULT 0.0",
                        "stock_actual INTEGER NOT NULL DEFAULT 0",
                        "stock_minimo INTEGER NOT NULL DEFAULT 1",
                        "atributos_json TEXT NOT NULL DEFAULT '{}'",
                        "activo BOOLEAN NOT NULL DEFAULT 1",
                        "FOREIGN KEY(categoria_id) REFERENCES categorias(id)",
                    ],
                    {
                        "id": "id",
                        "categoria_id": cat_expr,
                        "nombre": "nombre",
                        "marca": "marca",
                        "codigo_barras": "codigo_barras",
                        "costo_actual": "COALESCE(costo_actual, precio_compra)",
                        "precio_venta": "COALESCE(precio_venta, 0.0)",
                        "stock_actual": "COALESCE(stock_actual, 0)",
                        "stock_minimo": "COALESCE(stock_minimo, 1)",
                        "atributos_json": "COALESCE(NULLIF(TRIM(atributos_json), ''), '{}')",
                        "activo": "COALESCE(activo, 1)",
                    },
                )


def migrate_purchase_columns(engine: Engine) -> None:
    """Unifica compras y detalle_compras (con referencia_campana y codigo_campana_proveedor)."""
    with engine.begin() as connection:
        if _table_exists(connection, "compras"):
            cols_compra = _column_names(connection, "compras")
            prov_id_expr = (
                "COALESCE(id_proveedor, proveedor_id)"
                if "proveedor_id" in cols_compra
                else "id_proveedor"
                if "id_proveedor" in cols_compra
                else "NULL"
            )
            prov_nom_expr = (
                "COALESCE(NULLIF(TRIM(proveedor_nombre), ''), "
                "(SELECT nombre FROM proveedores p WHERE p.id = "
                f"{'compras.proveedor_id' if 'proveedor_id' in cols_compra else 'compras.id_proveedor'}), "
                "'Proveedor')"
                if ("proveedor_id" in cols_compra or "id_proveedor" in cols_compra)
                else "COALESCE(NULLIF(TRIM(proveedor_nombre), ''), 'Proveedor')"
            )
            ref_expr = (
                "COALESCE(referencia_campana, referencia)"
                if "referencia" in cols_compra
                else "referencia_campana"
                if "referencia_campana" in cols_compra
                else "NULL"
            )
            total_expr = (
                "COALESCE(total_pagado, total, 0.0)"
                if "total" in cols_compra
                else "COALESCE(total_pagado, 0.0)"
                if "total_pagado" in cols_compra
                else "0.0"
            )
            obs_expr = "observaciones" if "observaciones" in cols_compra else "NULL"
            fecha_expr = "fecha" if "fecha" in cols_compra else "CURRENT_TIMESTAMP"

            needs_rebuild = not {
                "id_proveedor",
                "proveedor_nombre",
                "referencia_campana",
                "total_pagado",
                "observaciones",
            }.issubset(cols_compra) or "proveedor_id" in cols_compra or "total" in cols_compra

            if needs_rebuild:
                _rebuild_table_without_columns(
                    connection,
                    "compras",
                    [
                        "id INTEGER PRIMARY KEY AUTOINCREMENT",
                        "fecha DATETIME NOT NULL",
                        "id_proveedor INTEGER",
                        "proveedor_nombre VARCHAR(150) NOT NULL",
                        "referencia_campana VARCHAR(100)",
                        "total_pagado FLOAT NOT NULL DEFAULT 0.0",
                        "observaciones TEXT",
                        "FOREIGN KEY(id_proveedor) REFERENCES proveedores(id)",
                    ],
                    {
                        "id": "id",
                        "fecha": fecha_expr,
                        "id_proveedor": prov_id_expr,
                        "proveedor_nombre": prov_nom_expr,
                        "referencia_campana": ref_expr,
                        "total_pagado": total_expr,
                        "observaciones": obs_expr,
                    },
                )

        if _table_exists(connection, "compra_detalles") and not _table_exists(
            connection, "detalle_compras"
        ):
            cols_det = _column_names(connection, "compra_detalles")
            cant_expr = (
                "COALESCE(cantidad_comprada, cantidad)"
                if "cantidad" in cols_det
                else "cantidad_comprada"
            )
            cod_expr = (
                "codigo_campana_proveedor"
                if "codigo_campana_proveedor" in cols_det
                else "NULL"
            )
            connection.execute(text("PRAGMA foreign_keys=OFF"))
            connection.execute(
                text(
                    "CREATE TABLE detalle_compras ("
                    "id INTEGER PRIMARY KEY AUTOINCREMENT, "
                    "id_compra INTEGER NOT NULL, "
                    "id_producto INTEGER NOT NULL, "
                    "codigo_campana_proveedor VARCHAR(80), "
                    "cantidad_comprada INTEGER NOT NULL, "
                    "costo_unitario FLOAT NOT NULL, "
                    "subtotal FLOAT NOT NULL, "
                    "FOREIGN KEY(id_compra) REFERENCES compras(id) ON DELETE CASCADE, "
                    "FOREIGN KEY(id_producto) REFERENCES productos(id)"
                    ")"
                )
            )
            connection.execute(
                text(
                    "INSERT INTO detalle_compras "
                    "(id, id_compra, id_producto, codigo_campana_proveedor, "
                    "cantidad_comprada, costo_unitario, subtotal) "
                    f"SELECT id, compra_id, producto_id, {cod_expr}, "
                    f"{cant_expr}, costo_unitario, subtotal FROM compra_detalles"
                )
            )
            connection.execute(text("DROP TABLE compra_detalles"))
            connection.execute(text("PRAGMA foreign_keys=ON"))
        elif _table_exists(connection, "detalle_compras"):
            _add_column_if_missing(
                connection,
                "detalle_compras",
                "codigo_campana_proveedor",
                "VARCHAR(80)",
            )


def migrate_sales_columns(engine: Engine) -> None:
    """Asegura columnas y tablas base de ventas y detalle_ventas."""
    with engine.begin() as connection:
        if _table_exists(connection, "ventas"):
            _add_column_if_missing(
                connection, "ventas", "metodo_pago", "VARCHAR(50) NOT NULL DEFAULT 'Efectivo'"
            )
            _add_column_if_missing(
                connection, "ventas", "anulada", "BOOLEAN NOT NULL DEFAULT 0"
            )
            _add_column_if_missing(
                connection,
                "ventas",
                "estado",
                "VARCHAR(20) NOT NULL DEFAULT 'COMPLETADA'",
            )


def migrate_stock_actual(engine: Engine) -> None:
    """Backfill idempotente de stock_actual desde entradas legadas si aplica."""
    with engine.begin() as connection:
        if not _table_exists(connection, "productos"):
            return
        _add_column_if_missing(
            connection, "productos", "stock_actual", "INTEGER NOT NULL DEFAULT 0"
        )
        if not _table_exists(connection, "entradas"):
            return

        rows = connection.execute(
            text(
                "SELECT producto_id, COALESCE(SUM(cantidad_restante), 0) "
                "FROM entradas GROUP BY producto_id"
            )
        ).all()
        for prod_id, restante in rows:
            stock_actual = connection.execute(
                text("SELECT COALESCE(stock_actual, 0) FROM productos WHERE id = :pid"),
                {"pid": prod_id},
            ).scalar_one_or_none()
            if stock_actual == 0 and int(restante or 0) > 0:
                connection.execute(
                    text("UPDATE productos SET stock_actual = :st WHERE id = :pid"),
                    {"st": int(restante), "pid": prod_id},
                )


def migrate_inventory_ledger(engine: Engine) -> None:
    """Crea movimientos_inventario y reconcilia entradas/salidas/stock_actual sin lotes."""
    with engine.begin() as connection:
        connection.execute(
            text(
                "CREATE TABLE IF NOT EXISTS movimientos_inventario ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, "
                "producto_id INTEGER NOT NULL, "
                "tipo VARCHAR(30) NOT NULL, "
                "cantidad INTEGER NOT NULL, "
                "costo_unitario FLOAT, "
                "motivo TEXT, "
                "stock_anterior INTEGER NOT NULL, "
                "stock_nuevo INTEGER NOT NULL, "
                "referencia_origen VARCHAR(120), "
                "id_detalle_compra INTEGER, "
                "id_detalle_venta INTEGER, "
                "fecha DATETIME NOT NULL, "
                "FOREIGN KEY(producto_id) REFERENCES productos(id)"
                ")"
            )
        )
        _add_column_if_missing(
            connection, "movimientos_inventario", "costo_unitario", "FLOAT"
        )
        _add_column_if_missing(connection, "movimientos_inventario", "motivo", "TEXT")
        _add_column_if_missing(
            connection,
            "movimientos_inventario",
            "referencia_origen",
            "VARCHAR(120)",
        )
        _add_column_if_missing(
            connection, "movimientos_inventario", "id_detalle_compra", "INTEGER"
        )
        _add_column_if_missing(
            connection, "movimientos_inventario", "id_detalle_venta", "INTEGER"
        )
        _add_column_if_missing(
            connection, "movimientos_inventario", "fecha", "DATETIME"
        )

        if not _table_exists(connection, "entradas"):
            return

        cols_entradas = _column_names(connection, "entradas")
        has_tipo = "tipo" in cols_entradas
        has_motivo = "motivo" in cols_entradas
        has_costo = "costo_unitario" in cols_entradas
        has_fecha = "fecha" in cols_entradas

        query_cols = ["id", "producto_id", "cantidad_ingresada", "cantidad_restante"]
        query_cols.append("tipo" if has_tipo else "'compra' AS tipo")
        query_cols.append("motivo" if has_motivo else "NULL AS motivo")
        query_cols.append("costo_unitario" if has_costo else "NULL AS costo_unitario")
        query_cols.append("fecha" if has_fecha else "NULL AS fecha")

        entradas = connection.execute(
            text(f"SELECT {', '.join(query_cols)} FROM entradas ORDER BY id")
        ).fetchall()

        stock_simulado: dict[int, int] = {}
        for entrada in entradas:
            e_id = entrada.id
            prod_id = entrada.producto_id
            cant_ing = int(entrada.cantidad_ingresada or 0)
            tipo_raw = (entrada.tipo or "compra").strip().lower()
            motivo_val = entrada.motivo
            costo_val = entrada.costo_unitario
            fecha_val = entrada.fecha or datetime.now().isoformat(sep=" ")

            ref = f"ENTRADA_LEGADA:{e_id}"
            ya_existe = connection.execute(
                text(
                    "SELECT COUNT(*) FROM movimientos_inventario "
                    "WHERE referencia_origen = :ref"
                ),
                {"ref": ref},
            ).scalar_one()
            if ya_existe:
                continue

            stock_ant = stock_simulado.get(prod_id, 0)
            if tipo_raw in {"salida_extra", "ajuste_salida", "merma"}:
                tipo_mov = "AJUSTE_SALIDA"
                delta = -abs(cant_ing)
            elif tipo_raw in {"ajuste_entrada", "entrada_extra", "inventario_inicial"}:
                tipo_mov = "AJUSTE_ENTRADA"
                delta = abs(cant_ing)
            else:
                tipo_mov = "COMPRA"
                delta = abs(cant_ing)

            stock_nvo = stock_ant + delta
            stock_simulado[prod_id] = stock_nvo

            connection.execute(
                text(
                    "INSERT INTO movimientos_inventario "
                    "(producto_id, tipo, cantidad, costo_unitario, motivo, "
                    "stock_anterior, stock_nuevo, referencia_origen, fecha) "
                    "VALUES (:pid, :tipo, :cant, :costo, :motivo, :ant, :nvo, :ref, :fecha)"
                ),
                {
                    "pid": prod_id,
                    "tipo": tipo_mov,
                    "cant": delta,
                    "costo": costo_val,
                    "motivo": motivo_val,
                    "ant": stock_ant,
                    "nvo": stock_nvo,
                    "ref": ref,
                    "fecha": fecha_val,
                },
            )

        if _table_exists(connection, "ventas") and _table_exists(
            connection, "venta_detalles"
        ):
            ventas_rows = connection.execute(
                text(
                    "SELECT vd.id, vd.venta_id, vd.producto_id, vd.cantidad_vendida, "
                    "v.fecha, COALESCE(v.anulada, 0) "
                    "FROM venta_detalles vd "
                    "JOIN ventas v ON v.id = vd.venta_id "
                    "ORDER BY vd.id"
                )
            ).fetchall()
            for vd_id, venta_id, prod_id, cant_vend, fecha_v, anulada in ventas_rows:
                ref = f"VENTA:{venta_id}:DETALLE:{vd_id}"
                ya_existe = connection.execute(
                    text(
                        "SELECT COUNT(*) FROM movimientos_inventario "
                        "WHERE referencia_origen = :ref"
                    ),
                    {"ref": ref},
                ).scalar_one()
                if ya_existe:
                    continue

                stock_ant = stock_simulado.get(prod_id, 0)
                delta = -abs(int(cant_vend or 0))
                stock_nvo = stock_ant + delta
                stock_simulado[prod_id] = stock_nvo
                connection.execute(
                    text(
                        "INSERT INTO movimientos_inventario "
                        "(producto_id, tipo, cantidad, costo_unitario, motivo, "
                        "stock_anterior, stock_nuevo, referencia_origen, fecha) "
                        "VALUES (:pid, 'VENTA', :cant, NULL, NULL, :ant, :nvo, :ref, :fecha)"
                    ),
                    {
                        "pid": prod_id,
                        "cant": delta,
                        "ant": stock_ant,
                        "nvo": stock_nvo,
                        "ref": ref,
                        "fecha": fecha_v or datetime.now().isoformat(sep=" "),
                    },
                )

                if anulada:
                    ref_anul = f"ANULACION_VENTA:{venta_id}:DETALLE:{vd_id}"
                    ya_anul = connection.execute(
                        text(
                            "SELECT COUNT(*) FROM movimientos_inventario "
                            "WHERE referencia_origen = :ref"
                        ),
                        {"ref": ref_anul},
                    ).scalar_one()
                    if not ya_anul:
                        cant_pos = abs(int(cant_vend or 0))
                        stock_nvo_anul = stock_nvo + cant_pos
                        stock_simulado[prod_id] = stock_nvo_anul
                        connection.execute(
                            text(
                                "INSERT INTO movimientos_inventario "
                                "(producto_id, tipo, cantidad, costo_unitario, motivo, "
                                "stock_anterior, stock_nuevo, referencia_origen, fecha) "
                                "VALUES (:pid, 'ANULACION_VENTA', :cant, NULL, "
                                "'Anulación de venta', :ant, :nvo, :ref, :fecha)"
                            ),
                            {
                                "pid": prod_id,
                                "cant": cant_pos,
                                "ant": stock_nvo,
                                "nvo": stock_nvo_anul,
                                "ref": ref_anul,
                                "fecha": fecha_v or datetime.now().isoformat(sep=" "),
                            },
                        )

        if _table_exists(connection, "productos"):
            productos_rows = connection.execute(
                text("SELECT id, COALESCE(stock_actual, 0) FROM productos")
            ).fetchall()
            for prod_id, stock_actual_bd in productos_rows:
                stock_actual_bd = int(stock_actual_bd or 0)
                stock_calc = stock_simulado.get(prod_id, stock_actual_bd)
                if stock_actual_bd != stock_calc:
                    diff = stock_actual_bd - stock_calc
                    tipo_ajuste = "AJUSTE_ENTRADA" if diff > 0 else "AJUSTE_SALIDA"
                    ref_conc = f"RECONCILIACION_STOCK:{prod_id}:{stock_actual_bd}"
                    ya_conc = connection.execute(
                        text(
                            "SELECT COUNT(*) FROM movimientos_inventario "
                            "WHERE referencia_origen = :ref"
                        ),
                        {"ref": ref_conc},
                    ).scalar_one()
                    if not ya_conc:
                        connection.execute(
                            text(
                                "INSERT INTO movimientos_inventario "
                                "(producto_id, tipo, cantidad, costo_unitario, motivo, "
                                "stock_anterior, stock_nuevo, referencia_origen, fecha) "
                                "VALUES (:pid, :tipo, :cant, NULL, "
                                "'Reconciliación de stock inicial', :ant, :nvo, :ref, :fecha)"
                            ),
                            {
                                "pid": prod_id,
                                "tipo": tipo_ajuste,
                                "cant": diff,
                                "ant": stock_calc,
                                "nvo": stock_actual_bd,
                                "ref": ref_conc,
                                "fecha": datetime.now().isoformat(sep=" "),
                            },
                        )

        connection.execute(text("DROP TABLE entradas"))
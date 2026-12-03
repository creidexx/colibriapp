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


def _coalesce_expr(parts: list[str], fallback: str = "NULL") -> str:
    clean = [p.strip() for p in parts if p and p.strip()]
    if not clean:
        return fallback
    if len(clean) == 1:
        return clean[0]
    return f"COALESCE({', '.join(clean)})"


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
            has_proveedores_table = _table_exists(connection, "proveedores")

            has_id_prov = "id_proveedor" in cols_compra
            has_prov_id = "proveedor_id" in cols_compra

            prov_id_expr = _coalesce_expr(
                [
                    "id_proveedor" if has_id_prov else "",
                    "proveedor_id" if has_prov_id else "",
                ],
                fallback="NULL",
            )

            nombre_partes: list[str] = []
            if "proveedor_nombre" in cols_compra:
                nombre_partes.append("NULLIF(TRIM(proveedor_nombre), '')")
            if has_proveedores_table and has_prov_id:
                nombre_partes.append(
                    "(SELECT nombre FROM proveedores p WHERE p.id = compras.proveedor_id)"
                )
            if has_proveedores_table and has_id_prov:
                nombre_partes.append(
                    "(SELECT nombre FROM proveedores p WHERE p.id = compras.id_proveedor)"
                )
            nombre_partes.append("'Proveedor'")
            prov_nom_expr = _coalesce_expr(nombre_partes, fallback="'Proveedor'")

            has_ref_campana = "referencia_campana" in cols_compra
            has_ref = "referencia" in cols_compra
            ref_expr = _coalesce_expr(
                [
                    "referencia_campana" if has_ref_campana else "",
                    "referencia" if has_ref else "",
                ],
                fallback="NULL",
            )

            has_total_pagado = "total_pagado" in cols_compra
            has_total = "total" in cols_compra
            total_expr = _coalesce_expr(
                [
                    "total_pagado" if has_total_pagado else "",
                    "total" if has_total else "",
                    "0.0",
                ],
                fallback="0.0",
            )

            obs_expr = "observaciones" if "observaciones" in cols_compra else "NULL"
            fecha_expr = (
                "COALESCE(fecha, CURRENT_TIMESTAMP)"
                if "fecha" in cols_compra
                else "CURRENT_TIMESTAMP"
            )

            needs_rebuild = (
                not {
                    "id_proveedor",
                    "proveedor_nombre",
                    "referencia_campana",
                    "total_pagado",
                    "observaciones",
                }.issubset(cols_compra)
                or has_prov_id
                or has_total
            )

            if needs_rebuild:
                cols_def = [
                    "id INTEGER PRIMARY KEY AUTOINCREMENT",
                    "fecha DATETIME NOT NULL",
                    "id_proveedor INTEGER",
                    "proveedor_nombre VARCHAR(150) NOT NULL",
                    "referencia_campana VARCHAR(100)",
                    "total_pagado FLOAT NOT NULL DEFAULT 0.0",
                    "observaciones TEXT",
                ]
                if has_proveedores_table:
                    cols_def.append(
                        "FOREIGN KEY(id_proveedor) REFERENCES proveedores(id)"
                    )

                _rebuild_table_without_columns(
                    connection,
                    "compras",
                    cols_def,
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
            compra_fk_expr = _coalesce_expr(
                [
                    "id_compra" if "id_compra" in cols_det else "",
                    "compra_id" if "compra_id" in cols_det else "",
                ],
                fallback="NULL",
            )
            prod_fk_expr = _coalesce_expr(
                [
                    "id_producto" if "id_producto" in cols_det else "",
                    "producto_id" if "producto_id" in cols_det else "",
                ],
                fallback="NULL",
            )
            cant_expr = _coalesce_expr(
                [
                    "cantidad_comprada" if "cantidad_comprada" in cols_det else "",
                    "cantidad" if "cantidad" in cols_det else "",
                    "0",
                ],
                fallback="0",
            )
            cod_expr = (
                "codigo_campana_proveedor"
                if "codigo_campana_proveedor" in cols_det
                else "NULL"
            )
            costo_expr = (
                "COALESCE(costo_unitario, 0.0)"
                if "costo_unitario" in cols_det
                else "0.0"
            )
            subtotal_expr = (
                "COALESCE(subtotal, 0.0)" if "subtotal" in cols_det else "0.0"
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
                    f"SELECT id, {compra_fk_expr}, {prod_fk_expr}, {cod_expr}, "
                    f"{cant_expr}, {costo_expr}, {subtotal_expr} FROM compra_detalles"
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
    """Asegura tablas de ventas y migra venta_detalles a detalle_ventas."""
    with engine.begin() as connection:
        if _table_exists(connection, "ventas"):
            _add_column_if_missing(
                connection,
                "ventas",
                "metodo_pago",
                "VARCHAR(50) NOT NULL DEFAULT 'Efectivo'",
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

        connection.execute(
            text(
                "CREATE TABLE IF NOT EXISTS detalle_ventas ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, "
                "venta_id INTEGER NOT NULL, "
                "producto_id INTEGER NOT NULL, "
                "cantidad_vendida INTEGER NOT NULL, "
                "precio_unitario FLOAT NOT NULL, "
                "costo_unitario_referencia FLOAT NOT NULL DEFAULT 0.0, "
                "subtotal FLOAT NOT NULL, "
                "FOREIGN KEY(venta_id) REFERENCES ventas(id) ON DELETE CASCADE, "
                "FOREIGN KEY(producto_id) REFERENCES productos(id)"
                ")"
            )
        )
        _add_column_if_missing(
            connection,
            "detalle_ventas",
            "costo_unitario_referencia",
            "FLOAT NOT NULL DEFAULT 0.0",
        )

        if not _table_exists(connection, "venta_detalles"):
            return

        columnas_legadas = _column_names(connection, "venta_detalles")
        venta_id_expr = _coalesce_expr(
            [
                "venta_id" if "venta_id" in columnas_legadas else "",
                "id_venta" if "id_venta" in columnas_legadas else "",
            ]
        )
        producto_id_expr = _coalesce_expr(
            [
                "producto_id" if "producto_id" in columnas_legadas else "",
                "id_producto" if "id_producto" in columnas_legadas else "",
            ]
        )
        cantidad_expr = _coalesce_expr(
            [
                "cantidad_vendida" if "cantidad_vendida" in columnas_legadas else "",
                "cantidad" if "cantidad" in columnas_legadas else "",
                "0",
            ],
            fallback="0",
        )
        precio_expr = (
            "COALESCE(precio_unitario, 0.0)"
            if "precio_unitario" in columnas_legadas
            else "0.0"
        )
        costo_expr = (
            "COALESCE(costo_unitario_referencia, 0.0)"
            if "costo_unitario_referencia" in columnas_legadas
            else "0.0"
        )
        subtotal_expr = (
            "COALESCE(subtotal, 0.0)"
            if "subtotal" in columnas_legadas
            else f"({cantidad_expr}) * ({precio_expr})"
        )

        connection.execute(
            text(
                "INSERT OR IGNORE INTO detalle_ventas "
                "(id, venta_id, producto_id, cantidad_vendida, precio_unitario, "
                "costo_unitario_referencia, subtotal) "
                f"SELECT id, {venta_id_expr}, {producto_id_expr}, {cantidad_expr}, "
                f"{precio_expr}, {costo_expr}, {subtotal_expr} "
                "FROM venta_detalles"
            )
        )
        connection.execute(text("DROP TABLE venta_detalles"))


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
            if not _table_exists(connection, "productos"):
                return

            _add_column_if_missing(
                connection, "productos", "stock_actual", "INTEGER NOT NULL DEFAULT 0"
            )
            costo_inicial_expr = (
                "costo_actual"
                if "costo_actual" in _column_names(connection, "productos")
                else "NULL"
            )
            productos_rows = connection.execute(
                text(
                    "SELECT id, COALESCE(stock_actual, 0), "
                    f"{costo_inicial_expr} FROM productos"
                )
            ).fetchall()
            for prod_id, stock_actual, costo_actual in productos_rows:
                stock_actual = int(stock_actual or 0)
                stock_anterior = connection.execute(
                    text(
                        "SELECT stock_nuevo FROM movimientos_inventario "
                        "WHERE producto_id = :pid ORDER BY id DESC LIMIT 1"
                    ),
                    {"pid": prod_id},
                ).scalar_one_or_none()
                stock_anterior = int(stock_anterior or 0)
                if stock_anterior == stock_actual:
                    continue

                referencia = (
                    f"RECONCILIACION_STOCK_SIN_ENTRADAS:{prod_id}:{stock_actual}"
                )
                existe = connection.execute(
                    text(
                        "SELECT COUNT(*) FROM movimientos_inventario "
                        "WHERE referencia_origen = :referencia"
                    ),
                    {"referencia": referencia},
                ).scalar_one()
                if existe:
                    continue

                diferencia = stock_actual - stock_anterior
                tipo = "AJUSTE_ENTRADA" if diferencia > 0 else "AJUSTE_SALIDA"
                connection.execute(
                    text(
                        "INSERT INTO movimientos_inventario "
                        "(producto_id, tipo, cantidad, costo_unitario, motivo, "
                        "stock_anterior, stock_nuevo, referencia_origen, fecha) "
                        "VALUES (:pid, :tipo, :cantidad, :costo, :motivo, "
                        ":anterior, :nuevo, :referencia, :fecha)"
                    ),
                    {
                        "pid": prod_id,
                        "tipo": tipo,
                        "cantidad": diferencia,
                        "costo": costo_actual,
                        "motivo": "Saldo inicial/reconciliación sin tabla legada",
                        "anterior": stock_anterior,
                        "nuevo": stock_actual,
                        "referencia": referencia,
                        "fecha": datetime.now().isoformat(sep=" "),
                    },
                )
            return

        cols_entradas = _column_names(connection, "entradas")
        cant_expr = _coalesce_expr(
            [
                "cantidad_ingresada" if "cantidad_ingresada" in cols_entradas else "",
                "cantidad" if "cantidad" in cols_entradas else "",
                "cantidad_restante" if "cantidad_restante" in cols_entradas else "",
                "0",
            ],
            fallback="0",
        )
        tipo_expr = "tipo" if "tipo" in cols_entradas else "'compra'"
        motivo_expr = "motivo" if "motivo" in cols_entradas else "NULL"
        costo_expr = "costo_unitario" if "costo_unitario" in cols_entradas else "NULL"
        fecha_expr = "fecha" if "fecha" in cols_entradas else "NULL"

        entradas = connection.execute(
            text(
                f"SELECT id, producto_id, {cant_expr} AS cant_val, "
                f"{tipo_expr} AS tipo_val, {motivo_expr} AS motivo_val, "
                f"{costo_expr} AS costo_val, {fecha_expr} AS fecha_val "
                "FROM entradas ORDER BY id"
            )
        ).fetchall()

        eventos: list[dict] = []
        for entrada in entradas:
            e_id = entrada.id
            prod_id = entrada.producto_id
            cant_ing = int(entrada.cant_val or 0)
            tipo_raw = (entrada.tipo_val or "compra").strip().lower()
            fecha_val = entrada.fecha_val or datetime.now().isoformat(sep=" ")

            if "salida" in tipo_raw or "merma" in tipo_raw:
                tipo_mov = "AJUSTE_SALIDA"
                delta = -abs(cant_ing)
                prioridad = 2
            elif "ajuste" in tipo_raw or "entrada_extra" in tipo_raw or "inventario_inicial" in tipo_raw:
                tipo_mov = "AJUSTE_ENTRADA"
                delta = abs(cant_ing)
                prioridad = 3
            else:
                tipo_mov = "COMPRA"
                delta = abs(cant_ing)
                prioridad = 0

            eventos.append(
                {
                    "fecha": str(fecha_val),
                    "prioridad": prioridad,
                    "seq": e_id,
                    "producto_id": prod_id,
                    "tipo": tipo_mov,
                    "cantidad": delta,
                    "costo_unitario": entrada.costo_val,
                    "motivo": entrada.motivo_val,
                    "referencia_origen": f"ENTRADA_LEGADA:{e_id}",
                    "anulada": False,
                }
            )

        tabla_detalle_venta = (
            "venta_detalles"
            if _table_exists(connection, "venta_detalles")
            else "detalle_ventas"
        )
        if _table_exists(connection, "ventas") and _table_exists(
            connection, tabla_detalle_venta
        ):
            cols_detalle_venta = _column_names(connection, tabla_detalle_venta)
            costo_venta_expr = (
                "COALESCE(vd.costo_unitario_referencia, 0.0)"
                if "costo_unitario_referencia" in cols_detalle_venta
                else "NULL"
            )
            ventas_rows = connection.execute(
                text(
                    "SELECT vd.id, vd.venta_id, vd.producto_id, vd.cantidad_vendida, "
                    f"{costo_venta_expr}, v.fecha, COALESCE(v.anulada, 0) "
                    f"FROM {tabla_detalle_venta} vd "
                    "JOIN ventas v ON v.id = vd.venta_id "
                    "ORDER BY vd.id"
                )
            ).fetchall()
            for (
                vd_id,
                venta_id,
                prod_id,
                cant_vend,
                costo_venta,
                fecha_v,
                anulada,
            ) in ventas_rows:
                fecha_str = str(fecha_v or datetime.now().isoformat(sep=" "))
                eventos.append(
                    {
                        "fecha": fecha_str,
                        "prioridad": 1,
                        "seq": vd_id,
                        "producto_id": prod_id,
                        "tipo": "VENTA",
                        "cantidad": -abs(int(cant_vend or 0)),
                        "costo_unitario": costo_venta,
                        "motivo": None,
                        "referencia_origen": f"VENTA:{venta_id}:DETALLE:{vd_id}",
                        "anulada": bool(anulada),
                        "venta_id": venta_id,
                        "vd_id": vd_id,
                    }
                )

        eventos.sort(key=lambda ev: (ev["fecha"], ev["prioridad"], ev["seq"]))

        stock_simulado: dict[int, int] = {}
        for ev in eventos:
            ref = ev["referencia_origen"]
            ya_existe = connection.execute(
                text(
                    "SELECT COUNT(*) FROM movimientos_inventario "
                    "WHERE referencia_origen = :ref"
                ),
                {"ref": ref},
            ).scalar_one()
            if ya_existe:
                continue

            prod_id = ev["producto_id"]
            stock_ant = stock_simulado.get(prod_id, 0)
            delta = ev["cantidad"]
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
                    "tipo": ev["tipo"],
                    "cant": delta,
                    "costo": ev["costo_unitario"],
                    "motivo": ev["motivo"],
                    "ant": stock_ant,
                    "nvo": stock_nvo,
                    "ref": ref,
                    "fecha": ev["fecha"],
                },
            )

            if ev["tipo"] == "VENTA" and ev.get("anulada"):
                ref_anul = f"ANULACION_VENTA:{ev['venta_id']}:DETALLE:{ev['vd_id']}"
                ya_anul = connection.execute(
                    text(
                        "SELECT COUNT(*) FROM movimientos_inventario "
                        "WHERE referencia_origen = :ref"
                    ),
                    {"ref": ref_anul},
                ).scalar_one()
                if not ya_anul:
                    cant_pos = abs(delta)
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
                            "fecha": ev["fecha"],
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
from sqlalchemy import inspect, text


def migrate_contact_columns(database_engine):
    migrations = {
        "clientes": {"telefono": "VARCHAR"},
        "proveedores": {"detalle_empresa": "TEXT"},
    }
    inspector = inspect(database_engine)
    table_names = set(inspector.get_table_names())
    table_columns = {
        table_name: {
            column["name"] for column in inspector.get_columns(table_name)
        }
        for table_name in table_names
    }
    with database_engine.begin() as connection:
        for table_name, columns in migrations.items():
            if table_name not in table_names:
                continue
            existing_columns = table_columns[table_name]
            for column_name, column_type in columns.items():
                if column_name not in existing_columns:
                    connection.execute(
                        text(
                            f'ALTER TABLE "{table_name}" ADD COLUMN '
                            f'"{column_name}" {column_type}'
                        )
                    )

            if table_name == "clientes":
                if "whatsapp" in existing_columns:
                    connection.execute(
                        text(
                            "UPDATE clientes SET telefono = whatsapp "
                            "WHERE (telefono IS NULL OR trim(telefono) = '') "
                            "AND whatsapp IS NOT NULL AND trim(whatsapp) != ''"
                        )
                    )
                obsolete_columns = ("whatsapp", "correo_electronico")
            elif table_name == "proveedores":
                legacy_advisor_fields = {"asesor_nombre", "telefono"}
                if (
                    "asesores" in table_names
                    and legacy_advisor_fields.issubset(existing_columns)
                ):
                    connection.execute(
                        text(
                            "INSERT INTO asesores "
                            "(id_proveedor, nombre, telefono) "
                            "SELECT proveedor.id, trim(proveedor.asesor_nombre), "
                            "trim(proveedor.telefono) "
                            "FROM proveedores AS proveedor "
                            "WHERE trim(coalesce(proveedor.asesor_nombre, '')) != '' "
                            "AND trim(coalesce(proveedor.telefono, '')) != '' "
                            "AND NOT EXISTS ("
                            "SELECT 1 FROM asesores AS asesor "
                            "WHERE asesor.id_proveedor = proveedor.id "
                            "AND asesor.nombre = trim(proveedor.asesor_nombre) "
                            "AND asesor.telefono = trim(proveedor.telefono)"
                            ")"
                        )
                    )
                obsolete_columns = (
                    "asesor_nombre",
                    "telefono",
                    "whatsapp",
                    "correo_electronico",
                )
            else:
                obsolete_columns = ()

            for column_name in obsolete_columns:
                if column_name in existing_columns:
                    connection.execute(
                        text(
                            f'ALTER TABLE "{table_name}" '
                            f'DROP COLUMN "{column_name}"'
                        )
                    )

        if "asesores" in table_names:
            obsolete_advisor_columns = table_columns["asesores"] & {
                "email",
                "correo_electronico",
            }
            for column_name in obsolete_advisor_columns:
                connection.execute(
                    text(
                        f'ALTER TABLE asesores DROP COLUMN "{column_name}"'
                    )
                )

        if "entradas" in table_names:
            entrada_columns = table_columns["entradas"]
            if "tipo" not in entrada_columns:
                connection.execute(
                    text(
                        "ALTER TABLE entradas ADD COLUMN tipo VARCHAR "
                        "NOT NULL DEFAULT 'compra'"
                    )
                )
            if "motivo" not in entrada_columns:
                connection.execute(text("ALTER TABLE entradas ADD COLUMN motivo VARCHAR"))



def migrate_catalog_columns(database_engine):
    inspector = inspect(database_engine)
    table_names = set(inspector.get_table_names())
    table_columns = {
        table_name: {
            column["name"] for column in inspector.get_columns(table_name)
        }
        for table_name in table_names
    }
    with database_engine.begin() as connection:
        if "productos" in table_names:
            columns = table_columns["productos"]
            additions = {
                "marca": "VARCHAR",
                "costo_actual": "FLOAT",
                "categoria_id": "INTEGER",
                "atributos_json": "JSON NOT NULL DEFAULT '{}'",
            }
            for name, column_type in additions.items():
                if name not in columns:
                    connection.execute(
                        text(
                            f'ALTER TABLE productos ADD COLUMN "{name}" {column_type}'
                        )
                    )
            if "precio_compra" in columns:
                connection.execute(
                    text(
                        "UPDATE productos SET costo_actual = precio_compra "
                        "WHERE costo_actual IS NULL"
                    )
                )
                connection.execute(
                    text("ALTER TABLE productos DROP COLUMN precio_compra")
                )

        if "atributos_config" in table_names:
            columns = table_columns["atributos_config"]
            if "opciones_json" not in columns:
                connection.execute(
                    text(
                        "ALTER TABLE atributos_config "
                        "ADD COLUMN opciones_json JSON"
                    )
                )


def migrate_client_telephone_not_null(database_engine):
    inspector = inspect(database_engine)
    if "clientes" not in inspector.get_table_names():
        return
    columns = {
        column["name"]: column
        for column in inspector.get_columns("clientes")
    }
    if "telefono" not in columns or not columns["telefono"]["nullable"]:
        return

    with database_engine.connect() as connection:
        faltantes = connection.execute(
            text(
                "SELECT COUNT(*) FROM clientes "
                "WHERE telefono IS NULL OR trim(telefono) = ''"
            )
        ).scalar_one()
    if faltantes:
        raise ValueError(
            f"No se puede hacer obligatorio el teléfono: "
            f"hay {faltantes} cliente(s) sin teléfono."
        )

    with database_engine.connect() as connection:
        connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
        connection.commit()
        try:
            with connection.begin():
                connection.execute(
                    text(
                        "CREATE TABLE clientes__new ("
                        "id INTEGER NOT NULL PRIMARY KEY, "
                        "nombre VARCHAR NOT NULL, "
                        "telefono VARCHAR NOT NULL)"
                    )
                )
                connection.execute(
                    text(
                        "INSERT INTO clientes__new (id, nombre, telefono) "
                        "SELECT id, nombre, telefono FROM clientes"
                    )
                )
                connection.execute(text("DROP TABLE clientes"))
                connection.execute(
                    text("ALTER TABLE clientes__new RENAME TO clientes")
                )
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.exec_driver_sql("PRAGMA foreign_keys=ON")
            connection.commit()


def migrate_purchase_columns(database_engine):
    table_names = set(inspect(database_engine).get_table_names())
    if "compras" not in table_names:
        return

    with database_engine.connect() as connection:
        connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
        connection.commit()
        try:
            with connection.begin():
                connection.execute(
                    text(
                        "CREATE TABLE IF NOT EXISTS detalle_compras ("
                        "id INTEGER NOT NULL PRIMARY KEY, "
                        "id_compra INTEGER NOT NULL REFERENCES compras(id), "
                        "id_producto INTEGER NOT NULL REFERENCES productos(id), "
                        "codigo_campana_proveedor VARCHAR, "
                        "cantidad_comprada INTEGER NOT NULL, "
                        "costo_unitario FLOAT NOT NULL, "
                        "subtotal FLOAT NOT NULL)"
                    )
                )

                if "compra_detalles" in table_names:
                    old_columns = {
                        column["name"]
                        for column in inspect(connection).get_columns(
                            "compra_detalles"
                        )
                    }

                    def old_column(new_name, legacy_name=None, fallback="NULL"):
                        if new_name in old_columns:
                            return f'"{new_name}"'
                        if legacy_name and legacy_name in old_columns:
                            return f'"{legacy_name}"'
                        return fallback

                    connection.execute(
                        text(
                            "INSERT OR IGNORE INTO detalle_compras "
                            "(id, id_compra, id_producto, codigo_campana_proveedor, "
                            "cantidad_comprada, costo_unitario, subtotal) "
                            "SELECT "
                            f'{old_column("id")}, '
                            f'{old_column("id_compra", "compra_id")}, '
                            f'{old_column("id_producto", "producto_id")}, '
                            f'{old_column("codigo_campana_proveedor")}, '
                            f'{old_column("cantidad_comprada", "cantidad", "0")}, '
                            f'{old_column("costo_unitario", fallback="0")}, '
                            f'{old_column("subtotal", fallback="0")} '
                            "FROM compra_detalles"
                        )
                    )
                    connection.execute(text("DROP TABLE compra_detalles"))

                purchase_columns = {
                    column["name"]
                    for column in inspect(connection).get_columns("compras")
                }
                required = {
                    "id_proveedor",
                    "proveedor_nombre",
                    "fecha",
                    "referencia_campana",
                    "observaciones",
                    "total_pagado",
                }
                if not required.issubset(purchase_columns):
                    provider_id = (
                        '"id_proveedor"'
                        if "id_proveedor" in purchase_columns
                        else (
                            '"proveedor_id"'
                            if "proveedor_id" in purchase_columns
                            else "NULL"
                        )
                    )
                    provider_name = (
                        '"proveedor_nombre"'
                        if "proveedor_nombre" in purchase_columns
                        else "NULL"
                    )
                    if "proveedores" in table_names:
                        provider_name = (
                            f"COALESCE({provider_name}, "
                            f"(SELECT nombre FROM proveedores WHERE id = {provider_id}))"
                        )
                    reference = (
                        '"referencia_campana"'
                        if "referencia_campana" in purchase_columns
                        else (
                            '"referencia"'
                            if "referencia" in purchase_columns
                            else "NULL"
                        )
                    )
                    total = (
                        '"total_pagado"'
                        if "total_pagado" in purchase_columns
                        else ('"total"' if "total" in purchase_columns else "0")
                    )
                    date_value = (
                        '"fecha"' if "fecha" in purchase_columns else "CURRENT_TIMESTAMP"
                    )
                    notes = (
                        '"observaciones"'
                        if "observaciones" in purchase_columns
                        else "NULL"
                    )
                    connection.execute(text("DROP TABLE IF EXISTS compras__new"))
                    connection.execute(
                        text(
                            "CREATE TABLE compras__new ("
                            "id INTEGER NOT NULL PRIMARY KEY, "
                            "id_proveedor INTEGER REFERENCES proveedores(id), "
                            "proveedor_nombre VARCHAR, "
                            "fecha DATETIME NOT NULL, "
                            "referencia_campana VARCHAR, "
                            "observaciones TEXT, "
                            "total_pagado FLOAT NOT NULL DEFAULT 0)"
                        )
                    )
                    connection.execute(
                        text(
                            "INSERT INTO compras__new "
                            "(id, id_proveedor, proveedor_nombre, fecha, "
                            "referencia_campana, observaciones, total_pagado) "
                            f"SELECT id, {provider_id}, {provider_name}, "
                            f"COALESCE({date_value}, CURRENT_TIMESTAMP), "
                            f"{reference}, {notes}, COALESCE({total}, 0) "
                            "FROM compras"
                        )
                    )
                    connection.execute(text("DROP TABLE compras"))
                    connection.execute(
                        text("ALTER TABLE compras__new RENAME TO compras")
                    )
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.exec_driver_sql("PRAGMA foreign_keys=ON")
            connection.commit()


def migrate_stock_actual(database_engine):
    inspector = inspect(database_engine)
    if "productos" not in inspector.get_table_names():
        return
    product_columns = {
        column["name"] for column in inspector.get_columns("productos")
    }
    if "stock_actual" in product_columns:
        return

    with database_engine.begin() as connection:
        connection.execute(
            text(
                "ALTER TABLE productos ADD COLUMN stock_actual "
                "INTEGER NOT NULL DEFAULT 0"
            )
        )
        if "entradas" in inspector.get_table_names():
            connection.execute(
                text(
                    "UPDATE productos SET stock_actual = COALESCE("
                    "(SELECT SUM(entradas.cantidad_restante) "
                    "FROM entradas WHERE entradas.producto_id = productos.id), 0)"
                )
            )


def migrate_sales_columns(database_engine):
    inspector = inspect(database_engine)
    if "ventas" not in inspector.get_table_names():
        return
    columns = {
        column["name"] for column in inspector.get_columns("ventas")
    }
    if "anulada" not in columns:
        with database_engine.begin() as connection:
            connection.execute(
                text(
                    "ALTER TABLE ventas ADD COLUMN anulada "
                    "BOOLEAN NOT NULL DEFAULT 0"
                )
            )


def migrate_inventory_ledger(database_engine):
    table_names = set(inspect(database_engine).get_table_names())
    if "entradas" not in table_names:
        return

    with database_engine.connect() as connection:
        connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
        connection.commit()
        try:
            with connection.begin():
                connection.execute(
                    text(
                        "CREATE TABLE IF NOT EXISTS movimientos_inventario ("
                        "id INTEGER NOT NULL PRIMARY KEY, "
                        "producto_id INTEGER NOT NULL REFERENCES productos(id), "
                        "tipo VARCHAR NOT NULL, "
                        "cantidad INTEGER NOT NULL, "
                        "costo_unitario FLOAT, "
                        "stock_anterior INTEGER NOT NULL, "
                        "stock_nuevo INTEGER NOT NULL, "
                        "referencia_origen VARCHAR UNIQUE, "
                        "motivo TEXT, fecha DATETIME NOT NULL)"
                    )
                )

                existing = {
                    row["referencia_origen"]: row
                    for row in connection.execute(
                        text(
                            "SELECT referencia_origen, cantidad, stock_nuevo "
                            "FROM movimientos_inventario "
                            "WHERE referencia_origen IS NOT NULL"
                        )
                    ).mappings()
                }
                products = {
                    row["id"]: int(row["stock_actual"] or 0)
                    for row in connection.execute(
                        text("SELECT id, stock_actual FROM productos")
                    ).mappings()
                }
                events = []
                purchase_detail_counts = {}
                entry_columns = {
                    column["name"]
                    for column in inspect(connection).get_columns("entradas")
                }

                if {"detalle_compras", "compras"}.issubset(table_names):
                    purchases = connection.execute(
                        text(
                            "SELECT detalle.id, detalle.id_compra, "
                            "detalle.id_producto, detalle.cantidad_comprada, "
                            "detalle.costo_unitario, compra.fecha "
                            "FROM detalle_compras AS detalle "
                            "JOIN compras AS compra ON compra.id = detalle.id_compra"
                        )
                    ).mappings()
                    for row in purchases:
                        match_key = (
                            row["id_compra"],
                            row["id_producto"],
                            int(row["cantidad_comprada"]),
                        )
                        purchase_detail_counts[match_key] = (
                            purchase_detail_counts.get(match_key, 0) + 1
                        )
                        events.append({
                            "producto_id": row["id_producto"],
                            "tipo": "COMPRA",
                            "cantidad": abs(int(row["cantidad_comprada"])),
                            "costo_unitario": row["costo_unitario"],
                            "fecha": row["fecha"],
                            "referencia_origen": (
                                f"LEGACY:COMPRA_DETALLE:{row['id']}"
                            ),
                            "motivo": "Migrado desde el detalle de compra",
                        })

                entry_fields = {
                    name: f'"{name}"' if name in entry_columns else fallback
                    for name, fallback in (
                        ("compra_id", "NULL"),
                        ("costo_unitario", "NULL"),
                        ("fecha", "CURRENT_TIMESTAMP"),
                        ("tipo", "'compra'"),
                        ("motivo", "NULL"),
                    )
                }
                query_entradas = (
                    "SELECT id, producto_id, cantidad_ingresada, "
                    f"{entry_fields['compra_id']} AS compra_id, "
                    f"{entry_fields['costo_unitario']} AS costo_unitario, "
                    f"{entry_fields['fecha']} AS fecha, "
                    f"{entry_fields['tipo']} AS tipo, "
                    f"{entry_fields['motivo']} AS motivo FROM entradas"
                )
                for row in connection.execute(text(query_entradas)).mappings():
                    tipo_legacy = str(row["tipo"] or "compra").casefold()
                    if tipo_legacy == "compra" and row["compra_id"] is not None:
                        match_key = (
                            row["compra_id"],
                            row["producto_id"],
                            abs(int(row["cantidad_ingresada"])),
                        )
                        if purchase_detail_counts.get(match_key, 0):
                            purchase_detail_counts[match_key] -= 1
                            continue
                    if tipo_legacy == "salida_extra":
                        tipo = "AJUSTE_SALIDA"
                        cantidad = -abs(int(row["cantidad_ingresada"]))
                    elif tipo_legacy in {"compra"}:
                        tipo = "COMPRA"
                        cantidad = abs(int(row["cantidad_ingresada"]))
                    else:
                        tipo = "AJUSTE_ENTRADA"
                        cantidad = abs(int(row["cantidad_ingresada"]))
                    events.append({
                        "producto_id": row["producto_id"],
                        "tipo": tipo,
                        "cantidad": cantidad,
                        "costo_unitario": row["costo_unitario"],
                        "fecha": row["fecha"],
                        "referencia_origen": f"LEGACY:ENTRADA:{row['id']}",
                        "motivo": row["motivo"],
                    })

                if {"venta_detalles", "ventas"}.issubset(table_names):
                    for row in connection.execute(
                        text(
                            "SELECT detalle.id, detalle.producto_id, "
                            "detalle.cantidad_vendida, venta.fecha "
                            "FROM venta_detalles AS detalle "
                            "JOIN ventas AS venta ON venta.id = detalle.venta_id"
                        )
                    ).mappings():
                        events.append({
                            "producto_id": row["producto_id"],
                            "tipo": "VENTA",
                            "cantidad": -abs(int(row["cantidad_vendida"])),
                            "costo_unitario": None,
                            "fecha": row["fecha"],
                            "referencia_origen": (
                                f"LEGACY:VENTA_DETALLE:{row['id']}"
                            ),
                            "motivo": None,
                        })

                for event in events:
                    if event["producto_id"] not in products:
                        raise ValueError(
                            "No se puede migrar el inventario: "
                            f"el producto {event['producto_id']} no existe."
                        )

                events.sort(
                    key=lambda event: (
                        str(event["fecha"] or ""),
                        event["producto_id"],
                        event["tipo"],
                        event["referencia_origen"],
                    )
                )
                balances = {producto_id: 0 for producto_id in products}
                for event in events:
                    reference = event["referencia_origen"]
                    if reference in existing:
                        balances[event["producto_id"]] = int(
                            existing[reference]["stock_nuevo"]
                        )
                        continue

                    producto_id = event["producto_id"]
                    anterior = balances[producto_id]
                    nuevo = anterior + event["cantidad"]
                    connection.execute(
                        text(
                            "INSERT INTO movimientos_inventario "
                            "(producto_id, tipo, cantidad, costo_unitario, "
                            "stock_anterior, stock_nuevo, referencia_origen, "
                            "motivo, fecha) VALUES "
                            "(:producto_id, :tipo, :cantidad, :costo_unitario, "
                            ":stock_anterior, :stock_nuevo, :referencia_origen, "
                            ":motivo, COALESCE(:fecha, CURRENT_TIMESTAMP))"
                        ),
                        {
                            **event,
                            "stock_anterior": anterior,
                            "stock_nuevo": nuevo,
                        },
                    )
                    balances[producto_id] = nuevo

                for producto_id, stock_actual in products.items():
                    diferencia = stock_actual - balances[producto_id]
                    if diferencia == 0:
                        continue
                    reference = f"LEGACY:CONCILIACION:{producto_id}"
                    if reference in existing:
                        continue
                    tipo = "AJUSTE_ENTRADA" if diferencia > 0 else "AJUSTE_SALIDA"
                    connection.execute(
                        text(
                            "INSERT INTO movimientos_inventario "
                            "(producto_id, tipo, cantidad, costo_unitario, "
                            "stock_anterior, stock_nuevo, referencia_origen, "
                            "motivo, fecha) VALUES "
                            "(:producto_id, :tipo, :cantidad, NULL, "
                            ":stock_anterior, :stock_nuevo, :referencia_origen, "
                            ":motivo, CURRENT_TIMESTAMP)"
                        ),
                        {
                            "producto_id": producto_id,
                            "tipo": tipo,
                            "cantidad": diferencia,
                            "stock_anterior": balances[producto_id],
                            "stock_nuevo": stock_actual,
                            "referencia_origen": reference,
                            "motivo": (
                                "Conciliación de stock al migrar el historial"
                            ),
                        },
                    )

                connection.execute(text("DROP TABLE entradas"))
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.exec_driver_sql("PRAGMA foreign_keys=ON")
            connection.commit()

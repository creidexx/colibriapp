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

            if table_name == "clientes" and "whatsapp" in existing_columns:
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

        if "productos" in table_names:
            producto_columns = table_columns["productos"]
            product_migrations = {
                "marca": "VARCHAR",
                "precio_compra": "FLOAT",
                "categoria_id": "INTEGER",
                "atributos_json": "JSON",
            }
            for column_name, column_type in product_migrations.items():
                if column_name not in producto_columns:
                    default = " DEFAULT '{}'" if column_name == "atributos_json" else ""
                    connection.execute(
                        text(
                            f'ALTER TABLE "productos" ADD COLUMN "{column_name}" '
                            f"{column_type}{default}"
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
    inspector = inspect(database_engine)
    with database_engine.begin() as connection:
        migrations = {
            "compras": {
                "referencia": "VARCHAR",
                "observaciones": "VARCHAR",
            },
            "compra_detalles": {
                "codigo_campana_proveedor": "VARCHAR",
            },
            "entradas": {
                "compra_id": "INTEGER REFERENCES compras(id)",
                "costo_unitario": "FLOAT",
            },
        }
        for table_name, columns in migrations.items():
            if table_name not in inspector.get_table_names():
                continue
            existing_columns = {
                column["name"] for column in inspector.get_columns(table_name)
            }
            for column_name, column_type in columns.items():
                if column_name not in existing_columns:
                    connection.execute(
                        text(
                            f'ALTER TABLE "{table_name}" ADD COLUMN "{column_name}" '
                            f"{column_type}"
                        )
                    )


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

from sqlalchemy import inspect, text


def migrate_contact_columns(database_engine):
    migrations = {
        "clientes": ("telefono", "whatsapp"),
        "proveedores": ("asesor_nombre", "telefono", "whatsapp"),
    }
    inspector = inspect(database_engine)
    with database_engine.begin() as connection:
        for table_name, column_names in migrations.items():
            if table_name not in inspector.get_table_names():
                continue
            existing_columns = {column["name"] for column in inspector.get_columns(table_name)}
            for column_name in column_names:
                if column_name not in existing_columns:
                    connection.execute(
                        text(f'ALTER TABLE "{table_name}" ADD COLUMN "{column_name}" VARCHAR')
                    )

        if "entradas" in inspector.get_table_names():
            entrada_columns = {
                column["name"] for column in inspector.get_columns("entradas")
            }
            if "tipo" not in entrada_columns:
                connection.execute(
                    text(
                        "ALTER TABLE entradas ADD COLUMN tipo VARCHAR "
                        "NOT NULL DEFAULT 'compra'"
                    )
                )
            if "motivo" not in entrada_columns:
                connection.execute(text("ALTER TABLE entradas ADD COLUMN motivo VARCHAR"))

        if "productos" in inspector.get_table_names():
            producto_columns = {
                column["name"] for column in inspector.get_columns("productos")
            }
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

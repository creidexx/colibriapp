from sqlalchemy import inspect, text


def migrate_contact_columns(database_engine):
    migrations = {
        "clientes": ("telefono", "whatsapp"),
        "proveedores": ("asesor_nombre", "telefono", "whatsapp"),
    }
    inspector = inspect(database_engine)
    with database_engine.begin() as connection:
        for table_name, column_names in migrations.items():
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

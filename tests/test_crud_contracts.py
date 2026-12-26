"""Pruebas de contratos CRUD aisladas sobre SQLite en memoria."""

import unittest
from unittest.mock import patch

from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from comun.esquemas_producto import (
    ProductoActualizacionEntrada,
    ProductoCreacionEntrada,
)
from consistencia.database import inicializar_base_datos
from consistencia.models import (
    Base,
    Categoria,
    Cliente,
    Compra,
    DetalleCompra,
    DetalleVenta,
    Producto,
    Proveedor,
    Venta,
    MovimientoInventario,
)
from cruds.crud_asesor import (
    crear_asesor,
    editar_asesor,
    listar_asesores_por_proveedor,
)
from cruds.crud_categoria import (
    crear_atributo_config,
    crear_categoria,
    listar_atributos_config,
)
from cruds.crud_cliente import crear_cliente, listar_clientes
from cruds.crud_compras import crear_compra, crear_detalle_compra, listar_compras
from cruds.crud_producto import crear_producto, editar_producto, listar_productos
from cruds.crud_proveedor import crear_proveedor, listar_proveedores
from cruds.crud_stock import crear_movimiento, listar_movimientos
from cruds.crud_ventas import (
    crear_detalle_venta,
    crear_venta,
    listar_ventas,
)
from services.compra_services import listar_compras as listar_compras_servicio
from services.stock_services import obtener_inventario
from services.venta_services import (
    listar_ventas as listar_ventas_servicio,
    obtener_historial_ventas_producto,
)


class CrudContractsTests(unittest.TestCase):
    """Comprueba mapeos del modelo, filtros y límites transaccionales CRUD."""

    def setUp(self):
        """Crea una base de datos y una sesión SQLite independientes."""
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.db = sessionmaker(bind=self.engine, expire_on_commit=False)()

    def tearDown(self):
        """Cierra la sesión y libera la base en memoria."""
        self.db.close()
        self.engine.dispose()

    def test_catalog_cruds_use_model_fields_and_flush_without_committing(self):
        """Verifica atributos de categoría y filtros de producto, preservando cero."""
        pendiente = crear_categoria("Temporal", db_session=self.db)
        pendiente_id = pendiente.id
        self.db.rollback()
        self.assertIsNone(self.db.get(Categoria, pendiente_id))

        categoria = crear_categoria("Perfumes", db_session=self.db)
        crear_atributo_config(
            categoria.id,
            "familia",
            "Familia olfativa",
            tipo_dato="texto",
            db_session=self.db,
        )
        producto = crear_producto(
            ProductoCreacionEntrada(
                nombre="Esencia",
                precio_venta=12.5,
                categoria_id=categoria.id,
                marca="Casa",
                atributos_json={"familia": "floral"},
            ),
            db_session=self.db,
        )
        self.assertEqual(
            [
                atributo.nombre_atributo
                for atributo in listar_atributos_config(
                    categoria.id, db_session=self.db
                )
            ],
            ["familia"],
        )
        self.assertEqual(
            [
                fila.id
                for fila in listar_productos(
                    categoria_id=categoria.id, db_session=self.db
                )
            ],
            [producto.id],
        )

        actualizado = editar_producto(
            producto.id,
            ProductoActualizacionEntrada(precio_venta=0),
            db_session=self.db,
        )
        self.assertEqual(actualizado.precio_venta, 0)

    def test_contact_cruds_match_provider_and_advisor_columns(self):
        """Comprueba el alta conjunta de proveedor/asesor y escrituras de contacto."""
        proveedor = crear_proveedor(
            "Distribuidora",
            nombre_asesor="Asesora inicial",
            telefono_asesor="555-0100",
            db_session=self.db,
        )
        asesor = crear_asesor(
            proveedor.id,
            "Asesor adicional",
            "555-0101",
            cargo_o_zona="Norte",
            db_session=self.db,
        )
        asesor = editar_asesor(
            asesor.id,
            telefono="555-0102",
            db_session=self.db,
        )
        cliente = crear_cliente("Cliente", "555-0200", db_session=self.db)

        self.assertEqual(
            [p.id for p in listar_proveedores(db_session=self.db)],
            [proveedor.id],
        )
        asesores = listar_asesores_por_proveedor(
            proveedor.id, db_session=self.db
        )
        self.assertEqual(
            [a.nombre for a in asesores],
            ["Asesora inicial", "Asesor adicional"],
        )
        self.assertEqual(asesores[1].id, asesor.id)
        self.assertEqual([c.id for c in listar_clientes(db_session=self.db)], [cliente.id])

    def test_purchase_and_stock_cruds_use_exact_model_columns_and_filters(self):
        """Comprueba columnas de campaña/Kardex y filtros por proveedor, producto y tipo."""
        proveedor = crear_proveedor(
            "Proveedor",
            nombre_asesor="Asesor",
            telefono_asesor="555-0300",
            db_session=self.db,
        )
        categoria = crear_categoria("Cuidado", db_session=self.db)
        producto = crear_producto(
            ProductoCreacionEntrada(
                nombre="Crema",
                precio_venta=20,
                categoria_id=categoria.id,
                marca=proveedor.nombre,
            ),
            db_session=self.db,
        )
        compra = crear_compra(
            proveedor.nombre,
            15,
            proveedor.id,
            referencia_campana="Campaña A",
            db_session=self.db,
        )
        detalle = crear_detalle_compra(
            compra.id,
            producto.id,
            3,
            5,
            15,
            codigo_campana_proveedor="COD-1",
            db_session=self.db,
        )
        movimiento = crear_movimiento(
            producto.id,
            "COMPRA",
            3,
            0,
            3,
            detalle_compra_id=detalle.id,
            db_session=self.db,
        )
        self.db.commit()

        self.assertEqual(compra.referencia_campana, "Campaña A")
        self.assertEqual(detalle.codigo_campana_proveedor, "COD-1")
        self.assertEqual(movimiento.id_detalle_compra, detalle.id)
        self.assertEqual(
            [
                fila.id
                for fila in listar_compras(
                    id_proveedor=proveedor.id,
                    producto_id=producto.id,
                    db_session=self.db,
                )
            ],
            [compra.id],
        )
        self.assertEqual(
            [
                fila.id
                for fila in listar_movimientos(
                    producto_id=producto.id,
                    tipo="compra",
                    db_session=self.db,
                )
            ],
            [movimiento.id],
        )

    def test_sales_crud_uses_client_and_detail_columns(self):
        """Comprueba venta, detalle y filtrado real por cliente."""
        cliente = crear_cliente("Compradora", "555-0400", db_session=self.db)
        producto = Producto(nombre="Perfume", precio_venta=25, stock_actual=2)
        self.db.add(producto)
        self.db.flush()
        venta = crear_venta(25, cliente.id, db_session=self.db)
        detalle = crear_detalle_venta(
            venta.id,
            producto.id,
            1,
            25,
            25,
            costo_unitario_referencia=10,
            db_session=self.db,
        )
        self.db.commit()

        self.assertEqual(detalle.venta_id, venta.id)
        self.assertEqual(detalle.producto_id, producto.id)
        self.assertEqual(
            [
                fila.id
                for fila in listar_ventas(
                    db_session=self.db, cliente_id=cliente.id
                )
            ],
            [venta.id],
        )

    def test_unitary_crud_rolls_back_non_integrity_commit_failures(self):
        """Revierte escrituras unitarias ante fallos de confirmación no-integridad."""
        with patch.object(
            self.db,
            "commit",
            side_effect=RuntimeError("fallo simulado de confirmación"),
        ), patch.object(self.db, "rollback", wraps=self.db.rollback) as rollback:
            with self.assertRaisesRegex(RuntimeError, "fallo simulado"):
                crear_cliente("Cliente pendiente", "555-0500", db_session=self.db)

        rollback.assert_called_once()
        self.assertEqual(listar_clientes(db_session=self.db), [])

    def test_database_enforces_foreign_keys_checks_and_normalized_uniqueness(self):
        """Comprueba restricciones del motor, no solo validaciones de servicios."""
        self.assertEqual(
            self.db.connection().exec_driver_sql("PRAGMA foreign_keys").scalar(),
            1,
        )
        with self.assertRaises(IntegrityError):
            self.db.add(
                Producto(
                    nombre="Producto huérfano",
                    categoria_id=999,
                    precio_venta=10,
                )
            )
            self.db.flush()
        self.db.rollback()

        with self.assertRaises(IntegrityError):
            self.db.add(Producto(nombre="Precio inválido", precio_venta=-1))
            self.db.flush()
        self.db.rollback()

        producto = Producto(nombre="Producto válido", precio_venta=1)
        self.db.add(producto)
        self.db.commit()
        with self.assertRaises(IntegrityError):
            self.db.add(
                MovimientoInventario(
                    producto_id=producto.id,
                    tipo="AJUSTE_ENTRADA",
                    cantidad=1,
                    stock_anterior=0,
                    stock_nuevo=2,
                )
            )
            self.db.flush()
        self.db.rollback()

        self.db.add(Proveedor(nombre="Casa de aromas"))
        self.db.commit()
        with self.assertRaises(IntegrityError):
            self.db.add(Proveedor(nombre=" CASA DE AROMAS "))
            self.db.flush()
        self.db.rollback()

    def test_database_initialization_does_not_migrate_existing_indexes(self):
        """No intenta recrear ni añadir índices en tablas ya existentes."""
        inicializar_base_datos(self.engine)
        with self.engine.begin() as conexion:
            conexion.exec_driver_sql(
                "DROP INDEX uq_categorias_nombre_normalizado"
            )
        inicializar_base_datos(self.engine)
        inicializar_base_datos(self.engine)
        with self.engine.connect() as conexion:
            indices = conexion.exec_driver_sql(
                "PRAGMA index_list(categorias)"
            ).all()
        self.assertNotIn(
            "uq_categorias_nombre_normalizado",
            {fila[1] for fila in indices},
        )
<<<<<<< HEAD

=======
>>>>>>> main
    def test_frequent_read_flows_eager_load_relationships_without_n_plus_one(self):
        """Mantiene constante la cantidad de SELECT al listar filas relacionadas."""
        proveedor = Proveedor(nombre="Distribuidor")
        categoria = Categoria(nombre="Fragancias")
        cliente = Cliente(nombre="Comprador", telefono="555-0600")
        producto = Producto(
            nombre="Perfume",
            categoria=categoria,
            marca="Distribuidor",
            precio_venta=20,
            stock_actual=3,
        )
        compra = Compra(
            proveedor=proveedor,
            proveedor_nombre=proveedor.nombre,
            total_pagado=10,
        )
        compra.detalles.append(
            DetalleCompra(
                producto=producto,
                cantidad_comprada=1,
                costo_unitario=10,
                subtotal=10,
            )
        )
        venta = Venta(cliente=cliente, total=20)
        venta.detalles.append(
            DetalleVenta(
                producto=producto,
                cantidad_vendida=1,
                precio_unitario=20,
                subtotal=20,
            )
        )
        self.db.add_all([compra, venta])
        self.db.commit()

        select_statements: list[str] = []

        def registrar_consulta(conn, cursor, statement, parameters, context, executemany):
            """Cuenta SELECT ejecutados durante el listado."""
            if statement.lstrip().upper().startswith("SELECT"):
                select_statements.append(statement)

        event.listen(self.engine, "before_cursor_execute", registrar_consulta)
        try:
            self.assertEqual(len(obtener_inventario(db_session=self.db)), 1)
            self.assertEqual(len(select_statements), 1)

            select_statements.clear()
            self.assertEqual(len(listar_compras_servicio(db_session=self.db)), 1)
            self.assertEqual(len(select_statements), 2)

            select_statements.clear()
            self.assertEqual(len(listar_ventas_servicio(db_session=self.db)), 1)
            self.assertEqual(len(select_statements), 2)

            select_statements.clear()
            self.assertEqual(
                len(obtener_historial_ventas_producto(producto.id, db_session=self.db)),
                1,
            )
            self.assertEqual(len(select_statements), 1)
        finally:
            event.remove(self.engine, "before_cursor_execute", registrar_consulta)


if __name__ == "__main__":
    unittest.main()

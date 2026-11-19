import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from consistencia.models import Base, Compra, Entrada, Producto, Proveedor, Venta
from controllers.compra_controller import CompraController
from services.compra_services import registrar_compra
from services.stock_services import (
    obtener_detalle,
    obtener_entradas_extra,
    obtener_inventario,
    obtener_movimientos,
    obtener_stock,
    registrar_entrada_extra,
    registrar_salida_extra,
)
from services.venta_services import registrar_venta


class FlujoInventarioTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine, expire_on_commit=False)
        self.db = self.Session()
        self.proveedor = Proveedor(nombre="Proveedor", correo_electronico="proveedor@example.com")
        self.db.add(self.proveedor)
        self.db.flush()
        self.producto = Producto(
            nombre="Perfume", precio_venta=25.0, proveedor_id=self.proveedor.id
        )
        self.db.add(self.producto)
        self.db.commit()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_compra_registra_detalle_y_aumenta_stock(self):
        compra = registrar_compra(
            self.proveedor.id,
            [{"producto_id": self.producto.id, "cantidad": 5, "costo_unitario": 8.5}],
            db_session=self.db,
        )

        self.assertEqual(compra.total, 42.5)
        self.assertEqual(len(compra.detalles), 1)
        self.assertEqual(obtener_stock(self.producto.id, db_session=self.db), 5)
        self.assertEqual(self.db.query(Entrada).count(), 1)

    def test_historial_de_compras_consulta_cabecera_y_detalle(self):
        compra = registrar_compra(
            self.proveedor.id,
            [{"producto_id": self.producto.id, "cantidad": 2, "costo_unitario": 8}],
            db_session=self.db,
        )

        self.assertEqual(CompraController.listar(db_session=self.db), [compra])
        self.assertIs(
            CompraController.obtener_por_id(compra.id, db_session=self.db),
            compra,
        )

    def test_venta_descuenta_lotes_fifo_y_totaliza(self):
        registrar_compra(
            self.proveedor.id,
            [{"producto_id": self.producto.id, "cantidad": 2, "costo_unitario": 8}],
            db_session=self.db,
        )
        registrar_compra(
            self.proveedor.id,
            [{"producto_id": self.producto.id, "cantidad": 4, "costo_unitario": 9}],
            db_session=self.db,
        )

        venta = registrar_venta(
            None,
            [{"producto_id": self.producto.id, "cantidad": 3, "precio_unitario": 25}],
            db_session=self.db,
        )

        lotes = self.db.query(Entrada).order_by(Entrada.id).all()
        self.assertEqual(venta.total, 75.0)
        self.assertEqual([lote.cantidad_restante for lote in lotes], [0, 3])
        self.assertEqual(obtener_stock(self.producto.id, db_session=self.db), 3)

    def test_historial_de_almacen_incluye_ventas_como_salidas(self):
        registrar_compra(
            self.proveedor.id,
            [{"producto_id": self.producto.id, "cantidad": 4, "costo_unitario": 8}],
            db_session=self.db,
        )
        venta = registrar_venta(
            None,
            [{"producto_id": self.producto.id, "cantidad": 2, "precio_unitario": 25}],
            db_session=self.db,
        )

        movimientos = obtener_movimientos(db_session=self.db)
        movimiento_venta = next(
            movimiento
            for movimiento in movimientos
            if movimiento["tipo"] == "venta"
        )

        self.assertEqual(movimiento_venta["cantidad"], -2)
        self.assertEqual(movimiento_venta["documento"], f"Venta #{venta.id}")
        self.assertEqual(
            {movimiento["tipo"] for movimiento in movimientos},
            {"compra", "venta"},
        )

    def test_falta_de_stock_revierte_la_venta_completa(self):
        registrar_compra(
            self.proveedor.id,
            [{"producto_id": self.producto.id, "cantidad": 1, "costo_unitario": 8}],
            db_session=self.db,
        )

        with self.assertRaisesRegex(ValueError, "Stock insuficiente"):
            registrar_venta(
                None,
                [{"producto_id": self.producto.id, "cantidad": 2, "precio_unitario": 25}],
                db_session=self.db,
            )

        self.assertEqual(self.db.query(Venta).count(), 0)
        self.assertEqual(obtener_stock(self.producto.id, db_session=self.db), 1)

    def test_inventario_incluye_productos_sin_entradas(self):
        inventario = obtener_inventario(db_session=self.db)
        self.assertEqual(len(inventario), 1)
        self.assertEqual(inventario[0]["nombre"], "Perfume")
        self.assertEqual(inventario[0]["stock"], 0)

    def test_detalle_de_inventario_muestra_stock_y_lotes(self):
        registrar_compra(
            self.proveedor.id,
            [{"producto_id": self.producto.id, "cantidad": 5, "costo_unitario": 8.5}],
            db_session=self.db,
        )

        detalle = obtener_detalle(self.producto.id, db_session=self.db)

        self.assertEqual(detalle["nombre"], "Perfume")
        self.assertEqual(detalle["proveedor"], "Proveedor")
        self.assertEqual(detalle["stock"], 5)
        self.assertEqual(len(detalle["entradas"]), 1)
        self.assertEqual(detalle["entradas"][0]["cantidad_ingresada"], 5)
        self.assertEqual(detalle["entradas"][0]["cantidad_restante"], 5)

    def test_entrada_extra_actualiza_stock_sin_crear_compra(self):
        entrada = registrar_entrada_extra(
            self.producto.id,
            "4",
            "inventario_inicial",
            "Conteo inicial",
            db_session=self.db,
        )

        self.assertEqual(entrada.tipo, "inventario_inicial")
        self.assertEqual(entrada.motivo, "Conteo inicial")
        self.assertEqual(obtener_stock(self.producto.id, db_session=self.db), 4)
        self.assertEqual(self.db.query(Compra).count(), 0)
        extras = obtener_entradas_extra(db_session=self.db)
        self.assertEqual(len(extras), 1)
        self.assertEqual(extras[0][1].id, self.producto.id)

        registrar_venta(
            None,
            [{"producto_id": self.producto.id, "cantidad": 1, "precio_unitario": 25}],
            db_session=self.db,
        )
        self.assertEqual(entrada.cantidad_restante, 3)
        self.assertEqual(self.db.query(Compra).count(), 0)

    def test_entrada_extra_rechaza_cantidad_no_entera(self):
        with self.assertRaisesRegex(ValueError, "entero"):
            registrar_entrada_extra(
                self.producto.id,
                "2.5",
                "entrada_extra",
                db_session=self.db,
            )
        self.assertEqual(obtener_stock(self.producto.id, db_session=self.db), 0)

    def test_salida_extra_descuenta_lotes_fifo_y_aparece_en_movimientos(self):
        registrar_compra(
            self.proveedor.id,
            [{"producto_id": self.producto.id, "cantidad": 2, "costo_unitario": 8}],
            db_session=self.db,
        )
        registrar_compra(
            self.proveedor.id,
            [{"producto_id": self.producto.id, "cantidad": 4, "costo_unitario": 9}],
            db_session=self.db,
        )

        salida = registrar_salida_extra(
            self.producto.id,
            "3",
            "Producto dañado",
            db_session=self.db,
        )

        lotes = self.db.query(Entrada).order_by(Entrada.id).all()
        self.assertEqual([lote.cantidad_restante for lote in lotes[:2]], [0, 3])
        self.assertEqual(salida.tipo, "salida_extra")
        self.assertEqual(salida.cantidad_ingresada, 3)
        self.assertEqual(salida.cantidad_restante, 0)
        self.assertEqual(salida.motivo, "Producto dañado")
        self.assertEqual(obtener_stock(self.producto.id, db_session=self.db), 3)
        self.assertEqual(
            [movimiento[0].id for movimiento in obtener_entradas_extra(db_session=self.db)],
            [salida.id],
        )

    def test_salida_extra_sin_stock_suficiente_revierte_el_movimiento(self):
        entrada = registrar_entrada_extra(
            self.producto.id,
            "2",
            "inventario_inicial",
            db_session=self.db,
        )

        with self.assertRaisesRegex(ValueError, "Stock insuficiente"):
            registrar_salida_extra(
                self.producto.id,
                "3",
                "Producto dañado",
                db_session=self.db,
            )

        self.assertEqual(entrada.cantidad_restante, 2)
        self.assertEqual(obtener_stock(self.producto.id, db_session=self.db), 2)
        self.assertEqual(
            self.db.query(Entrada).filter_by(tipo="salida_extra").count(),
            0,
        )

    def test_salida_extra_exige_motivo(self):
        with self.assertRaisesRegex(ValueError, "motivo"):
            registrar_salida_extra(
                self.producto.id,
                "1",
                "",
                db_session=self.db,
            )
        self.assertEqual(obtener_stock(self.producto.id, db_session=self.db), 0)

    def test_compra_no_permite_producto_de_otro_proveedor(self):
        otro = Proveedor(nombre="Otro", correo_electronico="otro@example.com")
        self.db.add(otro)
        self.db.commit()

        with self.assertRaisesRegex(ValueError, "no pertenece"):
            registrar_compra(
                otro.id,
                [{"producto_id": self.producto.id, "cantidad": 1, "costo_unitario": 8}],
                db_session=self.db,
            )

        self.assertEqual(self.db.query(Entrada).count(), 0)


if __name__ == "__main__":
    unittest.main()

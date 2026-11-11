import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from consistencia.models import Base, Entrada, Producto, Proveedor, Venta
from services.compra_services import registrar_compra
from services.stock_services import obtener_inventario, obtener_stock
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

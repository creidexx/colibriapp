"""Pruebas de operaciones de inventario, compras, ventas y devoluciones con sesiones SQLite aisladas."""

import unittest
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from consistencia.models import (
    Base,
    Cliente,
    Compra,
    Categoria,
    DevolucionCompra,
    DevolucionVenta,
    MovimientoInventario,
    Producto,
    Proveedor,
    Venta,
)
from controllers.compra_controller import CompraController
from controllers.producto_controller import ProductoController
from controllers.stock_controller import StockController
from controllers.venta_controller import VentaController
from cruds.crud_producto import (
    editar_producto as editar_producto_crud,
)
from services.compra_services import (
    registrar_compra,
    registrar_devolucion_compra,
)
from services.cliente_services import obtener_historial_compras_cliente
from services.producto_services import crear_producto_servicio
from services.producto_services import eliminar_producto_servicio
from services.stock_services import (
    obtener_detalle,
    obtener_entradas_extra,
    obtener_inventario,
    obtener_movimientos,
    obtener_stock,
    registrar_entrada_extra,
    registrar_salida_extra,
)
from services.excepciones import StockInsuficienteError
from services.excepciones import OperacionNoPermitidaError
from services.venta_services import (
    anular_venta,
    registrar_devolucion_venta,
    registrar_venta,
)


class FlujoInventarioTests(unittest.TestCase):
    """Agrupa los flujos integrales de inventario, compras, ventas y devoluciones."""
    def setUp(self):
        """Prepara una base SQLite en memoria y una sesión limpia para cada prueba."""
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine, expire_on_commit=False)
        self.db = self.Session()
        self.proveedor = Proveedor(nombre="Proveedor")
        self.db.add(self.proveedor)
        self.db.flush()
        self.categoria = Categoria(nombre="Perfumes")
        self.db.add(self.categoria)
        self.db.flush()
        self.producto = Producto(
            nombre="Perfume",
            precio_venta=25.0,
            categoria_id=self.categoria.id,
            marca=self.proveedor.nombre,
            stock_actual=0,
        )
        self.db.add(self.producto)
        self.db.commit()

    def tearDown(self):
        """Cierra la sesión y libera el motor SQLite creado por la prueba."""
        self.db.close()
        self.engine.dispose()

    def test_historial_compras_cliente_filtra_por_cliente_id(self):
        """Consulta las ventas usando el atributo cliente_id definido en Venta."""
        cliente = Cliente(nombre="Ana", telefono="555-0101")
        self.db.add(cliente)
        self.db.flush()
        venta = Venta(cliente_id=cliente.id, metodo_pago="Efectivo", total=25.0)
        self.db.add(venta)
        self.db.commit()

        historial = obtener_historial_compras_cliente(cliente.id, db_session=self.db)

        self.assertEqual(len(historial), 1)
        self.assertEqual(historial[0]["venta_id"], venta.id)
        self.assertEqual(historial[0]["total"], 25.0)

    def test_historial_compras_cliente_rechaza_cliente_inexistente(self):
        """Distingue un cliente inexistente de uno que no tiene compras."""
        with self.assertRaisesRegex(ValueError, "cliente con id 999 no existe"):
            obtener_historial_compras_cliente(999, db_session=self.db)

    def test_producto_nuevo_registra_stock_inicial_en_kardex(self):
        """Valida que crear producto con stock genere ajuste inicial y datos Kardex coherentes."""
        producto = ProductoController.crear(
            "Crema inicial",
            20.0,
            categoria_id=self.categoria.id,
            marca=self.proveedor.nombre,
            costo_actual=8.0,
            stock_actual=3,
            db_session=self.db,
        )

        self.assertEqual(producto["stock_actual"], 3)
        cargado = ProductoController.obtener(producto["id"], db_session=self.db)
        self.assertEqual(cargado["nombre"], "Crema inicial")
        self.assertEqual(
            ProductoController.buscar("Crema inicial", db_session=self.db)[0]["id"],
            producto["id"],
        )
        actualizado = ProductoController.editar(
            producto["id"],
            marca=self.proveedor.nombre,
            db_session=self.db,
        )
        self.assertEqual(actualizado["marca"], self.proveedor.nombre)

        movimiento = self.db.query(MovimientoInventario).one()
        self.assertEqual(movimiento.tipo, "AJUSTE_ENTRADA")
        self.assertEqual(movimiento.cantidad, 3)
        self.assertEqual((movimiento.stock_anterior, movimiento.stock_nuevo), (0, 3))

    def test_fallo_al_registrar_stock_inicial_revierte_producto_y_kardex(self):
        """Comprueba que un fallo al crear el movimiento revierta el producto y deje el Kardex vacío."""
        with patch(
            "services.producto_services.crear_movimiento",
            side_effect=RuntimeError("fallo de prueba"),
        ):
            with self.assertRaisesRegex(RuntimeError, "fallo de prueba"):
                crear_producto_servicio(
                    "Producto incompleto",
                    10.0,
                    categoria_id=self.categoria.id,
                    marca=self.proveedor.nombre,
                    stock_actual=2,
                    db_session=self.db,
                )

        self.assertIsNone(
            self.db.query(Producto)
            .filter(Producto.nombre == "Producto incompleto")
            .one_or_none()
        )
        self.assertEqual(self.db.query(MovimientoInventario).count(), 0)

    def test_crud_no_permite_editar_stock_fuera_del_servicio_de_inventario(self):
        """Exige que el CRUD rechace modificaciones directas de stock y conserve el saldo previo."""
        with self.assertRaisesRegex(ValueError, "servicios de inventario"):
            editar_producto_crud(
                self.producto.id,
                stock_actual=4,
                db_session=self.db,
            )

        self.assertEqual(self.producto.stock_actual, 0)

    def test_costo_no_se_edita_fuera_del_flujo_de_compras(self):
        """Exige que el costo solo cambie por compras y no mediante edición directa del producto."""
        with self.assertRaisesRegex(ValueError, "solo se actualiza al registrar una compra"):
            editar_producto_crud(
                self.producto.id,
                costo_actual=9.0,
                db_session=self.db,
            )

        self.assertIsNone(self.producto.costo_actual)

    def test_producto_con_movimientos_no_se_elimina_y_conserva_su_kardex(self):
        """Impide eliminar productos con historial y mantiene intactos sus movimientos."""
        registrar_entrada_extra(
            self.producto.id,
            2,
            "inventario_inicial",
            "Conteo de prueba",
            db_session=self.db,
        )

        with self.assertRaisesRegex(ValueError, "con historial"):
            eliminar_producto_servicio(self.producto.id, db_session=self.db)

        self.assertIsNotNone(self.db.get(Producto, self.producto.id))
        self.assertEqual(self.db.query(MovimientoInventario).count(), 1)

    def test_compra_registra_detalle_y_aumenta_stock(self):
        """Comprueba el detalle, el total pagado y el incremento de stock al registrar una compra."""
        compra = registrar_compra(
            self.proveedor.id,
            [{"producto_id": self.producto.id, "cantidad": 5, "costo_unitario": 8.5}],
            db_session=self.db,
        )

        self.assertEqual(compra.total_pagado, 42.5)
        self.assertEqual(len(compra.detalles), 1)
        self.assertEqual(obtener_stock(self.producto.id, db_session=self.db), 5)
        self.assertEqual(self.producto.stock_actual, 5)
        self.assertEqual(self.db.query(MovimientoInventario).count(), 1)

    def test_controlador_compras_registra_y_devuelve_resumen(self):
        """Comprueba que el controlador expone el registro de compra usado por la vista."""
        compra = CompraController.registrar(
            self.proveedor.id,
            [
                {
                    "producto_id": self.producto.id,
                    "cantidad": 2,
                    "costo_unitario": 8.5,
                }
            ],
            db_session=self.db,
        )

        self.assertIsNotNone(compra["id"])
        self.assertEqual(compra["total_pagado"], 17.0)
        self.assertEqual(self.producto.stock_actual, 2)

    def test_busqueda_de_compra_limita_productos_al_proveedor(self):
        """Solo lista en compras los productos asignados al proveedor seleccionado."""
        otro_proveedor = Proveedor(nombre="Proveedor alterno")
        otro_producto = Producto(
            nombre="Crema",
            marca=otro_proveedor.nombre,
            precio_venta=15.0,
            stock_actual=0,
        )
        self.db.add_all([otro_proveedor, otro_producto])
        self.db.commit()

        productos = CompraController.buscar_productos(
            self.proveedor.id,
            db_session=self.db,
        )
        productos_alternos = CompraController.buscar_productos(
            otro_proveedor.id,
            db_session=self.db,
        )

        self.assertEqual([producto["id"] for producto in productos], [self.producto.id])
        self.assertEqual(
            [producto["id"] for producto in productos_alternos],
            [otro_producto.id],
        )
        self.assertEqual(
            CompraController.buscar_productos(None, db_session=self.db),
            [],
        )

    def test_compra_rechaza_producto_asignado_a_otro_proveedor(self):
        """No permite mezclar productos de otro proveedor y evita escrituras parciales."""
        otro_proveedor = Proveedor(nombre="Proveedor alterno")
        self.db.add(otro_proveedor)
        self.db.flush()
        self.producto.marca = otro_proveedor.nombre
        self.db.commit()

        with self.assertRaisesRegex(ValueError, "no pertenece al proveedor"):
            registrar_compra(
                self.proveedor.id,
                [
                    {
                        "producto_id": self.producto.id,
                        "cantidad": 2,
                        "costo_unitario": 9.0,
                    }
                ],
                db_session=self.db,
            )

        self.assertEqual(self.db.query(Compra).count(), 0)
        self.assertEqual(self.db.query(MovimientoInventario).count(), 0)
        self.assertEqual(self.producto.stock_actual, 0)

    def test_compra_rechaza_proveedor_ausente_sin_cambios_parciales(self):
        """Impide registrar compras sin proveedor y conserva stock y Kardex."""
        with self.assertRaisesRegex(ValueError, "proveedor registrado"):
            registrar_compra(
                None,
                [
                    {
                        "producto_id": self.producto.id,
                        "cantidad": 2,
                        "costo_unitario": 9.0,
                    }
                ],
                db_session=self.db,
            )

        self.assertEqual(self.db.query(Compra).count(), 0)
        self.assertEqual(self.db.query(MovimientoInventario).count(), 0)
        self.assertEqual(self.producto.stock_actual, 0)

    def test_compra_inicializa_costo_si_el_stock_previo_no_tenia_costo(self):
        """Confirma que una primera compra establezca el costo cuando el stock previo no lo tenía."""
        self.producto.stock_actual = 5
        self.db.commit()

        registrar_compra(
            self.proveedor.id,
            [{"producto_id": self.producto.id, "cantidad": 2, "costo_unitario": 9.0}],
            db_session=self.db,
        )

        self.assertEqual(self.producto.costo_actual, 9.0)
        self.assertEqual(self.producto.stock_actual, 7)

    def test_historial_de_compras_consulta_cabecera_y_detalle(self):
        """Valida que el historial exponga la campaña, observaciones y código por detalle."""
        compra = registrar_compra(
            self.proveedor.id,
            [
                {
                    "producto_id": self.producto.id,
                    "cantidad": 2,
                    "costo_unitario": 8.0,
                    "codigo_campana_proveedor": "C14-02",
                }
            ],
            fecha="2026-11-18",
            referencia_campana="Campaña 14-2026",
            observaciones="Compra directa",
            db_session=self.db,
        )

        listado = CompraController.listar(db_session=self.db)
        self.assertEqual(len(listado), 1)
        self.assertEqual(listado[0]["referencia_campana"], "Campaña 14-2026")
        self.assertEqual(listado[0]["cantidad_unidades"], 2)

        detalle = CompraController.obtener_por_id(compra.id, db_session=self.db)
        self.assertEqual(detalle["observaciones"], "Compra directa")
        self.assertEqual(
            detalle["detalles"][0]["codigo_campana_proveedor"], "C14-02"
        )

    def test_compra_con_varios_productos_registra_costos_y_trazabilidad(self):
        """Comprueba costos, totales, stock y códigos de campaña para varios productos en una compra."""
        segundo = Producto(
            nombre="Crema",
            marca=self.proveedor.nombre,
            precio_venta=15.0,
            stock_actual=0,
        )
        self.db.add(segundo)
        self.db.commit()

        compra = registrar_compra(
            self.proveedor.id,
            [
                {
                    "producto_id": self.producto.id,
                    "cantidad": 3,
                    "costo_unitario": 8.5,
                    "codigo_campana_proveedor": "P-01",
                },
                {
                    "producto_id": segundo.id,
                    "cantidad": 4,
                    "costo_unitario": 0.0,
                    "codigo_campana_proveedor": "P-02",
                },
            ],
            referencia_campana="Campaña otoño",
            db_session=self.db,
        )

        movimientos = (
            self.db.query(MovimientoInventario)
            .filter(MovimientoInventario.tipo == "COMPRA")
            .order_by(MovimientoInventario.id)
            .all()
        )
        self.assertEqual(compra.total_pagado, 25.5)
        self.assertEqual(obtener_stock(self.producto.id, db_session=self.db), 3)
        self.assertEqual(obtener_stock(segundo.id, db_session=self.db), 4)
        self.assertEqual(
            [movimiento.costo_unitario for movimiento in movimientos],
            [8.5, 0.0],
        )
        self.assertEqual(
            [detalle.codigo_campana_proveedor for detalle in compra.detalles],
            ["P-01", "P-02"],
        )
        self.assertEqual(self.producto.costo_actual, 8.5)
        self.assertEqual(segundo.costo_actual, 0.0)

    def test_error_al_registrar_movimiento_revierte_compra_completa(self):
        """Exige reversión completa si falla el movimiento Kardex de una compra."""
        with patch(
            "services.compra_services.crear_movimiento",
            side_effect=RuntimeError("fallo de prueba"),
        ):
            with self.assertRaisesRegex(RuntimeError, "fallo de prueba"):
                registrar_compra(
                    self.proveedor.id,
                    [{"producto_id": self.producto.id, "cantidad": 2, "costo_unitario": 9.0}],
                    db_session=self.db,
                )

        self.assertEqual(self.db.query(Compra).count(), 0)
        self.assertEqual(self.db.query(MovimientoInventario).count(), 0)
        self.assertEqual(self.producto.stock_actual, 0)
        self.assertIsNone(self.producto.costo_actual)

    def test_fallo_en_item_revierte_toda_la_compra(self):
        """Verifica que un detalle inválido rechace toda la compra y no deje costos ni movimientos."""
        with self.assertRaisesRegex(ValueError, "cantidad"):
            registrar_compra(
                self.proveedor.id,
                [
                    {
                        "producto_id": self.producto.id,
                        "cantidad": 2,
                        "costo_unitario": 9.0,
                    },
                    {
                        "producto_id": self.producto.id,
                        "cantidad": 0,
                        "costo_unitario": 4.0,
                    },
                ],
                db_session=self.db,
            )

        self.assertEqual(self.db.query(Compra).count(), 0)
        self.assertEqual(self.db.query(MovimientoInventario).count(), 0)
        self.assertIsNone(self.producto.costo_actual)
        self.assertEqual(obtener_stock(self.producto.id, db_session=self.db), 0)

    def test_historial_filtra_compras_y_costos_por_producto(self):
        """Comprueba filtros por fechas y campaña además del historial ordenado de costos por producto."""
        registrar_compra(
            self.proveedor.id,
            [
                {
                    "producto_id": self.producto.id,
                    "cantidad": 2,
                    "costo_unitario": 8.0,
                    "codigo_campana_proveedor": "REV-1",
                }
            ],
            fecha="2026-11-18",
            referencia_campana="Campaña 14",
            db_session=self.db,
        )
        registrar_compra(
            self.proveedor.id,
            [
                {
                    "producto_id": self.producto.id,
                    "cantidad": 3,
                    "costo_unitario": 9.0,
                    "codigo_campana_proveedor": "REV-2",
                }
            ],
            fecha="2026-11-19",
            referencia_campana="Campaña 15",
            db_session=self.db,
        )

        compras = CompraController.listar(
            fecha_desde="2026-11-18",
            fecha_hasta="2026-11-18",
            termino="REV-1",
            db_session=self.db,
        )
        historial = CompraController.historial_producto(
            self.producto.id, db_session=self.db
        )

        self.assertEqual(len(compras), 1)
        self.assertEqual(compras[0]["referencia_campana"], "Campaña 14")
        self.assertEqual([item["costo_unitario"] for item in historial], [9.0, 8.0])

    def test_venta_descuenta_stock_unificado_y_totaliza(self):
        """Valida el total, las salidas sucesivas y el costo promedio tras una venta."""
        registrar_compra(
            self.proveedor.id,
            [{"producto_id": self.producto.id, "cantidad": 2, "costo_unitario": 8.0}],
            db_session=self.db,
        )
        registrar_compra(
            self.proveedor.id,
            [{"producto_id": self.producto.id, "cantidad": 4, "costo_unitario": 9.0}],
            db_session=self.db,
        )

        venta = registrar_venta(
            [{"producto_id": self.producto.id, "cantidad": 3, "precio_unitario": 25.0}],
            cliente_id=None,
            db_session=self.db,
        )

        self.assertEqual(venta.total, 75.0)
        movimientos = (
            self.db.query(MovimientoInventario)
            .order_by(MovimientoInventario.id)
            .all()
        )
        self.assertEqual(
            [movimiento.cantidad for movimiento in movimientos],
            [2, 4, -3],
        )
        self.assertEqual(
            [(m.stock_anterior, m.stock_nuevo) for m in movimientos],
            [(0, 2), (2, 6), (6, 3)],
        )
        self.assertEqual(self.producto.stock_actual, 3)
        self.assertEqual(self.producto.costo_actual, 8.67)
        self.assertEqual(obtener_stock(self.producto.id, db_session=self.db), 3)

    def test_controlador_pos_registra_y_devuelve_resumen_de_venta(self):
        """Comprueba el contrato de cobro que consume la vista de punto de venta."""
        self.producto.stock_actual = 2
        self.db.commit()

        venta = VentaController.registrar(
            items=[
                {
                    "producto_id": self.producto.id,
                    "cantidad": 1,
                    "precio_unitario": 25.0,
                }
            ],
            db_session=self.db,
        )

        self.assertIsNotNone(venta["id"])
        self.assertEqual(venta["total"], 25.0)
        self.assertEqual(self.producto.stock_actual, 1)

    def test_montos_de_compra_y_venta_rechazan_valores_no_finitos(self):
        """Rechaza NaN e infinito antes de escribir compra, venta o movimientos."""
        for costo in (float("nan"), float("inf")):
            with self.subTest(costo=costo):
                with self.assertRaisesRegex(ValueError, "finito"):
                    registrar_compra(
                        self.proveedor.id,
                        [
                            {
                                "producto_id": self.producto.id,
                                "cantidad": 1,
                                "costo_unitario": costo,
                            }
                        ],
                        db_session=self.db,
                    )
        self.assertEqual(self.db.query(Compra).count(), 0)

        registrar_entrada_extra(
            self.producto.id,
            2,
            "inventario_inicial",
            "Conteo de prueba",
            db_session=self.db,
        )
        for precio in (float("nan"), float("inf")):
            with self.subTest(precio=precio):
                with self.assertRaisesRegex(ValueError, "finito"):
                    registrar_venta(
                        [
                            {
                                "producto_id": self.producto.id,
                                "cantidad": 1,
                                "precio_unitario": precio,
                            }
                        ],
                        db_session=self.db,
                    )
        self.assertEqual(self.producto.stock_actual, 2)
        self.assertEqual(self.db.query(Venta).count(), 0)

    def test_listados_rechazan_rangos_de_fecha_invertidos(self):
        """Valida el orden de fechas en filtros de compras y ventas."""
        with self.assertRaisesRegex(ValueError, "fecha desde"):
            CompraController.listar(
                fecha_desde="2026-12-02",
                fecha_hasta="2026-12-01",
                db_session=self.db,
            )
        with self.assertRaisesRegex(ValueError, "fecha desde"):
            VentaController.listar(
                fecha_desde="2026-12-02",
                fecha_hasta="2026-12-01",
                db_session=self.db,
            )

    def test_anular_venta_devuelve_stock_y_registra_movimiento_una_sola_vez(self):
        """Comprueba devolución de stock al anular y que una segunda anulación sea rechazada sin duplicar Kardex."""
        registrar_entrada_extra(
            self.producto.id,
            "3",
            "inventario_inicial",
            "Inventario de prueba",
            db_session=self.db,
        )
        venta = registrar_venta(
            [{"producto_id": self.producto.id, "cantidad": 2, "precio_unitario": 25.0}],
            cliente_id=None,
            db_session=self.db,
        )

        anulada = anular_venta(venta.id, db_session=self.db)

        self.assertTrue(anulada["anulada"])
        self.assertEqual(self.producto.stock_actual, 3)
        movimiento = (
            self.db.query(MovimientoInventario)
            .filter_by(tipo="ANULACION_VENTA")
            .one()
        )
        self.assertEqual(movimiento.cantidad, 2)
        self.assertEqual((movimiento.stock_anterior, movimiento.stock_nuevo), (1, 3))

        with self.assertRaisesRegex(OperacionNoPermitidaError, "anulada"):
            anular_venta(venta.id, db_session=self.db)

        self.assertEqual(
            self.db.query(MovimientoInventario)
            .filter_by(tipo="ANULACION_VENTA")
            .count(),
            1,
        )

    def test_devoluciones_de_venta_parciales_reembolsan_precio_original_y_limita_unidades(self):
        """Verifica devoluciones parciales sucesivas, reembolso original y bloqueo al agotar unidades."""
        self.producto.stock_actual = 5
        self.db.commit()
        venta = registrar_venta(
            [{"producto_id": self.producto.id, "cantidad": 3, "precio_unitario": 25.0}],
            db_session=self.db,
        )
        detalle = venta.detalles[0]

        primera = VentaController.devolver(
            venta.id,
            [{"detalle_venta_id": detalle.id, "cantidad": 1}],
            "efectivo",
            db_session=self.db,
        )
        segunda = registrar_devolucion_venta(
            venta.id,
            [{"detalle_venta_id": detalle.id, "cantidad": 2}],
            "Transferencia",
            db_session=self.db,
        )

        self.assertEqual(primera["total_reembolsado"], 25.0)
        self.assertEqual(segunda["total_reembolsado"], 50.0)
        self.assertEqual(self.producto.stock_actual, 5)
        self.assertEqual(venta.estado, "DEVUELTA")
        detalle_actualizado = VentaController.obtener_por_id(
            venta.id, db_session=self.db
        )["detalles"][0]
        self.assertEqual(detalle_actualizado["cantidad_devuelta"], 3)
        self.assertEqual(detalle_actualizado["cantidad_disponible_devolucion"], 0)
        self.assertEqual(self.db.query(DevolucionVenta).count(), 2)

        with self.assertRaisesRegex(ValueError, "quedan 0"):
            registrar_devolucion_venta(
                venta.id,
                [{"detalle_venta_id": detalle.id, "cantidad": 1}],
                "Efectivo",
                db_session=self.db,
            )
        with self.assertRaisesRegex(ValueError, "ya tiene devoluciones"):
            anular_venta(venta.id, db_session=self.db)
        self.assertEqual(self.producto.stock_actual, 5)

    def test_error_de_kardex_revierte_devolucion_de_venta(self):
        """Exige que un fallo Kardex revierta stock y no cree devoluciones de venta."""
        self.producto.stock_actual = 3
        self.db.commit()
        venta = registrar_venta(
            [{"producto_id": self.producto.id, "cantidad": 1, "precio_unitario": 25.0}],
            db_session=self.db,
        )

        with patch(
            "services.venta_services.crear_movimiento",
            side_effect=RuntimeError("fallo de prueba"),
        ):
            with self.assertRaisesRegex(RuntimeError, "fallo de prueba"):
                registrar_devolucion_venta(
                    venta.id,
                    [{"detalle_venta_id": venta.detalles[0].id, "cantidad": 1}],
                    "Efectivo",
                    db_session=self.db,
                )

        self.assertEqual(self.producto.stock_actual, 2)
        self.assertEqual(self.db.query(DevolucionVenta).count(), 0)
        self.assertEqual(
            self.db.query(MovimientoInventario)
            .filter_by(tipo="DEVOLUCION_VENTA")
            .count(),
            0,
        )

    def test_devolucion_de_compra_recalcula_costo_y_limita_unidades(self):
        """Comprueba compensación, recalculo del costo, Kardex y límite de unidades devueltas a proveedor."""
        primera_compra = registrar_compra(
            self.proveedor.id,
            [{"producto_id": self.producto.id, "cantidad": 5, "costo_unitario": 8.0}],
            db_session=self.db,
        )
        registrar_compra(
            self.proveedor.id,
            [{"producto_id": self.producto.id, "cantidad": 5, "costo_unitario": 10.0}],
            db_session=self.db,
        )

        devolucion = CompraController.devolver(
            primera_compra.id,
            [{"detalle_compra_id": primera_compra.detalles[0].id, "cantidad": 2}],
            "Nota de crédito",
            referencia_compensacion="NC-28",
            db_session=self.db,
        )

        self.assertEqual(devolucion["monto_compensado"], 16.0)
        self.assertEqual(devolucion["tipo_compensacion"], "NOTA_CREDITO")
        self.assertEqual(devolucion["referencia_compensacion"], "NC-28")
        self.assertEqual(self.producto.stock_actual, 8)
        self.assertEqual(self.producto.costo_actual, 9.25)
        detalle_actualizado = CompraController.obtener_por_id(
            primera_compra.id, db_session=self.db
        )["detalles"][0]
        self.assertEqual(detalle_actualizado["cantidad_devuelta"], 2)
        self.assertEqual(detalle_actualizado["cantidad_disponible_devolucion"], 3)
        movimiento = (
            self.db.query(MovimientoInventario)
            .filter_by(tipo="DEVOLUCION_COMPRA")
            .one()
        )
        self.assertEqual(movimiento.cantidad, -2)
        self.assertEqual(movimiento.stock_nuevo, 8)

        with self.assertRaisesRegex(ValueError, "quedan 3"):
            registrar_devolucion_compra(
                primera_compra.id,
                [{"detalle_compra_id": primera_compra.detalles[0].id, "cantidad": 4}],
                "Reembolso",
                db_session=self.db,
            )
        self.assertEqual(self.producto.stock_actual, 8)
        self.assertEqual(self.db.query(DevolucionCompra).count(), 1)

    def test_devolucion_de_compra_sin_stock_no_crea_registros(self):
        """Impide devolver compra si no hay suficiente stock disponible y no genera registros."""
        compra = registrar_compra(
            self.proveedor.id,
            [{"producto_id": self.producto.id, "cantidad": 5, "costo_unitario": 8.0}],
            db_session=self.db,
        )
        registrar_venta(
            [{"producto_id": self.producto.id, "cantidad": 4, "precio_unitario": 25.0}],
            db_session=self.db,
        )

        with self.assertRaisesRegex(ValueError, "Stock insuficiente"):
            registrar_devolucion_compra(
                compra.id,
                [{"detalle_compra_id": compra.detalles[0].id, "cantidad": 2}],
                "Reembolso",
                db_session=self.db,
            )

        self.assertEqual(self.producto.stock_actual, 1)
        self.assertEqual(self.db.query(DevolucionCompra).count(), 0)

    def test_error_de_kardex_revierte_devolucion_de_compra(self):
        """Exige que un fallo Kardex conserve stock y costo sin registrar la devolución."""
        compra = registrar_compra(
            self.proveedor.id,
            [{"producto_id": self.producto.id, "cantidad": 3, "costo_unitario": 8.0}],
            db_session=self.db,
        )

        with patch(
            "services.compra_services.crear_movimiento",
            side_effect=RuntimeError("fallo de prueba"),
        ):
            with self.assertRaisesRegex(RuntimeError, "fallo de prueba"):
                registrar_devolucion_compra(
                    compra.id,
                    [{"detalle_compra_id": compra.detalles[0].id, "cantidad": 1}],
                    "Reembolso",
                    db_session=self.db,
                )

        self.assertEqual(self.producto.stock_actual, 3)
        self.assertEqual(self.producto.costo_actual, 8.0)
        self.assertEqual(self.db.query(DevolucionCompra).count(), 0)
        self.assertEqual(
            self.db.query(MovimientoInventario)
            .filter_by(tipo="DEVOLUCION_COMPRA")
            .count(),
            0,
        )

    def test_devolucion_de_compra_no_crea_valor_de_inventario_negativo(self):
        """Impide una devolución cuyo costo exceda el valor restante del inventario."""
        compra = registrar_compra(
            self.proveedor.id,
            [{"producto_id": self.producto.id, "cantidad": 2, "costo_unitario": 8.0}],
            db_session=self.db,
        )
        self.producto.costo_actual = 1.0
        self.db.commit()

        with self.assertRaisesRegex(ValueError, "excede el valor del inventario"):
            registrar_devolucion_compra(
                compra.id,
                [{"detalle_compra_id": compra.detalles[0].id, "cantidad": 1}],
                "Reembolso",
                db_session=self.db,
            )

        self.assertEqual(self.producto.stock_actual, 2)
        self.assertEqual(self.producto.costo_actual, 1.0)
        self.assertEqual(self.db.query(DevolucionCompra).count(), 0)

    def test_historial_de_almacen_incluye_ventas_como_salidas(self):
        """Comprueba que el Kardex combine compras y ventas con cantidades y documentos trazables."""
        registrar_compra(
            self.proveedor.id,
            [{"producto_id": self.producto.id, "cantidad": 4, "costo_unitario": 8.0}],
            db_session=self.db,
        )
        venta = registrar_venta(
            [{"producto_id": self.producto.id, "cantidad": 2, "precio_unitario": 25.0}],
            cliente_id=None,
            db_session=self.db,
        )

        movimientos = obtener_movimientos(db_session=self.db)
        movimiento_venta = next(
            movimiento
            for movimiento in movimientos
            if movimiento["tipo"] == "VENTA"
        )

        self.assertEqual(movimiento_venta["cantidad"], -2)
        self.assertIn(f"VENTA:{venta.id}:", movimiento_venta["documento"])
        self.assertEqual(
            {movimiento["tipo"] for movimiento in movimientos},
            {"COMPRA", "VENTA"},
        )

    def test_historial_de_ventas_por_producto(self):
        """Verifica que el historial por producto incluya cliente, cantidades y subtotales ordenados."""
        cliente = Cliente(nombre="Ana", telefono="555-0101")
        self.db.add(cliente)
        self.db.commit()

        registrar_compra(
            self.proveedor.id,
            [{"producto_id": self.producto.id, "cantidad": 5, "costo_unitario": 8.0}],
            db_session=self.db,
        )
        venta_anterior = registrar_venta(
            [{"producto_id": self.producto.id, "cantidad": 2, "precio_unitario": 25.0}],
            cliente_id=cliente.id,
            db_session=self.db,
        )
        venta_reciente = registrar_venta(
            [{"producto_id": self.producto.id, "cantidad": 1, "precio_unitario": 30.0}],
            cliente_id=None,
            db_session=self.db,
        )

        historial = VentaController.historial_producto(
            self.producto.id, db_session=self.db
        )

        self.assertEqual(
            [fila["venta_id"] for fila in historial],
            [venta_reciente.id, venta_anterior.id],
        )
        self.assertEqual(
            [fila["cliente_nombre"] for fila in historial],
            ["Mostrador / Sin cliente", "Ana"],
        )
        self.assertEqual([fila["cantidad_vendida"] for fila in historial], [1, 2])
        self.assertEqual([fila["subtotal"] for fila in historial], [30.0, 50.0])

    def test_falta_de_stock_revierte_la_venta_completa(self):
        """Exige rechazo completo ante faltante de stock sin ventas ni movimientos parciales."""
        registrar_compra(
            self.proveedor.id,
            [{"producto_id": self.producto.id, "cantidad": 1, "costo_unitario": 8.0}],
            db_session=self.db,
        )

        with self.assertRaisesRegex(StockInsuficienteError, "Stock insuficiente"):
            registrar_venta(
                [{"producto_id": self.producto.id, "cantidad": 2, "precio_unitario": 25.0}],
                cliente_id=None,
                db_session=self.db,
            )

        self.assertEqual(self.db.query(Venta).count(), 0)
        self.assertEqual(obtener_stock(self.producto.id, db_session=self.db), 1)
        self.assertEqual(self.producto.stock_actual, 1)

    def test_compra_y_venta_rechazan_cantidades_fraccionarias(self):
        """Comprueba que compras y ventas exijan cantidades enteras en sus servicios."""
        with self.assertRaisesRegex(ValueError, "número entero"):
            registrar_compra(
                self.proveedor.id,
                [{"producto_id": self.producto.id, "cantidad": 1.5, "costo_unitario": 8.0}],
                db_session=self.db,
            )

        with self.assertRaisesRegex(ValueError, "número entero"):
            registrar_venta(
                [{"producto_id": self.producto.id, "cantidad": 1.5}],
                db_session=self.db,
            )

        self.assertEqual(self.db.query(Compra).count(), 0)
        self.assertEqual(self.db.query(Venta).count(), 0)
        self.assertEqual(self.db.query(MovimientoInventario).count(), 0)
        self.assertEqual(self.producto.stock_actual, 0)

    def test_error_al_registrar_movimiento_revierte_venta_completa(self):
        """Exige que un fallo Kardex revierta el producto, la venta y los movimientos."""
        self.producto.stock_actual = 5
        self.db.commit()

        with patch(
            "services.venta_services.crear_movimiento",
            side_effect=RuntimeError("fallo de prueba"),
        ):
            with self.assertRaisesRegex(RuntimeError, "fallo de prueba"):
                registrar_venta(
                    [{"producto_id": self.producto.id, "cantidad": 2}],
                    db_session=self.db,
                )

        self.assertEqual(self.db.query(Venta).count(), 0)
        self.assertEqual(self.db.query(MovimientoInventario).count(), 0)
        self.assertEqual(self.producto.stock_actual, 5)

    def test_venta_agrupa_items_repetidos_al_validar_stock(self):
        """Comprueba que cantidades del mismo producto se sumen antes de validar disponibilidad."""
        self.producto.stock_actual = 5
        self.db.commit()

        with self.assertRaisesRegex(ValueError, "Stock insuficiente"):
            registrar_venta(
                [
                    {"producto_id": self.producto.id, "cantidad": 4},
                    {"producto_id": self.producto.id, "cantidad": 4},
                ],
                db_session=self.db,
            )

        self.assertEqual(self.db.query(Venta).count(), 0)
        self.assertEqual(self.producto.stock_actual, 5)

    def test_inventario_incluye_productos_sin_entradas(self):
        """Verifica que el inventario incluya productos con saldo cero aunque no tengan movimientos."""
        inventario = obtener_inventario(db_session=self.db)
        self.assertEqual(len(inventario), 1)
        self.assertEqual(inventario[0]["nombre"], "Perfume")
        self.assertEqual(inventario[0]["stock"], 0)

        listado_controlador = StockController.listar(db_session=self.db)
        self.assertEqual(listado_controlador[0]["id"], self.producto.id)
        self.assertEqual(listado_controlador[0]["nombre"], "Perfume")
        self.assertIn("marca", listado_controlador[0])

    def test_detalle_de_inventario_muestra_movimientos_y_stock(self):
        """Comprueba el resumen de stock y los movimientos asociados al detalle de un producto."""
        registrar_compra(
            self.proveedor.id,
            [{"producto_id": self.producto.id, "cantidad": 5, "costo_unitario": 8.5}],
            db_session=self.db,
        )

        detalle = obtener_detalle(self.producto.id, db_session=self.db)

        self.assertEqual(detalle["nombre"], "Perfume")
        self.assertEqual(detalle["stock"], 5)
        self.assertEqual(len(detalle["movimientos"]), 1)
        self.assertEqual(detalle["movimientos"][0]["cantidad"], 5)

    def test_entrada_extra_actualiza_stock_sin_crear_compra(self):
        """Valida ajustes positivos independientes de compras y su consulta en entradas extra."""
        entrada = registrar_entrada_extra(
            self.producto.id,
            "4",
            "inventario_inicial",
            "Conteo inicial",
            db_session=self.db,
        )

        self.assertEqual(entrada.tipo, "AJUSTE_ENTRADA")
        self.assertEqual(entrada.motivo, "Conteo inicial")
        self.assertEqual(obtener_stock(self.producto.id, db_session=self.db), 4)
        self.assertEqual(self.db.query(Compra).count(), 0)

        extras = obtener_entradas_extra(db_session=self.db)
        self.assertEqual(len(extras), 1)
        self.assertEqual(extras[0]["producto_id"], self.producto.id)
        self.assertEqual(extras[0]["producto"], self.producto.nombre)

        registrar_venta(
            [{"producto_id": self.producto.id, "cantidad": 1, "precio_unitario": 25.0}],
            cliente_id=None,
            db_session=self.db,
        )
        self.assertEqual(self.producto.stock_actual, 3)
        self.assertEqual(self.db.query(Compra).count(), 0)

    def test_entrada_extra_rechaza_cantidad_no_entera(self):
        """Exige que las entradas extra tengan cantidades enteras y no alteren el stock si fallan."""
        with self.assertRaisesRegex(ValueError, "entero"):
            registrar_entrada_extra(
                self.producto.id,
                "2.5",
                "entrada_extra",
                "Reposición",
                db_session=self.db,
            )
        self.assertEqual(obtener_stock(self.producto.id, db_session=self.db), 0)

    def test_entrada_extra_exige_tipo_reconocido_y_motivo(self):
        """Rechaza ajustes sin clasificación válida o motivo sin alterar existencias."""
        for tipo, motivo, mensaje in (
            ("otro", "Conteo", "tipo de ajuste"),
            ("entrada_extra", "  ", "motivo"),
        ):
            with self.subTest(tipo=tipo, motivo=motivo):
                with self.assertRaisesRegex(ValueError, mensaje):
                    registrar_entrada_extra(
                        self.producto.id,
                        1,
                        tipo,
                        motivo,
                        db_session=self.db,
                    )
        self.assertEqual(obtener_stock(self.producto.id, db_session=self.db), 0)

    def test_salida_extra_descuenta_stock_y_aparece_en_movimientos(self):
        """Comprueba ajustes negativos con motivo y su presencia en el Kardex consolidado."""
        registrar_compra(
            self.proveedor.id,
            [{"producto_id": self.producto.id, "cantidad": 2, "costo_unitario": 8.0}],
            db_session=self.db,
        )
        registrar_compra(
            self.proveedor.id,
            [{"producto_id": self.producto.id, "cantidad": 4, "costo_unitario": 9.0}],
            db_session=self.db,
        )

        salida = registrar_salida_extra(
            self.producto.id,
            "3",
            "Producto dañado",
            db_session=self.db,
        )

        movimientos = (
            self.db.query(MovimientoInventario)
            .order_by(MovimientoInventario.id)
            .all()
        )
        self.assertEqual(
            [movimiento.cantidad for movimiento in movimientos],
            [2, 4, -3],
        )
        self.assertEqual(salida.tipo, "AJUSTE_SALIDA")
        self.assertEqual(salida.cantidad, -3)
        self.assertEqual(salida.motivo, "Producto dañado")
        self.assertEqual(obtener_stock(self.producto.id, db_session=self.db), 3)
        self.assertEqual(self.producto.stock_actual, 3)
        self.assertEqual(
            [movimiento["id"] for movimiento in obtener_entradas_extra(db_session=self.db)],
            [salida.id],
        )

    def test_salida_extra_sin_stock_suficiente_revierte_el_movimiento(self):
        """Impide salidas mayores al stock disponible y no registra el ajuste rechazado."""
        registrar_entrada_extra(
            self.producto.id,
            "2",
            "inventario_inicial",
            "Conteo de prueba",
            db_session=self.db,
        )

        with self.assertRaisesRegex(StockInsuficienteError, "Stock insuficiente"):
            registrar_salida_extra(
                self.producto.id,
                "3",
                "Producto dañado",
                db_session=self.db,
            )

        self.assertEqual(self.producto.stock_actual, 2)
        self.assertEqual(obtener_stock(self.producto.id, db_session=self.db), 2)
        self.assertEqual(
            self.db.query(MovimientoInventario)
            .filter_by(tipo="AJUSTE_SALIDA")
            .count(),
            0,
        )

    def test_salida_extra_exige_motivo(self):
        """Exige un motivo válido para una salida extra y conserva el stock ante el rechazo."""
        with self.assertRaisesRegex(ValueError, "motivo"):
            registrar_salida_extra(
                self.producto.id,
                "1",
                "",
                db_session=self.db,
            )
        self.assertEqual(obtener_stock(self.producto.id, db_session=self.db), 0)


if __name__ == "__main__":
    unittest.main()
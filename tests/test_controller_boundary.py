"""Pruebas de errores y contratos de salida de los controladores."""

from datetime import datetime
from decimal import Decimal
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from comun.errores import DatoObligatorioError, ErrorValidacion
from comun.normalizacion import normalizar_texto_obligatorio
from controllers.clientes_controller import ClienteController
from controllers.stock_controller import StockController
from services.excepciones import ErrorColibri, StockInsuficienteError
from sqlalchemy.exc import IntegrityError, SQLAlchemyError


class ControllerBoundaryTests(unittest.TestCase):
    """Comprueba la propagación de errores y los resultados JSON-ready."""

    def test_no_convierte_value_error_inesperado_en_error_de_dominio(self) -> None:
        """Un ValueError técnico del servicio conserva su tipo y mensaje."""
        with patch(
            "controllers.clientes_controller.srv_crear_cliente",
            side_effect=ValueError("Nombre obligatorio."),
        ):
            with self.assertRaisesRegex(ValueError, "Nombre obligatorio") as contexto:
                ClienteController.crear(" ", "555-0100")
        self.assertNotIsInstance(contexto.exception, ErrorColibri)

    def test_no_convierte_integrity_error_en_error_de_negocio(self) -> None:
        """Los errores de integridad conservan su tipo técnico original."""
        error_db = IntegrityError("INSERT", {}, Exception("unique"))
        with patch(
            "controllers.clientes_controller.srv_eliminar_cliente",
            side_effect=error_db,
        ):
            with self.assertRaises(IntegrityError) as contexto:
                ClienteController.eliminar(1)
        self.assertIs(contexto.exception, error_db)

    def test_propaga_error_sqlalchemy_sin_ocultar_el_detalle(self) -> None:
        """Los errores SQL inesperados permanecen visibles para depuración."""
        error_db = SQLAlchemyError("internal")
        with patch(
            "controllers.clientes_controller.srv_obtener_clientes",
            side_effect=error_db,
        ):
            with self.assertRaises(SQLAlchemyError) as contexto:
                ClienteController.listar()
        self.assertIs(contexto.exception, error_db)

    def test_preserva_excepciones_de_dominio_y_sus_codigos(self) -> None:
        """La frontera conserva el tipo y código estable de errores de dominio."""
        error_dominio = StockInsuficienteError("Stock insuficiente.")
        with patch(
            "controllers.clientes_controller.srv_obtener_clientes",
            side_effect=error_dominio,
        ):
            with self.assertRaises(StockInsuficienteError) as contexto:
                ClienteController.listar()
        self.assertIs(contexto.exception, error_dominio)
        self.assertEqual(error_dominio.mensaje, "Stock insuficiente.")
        self.assertEqual(error_dominio.codigo, "STOCK_INSUFICIENTE")
        self.assertIsInstance(error_dominio, ErrorColibri)

    def test_campo_requerido_vacio_es_un_error_especifico(self) -> None:
        """Los textos vacíos se tipan como campos obligatorios ausentes."""
        with self.assertRaises(DatoObligatorioError) as contexto:
            normalizar_texto_obligatorio("   ", "nombre")
        self.assertEqual(contexto.exception.codigo, "DATO_OBLIGATORIO")
        self.assertIsInstance(contexto.exception, ErrorValidacion)

    def test_serializa_fechas_y_decimales_en_diccionarios(self) -> None:
        """Las salidas serializadas pueden codificarse con la biblioteca JSON."""
        datos = [{"fecha": datetime(2026, 12, 25, 9, 30), "saldo": Decimal("12.50")}]
        with patch(
            "controllers.clientes_controller.srv_obtener_clientes",
            return_value=datos,
        ):
            resultado = ClienteController.listar()

        self.assertEqual(resultado[0]["fecha"], "2026-12-25T09:30:00")
        self.assertEqual(resultado[0]["saldo"], 12.5)
        json.dumps(resultado)

    def test_rechaza_entidades_orm_y_numeros_no_finitos(self) -> None:
        """Evita devolver entidades ORM y números no válidos para JSON estricto."""
        entidad_orm = type("EntidadORM", (), {"__mapper__": object()})()
        resultados = (
            [entidad_orm],
            [{"saldo": float("nan")}],
            [{"saldo": Decimal("Infinity")}],
        )

        for resultado in resultados:
            with self.subTest(resultado=resultado):
                with patch(
                    "controllers.clientes_controller.srv_obtener_clientes",
                    return_value=resultado,
                ):
                    with self.assertRaises(TypeError):
                        ClienteController.listar()

    def test_stock_devuelve_diccionario_en_vez_de_movimiento_orm(self) -> None:
        """El registro de ajustes no expone la instancia del modelo SQLAlchemy."""
        movimiento = SimpleNamespace(
            id=5,
            producto_id=8,
            tipo="AJUSTE_ENTRADA",
            cantidad=3,
            stock_anterior=1,
            stock_nuevo=4,
            costo_unitario=Decimal("7.25"),
            motivo="Conteo",
            referencia_origen="AJUSTE_ENTRADA",
            fecha=datetime(2026, 12, 25, 9, 30),
        )
        with patch(
            "controllers.stock_controller.srv_registrar_entrada",
            return_value=movimiento,
        ):
            resultado = StockController.registrar_entrada_extra(
                8, 3, "inventario_inicial", "Conteo"
            )

        self.assertEqual(resultado["id"], 5)
        self.assertEqual(resultado["stock_anterior"], 1)
        self.assertEqual(resultado["stock_nuevo"], 4)
        self.assertEqual(resultado["costo_unitario"], 7.25)
        self.assertEqual(resultado["fecha"], "2026-12-25T09:30:00")
        json.dumps(resultado)


if __name__ == "__main__":
    unittest.main()

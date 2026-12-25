"""Pruebas de errores y contratos de salida de los controladores."""

from datetime import datetime
from decimal import Decimal
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from comun.errores import ErrorAplicacion, ErrorValidacion, ReglaNegocioError
from controllers.clientes_controller import ClienteController
from controllers.stock_controller import StockController
from sqlalchemy.exc import IntegrityError, SQLAlchemyError


class ControllerBoundaryTests(unittest.TestCase):
    """Comprueba la traducción de errores y los resultados JSON-ready."""

    def test_traduce_error_de_validacion_sin_perder_su_mensaje(self) -> None:
        """Los ValueError de servicios se exponen como ErrorValidacion."""
        with patch(
            "controllers.clientes_controller.srv_crear_cliente",
            side_effect=ValueError("Nombre obligatorio."),
        ):
            with self.assertRaisesRegex(ErrorValidacion, "Nombre obligatorio"):
                ClienteController.crear(" ", "555-0100")

    def test_traduce_restriccion_de_integridad_a_regla_de_negocio(self) -> None:
        """Los conflictos de integridad se distinguen de errores de validación."""
        error_db = IntegrityError("INSERT", {}, Exception("unique"))
        with patch(
            "controllers.clientes_controller.srv_eliminar_cliente",
            side_effect=error_db,
        ):
            with self.assertRaises(ReglaNegocioError):
                ClienteController.eliminar(1)

    def test_traduce_errores_sqlalchemy_a_error_de_aplicacion(self) -> None:
        """Los errores SQL no se filtran sin normalizar desde el controlador."""
        with patch(
            "controllers.clientes_controller.srv_obtener_clientes",
            side_effect=SQLAlchemyError("internal"),
        ):
            with self.assertRaises(ErrorAplicacion) as contexto:
                ClienteController.listar()
        self.assertNotIn("internal", str(contexto.exception))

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

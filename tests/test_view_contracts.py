"""Pruebas de contratos de presentación entre vistas y controladores."""

import queue
from types import MethodType, SimpleNamespace
import unittest
from unittest.mock import patch

from views.busqueda_inteligente_view import BusquedaInteligenteView
from views.main_view import MainView
from views.stock_detalle_window import StockDetalleWindow
from views.ventas_view import VentasView


class VariableFalsa:
    """Variable mínima para probar callbacks sin iniciar Tk."""

    def __init__(self, valor="") -> None:
        """Guarda el valor inicial."""
        self.valor = valor

    def get(self):
        """Devuelve el valor guardado."""
        return self.valor

    def set(self, valor) -> None:
        """Reemplaza el valor guardado."""
        self.valor = valor


class TablaFalsa:
    """Tabla mínima que conserva filas y etiquetas insertadas."""

    def __init__(self) -> None:
        """Inicializa el mapa de filas."""
        self.filas = {}

    def get_children(self):
        """Devuelve los identificadores de las filas actuales."""
        return tuple(self.filas)

    def delete(self, *identificadores) -> None:
        """Elimina filas indicadas o vacía la tabla."""
        if identificadores:
            for identificador in identificadores:
                self.filas.pop(identificador, None)
        else:
            self.filas.clear()

    def insert(self, _parent, _indice, iid=None, values=(), tags=()) -> None:
        """Guarda la fila y sus etiquetas."""
        identificador = iid or str(len(self.filas))
        self.filas[identificador] = {"values": values, "tags": tags}


class WidgetFalso:
    """Widget mínimo para comprobar que la vista de error ocupa el panel."""

    def __init__(self) -> None:
        """Prepara el registro de opciones de empaquetado."""
        self.pack_args = None

    def pack(self, **kwargs) -> None:
        """Registra las opciones con las que se muestra el widget."""
        self.pack_args = kwargs


class ViewContractTests(unittest.TestCase):
    """Verifica límites de presentación y adaptación de datos."""

    def test_fallo_al_abrir_vista_muestra_error_y_reintento(self) -> None:
        """No deja vacío el contenido cuando falla la construcción de una vista."""
        widgets = []

        class VistaRota:
            """Vista simulada que falla antes de terminar de construirse."""

            def __init__(self, _parent) -> None:
                """Simula una vista cuya consulta inicial falla."""
                raise RuntimeError("falló la consulta inicial")

        def crear_widget(*_args, **_kwargs):
            """Crea y registra un widget falso."""
            widget = WidgetFalso()
            widgets.append(widget)
            return widget

        main = SimpleNamespace(
            content=object(),
            clear_content=lambda: None,
            _actualizar_cabecera=lambda *_args, **_kwargs: None,
        )
        with (
            patch("views.main_view.tk.Frame", side_effect=crear_widget),
            patch("views.main_view.tk.Label", side_effect=crear_widget),
            patch("views.main_view.crear_boton", side_effect=crear_widget),
        ):
            MainView._mostrar(main, VistaRota, "Compras")

        self.assertTrue(widgets)
        self.assertEqual(widgets[0].pack_args["expand"], True)

    def test_busqueda_manual_sin_release_informa_que_esta_actualizada(self) -> None:
        """Confirma al usuario el resultado de una consulta manual sin novedades."""
        eventos: queue.Queue[tuple[None, None, bool]] = queue.Queue()
        eventos.put((None, None, True))
        botones: list[dict[str, object]] = []
        view = SimpleNamespace(
            _comprobacion_programada=True,
            _consulta_actualizacion_en_curso=True,
            _eventos_actualizacion=eventos,
            winfo_exists=lambda: True,
            boton_actualizaciones=SimpleNamespace(
                configure=lambda **kwargs: botones.append(kwargs)
            ),
        )

        with patch("views.main_view.messagebox.showinfo") as mostrar_aviso:
            MainView._procesar_resultado_actualizacion(view)

        mostrar_aviso.assert_called_once()
        self.assertIn("versión más reciente", mostrar_aviso.call_args.args[1])
        self.assertFalse(view._consulta_actualizacion_en_curso)
        self.assertEqual(botones[-1]["state"], "normal")

    def test_busqueda_pos_no_modifica_la_seleccion_ni_el_carrito(self) -> None:
        """La consulta rápida mantiene aislados los resultados del cobro activo."""
        producto = {
            "id": 5,
            "nombre": "Aroma",
            "marca": "Casa",
            "activo": True,
            "stock_actual": 4,
        }
        seleccionado = VariableFalsa("2 - Otro")
        lineas = {"0": {"producto_id": 2, "cantidad": 1}}
        view = SimpleNamespace(
            busqueda_producto_var=VariableFalsa("aroma"),
            resultados_catalogo={},
            tabla_catalogo=TablaFalsa(),
            producto_var=seleccionado,
            lineas=lineas,
            productos={"2": {"id": 2, "nombre": "Otro"}},
        )
        with patch(
            "views.ventas_view.ProductoController.buscar",
            return_value=[producto],
        ):
            VentasView.buscar_productos(view)

        self.assertEqual(view.tabla_catalogo.filas["5"]["values"], ("Aroma (Casa)", 4))
        self.assertEqual(seleccionado.get(), "2 - Otro")
        self.assertEqual(view.lineas, lineas)
        self.assertNotIn("5", view.productos)

    def test_linea_de_pos_no_repite_validacion_de_stock_en_la_vista(self) -> None:
        """El carrito captura la línea y deja la disponibilidad al servicio."""
        tabla = TablaFalsa()
        total = VariableFalsa()
        producto = {"id": 5, "nombre": "Aroma", "stock_actual": 1}
        lineas = {}
        view = SimpleNamespace(
            producto_var=VariableFalsa("5 - Aroma"),
            productos={"5": producto},
            cantidad_var=VariableFalsa("3"),
            precio_var=VariableFalsa("12.50"),
            lineas=lineas,
            siguiente_linea=0,
            tabla=tabla,
            total_var=total,
        )
        view.actualizar_total = lambda: total.set(
            f"Total: ${sum(linea['cantidad'] * linea['precio_unitario'] for linea in lineas.values()):.2f}"
        )

        VentasView.agregar_linea(view)

        self.assertEqual(len(lineas), 1)
        self.assertEqual(tabla.filas["0"]["values"][-1], 1)
        self.assertEqual(total.get(), "Total: $37.50")

    def test_busqueda_inteligente_etiqueta_sugerencias_y_muestra_stock(self) -> None:
        """Los productos parecidos se distinguen explícitamente de los exactos."""
        tabla = TablaFalsa()
        resultado = {
            "id": 8,
            "nombre": "Rosa suave",
            "marca": "Casa",
            "categoria_id": 3,
            "precio_venta": 20.0,
            "stock_actual": 2,
        }
        view = SimpleNamespace(
            nombre_var=VariableFalsa("aroma"),
            proveedor_var=VariableFalsa("Todos"),
            categoria_var=VariableFalsa("Todas"),
            solo_stock_var=VariableFalsa(False),
            permitir_parecidos_var=VariableFalsa(True),
            _campos_dinamicos={},
            _mapa_categorias={},
            _mapa_categorias_por_id={3: "Perfumes"},
            _mapa_proveedores_por_id={},
            tabla=tabla,
            _resultados=[],
            _resultados_por_iid={},
            _lbl_resumen=SimpleNamespace(configure=lambda **_kwargs: None),
        )
        for nombre_metodo in (
            "_filtros_activos_atributos",
            "_buscar_con_prioridades",
            "_poblar_tabla",
            "_resolver_nombre_proveedor",
            "_resolver_nombre_categoria",
            "_formatear_atributos",
        ):
            setattr(
                view,
                nombre_metodo,
                MethodType(
                    getattr(BusquedaInteligenteView, nombre_metodo),
                    view,
                ),
            )
        with patch(
            "views.busqueda_inteligente_view.ProductoController.listar",
            return_value=[resultado],
        ):
            BusquedaInteligenteView.buscar(view)

        self.assertEqual(tabla.filas["0_8"]["values"][0], "Parecido / sugerencia")
        self.assertEqual(tabla.filas["0_8"]["values"][5], 2)
        self.assertEqual(tabla.filas["0_8"]["tags"], ())

    def test_detalle_inventario_usa_id_del_diccionario_del_controlador(self) -> None:
        """El detalle identifica el producto con la clave real `id`."""
        class VariableCaptura:
            """Variable simple para capturar valores de la ventana."""

            def __init__(self) -> None:
                """Inicializa el valor capturado."""
                self.valor = None

            def set(self, valor) -> None:
                """Guarda el valor enviado por la vista."""
                self.valor = valor

        view = SimpleNamespace(
            producto_id=9,
            nombre_var=VariableCaptura(),
            proveedor_var=VariableCaptura(),
            precio_var=VariableCaptura(),
            stock_var=VariableCaptura(),
            tabla=TablaFalsa(),
        )

        with patch(
            "views.stock_detalle_window.StockController.obtener_detalle",
            return_value={
                "id": 9,
                "nombre": "Aroma",
                "proveedor": "Casa",
                "precio_venta": 25.0,
                "stock": 3,
                "movimientos": [],
            },
        ):
            StockDetalleWindow.actualizar(view)

        self.assertEqual(view.nombre_var.valor, "Aroma (ID 9)")
        self.assertEqual(view.stock_var.valor, "Existencias disponibles: 3")


if __name__ == "__main__":
    unittest.main()

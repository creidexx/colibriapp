"""Vista de punto de venta para preparar y cobrar ventas."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox
from typing import Any, cast

from controllers.clientes_controller import ClienteController
from controllers.producto_controller import ProductoController
from controllers.venta_controller import VentaController
from views.components import (
    AccionBoton,
    crear_boton,
    crear_campo_entrada,
    crear_combobox,
    crear_encabezado_vista,
    crear_etiqueta,
    crear_fila_acciones,
    crear_seccion_formulario,
    crear_tabla_datos,
    insertar_filas_alternadas,
    limpiar_tabla,
    obtener_iid_seleccionado,
    obtener_iids_seleccionados,
)
from views.stock_detalle_window import StockDetalleWindow
from views.theme import COLORES, COLORES_MODULOS, FUENTE_TARJETA_TITULO
from views.ui_helpers import (
    ejecutar_accion,
    extraer_id_etiqueta,
    formatear_moneda,
    parsear_entero,
    parsear_float_finito,
)


class VentasView(tk.Frame):
    """Administra el carrito de venta, consulta de existencias y cobro."""

    _PREFIJO_ESTILO = "Ventas"
    _CLIENTE_MOSTRADOR = "Venta mostrador"

    def __init__(self, parent: tk.Misc) -> None:
        """Construye los controles del POS y carga clientes y productos.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
        super().__init__(parent, bg=COLORES["fondo"])
        self._color_seccion: str = COLORES_MODULOS["ventas"]
        self.productos: dict[str, dict[str, Any]] = {
            str(producto["id"]): producto
            for producto in (ProductoController.listar(solo_activos=True) or [])
        }
        self.resultados_catalogo: dict[str, dict[str, Any]] = {}
        self.lineas: dict[str, dict[str, Any]] = {}
        self.siguiente_linea: int = 0

        crear_encabezado_vista(
            self,
            titulo="Punto de venta",
            subtitulo="Carrito de cobro, consulta rápida de stock y registro de ventas",
            color_acento=self._color_seccion,
            etiqueta_seccion="Ventas",
        )

        area_trabajo = tk.Frame(self, bg=COLORES["fondo"])
        area_trabajo.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        self.panel_venta = tk.Frame(area_trabajo, bg=COLORES["fondo"])
        self.panel_venta.pack(side="left", fill="both", expand=True)
        self.panel_consulta = crear_seccion_formulario(
            area_trabajo,
            titulo="Consulta de productos",
            color_seccion=self._color_seccion,
            padx=10,
            pady=10,
        )
        self._construir_panel_consulta()

        formulario = crear_seccion_formulario(
            self.panel_venta,
            titulo="Datos de la venta",
            color_seccion=self._color_seccion,
            padx=14,
            pady=10,
        )
        formulario.pack(fill="x", padx=24)

        crear_etiqueta(formulario, "Cliente (opcional)", superficie=True).grid(
            row=0, column=0, sticky="w", pady=4
        )
        self.cliente_var = tk.StringVar(value=self._CLIENTE_MOSTRADOR)
        self.clientes_por_id: dict[str, dict[str, Any]] = {
            str(cliente["id"]): cliente for cliente in (ClienteController.listar() or [])
        }
        valores_clientes = [self._CLIENTE_MOSTRADOR] + [
            f"{cliente['id']} - {cliente['nombre']}"
            for cliente in self.clientes_por_id.values()
        ]
        self.cliente_combo = crear_combobox(
            formulario,
            valores=valores_clientes,
            textvariable=self.cliente_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=35,
            solo_lectura=True,
        )
        self.cliente_combo.grid(row=0, column=1, sticky="w", pady=4)

        crear_etiqueta(formulario, "Producto", superficie=True).grid(
            row=1, column=0, sticky="w", pady=4
        )
        self.producto_var = tk.StringVar()
        valores_productos = [
            f"{producto['id']} - {producto['nombre']}"
            for producto in self.productos.values()
        ]
        self.producto_combo = crear_combobox(
            formulario,
            valores=valores_productos,
            textvariable=self.producto_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=35,
            solo_lectura=True,
            al_seleccionar=self.cargar_precio,
        )
        self.producto_combo.grid(row=1, column=1, sticky="w", pady=4)
        if self.productos:
            self.producto_combo.current(0)

        crear_etiqueta(formulario, "Cantidad", superficie=True).grid(
            row=2, column=0, sticky="w", pady=4
        )
        self.cantidad_var = tk.StringVar(value="1")
        crear_campo_entrada(
            formulario,
            textvariable=self.cantidad_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=12,
            al_enter=self.agregar_linea,
        ).grid(row=2, column=1, sticky="w", pady=4)

        crear_etiqueta(formulario, "Precio unitario", superficie=True).grid(
            row=3, column=0, sticky="w", pady=4
        )
        self.precio_var = tk.StringVar()
        crear_campo_entrada(
            formulario,
            textvariable=self.precio_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=12,
            al_enter=self.agregar_linea,
        ).grid(row=3, column=1, sticky="w", pady=4)
        self.cargar_precio()

        acciones_venta: list[AccionBoton] = [
            ("Consultar catálogo", self.alternar_panel_consulta, "secundario", "left"),
            ("Agregar producto", self.agregar_linea, "primario", "left"),
            ("Consultar stock", self.consultar_stock, "secundario", "left"),
            ("Quitar seleccionado", self.quitar_linea, "secundario", "left"),
            ("Cobrar venta", self.registrar, "primario", "left"),
        ]
        fila_botones = crear_fila_acciones(
            self.panel_venta,
            acciones=acciones_venta,
            color_seccion=self._color_seccion,
            padx=24,
            pady=8,
            separacion=8,
        )
        self.boton_consulta: tk.Button = cast(
            tk.Button, fila_botones.winfo_children()[0]
        )

        carrito = crear_seccion_formulario(
            self.panel_venta,
            titulo="Detalle del cobro",
            color_seccion=self._color_seccion,
            padx=10,
            pady=8,
        )
        carrito.pack(fill="both", expand=True, padx=24, pady=8)

        contenedor_tabla, self.tabla = crear_tabla_datos(
            carrito,
            espec_columnas=(
                ("producto", "Producto", 210, "w"),
                ("cantidad", "Cantidad", 75, "center"),
                ("precio", "Precio unitario", 110, "e"),
                ("subtotal", "Subtotal", 110, "e"),
                ("stock", "Stock actual", 90, "center"),
            ),
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            altura=10,
            selectmode="extended",
        )
        contenedor_tabla.pack(fill="both", expand=True)

        self.total_var = tk.StringVar(value="Total: $0.00")
        lbl_total = crear_etiqueta(
            carrito, "", superficie=True, fuente=FUENTE_TARJETA_TITULO
        )
        lbl_total.configure(textvariable=self.total_var, anchor="e")
        lbl_total.pack(anchor="e", pady=(8, 0))

    def _construir_panel_consulta(self) -> None:
        """Construye el panel de catálogo separado del formulario de cobro."""
        busqueda = tk.Frame(self.panel_consulta, bg=COLORES["superficie"])
        busqueda.pack(fill="x", pady=(0, 8))

        self.busqueda_producto_var = tk.StringVar()
        self.busqueda_producto_entry = crear_campo_entrada(
            busqueda,
            textvariable=self.busqueda_producto_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            al_enter=self.buscar_productos,
        )
        self.busqueda_producto_entry.pack(fill="x", pady=(0, 6))

        crear_boton(
            busqueda,
            "Buscar",
            self.buscar_productos,
            variante="primario",
            padx=10,
            pady=4,
            color_seccion=self._color_seccion,
        ).pack(side="left", padx=(0, 6))
        crear_boton(
            busqueda,
            "Limpiar",
            self.limpiar_busqueda_productos,
            variante="secundario",
            padx=10,
            pady=4,
            color_seccion=self._color_seccion,
        ).pack(side="left")

        contenedor_catalogo, self.tabla_catalogo = crear_tabla_datos(
            self.panel_consulta,
            espec_columnas=(
                ("producto", "Producto", 190, "w"),
                ("stock", "Stock", 65, "center"),
            ),
            color_seccion=self._color_seccion,
            prefijo_estilo="VentasCatalogo",
            altura=14,
            selectmode="browse",
        )
        contenedor_catalogo.pack(fill="both", expand=True, pady=(0, 8))
        self.tabla_catalogo.bind(
            "<Double-1>", lambda _event: self.seleccionar_producto_consulta()
        )
        crear_boton(
            self.panel_consulta,
            "Usar en el formulario",
            self.seleccionar_producto_consulta,
            variante="secundario",
            padx=10,
            pady=5,
            color_seccion=self._color_seccion,
        ).pack(fill="x")

    def _refrescar_carrito(self) -> None:
        """Redibuja la tabla del carrito manteniendo alternancia y actualiza el total."""
        filas = []
        for linea in self.lineas.values():
            cantidad = parsear_entero(linea["cantidad"], "La cantidad")
            precio = parsear_float_finito(
                linea["precio_unitario"], "El precio unitario"
            )
            stock_val = linea.get("stock_actual")
            filas.append(
                [
                    linea["nombre_producto"],
                    cantidad,
                    formatear_moneda(precio),
                    formatear_moneda(cantidad * precio),
                    0 if stock_val is None else stock_val,
                ]
            )
        iids = list(self.lineas.keys())
        insertar_filas_alternadas(self.tabla, filas, iids=iids)
        self.actualizar_total()

    def _limpiar_campos_linea(self) -> None:
        """Restablece la cantidad por defecto tras agregar un ítem al carrito."""
        self.cantidad_var.set("1")

    def _reiniciar_formulario_venta(self) -> None:
        """Limpia el carrito y devuelve el formulario a su estado inicial."""
        self.lineas.clear()
        limpiar_tabla(self.tabla)
        self.actualizar_total()
        self._limpiar_campos_linea()
        self.cliente_var.set(self._CLIENTE_MOSTRADOR)
        self.cargar_precio()

    def alternar_panel_consulta(self) -> None:
        """Muestra u oculta la consulta independiente del carrito de cobro."""
        if self.panel_consulta.winfo_manager():
            self.panel_consulta.pack_forget()
            self.boton_consulta.configure(text="Consultar catálogo")
            return
        self.panel_consulta.pack(
            side="right",
            fill="y",
            padx=(10, 0),
        )
        self.boton_consulta.configure(text="Ocultar catálogo")
        self.buscar_productos()

    def buscar_productos(self) -> None:
        """Busca productos y actualiza solo los resultados del panel de catálogo."""
        termino = self.busqueda_producto_var.get().strip().casefold()

        def mostrar_resultados(resultados: list[dict[str, Any]]) -> None:
            """Actualiza exclusivamente la tabla del catálogo consultado."""
            self.resultados_catalogo = {
                str(producto["id"]): producto for producto in resultados
            }
            filas_catalogo = [
                [
                    f"{producto['nombre']} ({producto['marca']})"
                    if producto.get("marca")
                    else producto["nombre"],
                    0
                    if producto.get("stock_actual") is None
                    else producto.get("stock_actual"),
                ]
                for producto in resultados
            ]
            iids_catalogo = [str(producto["id"]) for producto in resultados]
            insertar_filas_alternadas(
                self.tabla_catalogo,
                filas_catalogo,
                iids=iids_catalogo,
            )

        ejecutar_accion(
            self,
            lambda: [
                producto
                for producto in (ProductoController.buscar(termino) or [])
                if producto.get("activo", True)
            ],
            mensaje_error_inesperado="No se pudo consultar el catálogo.",
            on_exito=mostrar_resultados,
        )

    def limpiar_busqueda_productos(self) -> None:
        """Limpia el término y vuelve a consultar el catálogo completo."""
        self.busqueda_producto_var.set("")
        self.buscar_productos()

    def seleccionar_producto_consulta(self) -> None:
        """Carga el producto seleccionado al formulario sin añadirlo al carrito."""
        iid_seleccionado = obtener_iid_seleccionado(self.tabla_catalogo)
        if not iid_seleccionado:
            messagebox.showwarning(
                "Producto requerido",
                "Selecciona un producto del catálogo.",
                parent=self,
            )
            return
        producto = self.resultados_catalogo.get(iid_seleccionado)
        if producto is None:
            messagebox.showerror(
                "Producto no disponible",
                "Actualiza la consulta e inténtalo de nuevo.",
                parent=self,
            )
            return
        producto_id = str(producto["id"])
        self.productos[producto_id] = producto
        valores = list(self.producto_combo["values"])
        etiqueta = f"{producto['id']} - {producto['nombre']}"
        if etiqueta not in valores:
            valores.append(etiqueta)
            self.producto_combo["values"] = valores
        self.producto_var.set(etiqueta)
        self.cargar_precio()

    def _obtener_producto_actual(self) -> dict[str, Any] | None:
        """Resuelve el diccionario del producto seleccionado en el combo."""
        try:
            producto_id = extraer_id_etiqueta(self.producto_var.get())
        except ValueError:
            return None
        return self.productos.get(producto_id)

    def cargar_precio(self, _event: tk.Event[Any] | None = None) -> None:
        """Copia al campo de precio el valor propuesto del producto seleccionado."""
        producto = self._obtener_producto_actual()
        if producto is None:
            self.precio_var.set("")
            return
        precio_raw = producto.get("precio_venta")
        precio_float = parsear_float_finito(
            0.0 if precio_raw is None else precio_raw,
            "El precio propuesto",
        )
        self.precio_var.set(f"{precio_float:.2f}")

    def consultar_stock(self) -> None:
        """Abre el detalle de inventario del producto seleccionado."""
        producto = self._obtener_producto_actual()
        if producto is None:
            messagebox.showwarning(
                "Producto requerido",
                "Selecciona un producto.",
                parent=self,
            )
            return
        StockDetalleWindow(
            self,
            parsear_entero(producto["id"], "El identificador del producto"),
        )

    def agregar_linea(self) -> None:
        """Interpreta los campos y añade o acumula una línea en el carrito."""
        producto = self._obtener_producto_actual()
        if producto is None:
            messagebox.showwarning(
                "Producto requerido",
                "Selecciona un producto.",
                parent=self,
            )
            return
        try:
            cantidad = parsear_entero(self.cantidad_var.get(), "La cantidad")
            if cantidad <= 0:
                raise ValueError("La cantidad debe ser mayor que cero.")
            precio = round(
                parsear_float_finito(self.precio_var.get(), "El precio"), 2
            )
            if precio < 0:
                raise ValueError("El precio no puede ser negativo.")
        except ValueError as exc:
            messagebox.showerror(
                "Datos inválidos",
                str(exc) or "Cantidad o precio inválidos.",
                parent=self,
            )
            return

        stock_raw = producto.get("stock_actual")
        stock_actual = 0 if stock_raw is None else int(stock_raw)

        for linea in self.lineas.values():
            if (
                linea["producto_id"] == producto["id"]
                and linea["precio_unitario"] == precio
            ):
                cantidad_acumulada = (
                    parsear_entero(linea["cantidad"], "La cantidad") + cantidad
                )
                if cantidad_acumulada > stock_actual:
                    messagebox.showwarning(
                        "Stock insuficiente",
                        f"Solo hay {stock_actual} unidad(es) disponibles de "
                        f"'{producto['nombre']}' (solicitadas: {cantidad_acumulada}).",
                        parent=self,
                    )
                    return
                linea["cantidad"] = cantidad_acumulada
                linea["stock_actual"] = stock_actual
                self._refrescar_carrito()
                self._limpiar_campos_linea()
                return

        if cantidad > stock_actual:
            messagebox.showwarning(
                "Stock insuficiente",
                f"Solo hay {stock_actual} unidad(es) disponibles de "
                f"'{producto['nombre']}' (solicitadas: {cantidad}).",
                parent=self,
            )
            return

        clave = str(self.siguiente_linea)
        self.siguiente_linea += 1
        self.lineas[clave] = {
            "producto_id": producto["id"],
            "nombre_producto": producto["nombre"],
            "stock_actual": stock_actual,
            "cantidad": cantidad,
            "precio_unitario": precio,
        }
        self._refrescar_carrito()
        self._limpiar_campos_linea()

    def quitar_linea(self) -> None:
        """Elimina del carrito todas las filas seleccionadas."""
        claves = obtener_iids_seleccionados(self.tabla)
        if not claves:
            return
        for clave in claves:
            self.lineas.pop(clave, None)
        self._refrescar_carrito()

    def actualizar_total(self) -> None:
        """Recalcula y presenta el total de las líneas activas del carrito."""
        total = sum(
            parsear_entero(linea["cantidad"], "La cantidad")
            * parsear_float_finito(linea["precio_unitario"], "El precio unitario")
            for linea in self.lineas.values()
        )
        self.total_var.set(f"Total: {formatear_moneda(total)}")

    def registrar(self) -> None:
        """Envía el carrito al controlador para registrar la venta."""
        if not self.lineas:
            messagebox.showwarning(
                "Venta vacía",
                "Agrega al menos un producto antes de cobrar.",
                parent=self,
            )
            return
        try:
            cliente_id: int | None = parsear_entero(
                extraer_id_etiqueta(self.cliente_var.get()),
                "El identificador del cliente",
            )
        except ValueError:
            cliente_id = None

        payload_items = [
            {
                "producto_id": linea["producto_id"],
                "cantidad": linea["cantidad"],
                "precio_unitario": linea["precio_unitario"],
            }
            for linea in self.lineas.values()
        ]

        def registrar_venta() -> dict[str, Any]:
            """Solicita al controlador registrar la venta."""
            return VentaController.registrar(
                items=payload_items,
                cliente_id=cliente_id,
            )

        def al_registrar(venta: dict[str, Any]) -> None:
            """Confirma la venta, limpia el carrito y actualiza el stock en caché."""
            messagebox.showinfo(
                "Venta registrada",
                f"Venta #{venta['id']} registrada. Total: "
                f"{formatear_moneda(venta['total'])}",
                parent=self,
            )
            for item in payload_items:
                prod_key = str(item["producto_id"])
                prod_dict = self.productos.get(prod_key)
                if prod_dict is not None:
                    actual = int(prod_dict.get("stock_actual") or 0)
                    prod_dict["stock_actual"] = max(
                        0, actual - int(item["cantidad"])
                    )
            self._reiniciar_formulario_venta()

        ejecutar_accion(
            self,
            registrar_venta,
            titulo_error_validacion="No se pudo cobrar",
            mensaje_error_inesperado="No se pudo registrar la venta.",
            on_exito=al_registrar,
        )
"""Vista de punto de venta para preparar y cobrar ventas."""

import math
import tkinter as tk
from tkinter import messagebox, ttk

from controllers.clientes_controller import ClienteController
from controllers.producto_controller import ProductoController
from controllers.venta_controller import VentaController
from views.stock_detalle_window import StockDetalleWindow
from views.theme import (
    COLORES,
    COLORES_MODULOS,
    FUENTE_ETIQUETA,
    crear_boton,
    crear_encabezado_vista,
    estilo_campo_seccion,
)


class VentasView(tk.Frame):
    """Administra el carrito de venta, consulta de existencias y cobro."""

    def __init__(self, parent):
        """Construye los controles del POS y carga clientes y productos.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
        super().__init__(parent, bg=COLORES["fondo"])
        self._color_seccion = COLORES_MODULOS["ventas"]
        self._estilo_entry = estilo_campo_seccion(
            self, self._color_seccion, clase_base="TEntry", prefijo="Ventas"
        )
        self._estilo_combo = estilo_campo_seccion(
            self, self._color_seccion, clase_base="TCombobox", prefijo="Ventas"
        )
        self.controller = VentaController()
        self.producto_controller = ProductoController()
        self.cliente_controller = ClienteController()
        self.productos = {
            str(producto["id"]): producto
            for producto in self.producto_controller.listar(solo_activos=True)
        }
        self.resultados_catalogo: dict[str, dict] = {}
        self.lineas = {}
        self.siguiente_linea = 0

        crear_encabezado_vista(
            self,
            titulo="Punto de venta",
            subtitulo="Carrito de cobro, consulta rápida de stock y registro de ventas",
            color_acento=COLORES_MODULOS["ventas"],
        )

        area_trabajo = tk.Frame(self, bg=COLORES["fondo"])
        area_trabajo.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        self.panel_venta = tk.Frame(area_trabajo, bg=COLORES["fondo"])
        self.panel_venta.pack(side="left", fill="both", expand=True)
        self.panel_consulta = ttk.LabelFrame(
            area_trabajo,
            text="Consulta de productos",
            padding=10,
        )
        self._construir_panel_consulta()

        formulario = tk.Frame(
            self.panel_venta,
            bg=COLORES["superficie"],
            highlightthickness=1,
            highlightbackground=COLORES["borde"],
            padx=14,
            pady=10,
        )
        formulario.pack(fill="x", padx=24)

        tk.Label(
            formulario,
            text="Cliente (opcional)",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).grid(row=0, column=0, sticky="w", pady=4)
        self.cliente_var = tk.StringVar(value="Venta mostrador")
        self.cliente_combo = ttk.Combobox(
            formulario,
            textvariable=self.cliente_var,
            state="readonly",
            width=35,
            style=self._estilo_combo,
        )
        self.cliente_combo.grid(row=0, column=1, sticky="w", pady=4)
        self.clientes_por_id = {
            str(cliente["id"]): cliente
            for cliente in self.cliente_controller.listar()
        }
        self.cliente_combo["values"] = ["Venta mostrador"] + [
            f"{cliente['id']} - {cliente['nombre']}"
            for cliente in self.clientes_por_id.values()
        ]

        tk.Label(
            formulario,
            text="Producto",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).grid(row=1, column=0, sticky="w", pady=4)
        self.producto_var = tk.StringVar()
        self.producto_combo = ttk.Combobox(
            formulario,
            textvariable=self.producto_var,
            state="readonly",
            width=35,
            style=self._estilo_combo,
        )
        self.producto_combo.grid(row=1, column=1, sticky="w", pady=4)
        self.producto_combo["values"] = [
            f"{producto['id']} - {producto['nombre']}"
            for producto in self.productos.values()
        ]
        self.producto_combo.bind("<<ComboboxSelected>>", self.cargar_precio)
        if self.productos:
            self.producto_combo.current(0)

        tk.Label(
            formulario,
            text="Cantidad",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).grid(row=2, column=0, sticky="w", pady=4)
        self.cantidad_var = tk.StringVar(value="1")
        ttk.Entry(
            formulario,
            textvariable=self.cantidad_var,
            width=12,
            style=self._estilo_entry,
        ).grid(row=2, column=1, sticky="w", pady=4)

        tk.Label(
            formulario,
            text="Precio unitario",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).grid(row=3, column=0, sticky="w", pady=4)
        self.precio_var = tk.StringVar()
        ttk.Entry(
            formulario,
            textvariable=self.precio_var,
            width=12,
            style=self._estilo_entry,
        ).grid(row=3, column=1, sticky="w", pady=4)
        self.cargar_precio()

        botones = tk.Frame(self.panel_venta, bg=COLORES["fondo"])
        botones.pack(fill="x", padx=24, pady=8)
        self.boton_consulta = crear_boton(
            botones,
            "Consultar catálogo",
            self.alternar_panel_consulta,
            variante="secundario",
            padx=12,
            pady=5,
            color_seccion=self._color_seccion,
        )
        self.boton_consulta.pack(side="left", padx=(0, 8))
        crear_boton(
            botones,
            "Agregar producto",
            self.agregar_linea,
            variante="primario",
            padx=12,
            pady=5,
            color_seccion=self._color_seccion,
        ).pack(side="left", padx=(0, 8))
        crear_boton(
            botones,
            "Consultar stock",
            self.consultar_stock,
            variante="secundario",
            padx=12,
            pady=5,
            color_seccion=self._color_seccion,
        ).pack(side="left", padx=(0, 8))
        crear_boton(
            botones,
            "Quitar seleccionado",
            self.quitar_linea,
            variante="secundario",
            padx=12,
            pady=5,
            color_seccion=self._color_seccion,
        ).pack(side="left", padx=(0, 8))
        crear_boton(
            botones,
            "Cobrar venta",
            self.registrar,
            variante="primario",
            padx=14,
            pady=5,
            color_seccion=self._color_seccion,
        ).pack(side="left")

        carrito = tk.LabelFrame(
            self.panel_venta,
            text="Detalle del cobro",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
            highlightbackground=COLORES["borde"],
            padx=10,
            pady=8,
        )
        carrito.pack(fill="both", expand=True, padx=24, pady=8)
        self.tabla = ttk.Treeview(
            carrito,
            columns=("producto", "cantidad", "precio", "subtotal", "stock"),
            show="headings",
            height=10,
        )
        for columna, titulo in (
            ("producto", "Producto"),
            ("cantidad", "Cantidad"),
            ("precio", "Precio unitario"),
            ("subtotal", "Subtotal"),
            ("stock", "Stock actual"),
        ):
            self.tabla.heading(columna, text=titulo)
        self.tabla.column("producto", width=210)
        self.tabla.column("cantidad", width=75, anchor="center")
        self.tabla.column("precio", width=110, anchor="e")
        self.tabla.column("subtotal", width=110, anchor="e")
        self.tabla.column("stock", width=90, anchor="center")
        self.tabla.pack(fill="both", expand=True)
        self.total_var = tk.StringVar(value="Total: $0.00")
        tk.Label(
            carrito,
            textvariable=self.total_var,
            font=("Segoe UI", 12, "bold"),
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
        ).pack(anchor="e", pady=(8, 0))

    def _construir_panel_consulta(self) -> None:
        """Construye el panel de catálogo separado del formulario de cobro."""
        busqueda = ttk.Frame(self.panel_consulta)
        busqueda.pack(fill="x", pady=(0, 8))
        self.busqueda_producto_var = tk.StringVar()
        self.busqueda_producto_entry = ttk.Entry(
            busqueda,
            textvariable=self.busqueda_producto_var,
            style=self._estilo_entry,
        )
        self.busqueda_producto_entry.pack(fill="x", pady=(0, 6))
        self.busqueda_producto_entry.bind(
            "<Return>", lambda _event: self.buscar_productos()
        )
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

        self.tabla_catalogo = ttk.Treeview(
            self.panel_consulta,
            columns=("producto", "stock"),
            show="headings",
            height=14,
        )
        self.tabla_catalogo.heading("producto", text="Producto")
        self.tabla_catalogo.heading("stock", text="Stock")
        self.tabla_catalogo.column("producto", width=190, anchor="w")
        self.tabla_catalogo.column("stock", width=65, anchor="center")
        self.tabla_catalogo.pack(fill="both", expand=True, pady=(0, 8))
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
        """Busca productos y actualiza solo los resultados del panel de catálogo.

        No modifica la selección ni las líneas del carrito de cobro.
        """
        termino = self.busqueda_producto_var.get().strip().casefold()
        try:
            resultados = [
                producto
                for producto in self.producto_controller.buscar(termino)
                if producto["activo"]
            ]
        except Exception as exc:
            messagebox.showerror(
                "No se pudo consultar el catálogo",
                str(exc),
                parent=self,
            )
            return
        self.resultados_catalogo = {
            str(producto["id"]): producto for producto in resultados
        }
        self.tabla_catalogo.delete(*self.tabla_catalogo.get_children())
        for producto in resultados:
            self.tabla_catalogo.insert(
                "",
                "end",
                iid=str(producto["id"]),
                values=(
                    f"{producto['nombre']} ({producto['marca']})"
                    if producto["marca"]
                    else producto["nombre"],
                    producto["stock_actual"],
                ),
            )

    def limpiar_busqueda_productos(self) -> None:
        """Limpia el término y vuelve a consultar el catálogo completo."""
        self.busqueda_producto_var.set("")
        self.buscar_productos()

    def seleccionar_producto_consulta(self) -> None:
        """Carga el producto seleccionado al formulario sin añadirlo al carrito."""
        seleccion = self.tabla_catalogo.selection()
        if not seleccion:
            messagebox.showwarning(
                "Producto requerido",
                "Selecciona un producto del catálogo.",
                parent=self,
            )
            return
        producto = self.resultados_catalogo.get(seleccion[0])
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

    def cargar_precio(self, _event=None):
        """Copia al campo de precio el valor del producto seleccionado.

        Args:
            _event: Evento opcional de selección del desplegable.
        """
        producto_id = self.producto_var.get().split(" - ", 1)[0]
        producto = self.productos.get(producto_id)
        self.precio_var.set(
            f"{producto['precio_venta']:.2f}" if producto else ""
        )

    def consultar_stock(self):
        """Abre el detalle de inventario del producto seleccionado."""
        producto_id = self.producto_var.get().split(" - ", 1)[0]
        producto = self.productos.get(producto_id)
        if producto is None:
            messagebox.showwarning("Producto requerido", "Selecciona un producto.")
            return
        StockDetalleWindow(self, producto["id"])

    def agregar_linea(self):
        """Interpreta los campos y añade una línea al carrito de cobro.

        El servicio valida stock y reglas de venta al confirmar el cobro; aquí
        solo se comprueba que cantidad y precio puedan interpretarse.
        """
        producto_id = self.producto_var.get().split(" - ", 1)[0]
        producto = self.productos.get(producto_id)
        if producto is None:
            messagebox.showwarning("Producto requerido", "Selecciona un producto.")
            return
        try:
            cantidad = int(self.cantidad_var.get())
            precio = float(self.precio_var.get())
            if not math.isfinite(precio):
                raise ValueError("El precio debe ser un número finito.")
        except ValueError as exc:
            messagebox.showerror("Datos inválidos", str(exc) or "Cantidad o precio inválidos.")
            return

        clave = str(self.siguiente_linea)
        self.siguiente_linea += 1
        linea = {
            "producto_id": producto["id"],
            "cantidad": cantidad,
            "precio_unitario": round(precio, 2),
        }
        self.lineas[clave] = linea
        self.tabla.insert(
            "", "end", iid=clave,
            values=(
                producto["nombre"],
                cantidad,
                f"${precio:.2f}",
                f"${cantidad * precio:.2f}",
                producto["stock_actual"],
            ),
        )
        self.actualizar_total()

    def quitar_linea(self):
        """Elimina del carrito todas las filas seleccionadas."""
        for clave in self.tabla.selection():
            self.tabla.delete(clave)
            self.lineas.pop(clave, None)
        self.actualizar_total()

    def actualizar_total(self):
        """Recalcula y presenta el total de las líneas activas del carrito."""
        total = sum(linea["cantidad"] * linea["precio_unitario"] for linea in self.lineas.values())
        self.total_var.set(f"Total: ${total:.2f}")

    def registrar(self):
        """Envía el carrito al controlador para registrar la venta.

        Al completar el cobro limpia las líneas; los errores de validación y
        otros fallos se comunican mediante diálogos, sin borrar el carrito.
        """
        if not self.lineas:
            messagebox.showwarning("Venta vacía", "Agrega al menos un producto antes de cobrar.")
            return
        cliente = self.cliente_var.get().split(" - ", 1)[0]
        cliente_id = int(cliente) if cliente.isdigit() else None
        try:
            venta = self.controller.registrar(
                items=list(self.lineas.values()),
                cliente_id=cliente_id,
            )
            messagebox.showinfo(
                "Venta registrada",
                f"Venta #{venta['id']} registrada. Total: ${venta['total']:.2f}",
            )
            self.lineas.clear()
            self.tabla.delete(*self.tabla.get_children())
            self.actualizar_total()
        except (ValueError, TypeError) as exc:
            messagebox.showerror("No se pudo cobrar", str(exc))
        except Exception as exc:  # pragma: no cover
            messagebox.showerror("Error", f"No se pudo registrar la venta: {exc}")
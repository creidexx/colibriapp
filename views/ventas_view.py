"""Vista de punto de venta para preparar y cobrar ventas."""

import tkinter as tk
from tkinter import messagebox, ttk

from controllers.clientes_controller import ClienteController
from controllers.producto_controller import ProductoController
from controllers.stock_controller import StockController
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
        self.productos = {
            str(producto["id"]): producto
            for producto in ProductoController.listar(solo_activos=True)
        }
        self.lineas = {}
        self.siguiente_linea = 0

        crear_encabezado_vista(
            self,
            titulo="Punto de venta",
            subtitulo="Carrito de cobro, consulta rápida de stock y registro de ventas",
            color_acento=COLORES_MODULOS["ventas"],
        )

        formulario = tk.Frame(
            self,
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
            for cliente in ClienteController.listar()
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
            text="Buscar producto",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).grid(row=2, column=0, sticky="w", pady=4)
        busqueda_productos = tk.Frame(formulario, bg=COLORES["superficie"])
        busqueda_productos.grid(row=2, column=1, sticky="w", pady=4)
        self.busqueda_producto_var = tk.StringVar()
        self.busqueda_producto_entry = ttk.Entry(
            busqueda_productos,
            textvariable=self.busqueda_producto_var,
            width=22,
            style=self._estilo_entry,
        )
        self.busqueda_producto_entry.pack(side="left", padx=(0, 5))
        self.busqueda_producto_entry.bind(
            "<Return>", lambda _event: self.buscar_productos()
        )
        ttk.Button(
            busqueda_productos, text="Buscar", command=self.buscar_productos
        ).pack(side="left", padx=(0, 4))
        ttk.Button(
            busqueda_productos, text="Limpiar", command=self.limpiar_busqueda_productos
        ).pack(side="left")

        tk.Label(
            formulario,
            text="Cantidad",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).grid(row=3, column=0, sticky="w", pady=4)
        self.cantidad_var = tk.StringVar(value="1")
        ttk.Entry(
            formulario,
            textvariable=self.cantidad_var,
            width=12,
            style=self._estilo_entry,
        ).grid(row=3, column=1, sticky="w", pady=4)

        tk.Label(
            formulario,
            text="Precio unitario",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).grid(row=4, column=0, sticky="w", pady=4)
        self.precio_var = tk.StringVar()
        ttk.Entry(
            formulario,
            textvariable=self.precio_var,
            width=12,
            style=self._estilo_entry,
        ).grid(row=4, column=1, sticky="w", pady=4)
        self.cargar_precio()

        botones = tk.Frame(self, bg=COLORES["fondo"])
        botones.pack(fill="x", padx=24, pady=8)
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

        self.tabla = ttk.Treeview(
            self,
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
        self.tabla.pack(fill="both", expand=True, padx=24, pady=8)
        self.total_var = tk.StringVar(value="Total: $0.00")
        tk.Label(
            self,
            textvariable=self.total_var,
            font=("Segoe UI", 12, "bold"),
            bg=COLORES["fondo"],
            fg=COLORES["texto"],
        ).pack(anchor="e", padx=24, pady=(0, 20))

    def buscar_productos(self):
        """Busca productos por texto y actualiza las opciones del selector.

        El resultado actualiza el mapa usado por el formulario; si el producto
        elegido deja de estar entre los resultados, se limpian producto y precio.
        """
        termino = self.busqueda_producto_var.get().strip().casefold()
        resultados = [
            producto
            for producto in ProductoController.buscar(termino)
            if producto["activo"]
        ]
        self.productos = {
            str(producto["id"]): producto for producto in resultados
        }
        self.producto_combo["values"] = [
            f"{producto['id']} - {producto['nombre']}" for producto in resultados
        ]

        producto_id = self.producto_var.get().split(" - ", 1)[0]
        if producto_id not in {str(producto["id"]) for producto in resultados}:
            self.producto_var.set("")
            self.precio_var.set("")

    def limpiar_busqueda_productos(self):
        """Limpia el término y restaura la primera opción disponible."""
        self.busqueda_producto_var.set("")
        self.buscar_productos()
        if not self.producto_var.get() and self.productos:
            self.producto_combo.current(0)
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
        """Valida stock y precio, y añade una línea al carrito de venta.

        La cantidad considera también unidades del mismo producto ya presentes
        en el carrito; las entradas inválidas se notifican mediante diálogos.
        """
        producto_id = self.producto_var.get().split(" - ", 1)[0]
        producto = self.productos.get(producto_id)
        if producto is None:
            messagebox.showwarning("Producto requerido", "Selecciona un producto.")
            return
        try:
            cantidad = int(self.cantidad_var.get())
            precio = float(self.precio_var.get())
            disponible = StockController.obtener_stock(producto["id"])
            reservado = sum(
                linea["cantidad"] for linea in self.lineas.values()
                if linea["producto_id"] == producto["id"]
            )
            if cantidad <= 0 or precio < 0:
                raise ValueError("La cantidad debe ser positiva y el precio no puede ser negativo.")
            if cantidad + reservado > disponible:
                raise ValueError(f"Stock insuficiente: disponibles {disponible}, ya agregados {reservado}.")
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
                disponible,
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
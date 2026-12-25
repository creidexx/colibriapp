"""Vista de historial de ventas, devoluciones y ventas por producto."""

import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from controllers.venta_controller import VentaController
from views.theme import (
    COLORES,
    COLORES_MODULOS,
    FUENTE_ETIQUETA,
    crear_boton,
    crear_encabezado_vista,
    estilo_campo_seccion,
)


class VentasHistorialView(tk.Frame):
    """Muestra ventas, sus detalles, estados, devoluciones e historial por producto."""

    def __init__(self, parent):
        """Construye las pestañas de historial y carga las ventas iniciales.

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
        crear_encabezado_vista(
            self,
            titulo="Historial de ventas",
            subtitulo="Consulta de tickets, devoluciones, anulaciones y ventas por producto",
            color_acento=COLORES_MODULOS["ventas"],
        )

        acciones = tk.Frame(self, bg=COLORES["fondo"], padx=24, pady=8)
        acciones.pack(fill="x")
        self.resultados_var = tk.StringVar()
        tk.Label(
            acciones,
            textvariable=self.resultados_var,
            bg=COLORES["fondo"],
            fg=COLORES["texto_secundario"],
            font=FUENTE_ETIQUETA,
        ).pack(side="left")
        crear_boton(
            acciones,
            "Devolver línea seleccionada",
            self.devolver_seleccionada,
            variante="secundario",
            padx=12,
            pady=4,
            color_seccion=self._color_seccion,
        ).pack(side="right", padx=(8, 0))
        crear_boton(
            acciones,
            "Anular venta seleccionada",
            self.anular_seleccionada,
            variante="secundario",
            padx=12,
            pady=4,
            color_seccion=self._color_seccion,
        ).pack(side="right", padx=(8, 0))
        crear_boton(
            acciones,
            "Actualizar",
            self.actualizar,
            variante="secundario",
            padx=12,
            pady=4,
            color_seccion=self._color_seccion,
        ).pack(side="right")

        self.pestanas = ttk.Notebook(self)
        self.pestanas.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        self._crear_pestana_historial()
        self._crear_pestana_producto()
        self.pestanas.bind("<<NotebookTabChanged>>", self._al_cambiar_pestana)
        self.actualizar()

    def _crear_pestana_historial(self):
        """Construye la tabla de ventas y el panel con sus líneas de detalle."""
        pestana = ttk.Frame(self.pestanas, padding=10)
        self.pestanas.add(pestana, text="Historial de ventas")
        paneles = ttk.Panedwindow(pestana, orient="vertical")
        paneles.pack(fill="both", expand=True)
        maestro = ttk.Frame(paneles)
        detalle = ttk.Frame(paneles)
        paneles.add(maestro, weight=3)
        paneles.add(detalle, weight=2)

        columnas = ("id", "fecha", "cliente", "total", "estado")
        self.tabla = ttk.Treeview(maestro, columns=columnas, show="headings")
        for columna, titulo in zip(
            columnas, ("Venta", "Fecha", "Cliente", "Total", "Estado")
        ):
            self.tabla.heading(columna, text=titulo)
        self.tabla.column("id", width=75, anchor="center")
        self.tabla.column("fecha", width=170)
        self.tabla.column("cliente", width=260)
        self.tabla.column("total", width=120, anchor="e")
        self.tabla.column("estado", width=100, anchor="center")
        self.tabla.pack(fill="both", expand=True)
        self.tabla.bind("<<TreeviewSelect>>", self.mostrar_detalle)
        self.tabla.bind("<Double-1>", self.mostrar_detalle)

        self.detalle_encabezado_var = tk.StringVar(value="Detalle de la venta")
        ttk.Label(
            detalle,
            textvariable=self.detalle_encabezado_var,
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w", pady=(6, 4))
        columnas_detalle = (
            "producto",
            "cantidad",
            "devuelta",
            "disponible",
            "precio",
            "subtotal",
        )
        self.tabla_detalle = ttk.Treeview(
            detalle, columns=columnas_detalle, show="headings", height=6
        )
        for columna, titulo in zip(
            columnas_detalle,
            (
                "Producto",
                "Vendida",
                "Devuelta",
                "Pendiente",
                "Precio unitario",
                "Subtotal",
            ),
        ):
            self.tabla_detalle.heading(columna, text=titulo)
        self.tabla_detalle.column("producto", width=300)
        self.tabla_detalle.column("cantidad", width=90, anchor="center")
        self.tabla_detalle.column("devuelta", width=90, anchor="center")
        self.tabla_detalle.column("disponible", width=90, anchor="center")
        self.tabla_detalle.column("precio", width=130, anchor="e")
        self.tabla_detalle.column("subtotal", width=130, anchor="e")
        self.tabla_detalle.pack(fill="both", expand=True)
        self.total_detalle_var = tk.StringVar()
        self.venta_detalle_actual = None
        ttk.Label(
            detalle, textvariable=self.total_detalle_var, font=("Segoe UI", 10, "bold")
        ).pack(anchor="e", pady=(4, 0))

    def _crear_pestana_producto(self):
        """Construye el selector y la tabla de ventas agrupadas por producto."""
        pestana = ttk.Frame(self.pestanas, padding=10)
        self.pestanas.add(pestana, text="Historial por producto")
        ttk.Label(pestana, text="Buscar producto").pack(anchor="w")
        self.producto_var = tk.StringVar()
        self.producto_combo = ttk.Combobox(
            pestana,
            textvariable=self.producto_var,
            width=55,
            style=self._estilo_combo,
        )
        self.producto_combo.pack(fill="x", pady=(2, 8))
        self.producto_combo.bind("<KeyRelease>", self.filtrar_productos)
        self.producto_combo.bind(
            "<<ComboboxSelected>>", self.cargar_historial_producto
        )
        self.productos_por_id = {}

        self.resultados_producto_var = tk.StringVar(
            value="Busca y selecciona un producto para ver sus ventas."
        )
        ttk.Label(pestana, textvariable=self.resultados_producto_var).pack(
            anchor="w", pady=(0, 6)
        )
        columnas = (
            "venta",
            "fecha",
            "cliente",
            "cantidad",
            "precio",
            "subtotal",
        )
        self.tabla_historial_producto = ttk.Treeview(
            pestana, columns=columnas, show="headings"
        )
        for columna, titulo in zip(
            columnas,
            ("Venta", "Fecha", "Cliente", "Cantidad", "Precio unitario", "Subtotal"),
        ):
            self.tabla_historial_producto.heading(columna, text=titulo)
        self.tabla_historial_producto.column("venta", width=75, anchor="center")
        self.tabla_historial_producto.column("fecha", width=155)
        self.tabla_historial_producto.column("cliente", width=200)
        self.tabla_historial_producto.column("cantidad", width=90, anchor="center")
        self.tabla_historial_producto.column("precio", width=125, anchor="e")
        self.tabla_historial_producto.column("subtotal", width=125, anchor="e")
        self.tabla_historial_producto.pack(fill="both", expand=True)

    def actualizar(self):
        """Recarga las ventas y actualiza también el historial de producto activo."""
        try:
            ventas = VentaController.listar()
            filas = [
                (
                    venta,
                    self._formatear_fecha(venta["fecha"]),
                    venta["cliente_nombre"],
                    bool(venta["anulada"]),
                )
                for venta in ventas
            ]
        except Exception as exc:
            messagebox.showerror(
                "No se pudo consultar el historial", str(exc), parent=self
            )
            return

        self.tabla.delete(*self.tabla.get_children())
        self.tabla_detalle.delete(*self.tabla_detalle.get_children())
        self.detalle_encabezado_var.set("Detalle de la venta")
        self.total_detalle_var.set("")
        for venta, fecha, cliente, anulada in filas:
            self.tabla.insert(
                "",
                "end",
                iid=str(venta["id"]),
                values=(
                    venta["id"],
                    fecha,
                    cliente,
                    f"${venta['total']:.2f}",
                    self._etiqueta_estado(venta["estado"], anulada),
                ),
            )
        self.resultados_var.set(f"{len(filas)} venta(s)")
        if self.producto_var.get():
            self.cargar_historial_producto()

    def _al_cambiar_pestana(self, _event=None):
        """Actualiza los datos al volver a una pestaña del historial.

        Args:
            _event: Evento opcional de cambio de pestaña.
        """
        pestana = self.pestanas.index(self.pestanas.select())
        if pestana == 0:
            self.actualizar()
        else:
            self.filtrar_productos()
            self.cargar_historial_producto()

    def mostrar_detalle(self, _event=None):
        """Muestra las líneas de la venta seleccionada.

        Args:
            _event: Evento opcional de selección o doble clic en la tabla.
        """
        seleccion = self.tabla.selection()
        self.tabla_detalle.delete(*self.tabla_detalle.get_children())
        self.venta_detalle_actual = None
        self.detalle_encabezado_var.set("Detalle de la venta")
        self.total_detalle_var.set("")
        if not seleccion:
            if _event is None:
                messagebox.showwarning(
                    "Sin selección",
                    "Selecciona una venta para consultar su detalle.",
                    parent=self,
                )
            return

        try:
            venta = VentaController.obtener_por_id(int(seleccion[0]))
        except Exception as exc:
            messagebox.showerror(
                "No se pudo consultar la venta", str(exc), parent=self
            )
            return
        if venta is None:
            messagebox.showerror(
                "Venta no encontrada", "Actualiza el historial e inténtalo de nuevo.", parent=self
            )
            self.actualizar()
            return

        self.venta_detalle_actual = venta
        cliente = venta["cliente_nombre"]
        fecha = self._formatear_fecha(venta["fecha"])
        self.detalle_encabezado_var.set(
            f"Venta #{venta['id']}  |  {fecha}  |  {cliente}"
        )

        for linea in venta["detalles"]:
            self.tabla_detalle.insert(
                "",
                "end",
                iid=str(linea["id"]),
                values=(
                    linea["producto"],
                    linea["cantidad_vendida"],
                    linea["cantidad_devuelta"],
                    linea["cantidad_disponible_devolucion"],
                    f"${linea['precio_unitario']:.2f}",
                    f"${linea['subtotal']:.2f}",
                ),
            )
        self.total_detalle_var.set(f"Total: ${venta['total']:.2f}")

    @staticmethod
    def _formatear_fecha(fecha):
        """Formatea la fecha de una venta para presentarla en tabla.

        Args:
            fecha: Fecha y hora o ``None``.

        Returns:
            Fecha como ``AAAA-MM-DD HH:MM`` o cadena vacía si no hay fecha.
        """
        if isinstance(fecha, str):
            return fecha.replace("T", " ")[:16] if fecha else ""
        return fecha.strftime("%Y-%m-%d %H:%M") if fecha else ""

    @staticmethod
    def _etiqueta_estado(estado, anulada):
        """Traduce el estado registrado a una etiqueta visible.

        Args:
            estado: Estado textual de la venta.
            anulada: Indicador booleano de anulación.

        Returns:
            Etiqueta «Anulada», «Devuelta», «Devolución parcial» o «Vigente».
        """
        if anulada or estado == "ANULADA":
            return "Anulada"
        if estado == "DEVUELTA":
            return "Devuelta"
        if estado == "DEVOLUCION_PARCIAL":
            return "Devolución parcial"
        return "Vigente"

    def devolver_seleccionada(self):
        """Registra la devolución parcial o total de la línea seleccionada.

        Pide cantidad y método de reembolso, invoca el controlador y actualiza
        el historial tras completar correctamente la operación.
        """
        seleccion = self.tabla.selection()
        linea_seleccionada = self.tabla_detalle.selection()
        if not seleccion or not linea_seleccionada or self.venta_detalle_actual is None:
            messagebox.showwarning(
                "Sin selección",
                "Selecciona una venta y una línea para devolver.",
                parent=self,
            )
            return

        detalle_id = int(linea_seleccionada[0])
        linea = next(
            (
                item
                for item in self.venta_detalle_actual["detalles"]
                if int(item["id"]) == detalle_id
            ),
            None,
        )
        if linea is None or linea["cantidad_disponible_devolucion"] <= 0:
            messagebox.showwarning(
                "Sin unidades pendientes",
                "La línea seleccionada ya fue devuelta por completo.",
                parent=self,
            )
            return

        cantidad = simpledialog.askinteger(
            "Devolver producto",
            f"Unidades disponibles para devolver: "
            f"{linea['cantidad_disponible_devolucion']}",
            minvalue=1,
            maxvalue=linea["cantidad_disponible_devolucion"],
            parent=self,
        )
        if cantidad is None:
            return
        metodo = simpledialog.askstring(
            "Método de reembolso",
            "Escribe Efectivo o Transferencia:",
            initialvalue="Efectivo",
            parent=self,
        )
        if metodo is None:
            return
        try:
            devolucion = VentaController.devolver(
                int(self.venta_detalle_actual["id"]),
                [{"detalle_venta_id": detalle_id, "cantidad": cantidad}],
                metodo,
            )
        except (ValueError, TypeError) as exc:
            messagebox.showerror("No se pudo devolver", str(exc), parent=self)
            return
        except Exception as exc:
            messagebox.showerror(
                "Error", f"No se pudo registrar la devolución: {exc}", parent=self
            )
            return
        messagebox.showinfo(
            "Devolución registrada",
            f"Reembolso: ${devolucion['total_reembolsado']:.2f} "
            f"({devolucion['metodo_reembolso']}).",
            parent=self,
        )
        self.actualizar()

    def anular_seleccionada(self):
        """Confirma y solicita al controlador la anulación de la venta elegida."""
        seleccion = self.tabla.selection()
        if not seleccion:
            messagebox.showwarning(
                "Sin selección",
                "Selecciona una venta para anular.",
                parent=self,
            )
            return
        venta_id = int(seleccion[0])
        if not messagebox.askyesno(
            "Confirmar anulación",
            f"¿Anular la venta #{venta_id} y devolver sus unidades al stock?",
            parent=self,
        ):
            return
        try:
            VentaController.anular(venta_id)
        except (ValueError, TypeError) as exc:
            messagebox.showerror("No se pudo anular", str(exc), parent=self)
            return
        except Exception as exc:
            messagebox.showerror(
                "Error", f"No se pudo anular la venta: {exc}", parent=self
            )
            return
        self.actualizar()

    def filtrar_productos(self, _event=None):
        """Busca productos para la pestaña de historial por producto.

        Args:
            _event: Evento opcional de escritura en el selector.
        """
        texto_actual = self.producto_var.get()
        try:
            productos = VentaController.buscar_productos(texto_actual)
        except Exception as exc:
            messagebox.showerror(
                "No se pudieron buscar productos", str(exc), parent=self
            )
            return
        self.productos_por_id = {str(item["id"]): item for item in productos}
        self.producto_combo["values"] = [
            f'{item["id"]} - {item["nombre"]}'
            + (f' ({item["marca"]})' if item["marca"] else "")
            for item in productos
        ]
        self.producto_var.set(texto_actual)

    def cargar_historial_producto(self, _event=None):
        """Consulta y presenta las ventas del producto seleccionado.

        Args:
            _event: Evento opcional de selección del producto.
        """
        producto_id = self.producto_var.get().split(" - ", 1)[0]
        producto = self.productos_por_id.get(producto_id)
        self.tabla_historial_producto.delete(
            *self.tabla_historial_producto.get_children()
        )
        if producto is None:
            self.resultados_producto_var.set(
                "Busca y selecciona un producto para ver sus ventas."
            )
            return
        try:
            historial = VentaController.historial_producto(producto["id"])
        except Exception as exc:
            messagebox.showerror(
                "No se pudo consultar el historial del producto",
                str(exc),
                parent=self,
            )
            return

        for venta in historial:
            self.tabla_historial_producto.insert(
                "",
                "end",
                values=(
                    venta["venta_id"],
                    self._formatear_fecha(venta["fecha"]),
                    venta["cliente_nombre"],
                    venta["cantidad_vendida"],
                    f'${venta["precio_unitario"]:.2f}',
                    f'${venta["subtotal"]:.2f}',
                ),
            )
        self.resultados_producto_var.set(
            f'{len(historial)} venta(s) de {producto["nombre"]}'
        )
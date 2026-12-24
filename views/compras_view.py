"""Vista para registrar compras y actualizar existencias de productos."""

import math
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk
from datetime import date

from controllers.compra_controller import CompraController
from controllers.proveedor_controller import ProveedorController


class ComprasView(tk.Frame):
    """Prepara líneas de compra y las envía al controlador para su registro."""

    def __init__(self, parent):
        """Construye el formulario de compra y carga proveedores y productos.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
        super().__init__(parent, bg="white")
        self.controller = CompraController()
        self.productos_por_id = {}
        self.proveedores_por_id = {}
        self.lineas = {}
        self.siguiente_linea = 0
        self.proveedor_id_en_carrito = None

        tk.Label(
            self, text="Registro de compras", font=("Arial", 18, "bold"), bg="white"
        ).pack(pady=(15, 8))

        formulario = tk.Frame(self, bg="white")
        formulario.pack(fill="x", padx=20)
        tk.Label(formulario, text="Proveedor *", bg="white").grid(
            row=0, column=0, sticky="w", pady=4
        )
        self.proveedor_var = tk.StringVar()
        self.proveedor_combo = ttk.Combobox(
            formulario, textvariable=self.proveedor_var, state="readonly", width=34
        )
        self.proveedor_combo.grid(row=0, column=1, sticky="w", pady=4)
        self.proveedor_combo.bind("<<ComboboxSelected>>", self.cargar_productos)

        tk.Label(formulario, text="Fecha", bg="white").grid(
            row=0, column=2, sticky="w", padx=(18, 4)
        )
        self.fecha_var = tk.StringVar(value=date.today().isoformat())
        tk.Entry(formulario, textvariable=self.fecha_var, width=14).grid(
            row=0, column=3, sticky="w", pady=4
        )
        tk.Label(formulario, text="Referencia / campaña / factura", bg="white").grid(
            row=1, column=0, sticky="w", pady=4
        )
        self.referencia_campana_var = tk.StringVar()
        tk.Entry(formulario, textvariable=self.referencia_campana_var, width=38).grid(
            row=1, column=1, sticky="w", pady=4
        )
        tk.Label(formulario, text="Observaciones", bg="white").grid(
            row=1, column=2, sticky="w", padx=(18, 4)
        )
        self.observaciones_var = tk.StringVar()
        tk.Entry(formulario, textvariable=self.observaciones_var, width=35).grid(
            row=1, column=3, sticky="w", pady=4
        )
        bloque_items = tk.LabelFrame(
            self, text="Productos recibidos", bg="white", padx=12, pady=8
        )
        bloque_items.pack(fill="x", padx=20, pady=(8, 4))
        tk.Label(bloque_items, text="Buscar producto", bg="white").grid(
            row=0, column=0, sticky="w"
        )
        self.producto_var = tk.StringVar()
        self.producto_combo = ttk.Combobox(
            bloque_items, textvariable=self.producto_var, width=38
        )
        self.producto_combo.grid(row=0, column=1, sticky="ew", padx=(6, 12))
        self.producto_combo.bind("<KeyRelease>", self.filtrar_productos)
        self.producto_combo.bind("<Return>", lambda _event: self.agregar_linea())
        self.cantidad_var = tk.StringVar(value="1")
        self.costo_var = tk.StringVar()
        self.codigo_campana_var = tk.StringVar()
        for columna, titulo, variable, ancho in (
            (2, "Cantidad", self.cantidad_var, 8),
            (3, "Costo unitario", self.costo_var, 12),
            (4, "Código campaña", self.codigo_campana_var, 16),
        ):
            tk.Label(bloque_items, text=titulo, bg="white").grid(
                row=0, column=columna, sticky="w", padx=(0, 4)
            )
            tk.Entry(bloque_items, textvariable=variable, width=ancho).grid(
                row=1, column=columna, sticky="ew", padx=(0, 12)
            )
        ttk.Button(
            bloque_items,
            text="+ Agregar a la compra",
            command=self.agregar_linea,
        ).grid(row=1, column=5, sticky="ew", padx=(0, 4))
        bloque_items.columnconfigure(1, weight=1)

        acciones = tk.Frame(self, bg="white")
        acciones.pack(fill="x", padx=20, pady=(4, 2))
        ttk.Button(
            acciones, text="Editar seleccionado", command=self.editar_linea
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            acciones, text="Quitar seleccionado", command=self.quitar_linea
        ).pack(side="left", padx=(0, 8))

        self.tabla = ttk.Treeview(
            self,
            columns=("producto", "codigo", "cantidad", "costo", "subtotal"),
            show="headings",
            height=9,
        )
        for columna, titulo in (
            ("producto", "Producto"),
            ("codigo", "Cód. campaña"),
            ("cantidad", "Cantidad"),
            ("costo", "Costo unitario"),
            ("subtotal", "Subtotal"),
        ):
            self.tabla.heading(columna, text=titulo)
        self.tabla.column("producto", width=230)
        self.tabla.column("codigo", width=140)
        self.tabla.column("cantidad", width=80, anchor="center")
        self.tabla.column("costo", width=120, anchor="e")
        self.tabla.column("subtotal", width=120, anchor="e")
        self.tabla.pack(fill="both", expand=True, padx=20, pady=6)
        self.tabla.bind("<Double-1>", self.editar_linea)

        resumen = tk.Frame(self, bg="white")
        resumen.pack(fill="x", padx=20, pady=(0, 12))
        self.total_var = tk.StringVar(value="Ítems: 0  |  Total pagado: $0.00")
        tk.Label(
            resumen, textvariable=self.total_var, font=("Arial", 12, "bold"), bg="white"
        ).pack(side="left")
        ttk.Button(
            resumen,
            text="Guardar compra y actualizar stock",
            command=self.registrar,
        ).pack(side="right")
        self.cargar_proveedores()

    def cargar_proveedores(self, _event=None):
        """Carga proveedores y productos al inicializar o cambiar proveedor.

        Args:
            _event: Evento opcional de selección del proveedor.
        """
        proveedores = ProveedorController.listar()
        self.proveedores_por_id = {
            str(proveedor["id"]): proveedor
            for proveedor in proveedores
        }
        self.proveedor_combo["values"] = [
            f"{proveedor['id']} - {proveedor['nombre']}"
            for proveedor in proveedores
        ]
        self.proveedor_var.set("")
        self.cargar_productos()

    def cargar_productos(self, _event=None):
        """Actualiza las opciones de producto para el proveedor seleccionado.

        Args:
            _event: Evento opcional de selección del proveedor.
        """
        proveedor_id = self._proveedor_id_seleccionado()
        if self.lineas and proveedor_id != self.proveedor_id_en_carrito:
            proveedor = self.proveedores_por_id.get(
                str(self.proveedor_id_en_carrito)
            )
            if proveedor is not None:
                self.proveedor_var.set(
                    f"{proveedor['id']} - {proveedor['nombre']}"
                )
            messagebox.showwarning(
                "Proveedor de la compra",
                "Quita las líneas actuales antes de cambiar de proveedor.",
            )
            return
        self.producto_var.set("")
        self._actualizar_productos(proveedor_id, "")

    def filtrar_productos(self, _event=None):
        """Filtra las opciones de producto según el texto ingresado.

        Args:
            _event: Evento opcional de escritura en el selector.
        """
        proveedor_id = self._proveedor_id_seleccionado()
        self._actualizar_productos(proveedor_id, self.producto_var.get())

    def _proveedor_id_seleccionado(self):
        """Extrae el identificador numérico del proveedor seleccionado.

        Returns:
            Identificador numérico, o ``None`` si no hay proveedor seleccionado.
        """
        proveedor_id = self.proveedor_var.get().split(" - ", 1)[0]
        return int(proveedor_id) if proveedor_id.isdigit() else None

    def _actualizar_productos(self, proveedor_id, termino):
        """Consulta productos y actualiza las opciones manteniendo el texto.

        Args:
            proveedor_id: Identificador de proveedor o ``None``.
            termino: Texto utilizado para filtrar productos.
        """
        texto_actual = self.producto_var.get()
        productos = self.controller.buscar_productos(proveedor_id, termino)
        self.productos_por_id = {str(producto["id"]): producto for producto in productos}
        self.producto_combo["values"] = [
            f'{producto["id"]} - {producto["nombre"]}'
            + (f' ({producto["marca"]})' if producto["marca"] else "")
            for producto in productos
        ]
        if termino:
            self.producto_var.set(texto_actual)

    def agregar_linea(self):
        """Valida los datos capturados y agrega una línea a la compra.

        El código temporal de campaña se guarda en la línea y no modifica los
        datos maestros del producto.
        """
        proveedor_id = self._proveedor_id_seleccionado()
        if proveedor_id is None:
            messagebox.showwarning(
                "Proveedor requerido",
                "Selecciona un proveedor antes de agregar productos.",
            )
            return
        producto_id = self.producto_var.get().split(" - ", 1)[0]
        if producto_id not in self.productos_por_id:
            messagebox.showwarning(
                "Producto requerido", "Selecciona un producto del proveedor."
            )
            return
        try:
            cantidad = int(self.cantidad_var.get())
            costo = float(self.costo_var.get())
            if cantidad <= 0 or not math.isfinite(costo) or costo < 0:
                raise ValueError(
                    "La cantidad debe ser positiva y el costo debe ser válido."
                )
        except ValueError as exc:
            messagebox.showerror("Datos inválidos", str(exc) or "Cantidad o costo inválidos.")
            return

        producto = self.productos_por_id[producto_id]
        clave = str(self.siguiente_linea)
        self.siguiente_linea += 1
        costo = round(costo, 2)
        linea = {
            "producto_id": producto["id"],
            "cantidad": cantidad,
            "costo_unitario": costo,
            "codigo_campana_proveedor": self.codigo_campana_var.get().strip(),
        }
        self.proveedor_id_en_carrito = proveedor_id
        self.lineas[clave] = linea
        self.tabla.insert(
            "",
            "end",
            iid=clave,
            values=(
                producto["nombre"],
                linea["codigo_campana_proveedor"],
                cantidad,
                f'${linea["costo_unitario"]:.2f}',
                f'${cantidad * linea["costo_unitario"]:.2f}',
            ),
        )
        self.codigo_campana_var.set("")
        self.actualizar_total()

    def editar_linea(self, _event=None):
        """Permite modificar cantidad y costo de la línea seleccionada.

        Args:
            _event: Evento opcional de doble clic sobre una línea.
        """
        seleccion = self.tabla.selection()
        if not seleccion:
            return
        clave = seleccion[0]
        linea = self.lineas[clave]
        cantidad = simpledialog.askinteger(
            "Editar cantidad",
            "Cantidad recibida:",
            initialvalue=linea["cantidad"],
            minvalue=1,
            parent=self,
        )
        if cantidad is None:
            return
        costo = simpledialog.askfloat(
            "Editar costo",
            "Costo unitario:",
            initialvalue=linea["costo_unitario"],
            minvalue=0,
            parent=self,
        )
        if costo is None:
            return
        if not math.isfinite(costo) or costo < 0:
            messagebox.showerror(
                "Datos inválidos", "El costo unitario debe ser un número no negativo."
            )
            return
        costo = round(costo, 2)
        linea["cantidad"] = cantidad
        linea["costo_unitario"] = costo
        valores = list(self.tabla.item(clave, "values"))
        valores[2] = cantidad
        valores[3] = f'${linea["costo_unitario"]:.2f}'
        valores[4] = f'${cantidad * linea["costo_unitario"]:.2f}'
        self.tabla.item(clave, values=valores)
        self.actualizar_total()

    def quitar_linea(self):
        """Quita del detalle las líneas seleccionadas y recalcula el total."""
        for clave in self.tabla.selection():
            self.tabla.delete(clave)
            self.lineas.pop(clave, None)
        if not self.lineas:
            self.proveedor_id_en_carrito = None
        self.actualizar_total()

    def actualizar_total(self):
        """Calcula unidades y suma de subtotales de las líneas de compra."""
        total = sum(
            round(linea["cantidad"] * linea["costo_unitario"], 2)
            for linea in self.lineas.values()
        )
        unidades = sum(linea["cantidad"] for linea in self.lineas.values())
        self.total_var.set(
            f"Ítems: {unidades}  |  Total pagado: ${total:.2f}"
        )

    def registrar(self):
        """Registra la compra con cabecera y líneas, y limpia el formulario.

        Si no hay líneas o el controlador falla, muestra un aviso y conserva
        los datos capturados para que puedan corregirse o reintentarse.
        """
        proveedor_id = self._proveedor_id_seleccionado()
        if proveedor_id is None:
            messagebox.showwarning(
                "Proveedor requerido",
                "Selecciona un proveedor registrado antes de guardar la compra.",
            )
            return
        if not self.lineas:
            messagebox.showwarning(
                "Compra incompleta", "Agrega al menos un producto."
            )
            return
        try:
            compra = self.controller.registrar(
                proveedor_id,
                list(self.lineas.values()),
                fecha=self.fecha_var.get(),
                referencia_campana=self.referencia_campana_var.get(),
                observaciones=self.observaciones_var.get(),
            )
            messagebox.showinfo(
                "Compra registrada",
                f"Compra #{compra['id']} registrada. "
                f"Total: ${compra['total_pagado']:.2f}",
            )
            self.lineas.clear()
            self.proveedor_id_en_carrito = None
            self.tabla.delete(*self.tabla.get_children())
            self.fecha_var.set(date.today().isoformat())
            self.referencia_campana_var.set("")
            self.observaciones_var.set("")
            self.producto_var.set("")
            self.cantidad_var.set("1")
            self.costo_var.set("")
            self.codigo_campana_var.set("")
            self.actualizar_total()
        except (ValueError, TypeError) as exc:
            messagebox.showerror("No se pudo registrar", str(exc))
        except Exception as exc:  # pragma: no cover
            messagebox.showerror("Error", f"No se pudo registrar la compra: {exc}")

"""Vista para registrar compras y actualizar existencias de productos."""

from datetime import date
import math
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from controllers.compra_controller import CompraController
from controllers.proveedor_controller import ProveedorController
from views.theme import (
    COLORES,
    COLORES_MODULOS,
    FUENTE_ETIQUETA,
    crear_boton,
    crear_encabezado_vista,
    estilo_campo_seccion,
)


class ComprasView(tk.Frame):
    """Prepara líneas de compra y las envía al controlador para su registro."""

    def __init__(self, parent: tk.Misc) -> None:
        """Construye el formulario de compra y carga proveedores y productos.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
        super().__init__(parent, bg=COLORES["fondo"])
        self._color_seccion = COLORES_MODULOS["compras"]
        self._estilo_entry = estilo_campo_seccion(
            self, self._color_seccion, clase_base="TEntry", prefijo="Compras"
        )
        self._estilo_combo = estilo_campo_seccion(
            self, self._color_seccion, clase_base="TCombobox", prefijo="Compras"
        )
        self.controller = CompraController()
        self.proveedor_controller = ProveedorController()
        self.productos_por_id: dict[str, dict] = {}
        self.proveedores_por_id: dict[str, dict] = {}
        self.lineas: dict[str, dict] = {}
        self.siguiente_linea = 0
        self.proveedor_id_en_carrito: int | None = None
        color_seccion = COLORES_MODULOS["compras"]

        crear_encabezado_vista(
            self,
            titulo="Registro de compras",
            subtitulo="Ingreso rápido de mercancía, campaña y actualización de stock",
            color_acento=color_seccion,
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
            text="Proveedor *",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).grid(row=0, column=0, sticky="w", pady=4)
        self.proveedor_var = tk.StringVar()
        self.proveedor_combo = ttk.Combobox(
            formulario,
            textvariable=self.proveedor_var,
            state="readonly",
            width=34,
            style=self._estilo_combo,
        )
        self.proveedor_combo.grid(row=0, column=1, sticky="w", pady=4)
        self.proveedor_combo.bind("<<ComboboxSelected>>", self.cargar_productos)

        tk.Label(
            formulario,
            text="Fecha",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).grid(row=0, column=2, sticky="w", padx=(18, 6))
        self.fecha_var = tk.StringVar(value=date.today().isoformat())
        ttk.Entry(
            formulario,
            textvariable=self.fecha_var,
            width=14,
            style=self._estilo_entry,
        ).grid(row=0, column=3, sticky="w", pady=4)

        tk.Label(
            formulario,
            text="Referencia / campaña / factura",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).grid(row=1, column=0, sticky="w", pady=4)
        self.referencia_campana_var = tk.StringVar()
        ttk.Entry(
            formulario,
            textvariable=self.referencia_campana_var,
            width=38,
            style=self._estilo_entry,
        ).grid(row=1, column=1, sticky="w", pady=4)

        tk.Label(
            formulario,
            text="Observaciones",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).grid(row=1, column=2, sticky="w", padx=(18, 6))
        self.observaciones_var = tk.StringVar()
        ttk.Entry(
            formulario,
            textvariable=self.observaciones_var,
            width=35,
            style=self._estilo_entry,
        ).grid(row=1, column=3, sticky="w", pady=4)

        bloque_items = tk.LabelFrame(
            self,
            text="Productos recibidos",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
            highlightbackground=COLORES["borde"],
            padx=14,
            pady=10,
        )
        bloque_items.pack(fill="x", padx=24, pady=(10, 4))

        tk.Label(
            bloque_items,
            text="Buscar producto",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).grid(row=0, column=0, sticky="w")
        self.producto_var = tk.StringVar()
        self.producto_combo = ttk.Combobox(
            bloque_items,
            textvariable=self.producto_var,
            width=38,
            style=self._estilo_combo,
        )
        self.producto_combo.grid(row=0, column=1, sticky="ew", padx=(6, 12))
        self.producto_combo.bind("<KeyRelease>", self.filtrar_productos)
        self.producto_combo.bind("<Return>", lambda _event: self.agregar_linea())

        self.cantidad_var = tk.StringVar(value="1")
        self.costo_var = tk.StringVar()
        self.codigo_campana_var = tk.StringVar()
        for col_idx, titulo, variable, ancho in (
            (2, "Cantidad", self.cantidad_var, 8),
            (3, "Costo unitario", self.costo_var, 12),
            (4, "Código campaña", self.codigo_campana_var, 16),
        ):
            tk.Label(
                bloque_items,
                text=titulo,
                bg=COLORES["superficie"],
                fg=COLORES["texto"],
                font=FUENTE_ETIQUETA,
            ).grid(row=0, column=col_idx, sticky="w", padx=(0, 4))
            ttk.Entry(
                bloque_items,
                textvariable=variable,
                width=ancho,
                style=self._estilo_entry,
            ).grid(row=1, column=col_idx, sticky="ew", padx=(0, 12))

        crear_boton(
            bloque_items,
            "+ Agregar a la compra",
            self.agregar_linea,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=5,
        ).grid(row=1, column=5, sticky="ew", padx=(0, 4))
        bloque_items.columnconfigure(1, weight=1)

        acciones = tk.Frame(self, bg=COLORES["fondo"])
        acciones.pack(fill="x", padx=24, pady=(6, 2))
        crear_boton(
            acciones,
            "Editar seleccionado",
            self.editar_linea,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=5,
        ).pack(side="left", padx=(0, 8))
        crear_boton(
            acciones,
            "Quitar seleccionado",
            self.quitar_linea,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=5,
        ).pack(side="left", padx=(0, 8))

        self.tabla = ttk.Treeview(
            self,
            columns=("producto", "codigo", "cantidad", "costo", "subtotal"),
            show="headings",
            height=9,
        )
        for col_id, texto_col in (
            ("producto", "Producto"),
            ("codigo", "Cód. campaña"),
            ("cantidad", "Cantidad"),
            ("costo", "Costo unitario"),
            ("subtotal", "Subtotal"),
        ):
            self.tabla.heading(col_id, text=texto_col)
        self.tabla.column("producto", width=230)
        self.tabla.column("codigo", width=140)
        self.tabla.column("cantidad", width=80, anchor="center")
        self.tabla.column("costo", width=120, anchor="e")
        self.tabla.column("subtotal", width=120, anchor="e")
        self.tabla.pack(fill="both", expand=True, padx=24, pady=6)
        self.tabla.bind("<Double-1>", self.editar_linea)

        resumen = tk.Frame(self, bg=COLORES["fondo"])
        resumen.pack(fill="x", padx=24, pady=(0, 16))
        self.total_var = tk.StringVar(value="Ítems: 0  |  Total pagado: $0.00")
        tk.Label(
            resumen,
            textvariable=self.total_var,
            font=("Segoe UI", 12, "bold"),
            bg=COLORES["fondo"],
            fg=COLORES["texto"],
        ).pack(side="left")
        crear_boton(
            resumen,
            "Guardar compra y actualizar stock",
            self.registrar,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=14,
            pady=6,
        ).pack(side="right")
        self.cargar_proveedores()

    def cargar_proveedores(self, _event=None) -> None:
        """Carga proveedores y productos al inicializar o cambiar proveedor."""
        try:
            proveedores = self.proveedor_controller.listar()
        except Exception as exc:
            self.proveedores_por_id = {}
            self.proveedor_combo["values"] = []
            self.productos_por_id = {}
            self.producto_combo["values"] = []
            messagebox.showerror(
                "No se pudieron cargar los proveedores",
                str(exc),
                parent=self,
            )
            return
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

    def cargar_productos(self, _event=None) -> None:
        """Actualiza las opciones de producto para el proveedor seleccionado."""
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

    def filtrar_productos(self, _event=None) -> None:
        """Filtra las opciones de producto según el texto ingresado."""
        proveedor_id = self._proveedor_id_seleccionado()
        self._actualizar_productos(proveedor_id, self.producto_var.get())

    def _proveedor_id_seleccionado(self) -> int | None:
        """Extrae el identificador numérico del proveedor seleccionado."""
        texto_id = self.proveedor_var.get().split(" - ", 1)[0]
        return int(texto_id) if texto_id.isdigit() else None

    def _actualizar_productos(self, proveedor_id: int | None, termino: str) -> None:
        """Consulta productos y actualiza las opciones manteniendo el texto."""
        texto_actual = self.producto_var.get()
        try:
            productos = self.controller.buscar_productos(proveedor_id, termino)
        except Exception as exc:
            messagebox.showerror(
                "No se pudieron cargar los productos",
                str(exc),
                parent=self,
            )
            return
        self.productos_por_id = {str(producto["id"]): producto for producto in productos}
        self.producto_combo["values"] = [
            f'{producto["id"]} - {producto["nombre"]}'
            + (f' ({producto["marca"]})' if producto["marca"] else "")
            for producto in productos
        ]
        if termino:
            self.producto_var.set(texto_actual)

    def agregar_linea(self) -> None:
        """Valida los datos capturados y agrega una línea a la compra."""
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

    def editar_linea(self, _event=None) -> None:
        """Permite modificar cantidad y costo de la línea seleccionada."""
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

    def quitar_linea(self) -> None:
        """Quita del detalle las líneas seleccionadas y recalcula el total."""
        for clave in self.tabla.selection():
            self.tabla.delete(clave)
            self.lineas.pop(clave, None)
        if not self.lineas:
            self.proveedor_id_en_carrito = None
        self.actualizar_total()

    def actualizar_total(self) -> None:
        """Calcula unidades y suma de subtotales de las líneas de compra."""
        total = sum(
            round(linea["cantidad"] * linea["costo_unitario"], 2)
            for linea in self.lineas.values()
        )
        unidades = sum(linea["cantidad"] for linea in self.lineas.values())
        self.total_var.set(
            f"Ítems: {unidades}  |  Total pagado: ${total:.2f}"
        )

    def registrar(self) -> None:
        """Registra la compra con cabecera y líneas, y limpia el formulario."""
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
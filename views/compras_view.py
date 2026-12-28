"""Vista para registrar compras rápidas y actualizar existencias de productos."""

from __future__ import annotations

from datetime import date
import tkinter as tk
from tkinter import messagebox, simpledialog
from typing import Any

from controllers.compra_controller import CompraController
from controllers.proveedor_controller import ProveedorController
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
    obtener_iids_seleccionados,
)
from views.theme import COLORES, COLORES_MODULOS, FUENTE_TARJETA_TITULO
from views.ui_helpers import (
    ejecutar_accion,
    extraer_id_etiqueta,
    formatear_moneda,
    parsear_entero,
    parsear_float_finito,
)


class ComprasView(tk.Frame):
    """Prepara líneas de compra y las envía al controlador para su registro."""

    _PREFIJO_ESTILO = "Compras"

    def __init__(self, parent: tk.Misc) -> None:
        """Construye el formulario de compra y carga proveedores y productos.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
        super().__init__(parent, bg=COLORES["fondo"])
        self._color_seccion: str = COLORES_MODULOS["compras"]
        self.productos_por_id: dict[str, dict[str, Any]] = {}
        self.proveedores_por_id: dict[str, dict[str, Any]] = {}
        self.lineas: dict[str, dict[str, Any]] = {}
        self.siguiente_linea: int = 0
        self.proveedor_id_en_carrito: int | None = None

        crear_encabezado_vista(
            self,
            titulo="Registro de compras",
            subtitulo="Ingreso rápido de mercancía, campaña y actualización de stock",
            color_acento=self._color_seccion,
            etiqueta_seccion="Compras",
        )

        self._construir_formulario_cabecera()
        self._construir_bloque_items()

        acciones: list[AccionBoton] = [
            ("Editar seleccionado", self.editar_linea, "secundario", "left"),
            ("Quitar seleccionado", self.quitar_linea, "secundario", "left"),
        ]
        crear_fila_acciones(
            self,
            acciones=acciones,
            color_seccion=self._color_seccion,
            padx=24,
            pady=(6, 2),
            separacion=8,
        )

        contenedor, self.tabla = crear_tabla_datos(
            self,
            espec_columnas=(
                ("producto", "Producto", 230, "w"),
                ("codigo", "Cód. campaña", 140, "w"),
                ("cantidad", "Cantidad", 80, "center"),
                ("costo", "Costo unitario", 120, "e"),
                ("subtotal", "Subtotal", 120, "e"),
            ),
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            altura=9,
            selectmode="extended",
        )
        contenedor.pack(fill="both", expand=True, padx=24, pady=6)
        self.tabla.bind("<Double-1>", self.editar_linea)

        resumen = tk.Frame(self, bg=COLORES["fondo"])
        resumen.pack(fill="x", padx=24, pady=(0, 16))

        self.total_var = tk.StringVar(value="Ítems: 0  |  Total pagado: $0.00")
        tk.Label(
            resumen,
            textvariable=self.total_var,
            font=FUENTE_TARJETA_TITULO,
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

    def _construir_formulario_cabecera(self) -> None:
        """Construye los campos de proveedor, fecha, referencia y observaciones."""
        formulario = crear_seccion_formulario(
            self,
            titulo="Datos de la compra",
            color_seccion=self._color_seccion,
            padx=14,
            pady=10,
        )
        formulario.pack(fill="x", padx=24)

        crear_etiqueta(formulario, "Proveedor *", superficie=True).grid(
            row=0, column=0, sticky="w", pady=4
        )
        self.proveedor_var = tk.StringVar()
        self.proveedor_combo = crear_combobox(
            formulario,
            valores=[],
            textvariable=self.proveedor_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=34,
            solo_lectura=True,
            al_seleccionar=self.cargar_productos,
        )
        self.proveedor_combo.grid(row=0, column=1, sticky="w", pady=4)

        crear_etiqueta(formulario, "Fecha", superficie=True).grid(
            row=0, column=2, sticky="w", padx=(18, 6)
        )
        self.fecha_var = tk.StringVar(value=date.today().isoformat())
        crear_campo_entrada(
            formulario,
            textvariable=self.fecha_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=14,
        ).grid(row=0, column=3, sticky="w", pady=4)

        crear_etiqueta(
            formulario, "Referencia / campaña / factura", superficie=True
        ).grid(row=1, column=0, sticky="w", pady=4)
        self.referencia_campana_var = tk.StringVar()
        crear_campo_entrada(
            formulario,
            textvariable=self.referencia_campana_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=38,
        ).grid(row=1, column=1, sticky="w", pady=4)

        crear_etiqueta(formulario, "Observaciones", superficie=True).grid(
            row=1, column=2, sticky="w", padx=(18, 6)
        )
        self.observaciones_var = tk.StringVar()
        crear_campo_entrada(
            formulario,
            textvariable=self.observaciones_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=35,
        ).grid(row=1, column=3, sticky="w", pady=4)

    def _construir_bloque_items(self) -> None:
        """Construye el bloque de captura rápida de productos recibidos."""
        bloque_items = crear_seccion_formulario(
            self,
            titulo="Productos recibidos",
            color_seccion=self._color_seccion,
            padx=14,
            pady=10,
        )
        bloque_items.pack(fill="x", padx=24, pady=(10, 4))
        bloque_items.columnconfigure(1, weight=1)

        crear_etiqueta(bloque_items, "Buscar producto", superficie=True).grid(
            row=0, column=0, sticky="w"
        )
        self.producto_var = tk.StringVar()
        self.producto_combo = crear_combobox(
            bloque_items,
            valores=[],
            textvariable=self.producto_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=38,
            solo_lectura=False,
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
            crear_etiqueta(bloque_items, titulo, superficie=True).grid(
                row=0, column=col_idx, sticky="w", padx=(0, 4)
            )
            entrada = crear_campo_entrada(
                bloque_items,
                textvariable=variable,
                color_seccion=self._color_seccion,
                prefijo_estilo=self._PREFIJO_ESTILO,
                ancho=ancho,
                al_enter=self.agregar_linea if col_idx == 4 else None,
            )
            entrada.grid(row=1, column=col_idx, sticky="ew", padx=(0, 12))

        crear_boton(
            bloque_items,
            "+ Agregar a la compra",
            self.agregar_linea,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=5,
        ).grid(row=1, column=5, sticky="ew", padx=(0, 4))

    def _refrescar_tabla_lineas(self) -> None:
        """Redibuja la tabla de líneas manteniendo alternancia de filas."""
        filas: list[list[object]] = []
        iids: list[str] = []
        for clave, linea in self.lineas.items():
            cantidad = parsear_entero(linea["cantidad"], "La cantidad")
            costo_unitario = parsear_float_finito(
                linea["costo_unitario"], "El costo unitario"
            )
            subtotal = round(cantidad * costo_unitario, 2)
            filas.append(
                [
                    linea["nombre_producto"],
                    linea["codigo_campana_proveedor"] or "",
                    cantidad,
                    formatear_moneda(costo_unitario),
                    formatear_moneda(subtotal),
                ]
            )
            iids.append(clave)
        insertar_filas_alternadas(self.tabla, filas, iids=iids)
        self.actualizar_total()

    def cargar_proveedores(self, _event: object | None = None) -> None:
        """Carga proveedores y productos al inicializar o recargar el catálogo."""
        ejecutar_accion(
            self,
            ProveedorController.listar,
            mensaje_error_inesperado="No se pudieron cargar los proveedores.",
            on_exito=lambda proveedores: self._mostrar_proveedores(
                list(proveedores or [])
            ),
        )

    def _mostrar_proveedores(self, proveedores: list[dict[str, Any]]) -> None:
        """Actualiza el selector con el catálogo consultado."""
        self.proveedores_por_id = {
            str(proveedor["id"]): proveedor for proveedor in proveedores
        }
        self.proveedor_combo["values"] = [
            f"{proveedor['id']} - {proveedor['nombre']}"
            for proveedor in proveedores
        ]
        self.proveedor_var.set("")
        self.cargar_productos()

    def cargar_productos(self, _event: object | None = None) -> None:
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
                parent=self,
            )
            return
        self.producto_var.set("")
        self._actualizar_productos(proveedor_id, "")

    def filtrar_productos(self, _event: object | None = None) -> None:
        """Filtra las opciones de producto según el texto ingresado."""
        proveedor_id = self._proveedor_id_seleccionado()
        self._actualizar_productos(proveedor_id, self.producto_var.get())

    def _proveedor_id_seleccionado(self) -> int | None:
        """Extrae el identificador numérico del proveedor seleccionado."""
        try:
            etiqueta = extraer_id_etiqueta(self.proveedor_var.get())
            return parsear_entero(etiqueta, "El proveedor")
        except ValueError:
            return None

    def _actualizar_productos(
        self, proveedor_id: int | None, termino: str
    ) -> None:
        """Consulta productos y actualiza las opciones manteniendo el texto."""
        texto_actual = self.producto_var.get()
        ejecutar_accion(
            self,
            lambda: CompraController.buscar_productos(proveedor_id, termino),
            mensaje_error_inesperado="No se pudieron cargar los productos.",
            on_exito=lambda productos: self._mostrar_productos(
                list(productos or []), texto_actual, termino
            ),
        )

    def _mostrar_productos(
        self,
        productos: list[dict[str, Any]],
        texto_actual: str,
        termino: str,
    ) -> None:
        """Actualiza las opciones de productos tras consultar el catálogo."""
        self.productos_por_id = {
            str(producto["id"]): producto for producto in productos
        }
        self.producto_combo["values"] = [
            f'{producto["id"]} - {producto["nombre"]}'
            + (f' ({producto["marca"]})' if producto.get("marca") else "")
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
                parent=self,
            )
            return
        try:
            producto_id = extraer_id_etiqueta(self.producto_var.get())
        except ValueError:
            producto_id = ""
        if producto_id not in self.productos_por_id:
            messagebox.showwarning(
                "Producto requerido",
                "Selecciona un producto del catálogo.",
                parent=self,
            )
            return

        texto_cantidad = self.cantidad_var.get().strip()
        texto_costo = self.costo_var.get().strip()
        if not texto_cantidad or not texto_costo:
            messagebox.showerror(
                "Datos inválidos",
                "Indica la cantidad y el costo unitario del producto.",
                parent=self,
            )
            return

        try:
            cantidad = parsear_entero(texto_cantidad, "La cantidad")
            costo = parsear_float_finito(texto_costo, "El costo unitario")
            if cantidad <= 0 or costo < 0:
                raise ValueError(
                    "La cantidad debe ser positiva y el costo debe ser válido."
                )
        except ValueError as exc:
            messagebox.showerror(
                "Datos inválidos",
                str(exc) or "Cantidad o costo inválidos.",
                parent=self,
            )
            return

        producto = self.productos_por_id[producto_id]
        clave = str(self.siguiente_linea)
        self.siguiente_linea += 1
        costo_redondeado = round(costo, 2)
        codigo_campana = self.codigo_campana_var.get().strip() or None

        self.proveedor_id_en_carrito = proveedor_id
        self.lineas[clave] = {
            "producto_id": producto["id"],
            "nombre_producto": producto["nombre"],
            "cantidad": cantidad,
            "costo_unitario": costo_redondeado,
            "codigo_campana_proveedor": codigo_campana,
        }
        self.codigo_campana_var.set("")
        self._refrescar_tabla_lineas()

    def editar_linea(self, _event: object | None = None) -> None:
        """Permite modificar cantidad y costo de la línea seleccionada."""
        seleccionados = obtener_iids_seleccionados(self.tabla)
        if not seleccionados:
            return
        clave = seleccionados[0]
        linea = self.lineas.get(clave)
        if linea is None:
            return

        cantidad = simpledialog.askinteger(
            "Editar cantidad",
            "Cantidad recibida:",
            initialvalue=parsear_entero(linea["cantidad"], "La cantidad"),
            minvalue=1,
            parent=self,
        )
        if cantidad is None:
            return
        costo = simpledialog.askfloat(
            "Editar costo",
            "Costo unitario:",
            initialvalue=parsear_float_finito(
                linea["costo_unitario"], "El costo unitario"
            ),
            minvalue=0,
            parent=self,
        )
        if costo is None:
            return

        try:
            costo_validado = parsear_float_finito(costo, "El costo unitario")
        except ValueError as exc:
            messagebox.showerror("Datos inválidos", str(exc), parent=self)
            return
        if costo_validado < 0:
            messagebox.showerror(
                "Datos inválidos",
                "El costo unitario debe ser un número no negativo.",
                parent=self,
            )
            return

        linea["cantidad"] = cantidad
        linea["costo_unitario"] = round(costo_validado, 2)
        self._refrescar_tabla_lineas()

    def quitar_linea(self) -> None:
        """Quita del detalle las líneas seleccionadas y recalcula el total."""
        claves = obtener_iids_seleccionados(self.tabla)
        if not claves:
            return
        for clave in claves:
            self.lineas.pop(clave, None)
        if not self.lineas:
            self.proveedor_id_en_carrito = None
        self._refrescar_tabla_lineas()

    def actualizar_total(self) -> None:
        """Calcula unidades y suma de subtotales de las líneas de compra."""
        total = sum(
            round(
                parsear_entero(linea["cantidad"], "La cantidad")
                * parsear_float_finito(linea["costo_unitario"], "El costo unitario"),
                2,
            )
            for linea in self.lineas.values()
        )
        unidades = sum(
            parsear_entero(linea["cantidad"], "La cantidad")
            for linea in self.lineas.values()
        )
        self.total_var.set(f"Ítems: {unidades}  |  Total pagado: ${total:.2f}")

    def registrar(self) -> None:
        """Registra la compra con cabecera y líneas, y limpia el formulario."""
        proveedor_id = self._proveedor_id_seleccionado()
        if proveedor_id is None:
            messagebox.showwarning(
                "Proveedor requerido",
                "Selecciona un proveedor registrado antes de guardar la compra.",
                parent=self,
            )
            return
        if not self.lineas:
            messagebox.showwarning(
                "Compra incompleta",
                "Agrega al menos un producto.",
                parent=self,
            )
            return

        payload_lineas = [
            {
                k: v
                for k, v in linea.items()
                if k != "nombre_producto"
            }
            for linea in self.lineas.values()
        ]

        def registrar() -> dict[str, Any]:
            """Envía al controlador la compra capturada."""
            return CompraController.registrar(
                proveedor_id,
                payload_lineas,
                fecha=self.fecha_var.get().strip() or None,
                referencia_campana=self.referencia_campana_var.get().strip() or None,
                observaciones=self.observaciones_var.get().strip() or None,
            )

        def al_registrar(compra: dict[str, Any]) -> None:
            """Confirma el alta y limpia el formulario tras el éxito."""
            total_pagado = parsear_float_finito(
                compra.get("total_pagado", 0.0), "El total pagado"
            )
            messagebox.showinfo(
                "Compra registrada",
                f"Compra #{compra['id']} registrada. Total: "
                f"{formatear_moneda(total_pagado)}",
                parent=self,
            )
            self.lineas.clear()
            self.proveedor_id_en_carrito = None
            insertar_filas_alternadas(self.tabla, [])
            self.fecha_var.set(date.today().isoformat())
            self.referencia_campana_var.set("")
            self.observaciones_var.set("")
            self.producto_var.set("")
            self.cantidad_var.set("1")
            self.costo_var.set("")
            self.codigo_campana_var.set("")
            self.actualizar_total()

        ejecutar_accion(
            self,
            registrar,
            titulo_error_validacion="No se pudo registrar",
            mensaje_error_inesperado="No se pudo registrar la compra.",
            on_exito=al_registrar,
        )
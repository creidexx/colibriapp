"""Vista de historiales de compras, devoluciones a proveedor y producto."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, simpledialog, ttk
from typing import Any

from comun.enums import TipoCompensacionCompra
from comun.normalizacion import normalizar_entero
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
    crear_tabla_datos,
    insertar_filas_alternadas,
    obtener_iid_seleccionado,
)
from views.theme import COLORES, COLORES_MODULOS, FUENTE_TARJETA_TITULO
from views.ui_helpers import (
    buscar_por_id,
    ejecutar_accion,
    extraer_id_etiqueta,
    formatear_fecha,
    formatear_moneda,
    leer_campo,
    resolver_campo,
)

_TIPOS_NOTA_CREDITO = frozenset(
    {
        "nota de crédito",
        "nota de credito",
        TipoCompensacionCompra.NOTA_CREDITO.value.casefold(),
    }
)

def _a_flotante(valor: object, por_defecto: float = 0.0) -> float:
    """Convierte un valor genérico a ``float`` finito o devuelve ``por_defecto``."""
    if valor is None or isinstance(valor, bool):
        return por_defecto
    if isinstance(valor, (int, float)):
        resultado = float(valor)
        return resultado if resultado == resultado and abs(resultado) != float("inf") else por_defecto
    if isinstance(valor, str):
        texto = valor.strip()
        if not texto:
            return por_defecto
        try:
            resultado = float(texto)
        except ValueError:
            return por_defecto
        return resultado if resultado == resultado and abs(resultado) != float("inf") else por_defecto
    return por_defecto


class ComprasHistorialView(tk.Frame):
    """Presenta compras, sus líneas, devoluciones y el historial por producto."""

    _PREFIJO_ESTILO = "Compras"

    def __init__(self, parent: tk.Misc) -> None:
        """Construye pestañas y carga el historial inicial.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
        super().__init__(parent, bg=COLORES["fondo"])
        self._color_seccion: str = COLORES_MODULOS["compras"]
        self.compra_detalle_actual: dict[str, Any] | None = None
        self.proveedores_por_id: dict[str, dict[str, Any]] = {}
        self.productos_por_id: dict[str, dict[str, Any]] = {}

        crear_encabezado_vista(
            self,
            titulo="Historial de compras",
            subtitulo="Consulta de compras, devoluciones a proveedor e historial por producto",
            color_acento=self._color_seccion,
            etiqueta_seccion="Compras",
        )

        self._construir_acciones()
        self._construir_pestanas()
        self.actualizar()

    def _construir_acciones(self) -> None:
        """Crea la barra superior de acciones y el contador de resultados."""
        acciones: list[AccionBoton] = [
            ("Actualizar", self.actualizar, "primario", "right"),
            (
                "Devolver línea seleccionada",
                self.devolver_seleccionada,
                "secundario",
                "right",
            ),
        ]
        fila_acciones = crear_fila_acciones(
            self,
            acciones=acciones,
            color_seccion=self._color_seccion,
            padx=24,
            pady=8,
            separacion=8,
        )
        self.resultados_var = tk.StringVar(value="0 compra(s)")
        etiqueta_res = crear_etiqueta(fila_acciones, "", secundaria=True)
        etiqueta_res.configure(textvariable=self.resultados_var)
        etiqueta_res.pack(side="left")

    def _construir_pestanas(self) -> None:
        """Crea el cuaderno de pestañas para compras e historial por producto."""
        self.pestanas = ttk.Notebook(self)
        self.pestanas.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        self._crear_pestana_compras()
        self._crear_pestana_producto()
        self.pestanas.bind("<<NotebookTabChanged>>", self._al_cambiar_pestana)

    def _crear_pestana_compras(self) -> None:
        """Construye filtros y tablas maestro-detalle de compras."""
        pestana = ttk.Frame(self.pestanas, padding=10)
        self.pestanas.add(pestana, text="Compras")

        filtros = ttk.Frame(pestana)
        filtros.pack(fill="x", pady=(0, 8))
        filtros.columnconfigure(3, weight=1)

        self.desde_var = tk.StringVar()
        self.hasta_var = tk.StringVar()
        self.proveedor_var = tk.StringVar(value="Todos")
        self.termino_var = tk.StringVar()

        ttk.Label(filtros, text="Desde (AAAA-MM-DD)").grid(row=0, column=0, sticky="w")
        crear_campo_entrada(
            filtros,
            textvariable=self.desde_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=14,
            al_enter=self.actualizar,
        ).grid(row=1, column=0, padx=(0, 10), sticky="w")

        ttk.Label(filtros, text="Hasta (AAAA-MM-DD)").grid(row=0, column=1, sticky="w")
        crear_campo_entrada(
            filtros,
            textvariable=self.hasta_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=14,
            al_enter=self.actualizar,
        ).grid(row=1, column=1, padx=(0, 10), sticky="w")

        ttk.Label(filtros, text="Proveedor").grid(row=0, column=2, sticky="w")
        self.proveedor_combo = crear_combobox(
            filtros,
            valores=["Todos"],
            textvariable=self.proveedor_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=24,
            solo_lectura=True,
            al_seleccionar=self.actualizar,
        )
        self.proveedor_combo.grid(row=1, column=2, padx=(0, 10), sticky="w")

        ttk.Label(filtros, text="Campaña / producto / código").grid(
            row=0, column=3, sticky="w"
        )
        crear_campo_entrada(
            filtros,
            textvariable=self.termino_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=30,
            al_enter=self.actualizar,
        ).grid(row=1, column=3, padx=(0, 10), sticky="ew")

        contenedor_filtrar = tk.Frame(filtros, bg=COLORES["fondo"])
        contenedor_filtrar.grid(row=1, column=4, sticky="ew")
        crear_boton(
            contenedor_filtrar,
            "Filtrar",
            self.actualizar,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=4,
        ).pack(fill="x")

        self._actualizar_proveedores()

        paneles = ttk.Panedwindow(pestana, orient="vertical")
        paneles.pack(fill="both", expand=True)
        maestro = ttk.Frame(paneles)
        detalle = ttk.Frame(paneles)
        paneles.add(maestro, weight=3)
        paneles.add(detalle, weight=2)

        cont_maestro, self.tabla = crear_tabla_datos(
            maestro,
            espec_columnas=(
                ("id", "Compra", 65, "center"),
                ("fecha", "Fecha", 145, "w"),
                ("proveedor", "Proveedor", 160, "w"),
                ("referencia", "Campaña / referencia", 190, "w"),
                ("items", "Unidades", 80, "center"),
                ("total", "Total", 105, "e"),
            ),
            color_seccion=self._color_seccion,
            prefijo_estilo=f"{self._PREFIJO_ESTILO}Maestro",
            selectmode="browse",
        )
        cont_maestro.pack(fill="both", expand=True)
        self.tabla.bind("<<TreeviewSelect>>", self.mostrar_detalle)
        self.tabla.bind("<Double-1>", self.mostrar_detalle)

        tk.Label(
            detalle,
            text="Detalle de la compra",
            bg=COLORES["fondo"],
            fg=COLORES["texto"],
            font=FUENTE_TARJETA_TITULO,
        ).pack(anchor="w", pady=(6, 4))

        cont_detalle, self.tabla_detalle = crear_tabla_datos(
            detalle,
            espec_columnas=(
                ("producto", "Producto", 220, "w"),
                ("codigo", "Código de campaña", 160, "w"),
                ("cantidad", "Comprada", 80, "center"),
                ("devuelta", "Devuelta", 80, "center"),
                ("disponible", "Pendiente", 80, "center"),
                ("costo", "Costo unitario", 120, "e"),
                ("subtotal", "Subtotal", 120, "e"),
            ),
            color_seccion=self._color_seccion,
            prefijo_estilo=f"{self._PREFIJO_ESTILO}Detalle",
            altura=6,
            selectmode="browse",
        )
        cont_detalle.pack(fill="both", expand=True)

        self.total_detalle_var = tk.StringVar(value="")
        self.compra_detalle_actual = None
        tk.Label(
            detalle,
            textvariable=self.total_detalle_var,
            bg=COLORES["fondo"],
            fg=COLORES["texto"],
            font=FUENTE_TARJETA_TITULO,
        ).pack(anchor="e", pady=(4, 0))

    def _crear_pestana_producto(self) -> None:
        """Construye el selector y la tabla de historial por producto."""
        pestana = ttk.Frame(self.pestanas, padding=10)
        self.pestanas.add(pestana, text="Historial por producto")

        ttk.Label(pestana, text="Buscar producto").pack(anchor="w")
        self.producto_var = tk.StringVar()
        self.producto_combo = crear_combobox(
            pestana,
            valores=[],
            textvariable=self.producto_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=55,
            solo_lectura=False,
            al_seleccionar=self.cargar_historial_producto,
        )
        self.producto_combo.pack(anchor="w", fill="x", pady=(2, 10))
        self.producto_combo.bind("<KeyRelease>", self.filtrar_productos)

        self.productos_por_id = {}
        cont_prod, self.historial_producto = crear_tabla_datos(
            pestana,
            espec_columnas=(
                ("fecha", "Fecha", 150, "w"),
                ("proveedor", "Proveedor", 160, "w"),
                ("referencia", "Campaña / referencia", 180, "w"),
                ("codigo", "Código", 130, "w"),
                ("cantidad", "Cantidad", 90, "center"),
                ("costo", "Costo unitario", 120, "e"),
            ),
            color_seccion=self._color_seccion,
            prefijo_estilo=f"{self._PREFIJO_ESTILO}Producto",
            selectmode="browse",
        )
        cont_prod.pack(fill="both", expand=True)

    def _extraer_proveedor_id(self) -> int | None:
        """Obtiene el ID entero del proveedor seleccionado o ``None`` si es 'Todos'."""
        proveedor = self.proveedor_var.get().strip()
        if not proveedor or proveedor == "Todos":
            return None
        try:
            return normalizar_entero(
                extraer_id_etiqueta(proveedor), "El identificador del proveedor"
            )
        except ValueError:
            return None

    def actualizar(self) -> None:
        """Consulta compras con los filtros y actualiza la tabla de cabeceras."""
        ejecutar_accion(
            self,
            lambda: CompraController.listar(
                fecha_desde=self.desde_var.get().strip() or None,
                fecha_hasta=self.hasta_var.get().strip() or None,
                proveedor_id=self._extraer_proveedor_id(),
                termino=self.termino_var.get().strip() or None,
            ),
            titulo_error_validacion="Filtros inválidos",
            mensaje_error_inesperado="No se pudo consultar el historial de compras.",
            on_exito=lambda compras: self._mostrar_compras(list(compras or [])),
        )

    def _mostrar_compras(self, lista_compras: list[dict[str, Any]]) -> None:
        """Presenta las compras cargadas y limpia el detalle anterior."""
        insertar_filas_alternadas(self.tabla_detalle, [])
        self.compra_detalle_actual = None
        self.total_detalle_var.set("")

        filas: list[list[Any]] = []
        iids: list[str] = []
        for compra in lista_compras:
            unidades_raw = leer_campo(compra, "cantidad_unidades", 0)
            total_raw = compra.get("total_pagado")
            total_val = 0.0 if total_raw is None else float(total_raw)
            filas.append(
                [
                    compra["id"],
                    formatear_fecha(compra.get("fecha")),
                    compra.get("proveedor_nombre") or "",
                    compra.get("referencia_campana") or "",
                    normalizar_entero(
                        0 if unidades_raw is None else unidades_raw,
                        "La cantidad de unidades",
                    ),
                    formatear_moneda(total_val),
                ]
            )
            iids.append(str(compra["id"]))

        insertar_filas_alternadas(self.tabla, filas, iids=iids)
        self.resultados_var.set(f"{len(lista_compras)} compra(s)")

    def _actualizar_proveedores(self) -> None:
        """Refresca las opciones del filtro de proveedores."""
        ejecutar_accion(
            self,
            ProveedorController.listar,
            mensaje_error_inesperado="No se pudieron cargar los proveedores.",
            on_exito=lambda proveedores: self._mostrar_proveedores(
                list(proveedores or [])
            ),
        )

    def _mostrar_proveedores(self, proveedores: list[dict[str, Any]]) -> None:
        """Actualiza el filtro y conserva su selección si aún está disponible."""
        self.proveedores_por_id = {
            str(proveedor["id"]): proveedor for proveedor in proveedores
        }
        valores = ["Todos"] + [
            f"{proveedor['id']} - {proveedor['nombre']}" for proveedor in proveedores
        ]
        seleccion = self.proveedor_var.get()
        self.proveedor_combo["values"] = valores
        if seleccion != "Todos" and seleccion not in valores:
            self.proveedor_var.set("Todos")

    def _al_cambiar_pestana(self, _event: object | None = None) -> None:
        """Actualiza los datos al volver a una pestaña del historial."""
        if self.pestanas.index(self.pestanas.select()) == 0:
            self._actualizar_proveedores()
            self.actualizar()
            return
        self.filtrar_productos()

    def mostrar_detalle(self, _event: object | None = None) -> None:
        """Carga y representa las líneas de la compra seleccionada."""
        iid = obtener_iid_seleccionado(self.tabla)
        insertar_filas_alternadas(self.tabla_detalle, [])
        self.compra_detalle_actual = None
        self.total_detalle_var.set("")
        if iid is None:
            return
        compra_id = normalizar_entero(iid, "El identificador de compra")
        ejecutar_accion(
            self,
            lambda: CompraController.obtener_por_id(compra_id),
            mensaje_error_inesperado="No se pudo consultar la compra.",
            on_exito=self._mostrar_detalle_compra,
        )

    def _mostrar_detalle_compra(self, compra: dict[str, Any] | None) -> None:
        """Presenta las líneas y el total de una compra ya consultada."""
        if not compra:
            return
        self.compra_detalle_actual = compra

        detalles = list(compra.get("detalles") or [])
        filas_detalle: list[list[Any]] = []
        iids_detalle: list[str] = []

        for linea in detalles:
            comprada_raw = leer_campo(linea, "cantidad_comprada", 0)
            devuelta_raw = leer_campo(linea, "cantidad_devuelta", 0)
            disponible_raw = leer_campo(linea, "cantidad_disponible_devolucion", 0)
            costo_raw = linea.get("costo_unitario")
            subtotal_raw = linea.get("subtotal")

            costo_val = 0.0 if costo_raw is None else float(costo_raw)
            subtotal_val = 0.0 if subtotal_raw is None else float(subtotal_raw)

            filas_detalle.append(
                [
                    linea.get("producto") or "",
                    linea.get("codigo_campana_proveedor") or "",
                    normalizar_entero(
                        0 if comprada_raw is None else comprada_raw,
                        "La cantidad comprada",
                    ),
                    normalizar_entero(
                        0 if devuelta_raw is None else devuelta_raw,
                        "La cantidad devuelta",
                    ),
                    normalizar_entero(
                        0 if disponible_raw is None else disponible_raw,
                        "La cantidad disponible para devolución",
                    ),
                    formatear_moneda(costo_val),
                    formatear_moneda(subtotal_val),
                ]
            )
            iids_detalle.append(str(linea["id"]))

        insertar_filas_alternadas(
            self.tabla_detalle, filas_detalle, iids=iids_detalle
        )
        total_raw = compra.get("total_pagado")
        total_val = 0.0 if total_raw is None else float(total_raw)
        self.total_detalle_var.set(f"Total: {formatear_moneda(total_val)}")

    @staticmethod
    def _formatear_fecha(fecha: Any) -> str:
        """Formatea una fecha serializada para las tablas de historial."""
        return formatear_fecha(fecha)

    def devolver_seleccionada(self) -> None:
        """Registra una devolución de la línea seleccionada al proveedor."""
        iid_compra = obtener_iid_seleccionado(self.tabla)
        iid_linea = obtener_iid_seleccionado(self.tabla_detalle)
        if not iid_compra or not iid_linea or self.compra_detalle_actual is None:
            messagebox.showwarning(
                "Sin selección",
                "Selecciona una compra y una línea para devolver.",
                parent=self,
            )
            return

        detalle_id = normalizar_entero(iid_linea, "El identificador de la línea")
        linea_encontrada = buscar_por_id(
            self.compra_detalle_actual.get("detalles") or [],
            detalle_id,
        )
        linea = linea_encontrada if isinstance(linea_encontrada, dict) else None
        disponible_raw = (
            linea.get("cantidad_disponible_devolucion", 0) if linea else 0
        )
        disponible = normalizar_entero(
            0 if disponible_raw is None else disponible_raw,
            "Las unidades disponibles",
        )
        if linea is None or disponible <= 0:
            messagebox.showwarning(
                "Sin unidades pendientes",
                "La línea seleccionada ya fue devuelta por completo.",
                parent=self,
            )
            return

        cantidad = simpledialog.askinteger(
            "Devolver al proveedor",
            f"Unidades disponibles para devolver: {disponible}",
            minvalue=1,
            maxvalue=disponible,
            parent=self,
        )
        if cantidad is None:
            return

        tipo = simpledialog.askstring(
            "Compensación del proveedor",
            "Escribe Reembolso o Nota de crédito:",
            initialvalue="Reembolso",
            parent=self,
        )
        if tipo is None:
            return

        compra_id = normalizar_entero(
            self.compra_detalle_actual["id"],
            "El identificador de compra",
        )
        referencia: str | None = None
        if tipo.strip().casefold() in _TIPOS_NOTA_CREDITO:
            ref_ingresada = simpledialog.askstring(
                "Referencia de nota de crédito",
                "Número o referencia (opcional):",
                parent=self,
            )
            referencia = ref_ingresada.strip() if ref_ingresada else None

        tipo_limpio = tipo.strip()
        ejecutar_accion(
            self,
            lambda: CompraController.devolver(
                compra_id,
                [{"detalle_compra_id": detalle_id, "cantidad": cantidad}],
                tipo_limpio,
                referencia_compensacion=referencia,
            ),
            titulo_error_validacion="No se pudo devolver",
            mensaje_error_inesperado="No se pudo registrar la devolución al proveedor.",
            on_exito=lambda devolucion: self._confirmar_devolucion(
                devolucion, tipo_limpio
            ),
        )

    def _confirmar_devolucion(
        self,
        devolucion: dict[str, Any] | None,
        tipo: str,
    ) -> None:
        """Confirma la compensación y actualiza el historial."""
        monto_raw = resolver_campo(devolucion or {}, ("monto_compensado",), 0.0)
        monto = formatear_moneda(_a_flotante(monto_raw, 0.0))
        tipo_comp = resolver_campo(devolucion or {}, ("tipo_compensacion",), tipo)
        messagebox.showinfo(
            "Devolución registrada",
            f"Compensación: {monto} ({tipo_comp}).",
            parent=self,
        )


    def filtrar_productos(self, _event: object | None = None) -> None:
        """Busca productos para la pestaña de historial por producto."""
        texto_actual = self.producto_var.get()
        ejecutar_accion(
            self,
            lambda: CompraController.buscar_productos(None, texto_actual.strip()),
            mensaje_error_inesperado="No se pudieron buscar productos.",
            on_exito=lambda productos: self._mostrar_productos_historial(
                list(productos or []), texto_actual
            ),
        )

    def _mostrar_productos_historial(
        self,
        productos: list[dict[str, Any]],
        texto_actual: str,
    ) -> None:
        """Rellena el selector y conserva su texto de búsqueda."""
        self.productos_por_id = {str(item["id"]): item for item in productos}
        self.producto_combo["values"] = [
            f'{item["id"]} - {item["nombre"]}'
            + (f' ({item["marca"]})' if item.get("marca") else "")
            for item in productos
        ]
        self.producto_var.set(texto_actual)

    def cargar_historial_producto(self, _event: object | None = None) -> None:
        """Carga las compras del producto seleccionado en la pestaña."""
        try:
            producto_id_str = extraer_id_etiqueta(self.producto_var.get())
            producto_id = normalizar_entero(
                producto_id_str, "El identificador del producto"
            )
        except ValueError:
            return
        if str(producto_id) not in self.productos_por_id:
            return
        ejecutar_accion(
            self,
            lambda: CompraController.historial_producto(producto_id),
            mensaje_error_inesperado=(
                "No se pudo consultar el historial del producto."
            ),
            on_exito=lambda historial: self._mostrar_historial_producto(
                list(historial or [])
            ),
        )

    def _mostrar_historial_producto(
        self,
        historial: list[dict[str, Any]],
    ) -> None:
        """Presenta los movimientos de compra del producto seleccionado."""
        filas: list[list[Any]] = []
        for movimiento in historial:
            cantidad_raw = leer_campo(movimiento, "cantidad_comprada", 0)
            costo_raw = movimiento.get("costo_unitario")
            costo_val = 0.0 if costo_raw is None else float(costo_raw)
            filas.append(
                [
                    formatear_fecha(movimiento.get("fecha")),
                    movimiento.get("proveedor_nombre") or "",
                    movimiento.get("referencia_campana") or "",
                    movimiento.get("codigo_campana_proveedor") or "",
                    normalizar_entero(
                        0 if cantidad_raw is None else cantidad_raw,
                        "La cantidad comprada",
                    ),
                    formatear_moneda(costo_val),
                ]
            )
        insertar_filas_alternadas(self.historial_producto, filas)
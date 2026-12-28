"""Vista para ajustes manuales de inventario (entradas iniciales/extras y salidas/mermas)."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox
from typing import Any

from controllers.producto_controller import ProductoController
from controllers.stock_controller import StockController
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
    obtener_iid_seleccionado,
)
from views.theme import COLORES, COLORES_MODULOS, FUENTE_CUERPO


def _a_entero(valor: Any, defecto: int = 0) -> int:
    """Convierte un valor a int de forma segura sin confundir bool o None."""
    if valor is None or isinstance(valor, bool):
        return defecto
    try:
        return int(valor)
    except (TypeError, ValueError):
        return defecto


def _stock_producto(prod: dict[str, Any]) -> int:
    """Obtiene el stock actual del producto desde stock_actual o stock."""
    raw = (
        prod.get("stock_actual")
        if prod.get("stock_actual") is not None
        else prod.get("stock")
    )
    return _a_entero(raw, 0)


class EntradasExtraView(tk.Frame):
    """Gestiona entradas manuales, salidas por merma y consulta el historial de ajustes."""

    _PREFIJO_ESTILO = "EntradasExtra"
    _TIPOS_MOVIMIENTO: dict[str, str] = {
        "Entrada inicial / extra": "AJUSTE_ENTRADA",
        "Salida / merma": "AJUSTE_SALIDA",
    }

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent, bg=COLORES["fondo"])
        self._color_seccion = COLORES_MODULOS.get("stock", COLORES["primario"])
        self._mapa_productos: dict[str, dict[str, Any]] = {}
        self._movimientos: list[dict[str, Any]] = []

        crear_encabezado_vista(
            self,
            titulo="Ajustes de inventario",
            subtitulo="Entradas iniciales, ajustes extras y salidas por merma",
            color_acento=self._color_seccion,
            etiqueta_seccion="Inventario",
        )

        acciones: list[AccionBoton] = [
            (
                "Registrar entrada",
                lambda: self._preparar_y_guardar("AJUSTE_ENTRADA"),
                "primario",
                "left",
            ),
            (
                "Registrar salida / merma",
                lambda: self._preparar_y_guardar("AJUSTE_SALIDA"),
                "secundario",
                "left",
            ),
            ("Limpiar formulario", self.limpiar_formulario, "secundario", "left"),
            ("Actualizar", self.refrescar_todo, "secundario", "right"),
        ]
        crear_fila_acciones(
            self,
            acciones=acciones,
            color_seccion=self._color_seccion,
            padx=24,
            pady=(2, 8),
            separacion=8,
        )

        cuerpo = tk.Frame(self, bg=COLORES["fondo"])
        cuerpo.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        cuerpo.columnconfigure(0, weight=2)
        cuerpo.columnconfigure(1, weight=3)
        cuerpo.rowconfigure(0, weight=1)

        self._construir_panel_formulario(cuerpo)
        self._construir_panel_historial(cuerpo)
        self.refrescar_todo()

    def _construir_panel_formulario(self, contenedor: tk.Misc) -> None:
        panel = crear_seccion_formulario(
            contenedor,
            titulo="Nuevo ajuste manual",
            color_seccion=self._color_seccion,
            padx=16,
            pady=14,
        )
        panel.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        panel.columnconfigure(1, weight=1)

        crear_etiqueta(panel, "Tipo de ajuste *", superficie=True).grid(
            row=0, column=0, sticky="w", padx=(0, 10), pady=6
        )
        self.tipo_var = tk.StringVar(value="Entrada inicial / extra")
        crear_combobox(
            panel,
            valores=list(self._TIPOS_MOVIMIENTO.keys()),
            textvariable=self.tipo_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            solo_lectura=True,
            al_seleccionar=self._actualizar_proyeccion,
        ).grid(row=0, column=1, sticky="ew", pady=6)

        crear_etiqueta(panel, "Producto *", superficie=True).grid(
            row=1, column=0, sticky="w", padx=(0, 10), pady=6
        )
        fila_prod = tk.Frame(panel, bg=COLORES["superficie"])
        fila_prod.grid(row=1, column=1, sticky="ew", pady=6)
        fila_prod.columnconfigure(0, weight=1)

        self.producto_var = tk.StringVar()
        self.combo_producto = crear_combobox(
            fila_prod,
            valores=[],
            textvariable=self.producto_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            solo_lectura=True,
            al_seleccionar=self._actualizar_proyeccion,
        )
        self.combo_producto.grid(row=0, column=0, sticky="ew")

        crear_boton(
            fila_prod,
            "↻",
            self._cargar_productos,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=8,
            pady=3,
        ).grid(row=0, column=1, padx=(6, 0))

        crear_etiqueta(panel, "Cantidad *", superficie=True).grid(
            row=2, column=0, sticky="w", padx=(0, 10), pady=6
        )
        self.cantidad_var = tk.StringVar()
        self.cantidad_var.trace_add(
            "write", lambda *_args: self._actualizar_proyeccion()
        )
        crear_campo_entrada(
            panel,
            textvariable=self.cantidad_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
        ).grid(row=2, column=1, sticky="ew", pady=6)

        crear_etiqueta(panel, "Motivo (obligatorio en salida)", superficie=True).grid(
            row=3, column=0, sticky="nw", padx=(0, 10), pady=6
        )
        self.txt_motivo = tk.Text(
            panel,
            height=4,
            wrap="word",
            bg=COLORES["fondo"],
            fg=COLORES["texto"],
            font=FUENTE_CUERPO,
            highlightthickness=1,
            highlightbackground=COLORES["borde"],
            relief="flat",
            padx=8,
            pady=6,
        )
        self.txt_motivo.grid(row=3, column=1, sticky="ew", pady=6)

        caja_resumen = tk.Frame(
            panel,
            bg=COLORES["fondo"],
            highlightthickness=1,
            highlightbackground=COLORES["borde"],
            padx=10,
            pady=8,
        )
        caja_resumen.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(8, 12))
        self._lbl_proyeccion = crear_etiqueta(
            caja_resumen, "Stock actual: —  |  Stock proyectado: —"
        )
        self._lbl_proyeccion.pack(fill="x")

        acciones_frame = tk.Frame(panel, bg=COLORES["superficie"])
        acciones_frame.grid(row=5, column=0, columnspan=2, sticky="ew")

        crear_boton(
            acciones_frame,
            "Limpiar",
            self.limpiar_formulario,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=5,
        ).pack(side="right", padx=(8, 0))

        crear_boton(
            acciones_frame,
            "Guardar ajuste",
            self.guardar_ajuste,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=5,
        ).pack(side="right")

    def _construir_panel_historial(self, contenedor: tk.Misc) -> None:
        panel = crear_seccion_formulario(
            contenedor,
            titulo="Historial de ajustes manuales",
            color_seccion=self._color_seccion,
            padx=14,
            pady=12,
        )
        panel.grid(row=0, column=1, sticky="nsew")
        panel.rowconfigure(1, weight=1)
        panel.columnconfigure(0, weight=1)

        self._lbl_estado_tabla = crear_etiqueta(
            panel, "", superficie=True, secundaria=True, fuente=FUENTE_CUERPO
        )
        self._lbl_estado_tabla.grid(row=0, column=0, sticky="e", pady=(0, 4))

        filtros = tk.Frame(
            panel,
            bg=COLORES["fondo"],
            highlightthickness=1,
            highlightbackground=COLORES["borde"],
            padx=10,
            pady=8,
        )
        filtros.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        crear_etiqueta(filtros, "Tipo:").pack(side="left")
        self.filtro_tipo_var = tk.StringVar(value="Todos")
        crear_combobox(
            filtros,
            valores=["Todos", "AJUSTE_ENTRADA", "AJUSTE_SALIDA"],
            textvariable=self.filtro_tipo_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=18,
            solo_lectura=True,
            al_seleccionar=self._aplicar_filtros_tabla,
        ).pack(side="left", padx=(6, 12))

        crear_etiqueta(filtros, "Buscar:").pack(side="left")
        self.filtro_texto_var = tk.StringVar()
        crear_campo_entrada(
            filtros,
            textvariable=self.filtro_texto_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=22,
            al_enter=self._aplicar_filtros_tabla,
        ).pack(side="left", padx=(6, 8))

        crear_boton(
            filtros,
            "Filtrar",
            self._aplicar_filtros_tabla,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=3,
        ).pack(side="left", padx=(0, 4))
        crear_boton(
            filtros,
            "Limpiar",
            self._limpiar_filtros_tabla,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=3,
        ).pack(side="left")

        cont_tabla, self.tabla = crear_tabla_datos(
            panel,
            espec_columnas=(
                ("id", "ID", 55, "center"),
                ("fecha", "Fecha", 135, "w"),
                ("producto", "Producto", 175, "w"),
                ("tipo", "Tipo", 125, "w"),
                ("impacto", "Impacto en stock", 115, "center"),
                ("stock_anterior", "Stock anterior", 95, "center"),
                ("stock_nuevo", "Stock nuevo", 95, "center"),
                ("motivo", "Motivo", 190, "w"),
            ),
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            selectmode="browse",
            con_scroll_y=True,
            con_scroll_x=True,
        )
        cont_tabla.grid(row=1, column=0, sticky="nsew")
        self.tabla.bind("<Double-1>", lambda _e: self._ver_detalle_movimiento())

    def _cargar_productos(self) -> None:
        try:
            productos = list(ProductoController.listar() or [])
        except Exception as exc:
            messagebox.showerror(
                "Error", f"No se pudieron cargar los productos: {exc}", parent=self
            )
            return

        self._mapa_productos.clear()
        etiquetas: list[str] = []
        for prod in productos:
            nombre = str(prod.get("nombre") or f"Producto #{prod.get('id')}")
            marca = str(prod.get("marca") or "").strip()
            etiqueta = (
                f"{nombre}"
                + (f" ({marca})" if marca else "")
                + f" — Stock: {_stock_producto(prod)}"
            )
            etiquetas.append(etiqueta)
            self._mapa_productos[etiqueta] = prod

        self.combo_producto["values"] = etiquetas
        if etiquetas and self.producto_var.get() not in self._mapa_productos:
            self.combo_producto.current(0)
        elif not etiquetas:
            self.producto_var.set("")
        self._actualizar_proyeccion()

    def _producto_actual(self) -> dict[str, Any] | None:
        return self._mapa_productos.get(self.producto_var.get())

    def _tipo_seleccionado(self) -> str:
        return self._TIPOS_MOVIMIENTO.get(self.tipo_var.get(), "AJUSTE_ENTRADA")

    def _actualizar_proyeccion(self) -> None:
        prod = self._producto_actual()
        if prod is None:
            self._lbl_proyeccion.configure(
                text="Stock actual: —  |  Stock proyectado: —"
            )
            return

        stock_actual = _stock_producto(prod)
        try:
            cantidad = int(self.cantidad_var.get().strip())
        except ValueError:
            self._lbl_proyeccion.configure(
                text=f"Stock actual: {stock_actual}  |  Stock proyectado: —"
            )
            return

        if cantidad <= 0:
            self._lbl_proyeccion.configure(
                text=f"Stock actual: {stock_actual}  |  Stock proyectado: {stock_actual}"
            )
            return

        proyectado = (
            stock_actual + cantidad
            if self._tipo_seleccionado() == "AJUSTE_ENTRADA"
            else stock_actual - cantidad
        )
        alerta = " (¡supera stock disponible!)" if proyectado < 0 else ""
        self._lbl_proyeccion.configure(
            text=f"Stock actual: {stock_actual}  |  Stock proyectado: {proyectado}{alerta}"
        )

    def _preparar_y_guardar(self, tipo_codigo: str) -> None:
        etiqueta = next(
            (k for k, v in self._TIPOS_MOVIMIENTO.items() if v == tipo_codigo),
            "Entrada inicial / extra",
        )
        self.tipo_var.set(etiqueta)
        self._actualizar_proyeccion()
        self.guardar_ajuste()

    def guardar_ajuste(self) -> None:
        prod = self._producto_actual()
        if prod is None:
            messagebox.showwarning(
                "Producto requerido", "Selecciona un producto.", parent=self
            )
            return

        tipo = self._tipo_seleccionado()
        motivo = self.txt_motivo.get("1.0", "end").strip()
        cantidad_texto = self.cantidad_var.get().strip()
        if not cantidad_texto:
            messagebox.showwarning(
                "Cantidad requerida",
                "Ingresa una cantidad entera mayor a 0.",
                parent=self,
            )
            return
        if tipo == "AJUSTE_SALIDA" and not motivo:
            messagebox.showwarning(
                "Motivo obligatorio",
                "Debes indicar el motivo para registrar una salida o merma.",
                parent=self,
            )
            return

        producto_id = _a_entero(prod.get("id"), 0)
        if producto_id <= 0:
            messagebox.showerror(
                "Error", "El producto seleccionado no tiene un ID válido.", parent=self
            )
            return

        try:
            if tipo == "AJUSTE_ENTRADA":
                StockController.registrar_entrada_extra(
                    producto_id=producto_id,
                    cantidad=cantidad_texto,
                    tipo="ENTRADA_EXTRA",
                    motivo=motivo or "Ajuste de entrada / inventario inicial",
                )
            else:
                StockController.registrar_salida_extra(
                    producto_id=producto_id,
                    cantidad=cantidad_texto,
                    motivo=motivo,
                )
        except Exception as exc:
            messagebox.showerror("No se pudo guardar el ajuste", str(exc), parent=self)
            return

        messagebox.showinfo(
            "Ajuste registrado",
            "El ajuste de inventario se guardó correctamente.",
            parent=self,
        )
        self.limpiar_formulario()
        self.refrescar_todo()

    def limpiar_formulario(self) -> None:
        self.cantidad_var.set("")
        self.txt_motivo.delete("1.0", "end")
        self._actualizar_proyeccion()

    def _limpiar_filtros_tabla(self) -> None:
        self.filtro_tipo_var.set("Todos")
        self.filtro_texto_var.set("")
        self._aplicar_filtros_tabla()

    def _aplicar_filtros_tabla(self) -> None:
        tipo_filtro = self.filtro_tipo_var.get()
        texto_filtro = self.filtro_texto_var.get().strip().lower()

        filas: list[list[object]] = []
        iids: list[str] = []
        for mov in self._movimientos:
            tipo_mov = str(mov.get("tipo") or mov.get("tipo_movimiento") or "")
            if tipo_filtro != "Todos" and tipo_mov != tipo_filtro:
                continue
            prod_nombre = str(
                mov.get("producto") or f"Producto #{mov.get('producto_id')}"
            )
            motivo = str(mov.get("motivo") or "")
            if texto_filtro and texto_filtro not in f"{prod_nombre} {motivo}".lower():
                continue

            cant = _a_entero(mov.get("cantidad"), 0)
            signo = "+" if cant > 0 else ""
            filas.append(
                [
                    mov.get("id", ""),
                    str(mov.get("fecha") or "")[:16],
                    prod_nombre,
                    tipo_mov,
                    f"{signo}{cant}",
                    mov.get("stock_anterior", ""),
                    mov.get("stock_nuevo", ""),
                    motivo,
                ]
            )
            iids.append(str(mov.get("id", "")))

        insertar_filas_alternadas(self.tabla, filas, iids=iids)
        self._lbl_estado_tabla.configure(
            text=(
                "Sin movimientos manuales registrados."
                if not filas
                else f"{len(filas)} registro(s)"
            )
        )

    def _ver_detalle_movimiento(self) -> None:
        mov_id = obtener_iid_seleccionado(self.tabla)
        if mov_id is None:
            return
        mov = next((m for m in self._movimientos if str(m.get("id")) == mov_id), None)
        if not mov:
            return
        detalle = (
            f"Movimiento #{mov.get('id')}\n"
            f"Tipo: {mov.get('tipo')}\n"
            f"Cantidad: {mov.get('cantidad')}\n"
            f"Stock anterior: {mov.get('stock_anterior')} -> Stock nuevo: {mov.get('stock_nuevo')}\n"
            f"Motivo: {mov.get('motivo') or '—'}\n"
            f"Fecha: {mov.get('fecha') or '—'}"
        )
        messagebox.showinfo("Detalle del ajuste", detalle, parent=self)

    def refrescar_todo(self) -> None:
        self._cargar_productos()
        try:
            movs = StockController.listar_entradas_extra()
        except Exception as exc:
            messagebox.showerror(
                "Error",
                f"No se pudo cargar el historial de ajustes: {exc}",
                parent=self,
            )
            return
        self._movimientos = list(movs or [])
        self._aplicar_filtros_tabla()


AjustesInventarioView = EntradasExtraView
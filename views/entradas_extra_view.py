"""Vista para ajustes manuales de inventario (entradas iniciales/extras y salidas/mermas)."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any

from controllers.producto_controller import ProductoController
from controllers.stock_controller import StockController
from views.theme import (
    COLORES,
    COLORES_MODULOS,
    FUENTE_CUERPO,
    FUENTE_ETIQUETA,
    FUENTE_SUBTITULO,
    crear_boton,
    crear_encabezado_vista,
    estilo_campo_seccion,
)


def _a_entero(valor: Any, defecto: int = 0) -> int:
    """Convierte un valor a int de forma segura para evitar errores de tipo."""
    if valor is None or isinstance(valor, bool):
        return defecto
    try:
        return int(valor)
    except (TypeError, ValueError):
        return defecto


class EntradasExtraView(tk.Frame):
    """Gestiona entradas manuales, salidas por merma y consulta el historial de ajustes."""

    _TIPOS_MOVIMIENTO: dict[str, str] = {
        "Entrada inicial / extra": "AJUSTE_ENTRADA",
        "Salida / merma": "AJUSTE_SALIDA",
    }

    def __init__(self, parent: tk.Misc) -> None:
        """Construye la vista de ajustes de inventario con el estilo del módulo.

        Args:
            parent: Widget Tkinter contenedor.
        """
        super().__init__(parent, bg=COLORES["fondo"])
        self._color_seccion = (
            COLORES_MODULOS.get("ajustes_inventario")
            or COLORES_MODULOS.get("inventario")
            or COLORES_MODULOS.get("stock")
            or COLORES["primario"]
        )
        self._estilo_entry = estilo_campo_seccion(
            self,
            self._color_seccion,
            clase_base="TEntry",
            prefijo="EntradasExtra",
        )
        self._estilo_combo = estilo_campo_seccion(
            self,
            self._color_seccion,
            clase_base="TCombobox",
            prefijo="EntradasExtra",
        )

        self._productos: list[dict[str, Any]] = []
        self._mapa_productos: dict[str, dict[str, Any]] = {}
        self._movimientos: list[dict[str, Any]] = []

        crear_encabezado_vista(
            self,
            titulo="Ajustes de inventario",
            subtitulo="Entradas iniciales, ajustes extras y salidas por merma",
            color_acento=self._color_seccion,
        )

        barra_acciones = tk.Frame(self, bg=COLORES["fondo"])
        barra_acciones.pack(fill="x", padx=24, pady=(2, 8))

        crear_boton(
            barra_acciones,
            "Registrar entrada",
            lambda: self._preparar_y_guardar("AJUSTE_ENTRADA"),
            variante="primario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=5,
        ).pack(side="left", padx=(0, 8))

        crear_boton(
            barra_acciones,
            "Registrar salida / merma",
            lambda: self._preparar_y_guardar("AJUSTE_SALIDA"),
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=5,
        ).pack(side="left", padx=(0, 8))

        crear_boton(
            barra_acciones,
            "Limpiar formulario",
            self.limpiar_formulario,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=5,
        ).pack(side="left", padx=(0, 8))

        crear_boton(
            barra_acciones,
            "Actualizar",
            self.refrescar_todo,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=5,
        ).pack(side="right")

        cuerpo = tk.Frame(self, bg=COLORES["fondo"])
        cuerpo.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        cuerpo.columnconfigure(0, weight=2)
        cuerpo.columnconfigure(1, weight=3)
        cuerpo.rowconfigure(0, weight=1)

        self._construir_panel_formulario(cuerpo)
        self._construir_panel_historial(cuerpo)

        self.refrescar_todo()

    def _construir_panel_formulario(self, contenedor: tk.Misc) -> None:
        """Construye el panel izquierdo para registrar ajustes manuales."""
        panel = tk.Frame(
            contenedor,
            bg=COLORES["superficie"],
            highlightthickness=1,
            highlightbackground=COLORES["borde"],
            padx=16,
            pady=14,
        )
        panel.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        panel.columnconfigure(1, weight=1)

        tk.Label(
            panel,
            text="Nuevo ajuste manual",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_SUBTITULO,
            anchor="w",
        ).grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))

        tk.Label(
            panel,
            text="Tipo de ajuste *",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
            anchor="w",
        ).grid(row=1, column=0, sticky="w", padx=(0, 10), pady=6)

        self.tipo_var = tk.StringVar(value="Entrada inicial / extra")
        self.combo_tipo = ttk.Combobox(
            panel,
            textvariable=self.tipo_var,
            state="readonly",
            values=list(self._TIPOS_MOVIMIENTO.keys()),
            style=self._estilo_combo,
        )
        self.combo_tipo.grid(row=1, column=1, sticky="ew", pady=6)
        self.combo_tipo.bind("<<ComboboxSelected>>", lambda _e: self._actualizar_proyeccion())

        tk.Label(
            panel,
            text="Producto *",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
            anchor="w",
        ).grid(row=2, column=0, sticky="w", padx=(0, 10), pady=6)

        fila_prod = tk.Frame(panel, bg=COLORES["superficie"])
        fila_prod.grid(row=2, column=1, sticky="ew", pady=6)
        fila_prod.columnconfigure(0, weight=1)

        self.producto_var = tk.StringVar()
        self.combo_producto = ttk.Combobox(
            fila_prod,
            textvariable=self.producto_var,
            state="readonly",
            style=self._estilo_combo,
        )
        self.combo_producto.grid(row=0, column=0, sticky="ew")
        self.combo_producto.bind(
            "<<ComboboxSelected>>",
            lambda _e: self._actualizar_proyeccion(),
        )

        crear_boton(
            fila_prod,
            "↻",
            self._cargar_productos,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=8,
            pady=3,
        ).grid(row=0, column=1, padx=(6, 0))

        tk.Label(
            panel,
            text="Cantidad *",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
            anchor="w",
        ).grid(row=3, column=0, sticky="w", padx=(0, 10), pady=6)

        self.cantidad_var = tk.StringVar()
        self.entry_cantidad = ttk.Entry(
            panel,
            textvariable=self.cantidad_var,
            style=self._estilo_entry,
        )
        self.entry_cantidad.grid(row=3, column=1, sticky="ew", pady=6)
        self.cantidad_var.trace_add("write", lambda *_args: self._actualizar_proyeccion())

        tk.Label(
            panel,
            text="Motivo (obligatorio en salida)",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
            anchor="nw",
        ).grid(row=4, column=0, sticky="nw", padx=(0, 10), pady=6)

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
        self.txt_motivo.grid(row=4, column=1, sticky="ew", pady=6)

        caja_resumen = tk.Frame(
            panel,
            bg=COLORES["fondo"],
            highlightthickness=1,
            highlightbackground=COLORES["borde"],
            padx=10,
            pady=8,
        )
        caja_resumen.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(8, 12))

        self._lbl_proyeccion = tk.Label(
            caja_resumen,
            text="Stock actual: —  |  Stock proyectado: —",
            bg=COLORES["fondo"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
            anchor="w",
        )
        self._lbl_proyeccion.pack(fill="x")

        self._lbl_ayuda = tk.Label(
            caja_resumen,
            text="Las entradas suman al stock actual; las salidas/mermas descuentan y exigen motivo.",
            bg=COLORES["fondo"],
            fg=COLORES["texto_secundario"],
            font=FUENTE_CUERPO,
            wraplength=360,
            justify="left",
            anchor="w",
        )
        self._lbl_ayuda.pack(fill="x", pady=(4, 0))

        fila_guardar = tk.Frame(panel, bg=COLORES["superficie"])
        fila_guardar.grid(row=6, column=0, columnspan=2, sticky="ew")

        crear_boton(
            fila_guardar,
            "Guardar ajuste",
            self.guardar_ajuste,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=14,
            pady=7,
        ).pack(side="right")

        crear_boton(
            fila_guardar,
            "Limpiar",
            self.limpiar_formulario,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=7,
        ).pack(side="right", padx=(0, 8))

    def _construir_panel_historial(self, contenedor: tk.Misc) -> None:
        """Construye el panel derecho con filtros y tabla de movimientos manuales."""
        panel = tk.Frame(
            contenedor,
            bg=COLORES["superficie"],
            highlightthickness=1,
            highlightbackground=COLORES["borde"],
            padx=14,
            pady=12,
        )
        panel.grid(row=0, column=1, sticky="nsew")
        panel.rowconfigure(2, weight=1)
        panel.columnconfigure(0, weight=1)

        cabecera = tk.Frame(panel, bg=COLORES["superficie"])
        cabecera.grid(row=0, column=0, sticky="ew", pady=(0, 8))

        tk.Label(
            cabecera,
            text="Historial de ajustes manuales",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_SUBTITULO,
        ).pack(side="left")

        self._lbl_estado_tabla = tk.Label(
            cabecera,
            text="",
            bg=COLORES["superficie"],
            fg=COLORES["texto_secundario"],
            font=FUENTE_CUERPO,
        )
        self._lbl_estado_tabla.pack(side="right")

        filtros = tk.Frame(
            panel,
            bg=COLORES["fondo"],
            highlightthickness=1,
            highlightbackground=COLORES["borde"],
            padx=10,
            pady=8,
        )
        filtros.grid(row=1, column=0, sticky="ew", pady=(0, 10))

        tk.Label(
            filtros,
            text="Tipo:",
            bg=COLORES["fondo"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).pack(side="left")

        self.filtro_tipo_var = tk.StringVar(value="Todos")
        combo_filtro = ttk.Combobox(
            filtros,
            textvariable=self.filtro_tipo_var,
            state="readonly",
            width=18,
            values=["Todos", "AJUSTE_ENTRADA", "AJUSTE_SALIDA"],
            style=self._estilo_combo,
        )
        combo_filtro.pack(side="left", padx=(6, 12))
        combo_filtro.bind("<<ComboboxSelected>>", lambda _e: self._aplicar_filtros_tabla())

        tk.Label(
            filtros,
            text="Buscar:",
            bg=COLORES["fondo"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).pack(side="left")

        self.filtro_texto_var = tk.StringVar()
        entry_filtro = ttk.Entry(
            filtros,
            textvariable=self.filtro_texto_var,
            width=22,
            style=self._estilo_entry,
        )
        entry_filtro.pack(side="left", padx=(6, 8))
        entry_filtro.bind("<Return>", lambda _e: self._aplicar_filtros_tabla())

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

        columnas = (
            "id",
            "fecha",
            "producto",
            "tipo",
            "impacto",
            "stock_anterior",
            "stock_nuevo",
            "motivo",
        )
        self.tabla = ttk.Treeview(
            panel,
            columns=columnas,
            show="headings",
            selectmode="browse",
        )
        self.tabla.heading("id", text="ID")
        self.tabla.column("id", width=55, anchor="center")

        self.tabla.heading("fecha", text="Fecha")
        self.tabla.column("fecha", width=135, anchor="w")

        self.tabla.heading("producto", text="Producto")
        self.tabla.column("producto", width=175, anchor="w")

        self.tabla.heading("tipo", text="Tipo")
        self.tabla.column("tipo", width=125, anchor="w")

        self.tabla.heading("impacto", text="Impacto en stock")
        self.tabla.column("impacto", width=115, anchor="center")

        self.tabla.heading("stock_anterior", text="Stock anterior")
        self.tabla.column("stock_anterior", width=95, anchor="center")

        self.tabla.heading("stock_nuevo", text="Stock nuevo")
        self.tabla.column("stock_nuevo", width=95, anchor="center")

        self.tabla.heading("motivo", text="Motivo")
        self.tabla.column("motivo", width=190, anchor="w")

        scroll_y = ttk.Scrollbar(panel, orient="vertical", command=self.tabla.yview)
        scroll_x = ttk.Scrollbar(panel, orient="horizontal", command=self.tabla.xview)
        self.tabla.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        self.tabla.grid(row=2, column=0, sticky="nsew")
        scroll_y.grid(row=2, column=1, sticky="ns")
        scroll_x.grid(row=3, column=0, sticky="ew", pady=(4, 0))
        self.tabla.bind("<Double-1>", lambda _e: self._ver_detalle_movimiento())

    def _cargar_productos(self) -> None:
        """Carga el catálogo de productos en el selector."""
        try:
            productos = ProductoController.listar()
        except Exception as exc:
            messagebox.showerror("Error", f"No se pudieron cargar los productos: {exc}")
            return

        self._productos = list(productos or [])
        self._mapa_productos.clear()
        etiquetas: list[str] = []

        for prod in self._productos:
            nombre = str(prod.get("nombre") or f"Producto #{prod.get('id')}")
            marca = str(prod.get("marca") or "").strip()
            valor_stock = (
                prod.get("stock_actual")
                if prod.get("stock_actual") is not None
                else prod.get("stock")
            )
            stock = _a_entero(valor_stock, 0)
            etiqueta = f"{nombre}" + (f" ({marca})" if marca else "") + f" — Stock: {stock}"
            etiquetas.append(etiqueta)
            self._mapa_productos[etiqueta] = prod

        self.combo_producto["values"] = etiquetas
        if etiquetas and self.producto_var.get() not in self._mapa_productos:
            self.combo_producto.current(0)
        elif not etiquetas:
            self.producto_var.set("")

        self._actualizar_proyeccion()

    def _producto_actual(self) -> dict[str, Any] | None:
        """Devuelve el diccionario del producto seleccionado o None."""
        return self._mapa_productos.get(self.producto_var.get())

    def _tipo_seleccionado(self) -> str:
        """Devuelve el código de movimiento según la etiqueta elegida."""
        return self._TIPOS_MOVIMIENTO.get(self.tipo_var.get(), "AJUSTE_ENTRADA")

    def _actualizar_proyeccion(self) -> None:
        """Calcula y muestra el stock proyectado según tipo y cantidad."""
        prod = self._producto_actual()
        if prod is None:
            self._lbl_proyeccion.configure(text="Stock actual: —  |  Stock proyectado: —")
            return

        valor_stock = (
            prod.get("stock_actual")
            if prod.get("stock_actual") is not None
            else prod.get("stock")
        )
        stock_actual = _a_entero(valor_stock, 0)
        raw_cant = self.cantidad_var.get().strip()
        try:
            cantidad = int(raw_cant)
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

        tipo = self._tipo_seleccionado()
        proyectado = (
            stock_actual + cantidad
            if tipo == "AJUSTE_ENTRADA"
            else stock_actual - cantidad
        )
        alerta = " (¡supera stock disponible!)" if proyectado < 0 else ""
        self._lbl_proyeccion.configure(
            text=f"Stock actual: {stock_actual}  |  Stock proyectado: {proyectado}{alerta}"
        )

    def _preparar_y_guardar(self, tipo_codigo: str) -> None:
        """Establece el tipo de ajuste desde la barra superior y guarda."""
        etiqueta = next(
            (k for k, v in self._TIPOS_MOVIMIENTO.items() if v == tipo_codigo),
            "Entrada inicial / extra",
        )
        self.tipo_var.set(etiqueta)
        self._actualizar_proyeccion()
        self.guardar_ajuste()

    def guardar_ajuste(self) -> None:
        """Valida y registra una entrada extra o salida/merma mediante StockController."""
        prod = self._producto_actual()
        if prod is None:
            messagebox.showwarning("Producto requerido", "Selecciona un producto.")
            return

        tipo = self._tipo_seleccionado()
        motivo = self.txt_motivo.get("1.0", "end").strip()
        cantidad_texto = self.cantidad_var.get().strip()

        if not cantidad_texto:
            messagebox.showwarning("Cantidad requerida", "Ingresa una cantidad entera mayor a 0.")
            return

        if tipo == "AJUSTE_SALIDA" and not motivo:
            messagebox.showwarning(
                "Motivo obligatorio",
                "Debes indicar el motivo para registrar una salida o merma.",
            )
            return

        producto_id = _a_entero(prod.get("id"), 0)
        if producto_id <= 0:
            messagebox.showerror("Error", "El producto seleccionado no tiene un ID válido.")
            return


        try:
            if tipo == "AJUSTE_ENTRADA":
                StockController.registrar_entrada_extra(
                    producto_id,
                    cantidad_texto,
                    "AJUSTE_ENTRADA",
                    motivo=motivo or "Ajuste de entrada / inventario inicial",
                )
            else:
                StockController.registrar_salida_extra(
                    producto_id=producto_id,
                    cantidad=cantidad_texto,
                    motivo=motivo,
                )
        except Exception as exc:
            messagebox.showerror("No se pudo guardar el ajuste", str(exc))
            return

        messagebox.showinfo("Ajuste registrado", "El ajuste de inventario se guardó correctamente.")
        self.limpiar_formulario()
        self.refrescar_todo()

    def limpiar_formulario(self) -> None:
        """Limpia cantidad y motivo manteniendo tipo y producto listos."""
        self.cantidad_var.set("")
        self.txt_motivo.delete("1.0", "end")
        self._actualizar_proyeccion()

    def _limpiar_filtros_tabla(self) -> None:
        """Restablece los filtros del historial y vuelve a mostrar todos los ajustes."""
        self.filtro_tipo_var.set("Todos")
        self.filtro_texto_var.set("")
        self._aplicar_filtros_tabla()

    def _aplicar_filtros_tabla(self) -> None:
        """Filtra los movimientos cargados según tipo y texto."""
        tipo_filtro = self.filtro_tipo_var.get()
        texto_filtro = self.filtro_texto_var.get().strip().lower()

        filtrados: list[dict[str, Any]] = []
        for mov in self._movimientos:
            tipo_mov = str(mov.get("tipo") or mov.get("tipo_movimiento") or "")
            if tipo_filtro != "Todos" and tipo_mov != tipo_filtro:
                continue

            nombre_prod = str(mov.get("producto") or f"Producto #{mov.get('producto_id')}")
            motivo = str(mov.get("motivo") or "")
            if texto_filtro and texto_filtro not in f"{nombre_prod} {motivo}".lower():
                continue

            filtrados.append(mov)

        self.tabla.delete(*self.tabla.get_children())
        for mov in filtrados:
            cant = _a_entero(mov.get("cantidad"), 0)
            signo = "+" if cant > 0 else ""
            prod_nombre = str(mov.get("producto") or "")
            if not prod_nombre and mov.get("producto_id") is not None:
                prod_match = next(
                    (p for p in self._productos if p.get("id") == mov.get("producto_id")),
                    None,
                )
                prod_nombre = (
                    str(prod_match.get("nombre"))
                    if prod_match
                    else f"Producto #{mov.get('producto_id')}"
                )

            fecha_str = str(mov.get("fecha") or "")
            if len(fecha_str) > 16:
                fecha_str = fecha_str[:16]

            self.tabla.insert(
                "",
                "end",
                iid=str(mov.get("id", "")),
                values=(
                    mov.get("id", ""),
                    fecha_str,
                    prod_nombre,
                    mov.get("tipo") or mov.get("tipo_movimiento") or "",
                    f"{signo}{cant}",
                    mov.get("stock_anterior", ""),
                    mov.get("stock_nuevo", ""),
                    mov.get("motivo") or "",
                ),
            )

        if not filtrados:
            self._lbl_estado_tabla.configure(text="Sin movimientos manuales registrados.")
        else:
            self._lbl_estado_tabla.configure(text=f"{len(filtrados)} registro(s)")

    def _ver_detalle_movimiento(self) -> None:
        """Muestra un resumen del movimiento seleccionado en la tabla."""
        sel = self.tabla.selection()
        if not sel:
            return
        mov_id = sel[0]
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
        messagebox.showinfo("Detalle del ajuste", detalle)

    def refrescar_todo(self) -> None:
        """Recarga productos y el historial de ajustes manuales."""
        self._cargar_productos()
        try:
            movs = StockController.listar_entradas_extra()
        except Exception as exc:
            messagebox.showerror("Error", f"No se pudo cargar el historial de ajustes: {exc}")
            return
        self._movimientos = list(movs or [])
        self._aplicar_filtros_tabla()


AjustesInventarioView = EntradasExtraView
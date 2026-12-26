"""Vista de búsqueda inteligente y facetada de productos para COLIBRIAPP."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any

from controllers.producto_controller import ProductoController
from controllers.proveedor_controller import ProveedorController
from views.theme import (
    COLORES,
    COLORES_MODULOS,
    FUENTE_CUERPO,
    FUENTE_ETIQUETA,
    crear_boton,
    crear_encabezado_vista,
    estilo_campo_seccion,
)


def _a_entero(valor: Any, defecto: int = 0) -> int:
    """Convierte un valor a int de forma segura sin confundir None, bool o cadenas."""
    if valor is None or isinstance(valor, bool):
        return defecto
    try:
        return int(valor)
    except (TypeError, ValueError):
        return defecto


def _a_flotante(valor: Any, defecto: float = 0.0) -> float:
    """Convierte un valor a float de forma segura."""
    if valor is None or isinstance(valor, bool):
        return defecto
    try:
        num = float(valor)
        return num if num == num and num not in (float("inf"), float("-inf")) else defecto
    except (TypeError, ValueError):
        return defecto


def _normalizar_dict(valor: Any) -> dict[str, Any]:
    """Devuelve un diccionario limpio o {} si no es dict."""
    if isinstance(valor, dict):
        return dict(valor)
    return {}


class _ComboAutocompletado(ttk.Combobox):
    """Combobox editable con filtrado en vivo al escribir."""

    def __init__(
        self,
        parent: tk.Misc,
        opciones: list[str] | None = None,
        on_cambio: Any | None = None,
        **kwargs: Any,
    ) -> None:
        """Inicializa el combo editable con sus opciones y callbacks.

        Args:
            parent: Widget Tkinter que contendrá el combobox.
            opciones: Valores disponibles para filtrar.
            on_cambio: Callback opcional al seleccionar una opción.
            **kwargs: Opciones adicionales para ``ttk.Combobox``.
        """
        super().__init__(parent, **kwargs)
        self._todas_opciones: list[str] = list(opciones or [])
        self._on_cambio = on_cambio
        self["values"] = self._todas_opciones
        self.bind("<KeyRelease>", self._on_tecla)
        self.bind("<<ComboboxSelected>>", self._on_seleccion)

    def establecer_opciones(self, opciones: list[str], mantener_actual: bool = True) -> None:
        """Actualiza el catálogo completo de sugerencias."""
        actual = self.get()
        self._todas_opciones = list(opciones)
        self["values"] = self._todas_opciones
        if mantener_actual and actual in self._todas_opciones:
            self.set(actual)

    def _on_tecla(self, event: tk.Event[Any]) -> None:
        """Filtra sugerencias según el texto escrito sin interrumpir teclas de navegación."""
        if event.keysym in (
            "Up",
            "Down",
            "Left",
            "Right",
            "Return",
            "Escape",
            "Tab",
            "Shift_L",
            "Shift_R",
            "Control_L",
            "Control_R",
            "Alt_L",
            "Alt_R",
        ):
            return
        texto = self.get().strip().lower()
        if not texto:
            self["values"] = self._todas_opciones
            return
        coincidencias = [
            op for op in self._todas_opciones if texto in op.lower()
        ]
        self["values"] = coincidencias if coincidencias else self._todas_opciones

    def _on_seleccion(self, _event: tk.Event[Any]) -> None:
        """Dispara callback opcional cuando se elige una opción de la lista."""
        if callable(self._on_cambio):
            self._on_cambio()


class BusquedaInteligenteView(tk.Frame):
    """Buscador inteligente por nombre, proveedor, categoría, atributos y parecidos."""

    def __init__(
        self,
        parent: tk.Misc,
        on_seleccionar: Any | None = None,
    ) -> None:
        """Construye la vista de búsqueda inteligente.

        Args:
            parent: Widget Tkinter contenedor.
            on_seleccionar: Callback opcional al activar un resultado.
        """
        super().__init__(parent, bg=COLORES["fondo"])
        self._on_seleccionar = on_seleccionar
        self._color_seccion = (
            COLORES_MODULOS.get("busqueda_inteligente")
            or COLORES_MODULOS.get("buscador")
            or COLORES_MODULOS.get("productos")
            or COLORES_MODULOS.get("inventario")
            or COLORES["primario"]
        )
        self._estilo_entry = estilo_campo_seccion(
            self,
            self._color_seccion,
            clase_base="TEntry",
            prefijo="BusquedaInteligente",
        )
        self._estilo_combo = estilo_campo_seccion(
            self,
            self._color_seccion,
            clase_base="TCombobox",
            prefijo="BusquedaInteligente",
        )

        self._productos_base: list[dict[str, Any]] = []
        self._nombres_sugeridos: list[str] = []
        self._proveedores: list[dict[str, Any]] = []
        self._mapa_proveedores: dict[str, dict[str, Any]] = {}
        self._mapa_proveedores_por_id: dict[int, str] = {}
        self._categorias: list[dict[str, Any]] = []
        self._mapa_categorias: dict[str, dict[str, Any]] = {}
        self._mapa_categorias_por_id: dict[int, str] = {}
        self._atributos_actuales: list[dict[str, Any]] = []
        self._campos_dinamicos: dict[str, tk.StringVar] = {}
        self._resultados: list[dict[str, Any]] = []
        self._resultados_por_iid: dict[str, dict[str, Any]] = {}

        crear_encabezado_vista(
            self,
            titulo="Búsqueda inteligente",
            subtitulo="Filtra productos por nombre, proveedor, categoría, atributos y parecidos",
            color_acento=self._color_seccion,
        )

        barra_acciones = tk.Frame(self, bg=COLORES["fondo"])
        barra_acciones.pack(fill="x", padx=24, pady=(2, 6))

        crear_boton(
            barra_acciones,
            "Buscar",
            self.buscar,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=5,
        ).pack(side="left", padx=(0, 8))

        crear_boton(
            barra_acciones,
            "Limpiar filtros",
            self.limpiar_filtros,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=5,
        ).pack(side="left", padx=(0, 8))

        crear_boton(
            barra_acciones,
            "Ver detalle",
            self._ver_detalle_seleccionado,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=5,
        ).pack(side="left", padx=(0, 8))

        self._lbl_resumen = tk.Label(
            barra_acciones,
            text="Selecciona filtros y busca productos.",
            bg=COLORES["fondo"],
            fg=COLORES["texto_secundario"],
            font=FUENTE_CUERPO,
        )
        self._lbl_resumen.pack(side="right")

        self._construir_panel_filtros()
        self._construir_tabla_resultados()
        self._cargar_catalogos_filtros()
        self.buscar()

    def _construir_panel_filtros(self) -> None:
        """Crea el panel superior con autocompletado de nombre y proveedor, categoría y atributos."""
        marco = tk.Frame(
            self,
            bg=COLORES["superficie"],
            highlightthickness=1,
            highlightbackground=COLORES["borde"],
            padx=14,
            pady=10,
        )
        marco.pack(fill="x", padx=24, pady=(0, 10))

        fila_1 = tk.Frame(marco, bg=COLORES["superficie"])
        fila_1.pack(fill="x")

        tk.Label(
            fila_1,
            text="Nombre:",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).pack(side="left")

        self.nombre_var = tk.StringVar()
        self.combo_nombre = _ComboAutocompletado(
            fila_1,
            textvariable=self.nombre_var,
            width=26,
            style=self._estilo_combo,
        )
        self.combo_nombre.pack(side="left", padx=(6, 14))
        self.combo_nombre.bind("<Return>", lambda _e: self.buscar())

        tk.Label(
            fila_1,
            text="Proveedor:",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).pack(side="left")

        self.proveedor_var = tk.StringVar(value="Todos")
        self.combo_proveedor = _ComboAutocompletado(
            fila_1,
            textvariable=self.proveedor_var,
            opciones=["Todos"],
            width=24,
            style=self._estilo_combo,
        )
        self.combo_proveedor.pack(side="left", padx=(6, 14))
        self.combo_proveedor.bind("<Return>", lambda _e: self.buscar())

        tk.Label(
            fila_1,
            text="Categoría:",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).pack(side="left")

        self.categoria_var = tk.StringVar(value="Todas")
        self.combo_categoria = ttk.Combobox(
            fila_1,
            textvariable=self.categoria_var,
            state="readonly",
            width=20,
            values=["Todas"],
            style=self._estilo_combo,
        )
        self.combo_categoria.pack(side="left", padx=(6, 0))
        self.combo_categoria.bind(
            "<<ComboboxSelected>>",
            lambda _e: self._on_categoria_cambiada(),
        )

        fila_2 = tk.Frame(marco, bg=COLORES["superficie"])
        fila_2.pack(fill="x", pady=(8, 0))

        self.solo_stock_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            fila_2,
            text="Solo con stock (> 0)",
            variable=self.solo_stock_var,
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            activebackground=COLORES["superficie"],
            selectcolor=COLORES["fondo"],
            font=FUENTE_CUERPO,
            command=self.buscar,
        ).pack(side="left", padx=(0, 14))

        self.permitir_parecidos_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            fila_2,
            text="Sugerir parecidos",
            variable=self.permitir_parecidos_var,
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            activebackground=COLORES["superficie"],
            selectcolor=COLORES["fondo"],
            font=FUENTE_CUERPO,
            command=self.buscar,
        ).pack(side="left", padx=(0, 16))

        self._marco_atributos = tk.Frame(fila_2, bg=COLORES["superficie"])
        self._marco_atributos.pack(side="left", fill="x", expand=True)
        self._renderizar_campos_atributos([])

    def _renderizar_campos_atributos(self, atributos: list[dict[str, Any]]) -> None:
        """Dibuja dinámicamente los filtros de atributos para la categoría activa."""
        for widget in self._marco_atributos.winfo_children():
            widget.destroy()
        self._campos_dinamicos.clear()

        if not atributos:
            tk.Label(
                self._marco_atributos,
                text="Atributos dinámicos: elige una categoría con atributos configurados.",
                bg=COLORES["superficie"],
                fg=COLORES["texto_secundario"],
                font=FUENTE_CUERPO,
            ).pack(side="left")
            return

        tk.Label(
            self._marco_atributos,
            text="Atributos:",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).pack(side="left", padx=(0, 6))

        for attr in atributos:
            clave = str(attr.get("nombre_atributo") or attr.get("nombre") or "").strip()
            if not clave:
                continue
            etiqueta = str(
                attr.get("etiqueta_amigable") or attr.get("etiqueta") or clave
            ).strip()
            var = tk.StringVar()
            self._campos_dinamicos[clave] = var

            tk.Label(
                self._marco_atributos,
                text=f"{etiqueta}:",
                bg=COLORES["superficie"],
                fg=COLORES["texto"],
                font=FUENTE_CUERPO,
            ).pack(side="left", padx=(4, 2))

            opciones_raw = attr.get("opciones") or attr.get("opciones_json")
            opciones: list[str] = []
            if isinstance(opciones_raw, list):
                opciones = [""] + [str(op) for op in opciones_raw if str(op).strip()]

            if opciones:
                widget: tk.Widget = _ComboAutocompletado(
                    self._marco_atributos,
                    textvariable=var,
                    opciones=opciones,
                    width=13,
                    style=self._estilo_combo,
                )
            else:
                widget = ttk.Entry(
                    self._marco_atributos,
                    textvariable=var,
                    width=14,
                    style=self._estilo_entry,
                )
            widget.pack(side="left", padx=(0, 8))
            widget.bind("<Return>", lambda _e: self.buscar())

    def _construir_tabla_resultados(self) -> None:
        """Crea la tabla de resultados con proveedor y atributos."""
        contenedor = tk.Frame(
            self,
            bg=COLORES["superficie"],
            highlightthickness=1,
            highlightbackground=COLORES["borde"],
            padx=10,
            pady=10,
        )
        contenedor.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        contenedor.rowconfigure(0, weight=1)
        contenedor.columnconfigure(0, weight=1)

        columnas = (
            "resultado",
            "id",
            "nombre",
            "proveedor",
            "categoria",
            "stock",
            "precio",
            "atributos",
        )
        self.tabla = ttk.Treeview(
            contenedor,
            columns=columnas,
            show="headings",
            selectmode="browse",
        )

        self.tabla.heading("resultado", text="Resultado")
        self.tabla.column("resultado", width=155, anchor="w")

        self.tabla.heading("id", text="ID")
        self.tabla.column("id", width=60, anchor="center")

        self.tabla.heading("nombre", text="Nombre")
        self.tabla.column("nombre", width=210, anchor="w")

        self.tabla.heading("proveedor", text="Proveedor")
        self.tabla.column("proveedor", width=140, anchor="w")

        self.tabla.heading("categoria", text="Categoría")
        self.tabla.column("categoria", width=130, anchor="w")

        self.tabla.heading("stock", text="Stock")
        self.tabla.column("stock", width=80, anchor="center")

        self.tabla.heading("precio", text="Precio")
        self.tabla.column("precio", width=110, anchor="e")

        self.tabla.heading("atributos", text="Atributos")
        self.tabla.column("atributos", width=230, anchor="w")

        scroll_y = ttk.Scrollbar(contenedor, orient="vertical", command=self.tabla.yview)
        scroll_x = ttk.Scrollbar(contenedor, orient="horizontal", command=self.tabla.xview)
        self.tabla.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        self.tabla.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew", pady=(4, 0))

        self.tabla.bind("<Double-1>", lambda _e: self._al_activar_resultado())
        self.tabla.bind("<Return>", lambda _e: self._al_activar_resultado())

    def _cargar_catalogos_filtros(self) -> None:
        """Carga sugerencias de nombres, proveedores y categorías para los filtros."""
        try:
            prods = [
                dict(p)
                for p in (ProductoController.listar() or [])
                if isinstance(p, dict)
            ]
        except Exception:
            prods = []
        self._productos_base = prods

        nombres_unicos: list[str] = []
        vistos_nombres: set[str] = set()
        for p in self._productos_base:
            nom = str(p.get("nombre") or "").strip()
            if nom and nom.lower() not in vistos_nombres:
                vistos_nombres.add(nom.lower())
                nombres_unicos.append(nom)
        self._nombres_sugeridos = nombres_unicos
        self.combo_nombre.establecer_opciones(self._nombres_sugeridos, mantener_actual=True)

        self._proveedores = []
        self._mapa_proveedores.clear()
        self._mapa_proveedores_por_id.clear()
        nombres_prov = ["Todos"]
        try:
            provs = ProveedorController.listar()
            for pv in (provs or []):
                if isinstance(pv, dict):
                    item = dict(pv)
                    self._proveedores.append(item)
                    p_nombre = str(item.get("nombre") or "").strip()
                    p_id = _a_entero(item.get("id"), 0)
                    if p_id > 0 and p_nombre:
                        self._mapa_proveedores_por_id[p_id] = p_nombre
                    if p_nombre and p_nombre not in self._mapa_proveedores:
                        self._mapa_proveedores[p_nombre] = item
                        nombres_prov.append(p_nombre)
        except Exception:
            pass
        self.combo_proveedor.establecer_opciones(nombres_prov, mantener_actual=True)
        if not self.proveedor_var.get().strip():
            self.proveedor_var.set("Todos")

        listar_cats = getattr(ProductoController, "listar_categorias", None)
        self._categorias = []
        self._mapa_categorias.clear()
        self._mapa_categorias_por_id.clear()
        valores_cat = ["Todas"]
        if callable(listar_cats):
            try:
                cats = listar_cats()
                for c in (cats or []):
                    if isinstance(c, dict):
                        item_c = dict(c)
                        self._categorias.append(item_c)
                        c_nombre = str(item_c.get("nombre") or "").strip()
                        c_id = _a_entero(item_c.get("id"), 0)
                        if c_id > 0 and c_nombre:
                            self._mapa_categorias_por_id[c_id] = c_nombre
                        if c_nombre and c_nombre not in self._mapa_categorias:
                            self._mapa_categorias[c_nombre] = item_c
                            valores_cat.append(c_nombre)
            except Exception:
                pass
        self.combo_categoria["values"] = valores_cat
        if self.categoria_var.get() not in self._mapa_categorias:
            self.categoria_var.set("Todas")

    def _on_categoria_cambiada(self) -> None:
        """Actualiza los filtros dinámicos de atributos al cambiar la categoría."""
        cat = self._mapa_categorias.get(self.categoria_var.get())
        atributos: list[dict[str, Any]] = []
        if cat is not None:
            cat_id = _a_entero(cat.get("id"), 0)
            listar_attrs = getattr(ProductoController, "listar_atributos_categoria", None)
            if callable(listar_attrs) and cat_id > 0:
                try:
                    raw_attrs = listar_attrs(cat_id)
                    atributos = [
                        dict(a) for a in (raw_attrs or []) if isinstance(a, dict)
                    ]
                except Exception:
                    atributos = []
            elif isinstance(cat.get("atributos"), list):
                atributos = [
                    dict(a) for a in cat["atributos"] if isinstance(a, dict)
                ]

        self._atributos_actuales = atributos
        self._renderizar_campos_atributos(atributos)
        self.buscar()

    def _filtros_activos_atributos(self) -> dict[str, str]:
        """Devuelve solo los atributos dinámicos con valor no vacío."""
        activos: dict[str, str] = {}
        for clave, var in self._campos_dinamicos.items():
            val = var.get().strip()
            if val:
                activos[clave] = val
        return activos

    def limpiar_filtros(self) -> None:
        """Limpia nombre, proveedor, categoría, atributos y checks."""
        self.nombre_var.set("")
        self.combo_nombre.establecer_opciones(self._nombres_sugeridos, mantener_actual=False)
        self.proveedor_var.set("Todos")
        self.categoria_var.set("Todas")
        self.solo_stock_var.set(False)
        self.permitir_parecidos_var.set(True)
        self._atributos_actuales = []
        self._renderizar_campos_atributos([])
        self.buscar()

    def buscar(self) -> None:
        """Ejecuta búsqueda por nombre, proveedor, categoría, atributos y parecidos."""
        nombre_filtro = self.nombre_var.get().strip()
        prov_filtro = self.proveedor_var.get().strip()
        prov_activo = (
            prov_filtro if prov_filtro and prov_filtro.lower() != "todos" else None
        )
        cat_nombre = self.categoria_var.get().strip()
        cat_obj = self._mapa_categorias.get(cat_nombre) if cat_nombre != "Todas" else None
        filtros_attr = self._filtros_activos_atributos()
        solo_stock = bool(self.solo_stock_var.get())
        permitir_parecidos = bool(self.permitir_parecidos_var.get())

        items_etiquetados = self._buscar_con_prioridades(
            nombre_filtro=nombre_filtro,
            proveedor_filtro=prov_activo,
            categoria_nombre=cat_nombre if cat_obj else None,
            filtros_attr=filtros_attr,
            solo_stock=solo_stock,
            permitir_parecidos=permitir_parecidos,
        )
        self._poblar_tabla(items_etiquetados)

    def _resolver_nombre_proveedor(self, prod: dict[str, Any]) -> str:
        """Obtiene el nombre del proveedor asociado al producto."""
        directo = str(
            prod.get("proveedor")
            or prod.get("nombre_proveedor")
            or prod.get("marca")
            or ""
        ).strip()
        if directo:
            return directo
        prov_id = _a_entero(
            prod.get("proveedor_id")
            if prod.get("proveedor_id") is not None
            else prod.get("id_proveedor"),
            0,
        )
        return self._mapa_proveedores_por_id.get(prov_id, "—")

    def _resolver_nombre_categoria(self, prod: dict[str, Any]) -> str:
        """Obtiene el nombre de categoría de un producto."""
        directa = str(
            prod.get("categoria") or prod.get("nombre_categoria") or ""
        ).strip()
        if directa:
            return directa
        cat_id = _a_entero(
            prod.get("categoria_id")
            if prod.get("categoria_id") is not None
            else prod.get("id_categoria"),
            0,
        )
        return self._mapa_categorias_por_id.get(cat_id, "—")

    def _buscar_con_prioridades(
        self,
        nombre_filtro: str,
        proveedor_filtro: str | None,
        categoria_nombre: str | None,
        filtros_attr: dict[str, str],
        solo_stock: bool,
        permitir_parecidos: bool,
    ) -> list[tuple[str, dict[str, Any]]]:
        """Filtra por nombre, proveedor, categoría y atributos, con fallback de parecidos."""
        try:
            todos = [
                dict(p)
                for p in (ProductoController.listar() or [])
                if isinstance(p, dict)
            ]
        except Exception as exc:
            messagebox.showerror("Error", f"No se pudieron cargar los productos: {exc}")
            return []

        nom_low = nombre_filtro.lower()
        prov_low = proveedor_filtro.lower() if proveedor_filtro else ""
        exactos: list[tuple[int, dict[str, Any]]] = []
        parecidos: list[tuple[int, dict[str, Any]]] = []

        for prod in todos:
            stock = _a_entero(
                prod.get("stock_actual")
                if prod.get("stock_actual") is not None
                else prod.get("stock"),
                0,
            )
            if solo_stock and stock <= 0:
                continue

            nombre = str(prod.get("nombre") or "").lower()
            proveedor = self._resolver_nombre_proveedor(prod).lower()
            categoria = self._resolver_nombre_categoria(prod).strip()
            attrs = _normalizar_dict(prod.get("atributos_json"))

            cumple_cat = (
                True
                if not categoria_nombre
                else (categoria.lower() == categoria_nombre.lower())
            )
            cumple_prov = True if not prov_low else (prov_low in proveedor)

            cumple_nom = True
            puntaje_nom = 0
            if nom_low:
                if nombre == nom_low:
                    puntaje_nom = 100
                elif nombre.startswith(nom_low):
                    puntaje_nom = 80
                elif nom_low in nombre:
                    puntaje_nom = 60
                else:
                    cumple_nom = False

            coincidencias_attr = 0
            cumple_todos_attr = True
            for k, v in filtros_attr.items():
                val_prod = str(attrs.get(k) or "").lower()
                v_low = v.lower()
                if val_prod == v_low:
                    coincidencias_attr += 20
                elif v_low in val_prod:
                    coincidencias_attr += 10
                else:
                    cumple_todos_attr = False

            if cumple_cat and cumple_prov and cumple_nom and cumple_todos_attr:
                score = (
                    puntaje_nom
                    + (30 if prov_low else 0)
                    + coincidencias_attr
                    + (5 if stock > 0 else 0)
                )
                exactos.append((score, prod))
            elif permitir_parecidos:
                score_parecido = 0
                if cumple_cat:
                    score_parecido += 25
                if cumple_prov and prov_low:
                    score_parecido += 25
                if nom_low and any(
                    tok in nombre for tok in nom_low.split() if len(tok) > 1
                ):
                    score_parecido += 20
                score_parecido += coincidencias_attr
                if stock > 0:
                    score_parecido += 15
                if score_parecido > 0:
                    parecidos.append((score_parecido, prod))

        exactos.sort(key=lambda par: par[0], reverse=True)
        if exactos:
            return [("Coincidencia", prod) for _, prod in exactos]

        if permitir_parecidos and parecidos:
            parecidos.sort(key=lambda par: par[0], reverse=True)
            return [("Parecido / sugerencia", prod) for _, prod in parecidos]

        return []

    def _formatear_atributos(self, attrs: dict[str, Any]) -> str:
        """Formatea el diccionario de atributos JSON para mostrar en la tabla."""
        if not attrs:
            return "—"
        partes = [
            f"{k}: {v}"
            for k, v in attrs.items()
            if v is not None and str(v).strip() != ""
        ]
        return ", ".join(partes) if partes else "—"

    def _poblar_tabla(self, items: list[tuple[str, dict[str, Any]]]) -> None:
        """Llena la tabla de resultados y actualiza el resumen."""
        self.tabla.delete(*self.tabla.get_children())
        self._resultados = [prod for _, prod in items]
        self._resultados_por_iid.clear()

        for idx, (etiqueta_res, prod) in enumerate(items):
            prod_id = prod.get("id", "")
            iid = f"{idx}_{prod_id}"
            self._resultados_por_iid[iid] = prod

            nombre = str(prod.get("nombre") or "")
            proveedor = self._resolver_nombre_proveedor(prod)
            categoria = self._resolver_nombre_categoria(prod)
            stock = _a_entero(
                prod.get("stock_actual")
                if prod.get("stock_actual") is not None
                else prod.get("stock"),
                0,
            )
            precio_raw = (
                prod.get("precio_venta")
                if prod.get("precio_venta") is not None
                else prod.get("precio")
            )
            precio_num = _a_flotante(precio_raw, 0.0)
            precio_str = f"${precio_num:,.0f}" if precio_raw is not None else "—"
            attrs_str = self._formatear_atributos(
                _normalizar_dict(prod.get("atributos_json"))
            )

            self.tabla.insert(
                "",
                "end",
                iid=iid,
                values=(
                    etiqueta_res,
                    prod_id,
                    nombre,
                    proveedor,
                    categoria,
                    stock,
                    precio_str,
                    attrs_str,
                ),
            )

        total = len(items)
        if total == 0:
            self._lbl_resumen.configure(
                text="No se encontraron productos con los filtros indicados."
            )
        else:
            parecidos_cnt = sum(
                1
                for tag, _ in items
                if "parecido" in tag.lower() or "sugerencia" in tag.lower()
            )
            if parecidos_cnt:
                self._lbl_resumen.configure(
                    text=f"{total} resultado(s) ({parecidos_cnt} sugerencia(s) parecida(s))."
                )
            else:
                self._lbl_resumen.configure(text=f"{total} producto(s) encontrado(s).")

    def _producto_seleccionado(self) -> dict[str, Any] | None:
        """Retorna el producto seleccionado en la tabla o None."""
        sel = self.tabla.selection()
        if not sel:
            return None
        return self._resultados_por_iid.get(sel[0])

    def _al_activar_resultado(self) -> None:
        """Ejecuta callback si está configurado o abre el detalle del producto."""
        prod = self._producto_seleccionado()
        if prod is None:
            return
        if callable(self._on_seleccionar):
            self._on_seleccionar(prod)
        else:
            self._mostrar_detalle(prod)

    def _ver_detalle_seleccionado(self) -> None:
        """Muestra el detalle del producto seleccionado en un cuadro informativo."""
        prod = self._producto_seleccionado()
        if prod is None:
            messagebox.showwarning("Sin selección", "Selecciona un producto de la tabla.")
            return
        self._mostrar_detalle(prod)

    def _mostrar_detalle(self, prod: dict[str, Any]) -> None:
        """Abre un diálogo con la ficha completa del producto."""
        stock = _a_entero(
            prod.get("stock_actual")
            if prod.get("stock_actual") is not None
            else prod.get("stock"),
            0,
        )
        attrs_texto = self._formatear_atributos(
            _normalizar_dict(prod.get("atributos_json"))
        )
        categoria = self._resolver_nombre_categoria(prod)
        proveedor = self._resolver_nombre_proveedor(prod)
        precio_val = (
            prod.get("precio_venta")
            if prod.get("precio_venta") is not None
            else prod.get("precio")
        )
        texto = (
            f"ID: {prod.get('id', '—')}\n"
            f"Nombre: {prod.get('nombre') or '—'}\n"
            f"Proveedor: {proveedor}\n"
            f"Categoría: {categoria}\n"
            f"Stock actual: {stock}\n"
            f"Precio: {precio_val if precio_val is not None else '—'}\n"
            f"Atributos: {attrs_texto}"
        )
        messagebox.showinfo("Detalle del producto", texto)


BuscadorView = BusquedaInteligenteView
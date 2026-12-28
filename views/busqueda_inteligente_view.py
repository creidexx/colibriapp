"""Vista de búsqueda inteligente y facetada de productos para COLIBRIAPP."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any

from controllers.producto_controller import ProductoController
from controllers.proveedor_controller import ProveedorController
from views.components import (
    AccionBoton,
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
from views.theme import COLORES, COLORES_MODULOS, FUENTE_CUERPO, FUENTE_ETIQUETA
from views.ui_helpers import (
    ejecutar_accion,
    formatear_moneda,
    parsear_entero,
    parsear_float_finito,
    resolver_campo,
)

_TECLAS_NAVEGACION = frozenset(
    {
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
    }
)


def _a_entero(valor: Any, defecto: int = 0) -> int:
    """Convierte un entero opcional sin ocultar datos no válidos."""
    return defecto if valor is None else parsear_entero(valor)


def _a_flotante(valor: Any, defecto: float = 0.0) -> float:
    """Convierte un decimal opcional y finito sin ocultar datos inválidos."""
    return defecto if valor is None else parsear_float_finito(valor)


def _normalizar_dict(valor: Any) -> dict[str, Any]:
    """Devuelve una copia de atributos o rechaza estructuras mal formadas."""
    if valor is None:
        return {}
    if not isinstance(valor, dict):
        raise TypeError("Los atributos del producto deben ser un objeto.")
    return dict(valor)


def _obtener_stock(prod: dict[str, Any]) -> int:
    """Obtiene el stock actual del producto desde stock_actual o stock."""
    raw = resolver_campo(prod, ("stock_actual", "stock"), 0)
    return _a_entero(raw, 0)


def _obtener_precio(prod: dict[str, Any]) -> Any:
    """Obtiene el precio del producto desde precio_venta o precio."""
    return resolver_campo(prod, ("precio_venta", "precio"))


class _ComboAutocompletado(ttk.Combobox):
    """Combobox editable con filtrado en vivo al escribir."""

    def __init__(
        self,
        parent: tk.Misc,
        opciones: list[str] | None = None,
        on_cambio: Any | None = None,
        **kwargs: Any,
    ) -> None:
        """Inicializa el combo editable con sus opciones y callbacks."""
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
        if event.keysym in _TECLAS_NAVEGACION:
            return
        texto = self.get().strip().lower()
        if not texto:
            self["values"] = self._todas_opciones
            return
        coincidencias = [op for op in self._todas_opciones if texto in op.lower()]
        self["values"] = coincidencias if coincidencias else self._todas_opciones

    def _on_seleccion(self, _event: tk.Event[Any]) -> None:
        """Dispara callback opcional cuando se elige una opción de la lista."""
        if callable(self._on_cambio):
            self._on_cambio()


class BusquedaInteligenteView(tk.Frame):
    """Buscador inteligente por nombre, proveedor, categoría, atributos y parecidos."""

    _PREFIJO_ESTILO = "BusquedaInteligente"

    def __init__(
        self,
        parent: tk.Misc,
        on_seleccionar: Any | None = None,
    ) -> None:
        """Construye la vista de búsqueda inteligente."""
        super().__init__(parent, bg=COLORES["fondo"])
        self._on_seleccionar = on_seleccionar
        self._color_seccion = (
            COLORES_MODULOS.get("busqueda_inteligente")
            or COLORES_MODULOS.get("buscador")
            or COLORES_MODULOS.get("productos")
            or COLORES_MODULOS.get("stock")
            or COLORES["primario"]
        )

        self._productos_base: list[dict[str, Any]] = []
        self._nombres_sugeridos: list[str] = []
        self._mapa_proveedores: dict[str, dict[str, Any]] = {}
        self._mapa_proveedores_por_id: dict[int, str] = {}
        self._mapa_categorias: dict[str, dict[str, Any]] = {}
        self._mapa_categorias_por_id: dict[int, str] = {}
        self._campos_dinamicos: dict[str, tk.StringVar] = {}
        self._resultados_por_iid: dict[str, dict[str, Any]] = {}

        crear_encabezado_vista(
            self,
            titulo="Búsqueda inteligente",
            subtitulo="Filtra productos por nombre, proveedor, categoría, atributos y parecidos",
            color_acento=self._color_seccion,
            etiqueta_seccion="Buscador",
        )

        acciones: list[AccionBoton] = [
            ("Buscar", self.buscar, "primario", "left"),
            ("Limpiar filtros", self.limpiar_filtros, "secundario", "left"),
            ("Ver detalle", self._ver_detalle_seleccionado, "secundario", "left"),
        ]
        fila_acciones = crear_fila_acciones(
            self,
            acciones=acciones,
            color_seccion=self._color_seccion,
            padx=24,
            pady=(2, 6),
            separacion=8,
        )

        self._lbl_resumen = tk.Label(
            fila_acciones,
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

    def _crear_combo_filtrado(
        self,
        parent: tk.Misc,
        variable: tk.StringVar,
        opciones: list[str],
        ancho: int,
    ) -> _ComboAutocompletado:
        """Crea un combobox autocompletable con el estilo de la sección."""
        combo = crear_combobox(
            parent,
            valores=opciones,
            textvariable=variable,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=ancho,
            solo_lectura=False,
        )
        combo.__class__ = _ComboAutocompletado
        combo._todas_opciones = list(opciones)  # type: ignore[attr-defined]
        combo._on_cambio = None  # type: ignore[attr-defined]
        combo.bind("<KeyRelease>", combo._on_tecla)  # type: ignore[attr-defined]
        combo.bind("<<ComboboxSelected>>", combo._on_seleccion)  # type: ignore[attr-defined]
        combo.bind("<Return>", lambda _e: self.buscar())
        return combo  # type: ignore[return-value]

    def _construir_panel_filtros(self) -> None:
        """Crea el panel superior con autocompletado de nombre y proveedor, categoría y atributos."""
        marco = crear_seccion_formulario(
            self,
            titulo="Filtros de búsqueda",
            color_seccion=self._color_seccion,
            padx=14,
            pady=10,
        )
        marco.pack(fill="x", padx=24, pady=(0, 10))

        fila_1 = tk.Frame(marco, bg=COLORES["superficie"])
        fila_1.pack(fill="x")

        crear_etiqueta(fila_1, "Nombre:", superficie=True).pack(side="left")
        self.nombre_var = tk.StringVar()
        self.combo_nombre = self._crear_combo_filtrado(fila_1, self.nombre_var, [], 26)
        self.combo_nombre.pack(side="left", padx=(6, 14))

        crear_etiqueta(fila_1, "Proveedor:", superficie=True).pack(side="left")
        self.proveedor_var = tk.StringVar(value="Todos")
        self.combo_proveedor = self._crear_combo_filtrado(
            fila_1, self.proveedor_var, ["Todos"], 24
        )
        self.combo_proveedor.pack(side="left", padx=(6, 14))

        crear_etiqueta(fila_1, "Categoría:", superficie=True).pack(side="left")
        self.categoria_var = tk.StringVar(value="Todas")
        self.combo_categoria = crear_combobox(
            fila_1,
            valores=["Todas"],
            textvariable=self.categoria_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=20,
            solo_lectura=True,
            al_seleccionar=self._on_categoria_cambiada,
        )
        self.combo_categoria.pack(side="left", padx=(6, 0))

        fila_2 = tk.Frame(marco, bg=COLORES["superficie"])
        fila_2.pack(fill="x", pady=(8, 0))

        for texto_chk, var_chk in (
            ("Solo con stock (> 0)", tk.BooleanVar(value=False)),
            ("Sugerir parecidos", tk.BooleanVar(value=True)),
        ):
            if "stock" in texto_chk.lower():
                self.solo_stock_var = var_chk
            else:
                self.permitir_parecidos_var = var_chk
            tk.Checkbutton(
                fila_2,
                text=texto_chk,
                variable=var_chk,
                bg=COLORES["superficie"],
                fg=COLORES["texto"],
                activebackground=COLORES["superficie"],
                selectcolor=COLORES["fondo"],
                font=FUENTE_CUERPO,
                command=self.buscar,
            ).pack(side="left", padx=(0, 14))

        self._marco_atributos = tk.Frame(fila_2, bg=COLORES["superficie"])
        self._marco_atributos.pack(side="left", fill="x", expand=True)
        self._renderizar_campos_atributos([])

    def _renderizar_campos_atributos(self, atributos: list[dict[str, Any]]) -> None:
        """Dibuja dinámicamente los filtros de atributos para la categoría activa."""
        for widget in self._marco_atributos.winfo_children():
            widget.destroy()
        self._campos_dinamicos.clear()

        if not atributos:
            crear_etiqueta(
                self._marco_atributos,
                "Atributos dinámicos: elige una categoría con atributos configurados.",
                superficie=True,
                secundaria=True,
                fuente=FUENTE_CUERPO,
            ).pack(side="left")
            return

        crear_etiqueta(
            self._marco_atributos,
            "Atributos:",
            superficie=True,
            fuente=FUENTE_ETIQUETA,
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

            crear_etiqueta(
                self._marco_atributos,
                f"{etiqueta}:",
                superficie=True,
                fuente=FUENTE_CUERPO,
            ).pack(side="left", padx=(4, 2))

            opciones_raw = attr.get("opciones") or attr.get("opciones_json")
            opciones = (
                [""] + [str(op) for op in opciones_raw if str(op).strip()]
                if isinstance(opciones_raw, list)
                else []
            )

            if opciones:
                widget_attr: tk.Widget = self._crear_combo_filtrado(
                    self._marco_atributos, var, opciones, 13
                )
            else:
                widget_attr = crear_campo_entrada(
                    self._marco_atributos,
                    textvariable=var,
                    color_seccion=self._color_seccion,
                    prefijo_estilo=self._PREFIJO_ESTILO,
                    ancho=14,
                    al_enter=self.buscar,
                )
            widget_attr.pack(side="left", padx=(0, 8))

    def _construir_tabla_resultados(self) -> None:
        """Crea la tabla de resultados con proveedor y atributos."""
        marco_tabla = crear_seccion_formulario(
            self,
            titulo="Resultados de búsqueda",
            color_seccion=self._color_seccion,
            padx=10,
            pady=10,
        )
        marco_tabla.pack(fill="both", expand=True, padx=24, pady=(0, 20))

        contenedor, self.tabla = crear_tabla_datos(
            marco_tabla,
            espec_columnas=(
                ("resultado", "Resultado", 155, "w"),
                ("id", "ID", 60, "center"),
                ("nombre", "Nombre", 210, "w"),
                ("proveedor", "Proveedor", 140, "w"),
                ("categoria", "Categoría", 130, "w"),
                ("stock", "Stock", 80, "center"),
                ("precio", "Precio", 110, "e"),
                ("atributos", "Atributos", 230, "w"),
            ),
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            selectmode="browse",
            con_scroll_y=True,
            con_scroll_x=True,
        )
        contenedor.pack(fill="both", expand=True)

        self.tabla.bind("<Double-1>", lambda _e: self._al_activar_resultado())
        self.tabla.bind("<Return>", lambda _e: self._al_activar_resultado())

    def _indexar_catalogo(
        self,
        items: list[Any],
        mapa_nombre: dict[str, dict[str, Any]],
        mapa_id: dict[int, str],
        etiqueta_inicial: str | None = None,
    ) -> list[str]:
        """Normaliza diccionarios de catálogo y construye mapas por nombre e ID."""
        mapa_nombre.clear()
        mapa_id.clear()
        valores = [etiqueta_inicial] if etiqueta_inicial else []
        for raw in items or []:
            if not isinstance(raw, dict):
                raise TypeError("El catálogo contiene un registro inválido.")
            item = dict(raw)
            nombre = str(item.get("nombre") or "").strip()
            item_id = _a_entero(item.get("id"), 0)
            if item_id > 0 and nombre:
                mapa_id[item_id] = nombre
            if nombre and nombre not in mapa_nombre:
                mapa_nombre[nombre] = item
                valores.append(nombre)
        return valores

    def _cargar_catalogos_filtros(self) -> None:
        """Carga sugerencias de nombres, proveedores y categorías para los filtros."""
        productos = ProductoController.listar() or []
        if any(not isinstance(producto, dict) for producto in productos):
            raise TypeError("El catálogo de productos contiene un registro inválido.")
        self._productos_base = [dict(producto) for producto in productos]

        nombres_unicos: list[str] = []
        vistos: set[str] = set()
        for p in self._productos_base:
            nom = str(p.get("nombre") or "").strip()
            if nom and nom.lower() not in vistos:
                vistos.add(nom.lower())
                nombres_unicos.append(nom)
        self._nombres_sugeridos = nombres_unicos
        self.combo_nombre.establecer_opciones(self._nombres_sugeridos, mantener_actual=True)

        provs = ProveedorController.listar() or []
        nombres_prov = self._indexar_catalogo(
            provs, self._mapa_proveedores, self._mapa_proveedores_por_id, "Todos"
        )
        self.combo_proveedor.establecer_opciones(nombres_prov, mantener_actual=True)
        if not self.proveedor_var.get().strip():
            self.proveedor_var.set("Todos")

        listar_cats = getattr(ProductoController, "listar_categorias", None)
        cats: list[Any] = []
        if callable(listar_cats):
            cats = list(listar_cats() or [])
        valores_cat = self._indexar_catalogo(
            cats, self._mapa_categorias, self._mapa_categorias_por_id, "Todas"
        )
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
                atributos = [
                    dict(atributo) for atributo in (listar_attrs(cat_id) or [])
                ]
            elif isinstance(cat.get("atributos"), list):
                atributos = [dict(atributo) for atributo in cat["atributos"]]

        self._renderizar_campos_atributos(atributos)
        self.buscar()

    def _filtros_activos_atributos(self) -> dict[str, str]:
        """Devuelve solo los atributos dinámicos con valor no vacío."""
        return {
            clave: val
            for clave, var in self._campos_dinamicos.items()
            if (val := var.get().strip())
        }

    def limpiar_filtros(self) -> None:
        """Limpia nombre, proveedor, categoría, atributos y checks."""
        self.nombre_var.set("")
        self.combo_nombre.establecer_opciones(self._nombres_sugeridos, mantener_actual=False)
        self.proveedor_var.set("Todos")
        self.categoria_var.set("Todas")
        self.solo_stock_var.set(False)
        self.permitir_parecidos_var.set(True)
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

        ejecutar_accion(
            self,
            lambda: self._buscar_con_prioridades(
                nombre_filtro=nombre_filtro,
                proveedor_filtro=prov_activo,
                categoria_nombre=cat_nombre if cat_obj else None,
                filtros_attr=self._filtros_activos_atributos(),
                solo_stock=bool(self.solo_stock_var.get()),
                permitir_parecidos=bool(self.permitir_parecidos_var.get()),
            ),
            mensaje_error_inesperado="No se pudo completar la búsqueda de productos.",
            on_exito=self._poblar_tabla,
        )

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
        valor_id = resolver_campo(prod, ("proveedor_id", "id_proveedor"))
        if valor_id is None:
            return "—"
        prov_id = parsear_entero(valor_id, "El identificador del proveedor")
        return self._mapa_proveedores_por_id.get(prov_id, "—")

    def _resolver_nombre_categoria(self, prod: dict[str, Any]) -> str:
        """Obtiene el nombre de categoría de un producto."""
        directa = str(prod.get("categoria") or prod.get("nombre_categoria") or "").strip()
        if directa:
            return directa
        valor_id = resolver_campo(prod, ("categoria_id", "id_categoria"))
        if valor_id is None:
            return "—"
        cat_id = parsear_entero(valor_id, "El identificador de categoría")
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
        todos = ProductoController.listar() or []
        if any(not isinstance(producto, dict) for producto in todos):
            raise TypeError("El catálogo de productos contiene un registro inválido.")
        if not todos:
            return []

        nom_low = nombre_filtro.lower()
        prov_low = proveedor_filtro.lower() if proveedor_filtro else ""
        tokens_nom = [tok for tok in nom_low.split() if len(tok) > 1]
        exactos: list[tuple[int, dict[str, Any]]] = []
        parecidos: list[tuple[int, dict[str, Any]]] = []

        for prod in todos:
            stock = _obtener_stock(prod)
            if solo_stock and stock <= 0:
                continue

            nombre = str(prod.get("nombre") or "").lower()
            proveedor = self._resolver_nombre_proveedor(prod).lower()
            categoria = self._resolver_nombre_categoria(prod).strip()
            attrs = _normalizar_dict(prod.get("atributos_json"))

            cumple_cat = not categoria_nombre or categoria.lower() == categoria_nombre.lower()
            cumple_prov = not prov_low or prov_low in proveedor

            puntaje_nom = 0
            cumple_nom = True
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
            for clave, valor in filtros_attr.items():
                val_prod = str(attrs.get(clave) or "").lower()
                val_low = valor.lower()
                if val_prod == val_low:
                    coincidencias_attr += 20
                elif val_low in val_prod:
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
                score_parecido = (
                    (25 if cumple_cat else 0)
                    + (25 if cumple_prov and prov_low else 0)
                    + (20 if any(tok in nombre for tok in tokens_nom) else 0)
                    + coincidencias_attr
                    + (15 if stock > 0 else 0)
                )
                if score_parecido > 0:
                    parecidos.append((score_parecido, prod))

        if exactos:
            exactos.sort(key=lambda par: par[0], reverse=True)
            return [("Coincidencia", prod) for _, prod in exactos]

        if permitir_parecidos and parecidos:
            parecidos.sort(key=lambda par: par[0], reverse=True)
            return [("Parecido / sugerencia", prod) for _, prod in parecidos]

        return []

    def _formatear_atributos(self, attrs: dict[str, Any]) -> str:
        """Formatea el diccionario de atributos JSON para mostrar en la tabla."""
        partes = [
            f"{k}: {v}"
            for k, v in attrs.items()
            if v is not None and str(v).strip() != ""
        ]
        return ", ".join(partes) if partes else "—"

    def _poblar_tabla(self, items: list[tuple[str, dict[str, Any]]]) -> None:
        """Llena la tabla de resultados y actualiza el resumen."""
        self._resultados_por_iid.clear()
        filas: list[list[object]] = []
        iids: list[str] = []

        for idx, (etiqueta_res, prod) in enumerate(items):
            prod_id = prod.get("id", "")
            iid = f"{idx}_{prod_id}"
            iids.append(iid)
            self._resultados_por_iid[iid] = prod

            precio_raw = _obtener_precio(prod)
            precio_str = (
                formatear_moneda(
                    _a_flotante(precio_raw, 0.0),
                    simbolo="$",
                    decimales=0,
                )
                if precio_raw is not None
                else "—"
            )
            attrs_str = self._formatear_atributos(_normalizar_dict(prod.get("atributos_json")))

            filas.append(
                [
                    etiqueta_res,
                    prod_id,
                    str(prod.get("nombre") or ""),
                    self._resolver_nombre_proveedor(prod),
                    self._resolver_nombre_categoria(prod),
                    _obtener_stock(prod),
                    precio_str,
                    attrs_str,
                ]
            )

        insertar_filas_alternadas(self.tabla, filas, iids=iids)

        total = len(items)
        if total == 0:
            self._lbl_resumen.configure(text="No se encontraron productos con los filtros indicados.")
            return

        parecidos_cnt = sum(
            1 for tag, _ in items if "parecido" in tag.lower() or "sugerencia" in tag.lower()
        )
        if parecidos_cnt:
            self._lbl_resumen.configure(
                text=f"{total} resultado(s) ({parecidos_cnt} sugerencia(s) parecida(s))."
            )
        else:
            self._lbl_resumen.configure(text=f"{total} producto(s) encontrado(s).")

    def _producto_seleccionado(self) -> dict[str, Any] | None:
        """Retorna el producto seleccionado en la tabla o None."""
        iid = obtener_iid_seleccionado(self.tabla)
        return self._resultados_por_iid.get(iid) if iid is not None else None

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
        attrs_texto = self._formatear_atributos(_normalizar_dict(prod.get("atributos_json")))
        precio_val = _obtener_precio(prod)
        texto = (
            f"ID: {prod.get('id', '—')}\n"
            f"Nombre: {prod.get('nombre') or '—'}\n"
            f"Proveedor: {self._resolver_nombre_proveedor(prod)}\n"
            f"Categoría: {self._resolver_nombre_categoria(prod)}\n"
            f"Stock actual: {_obtener_stock(prod)}\n"
            f"Precio: {precio_val if precio_val is not None else '—'}\n"
            f"Atributos: {attrs_texto}"
        )
        messagebox.showinfo("Detalle del producto", texto)


BuscadorView = BusquedaInteligenteView

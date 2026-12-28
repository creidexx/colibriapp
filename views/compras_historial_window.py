"""Vista de historiales de compras, devoluciones a proveedor y producto."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, simpledialog, ttk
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
    crear_tabla_datos,
    insertar_filas_alternadas,
    obtener_iid_seleccionado,
)
from views.theme import COLORES, COLORES_MODULOS, FUENTE_TARJETA_TITULO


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

        acciones: list[AccionBoton] = [
            ("Actualizar", self.actualizar, "primario", "right"),
            ("Devolver línea seleccionada", self.devolver_seleccionada, "secundario", "right"),
        ]
        fila_acciones = crear_fila_acciones(
            self,
            acciones=acciones,
            color_seccion=self._color_seccion,
            padx=24,
            pady=8,
            separacion=8,
        )
        self.resultados_var = tk.StringVar()
        etiqueta_res = crear_etiqueta(
            fila_acciones,
            "",
            secundaria=True,
        )
        etiqueta_res.configure(textvariable=self.resultados_var)
        etiqueta_res.pack(side="left")

        self.pestanas = ttk.Notebook(self)
        self.pestanas.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        self._crear_pestana_compras()
        self._crear_pestana_producto()
        self.pestanas.bind("<<NotebookTabChanged>>", self._al_cambiar_pestana)
        self.actualizar()

    def _crear_pestana_compras(self) -> None:
        """Construye filtros y tablas de cabecera y detalle de compras."""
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

        self.total_detalle_var = tk.StringVar()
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
        prefijo = proveedor.split(" - ", 1)[0].strip()
        return int(prefijo) if prefijo.isdigit() else None

    def actualizar(self) -> None:
        """Consulta compras con los filtros y actualiza la tabla de cabeceras."""
        try:
            compras = CompraController.listar(
                fecha_desde=self.desde_var.get().strip() or None,
                fecha_hasta=self.hasta_var.get().strip() or None,
                proveedor_id=self._extraer_proveedor_id(),
                termino=self.termino_var.get().strip() or None,
            )
        except (ValueError, TypeError) as exc:
            messagebox.showerror("Filtros inválidos", str(exc), parent=self)
            return
        except Exception as exc:
            messagebox.showerror(
                "No se pudo consultar el historial", str(exc), parent=self
            )
            return

        insertar_filas_alternadas(self.tabla_detalle, [])
        self.compra_detalle_actual = None
        self.total_detalle_var.set("")

        lista_compras = list(compras or [])
        filas = [
            [
                compra["id"],
                self._formatear_fecha(compra.get("fecha")),
                compra.get("proveedor_nombre") or "",
                compra.get("referencia_campana") or "",
                int(compra.get("cantidad_unidades") or 0),
                f"${float(compra.get('total_pagado') or 0.0):.2f}",
            ]
            for compra in lista_compras
        ]
        iids = [str(compra["id"]) for compra in lista_compras]
        insertar_filas_alternadas(self.tabla, filas, iids=iids)
        self.resultados_var.set(f"{len(lista_compras)} compra(s)")

    def _actualizar_proveedores(self) -> None:
        """Refresca las opciones del filtro de proveedores."""
        try:
            proveedores = list(ProveedorController.listar() or [])
        except Exception as exc:
            messagebox.showerror(
                "No se pudieron cargar los proveedores",
                str(exc),
                parent=self,
            )
            return
        self.proveedores_por_id = {
            str(proveedor["id"]): proveedor for proveedor in proveedores
        }
        valores = ["Todos"] + [
            f"{proveedor['id']} - {proveedor['nombre']}"
            for proveedor in proveedores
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
        else:
            self.filtrar_productos()

    def mostrar_detalle(self, _event: object | None = None) -> None:
        """Carga y representa las líneas de la compra seleccionada."""
        iid = obtener_iid_seleccionado(self.tabla)
        insertar_filas_alternadas(self.tabla_detalle, [])
        self.compra_detalle_actual = None
        self.total_detalle_var.set("")
        if iid is None:
            return
        try:
            compra = CompraController.obtener_por_id(int(iid))
        except Exception as exc:
            messagebox.showerror(
                "No se pudo consultar la compra", str(exc), parent=self
            )
            return
        if not compra:
            return
        self.compra_detalle_actual = compra

        detalles = list(compra.get("detalles") or [])
        filas_detalle = [
            [
                linea.get("producto") or "",
                linea.get("codigo_campana_proveedor") or "",
                int(linea.get("cantidad_comprada") or 0),
                int(linea.get("cantidad_devuelta") or 0),
                int(linea.get("cantidad_disponible_devolucion") or 0),
                f"${float(linea.get('costo_unitario') or 0.0):.2f}",
                f"${float(linea.get('subtotal') or 0.0):.2f}",
            ]
            for linea in detalles
        ]
        iids_detalle = [str(linea["id"]) for linea in detalles]
        insertar_filas_alternadas(
            self.tabla_detalle, filas_detalle, iids=iids_detalle
        )
        total_pagado = float(compra.get("total_pagado") or 0.0)
        self.total_detalle_var.set(f"Total: ${total_pagado:.2f}")

    @staticmethod
    def _formatear_fecha(fecha: Any) -> str:
        """Formatea una fecha serializada para las tablas de historial."""
        if not fecha:
            return ""
        if isinstance(fecha, str):
            return fecha.replace("T", " ")[:16]
        return fecha.strftime("%Y-%m-%d %H:%M")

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

        detalle_id = int(iid_linea)
        linea = next(
            (
                item
                for item in (self.compra_detalle_actual.get("detalles") or [])
                if int(item["id"]) == detalle_id
            ),
            None,
        )
        disponible = (
            int(linea.get("cantidad_disponible_devolucion") or 0)
            if linea is not None
            else 0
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
        referencia: str | None = None
        if tipo.strip().casefold() in (
            "nota de crédito",
            "nota de credito",
            "nota_credito",
        ):
            ref_ingresada = simpledialog.askstring(
                "Referencia de nota de crédito",
                "Número o referencia (opcional):",
                parent=self,
            )
            referencia = ref_ingresada.strip() if ref_ingresada else None

        try:
            devolucion = CompraController.devolver(
                int(self.compra_detalle_actual["id"]),
                [{"detalle_compra_id": detalle_id, "cantidad": cantidad}],
                tipo.strip(),
                referencia_compensacion=referencia,
            )
        except (ValueError, TypeError) as exc:
            messagebox.showerror("No se pudo devolver", str(exc), parent=self)
            return
        except Exception as exc:
            messagebox.showerror(
                "Error", f"No se pudo registrar la devolución: {exc}", parent=self
            )
            return

        monto = float((devolucion or {}).get("monto_compensado") or 0.0)
        tipo_comp = (devolucion or {}).get("tipo_compensacion") or tipo.strip()
        messagebox.showinfo(
            "Devolución registrada",
            f"Compensación: ${monto:.2f} ({tipo_comp}).",
            parent=self,
        )
        self.actualizar()

    def filtrar_productos(self, _event: object | None = None) -> None:
        """Busca productos para la pestaña de historial por producto."""
        texto_actual = self.producto_var.get()
        try:
            productos = list(
                CompraController.buscar_productos(None, texto_actual.strip()) or []
            )
        except Exception as exc:
            messagebox.showerror(
                "No se pudo buscar productos", str(exc), parent=self
            )
            return
        self.productos_por_id = {str(item["id"]): item for item in productos}
        self.producto_combo["values"] = [
            f'{item["id"]} - {item["nombre"]}'
            + (f' ({item["marca"]})' if item.get("marca") else "")
            for item in productos
        ]
        self.producto_var.set(texto_actual)

    def cargar_historial_producto(self, _event: object | None = None) -> None:
        """Carga las compras del producto seleccionado en la pestaña."""
        producto_id = self.producto_var.get().split(" - ", 1)[0].strip()
        producto = self.productos_por_id.get(producto_id)
        if producto is None:
            return
        try:
            historial = list(
                CompraController.historial_producto(producto["id"]) or []
            )
        except Exception as exc:
            messagebox.showerror(
                "No se pudo consultar el historial del producto", str(exc), parent=self
            )
            return

        filas = [
            [
                self._formatear_fecha(movimiento.get("fecha")),
                movimiento.get("proveedor_nombre") or "",
                movimiento.get("referencia_campana") or "",
                movimiento.get("codigo_campana_proveedor") or "",
                int(movimiento.get("cantidad_comprada") or 0),
                f"${float(movimiento.get('costo_unitario') or 0.0):.2f}",
            ]
            for movimiento in historial
        ]
        insertar_filas_alternadas(self.historial_producto, filas)
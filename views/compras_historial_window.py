"""Vista de historiales de compras, devoluciones a proveedor y producto."""

from typing import Any
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from controllers.compra_controller import CompraController
from controllers.proveedor_controller import ProveedorController
from views.components import crear_boton
from views.theme import (
    COLORES,
    COLORES_MODULOS,
    FUENTE_ETIQUETA,
    estilo_campo_seccion,
)


class ComprasHistorialView(tk.Frame):
    """Presenta compras, sus líneas, devoluciones y el historial por producto."""

    def __init__(self, parent: tk.Misc) -> None:
        """Construye pestañas y carga el historial inicial.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
        super().__init__(parent, bg=COLORES["fondo"])
        self._color_seccion: str = COLORES_MODULOS["compras"]
        self._estilo_entry: str = estilo_campo_seccion(
            self,
            self._color_seccion,
            clase_base="TEntry",
            prefijo="Compras",
        )
        self._estilo_combo: str = estilo_campo_seccion(
            self,
            self._color_seccion,
            clase_base="TCombobox",
            prefijo="Compras",
        )
        self.compra_detalle_actual: dict[str, Any] | None = None
        self.proveedores_por_id: dict[str, dict[str, Any]] = {}
        self.productos_por_id: dict[str, dict[str, Any]] = {}

        self._construir_encabezado()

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
            color_seccion=self._color_seccion,
            padx=12,
            pady=4,
        ).pack(side="right", padx=(8, 0))
        crear_boton(
            acciones,
            "Actualizar",
            self.actualizar,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=4,
        ).pack(side="right")

        self.pestanas = ttk.Notebook(self)
        self.pestanas.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        self._crear_pestana_compras()
        self._crear_pestana_producto()
        self.pestanas.bind("<<NotebookTabChanged>>", self._al_cambiar_pestana)
        self.actualizar()

    def _construir_encabezado(self) -> None:
        """Construye la cabecera superior de la vista con acento de sección."""
        encabezado = tk.Frame(self, bg=COLORES["fondo"])
        encabezado.pack(fill="x", padx=24, pady=(14, 8))

        tk.Frame(
            encabezado,
            bg=self._color_seccion,
            width=5,
            height=42,
        ).pack(side="left", padx=(0, 12))

        textos = tk.Frame(encabezado, bg=COLORES["fondo"])
        textos.pack(side="left", fill="x", expand=True)

        tk.Label(
            textos,
            text="Historial de compras",
            bg=COLORES["fondo"],
            fg=COLORES["texto"],
            font=("Segoe UI", 16, "bold"),
        ).pack(anchor="w")

        tk.Label(
            textos,
            text="Consulta de compras, devoluciones a proveedor e historial por producto",
            bg=COLORES["fondo"],
            fg=COLORES["texto_secundario"],
            font=FUENTE_ETIQUETA,
        ).pack(anchor="w", pady=(2, 0))

    def _crear_pestana_compras(self) -> None:
        """Construye filtros y tablas de cabecera y detalle de compras."""
        pestana = ttk.Frame(self.pestanas, padding=10)
        self.pestanas.add(pestana, text="Compras")
        filtros = ttk.Frame(pestana)
        filtros.pack(fill="x", pady=(0, 8))

        ttk.Label(filtros, text="Desde (AAAA-MM-DD)").grid(
            row=0, column=0, sticky="w"
        )
        self.desde_var = tk.StringVar()
        entrada_desde = ttk.Entry(
            filtros,
            textvariable=self.desde_var,
            width=14,
            style=self._estilo_entry,
        )
        entrada_desde.grid(row=1, column=0, padx=(0, 10), sticky="w")
        entrada_desde.bind("<Return>", lambda _event: self.actualizar())

        ttk.Label(filtros, text="Hasta (AAAA-MM-DD)").grid(
            row=0, column=1, sticky="w"
        )
        self.hasta_var = tk.StringVar()
        entrada_hasta = ttk.Entry(
            filtros,
            textvariable=self.hasta_var,
            width=14,
            style=self._estilo_entry,
        )
        entrada_hasta.grid(row=1, column=1, padx=(0, 10), sticky="w")
        entrada_hasta.bind("<Return>", lambda _event: self.actualizar())

        ttk.Label(filtros, text="Proveedor").grid(row=0, column=2, sticky="w")
        self.proveedor_var = tk.StringVar(value="Todos")
        self.proveedor_combo = ttk.Combobox(
            filtros,
            textvariable=self.proveedor_var,
            state="readonly",
            width=24,
            style=self._estilo_combo,
        )
        self.proveedor_combo.grid(row=1, column=2, padx=(0, 10), sticky="w")
        self.proveedor_combo.bind(
            "<<ComboboxSelected>>", lambda _event: self.actualizar()
        )

        ttk.Label(filtros, text="Campaña / producto / código").grid(
            row=0, column=3, sticky="w"
        )
        self.termino_var = tk.StringVar()
        busqueda = ttk.Entry(
            filtros,
            textvariable=self.termino_var,
            width=30,
            style=self._estilo_entry,
        )
        busqueda.grid(row=1, column=3, padx=(0, 10), sticky="ew")
        busqueda.bind("<Return>", lambda _event: self.actualizar())

        crear_boton(
            filtros,
            "Filtrar",
            self.actualizar,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=4,
        ).grid(row=1, column=4, sticky="ew")
        filtros.columnconfigure(3, weight=1)

        self._actualizar_proveedores()

        paneles = ttk.Panedwindow(pestana, orient="vertical")
        paneles.pack(fill="both", expand=True)
        maestro = ttk.Frame(paneles)
        detalle = ttk.Frame(paneles)
        paneles.add(maestro, weight=3)
        paneles.add(detalle, weight=2)

        columnas = (
            "id",
            "fecha",
            "proveedor",
            "referencia",
            "items",
            "total",
        )
        self.tabla = ttk.Treeview(maestro, columns=columnas, show="headings")
        for columna, titulo in zip(
            columnas,
            (
                "Compra",
                "Fecha",
                "Proveedor",
                "Campaña / referencia",
                "Unidades",
                "Total",
            ),
        ):
            self.tabla.heading(columna, text=titulo)
        self.tabla.column("id", width=65, anchor="center")
        self.tabla.column("fecha", width=145)
        self.tabla.column("proveedor", width=160)
        self.tabla.column("referencia", width=190)
        self.tabla.column("items", width=80, anchor="center")
        self.tabla.column("total", width=105, anchor="e")
        self.tabla.pack(fill="both", expand=True)
        self.tabla.bind("<<TreeviewSelect>>", self.mostrar_detalle)
        self.tabla.bind("<Double-1>", self.mostrar_detalle)

        ttk.Label(
            detalle, text="Detalle de la compra", font=("Segoe UI", 10, "bold")
        ).pack(anchor="w", pady=(6, 4))
        columnas_detalle = (
            "producto",
            "codigo",
            "cantidad",
            "devuelta",
            "disponible",
            "costo",
            "subtotal",
        )
        self.tabla_detalle = ttk.Treeview(
            detalle, columns=columnas_detalle, show="headings", height=6
        )
        for columna, titulo in zip(
            columnas_detalle,
            (
                "Producto",
                "Código de campaña",
                "Comprada",
                "Devuelta",
                "Pendiente",
                "Costo unitario",
                "Subtotal",
            ),
        ):
            self.tabla_detalle.heading(columna, text=titulo)
        self.tabla_detalle.column("producto", width=220)
        self.tabla_detalle.column("codigo", width=160)
        self.tabla_detalle.column("cantidad", width=80, anchor="center")
        self.tabla_detalle.column("devuelta", width=80, anchor="center")
        self.tabla_detalle.column("disponible", width=80, anchor="center")
        self.tabla_detalle.column("costo", width=120, anchor="e")
        self.tabla_detalle.column("subtotal", width=120, anchor="e")
        self.tabla_detalle.pack(fill="both", expand=True)
        self.total_detalle_var = tk.StringVar()
        self.compra_detalle_actual = None
        ttk.Label(
            detalle,
            textvariable=self.total_detalle_var,
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="e", pady=(4, 0))

    def _crear_pestana_producto(self) -> None:
        """Construye el selector y la tabla de historial por producto."""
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
        self.producto_combo.pack(anchor="w", fill="x", pady=(2, 10))
        self.producto_combo.bind("<KeyRelease>", self.filtrar_productos)
        self.producto_combo.bind(
            "<<ComboboxSelected>>", self.cargar_historial_producto
        )
        self.productos_por_id = {}
        self.historial_producto = ttk.Treeview(
            pestana,
            columns=("fecha", "proveedor", "referencia", "codigo", "cantidad", "costo"),
            show="headings",
        )
        for columna, titulo in zip(
            ("fecha", "proveedor", "referencia", "codigo", "cantidad", "costo"),
            (
                "Fecha",
                "Proveedor",
                "Campaña / referencia",
                "Código",
                "Cantidad",
                "Costo unitario",
            ),
        ):
            self.historial_producto.heading(columna, text=titulo)
        self.historial_producto.column("fecha", width=150)
        self.historial_producto.column("proveedor", width=160)
        self.historial_producto.column("referencia", width=180)
        self.historial_producto.column("codigo", width=130)
        self.historial_producto.column("cantidad", width=90, anchor="center")
        self.historial_producto.column("costo", width=120, anchor="e")
        self.historial_producto.pack(fill="both", expand=True)

    def _extraer_proveedor_id(self) -> int | None:
        """Obtiene el ID entero del proveedor seleccionado o ``None`` si es 'Todos'."""
        proveedor = self.proveedor_var.get().strip()
        if not proveedor or proveedor == "Todos":
            return None
        prefijo = proveedor.split(" - ", 1)[0].strip()
        return int(prefijo) if prefijo.isdigit() else None

    def actualizar(self) -> None:
        """Consulta compras con los filtros y actualiza la tabla de cabeceras."""
        proveedor_id = self._extraer_proveedor_id()
        fecha_desde = self.desde_var.get().strip() or None
        fecha_hasta = self.hasta_var.get().strip() or None
        termino = self.termino_var.get().strip() or None

        try:
            compras = CompraController.listar(
                fecha_desde=fecha_desde,
                fecha_hasta=fecha_hasta,
                proveedor_id=proveedor_id,
                termino=termino,
            )
        except (ValueError, TypeError) as exc:
            messagebox.showerror("Filtros inválidos", str(exc), parent=self)
            return
        except Exception as exc:
            messagebox.showerror(
                "No se pudo consultar el historial", str(exc), parent=self
            )
            return

        self.tabla.delete(*self.tabla.get_children())
        self.tabla_detalle.delete(*self.tabla_detalle.get_children())
        self.compra_detalle_actual = None
        self.total_detalle_var.set("")

        lista_compras = list(compras or [])
        for compra in lista_compras:
            total_pagado = float(compra.get("total_pagado") or 0.0)
            self.tabla.insert(
                "",
                "end",
                iid=str(compra["id"]),
                values=(
                    compra["id"],
                    self._formatear_fecha(compra.get("fecha")),
                    compra.get("proveedor_nombre") or "",
                    compra.get("referencia_campana") or "",
                    int(compra.get("cantidad_unidades") or 0),
                    f"${total_pagado:.2f}",
                ),
            )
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
        """Actualiza los datos al volver a una pestaña del historial.

        Args:
            _event: Evento opcional de cambio de pestaña.
        """
        pestana = self.pestanas.index(self.pestanas.select())
        if pestana == 0:
            self._actualizar_proveedores()
            self.actualizar()
        else:
            self.filtrar_productos()

    def mostrar_detalle(self, _event: object | None = None) -> None:
        """Carga y representa las líneas de la compra seleccionada."""
        seleccion = self.tabla.selection()
        self.tabla_detalle.delete(*self.tabla_detalle.get_children())
        self.compra_detalle_actual = None
        self.total_detalle_var.set("")
        if not seleccion:
            return
        try:
            compra = CompraController.obtener_por_id(int(seleccion[0]))
        except Exception as exc:
            messagebox.showerror(
                "No se pudo consultar la compra", str(exc), parent=self
            )
            return
        if not compra:
            return
        self.compra_detalle_actual = compra

        for linea in compra.get("detalles") or []:
            costo_unitario = float(linea.get("costo_unitario") or 0.0)
            subtotal = float(linea.get("subtotal") or 0.0)
            self.tabla_detalle.insert(
                "",
                "end",
                iid=str(linea["id"]),
                values=(
                    linea.get("producto") or "",
                    linea.get("codigo_campana_proveedor") or "",
                    int(linea.get("cantidad_comprada") or 0),
                    int(linea.get("cantidad_devuelta") or 0),
                    int(linea.get("cantidad_disponible_devolucion") or 0),
                    f"${costo_unitario:.2f}",
                    f"${subtotal:.2f}",
                ),
            )
        total_pagado = float(compra.get("total_pagado") or 0.0)
        self.total_detalle_var.set(f"Total: ${total_pagado:.2f}")

    @staticmethod
    def _formatear_fecha(fecha: Any) -> str:
        """Formatea una fecha serializada para las tablas de historial.

        Args:
            fecha: Fecha, fecha-hora, cadena ISO o ``None``.

        Returns:
            Fecha como ``AAAA-MM-DD HH:MM`` o cadena vacía.
        """
        if not fecha:
            return ""
        if isinstance(fecha, str):
            return fecha.replace("T", " ")[:16]
        return fecha.strftime("%Y-%m-%d %H:%M")

    def devolver_seleccionada(self) -> None:
        """Registra una devolución de la línea seleccionada al proveedor."""
        seleccion = self.tabla.selection()
        linea_seleccionada = self.tabla_detalle.selection()
        if (
            not seleccion
            or not linea_seleccionada
            or self.compra_detalle_actual is None
        ):
            messagebox.showwarning(
                "Sin selección",
                "Selecciona una compra y una línea para devolver.",
                parent=self,
            )
            return

        detalle_id = int(linea_seleccionada[0])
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
        self.historial_producto.delete(*self.historial_producto.get_children())
        for movimiento in historial:
            costo_unitario = float(movimiento.get("costo_unitario") or 0.0)
            self.historial_producto.insert(
                "",
                "end",
                values=(
                    self._formatear_fecha(movimiento.get("fecha")),
                    movimiento.get("proveedor_nombre") or "",
                    movimiento.get("referencia_campana") or "",
                    movimiento.get("codigo_campana_proveedor") or "",
                    int(movimiento.get("cantidad_comprada") or 0),
                    f"${costo_unitario:.2f}",
                ),
            )
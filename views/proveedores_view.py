"""Vista para gestionar proveedores y sus asesores comerciales."""

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any

from controllers.proveedor_controller import ProveedorController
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


class ProveedoresView(tk.Frame):
    """Gestiona empresas proveedoras y despliega un panel lateral para asesores."""

    def __init__(self, parent: tk.Misc) -> None:
        """Construye la vista principal de proveedores y el panel lateral de asesores.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
        super().__init__(parent, bg=COLORES["fondo"])
        self._color_seccion = COLORES_MODULOS["proveedores"]
        self._estilo_entry = estilo_campo_seccion(
            self,
            self._color_seccion,
            clase_base="TEntry",
            prefijo="Proveedores",
        )
        self._estilo_combo = estilo_campo_seccion(
            self,
            self._color_seccion,
            clase_base="TCombobox",
            prefijo="Proveedores",
        )
        self._panel_abierto = False
        self._mostrar_solo_empresa = False
        self._proveedor_actual: dict[str, Any] | None = None
        self._todos_asesores: list[dict[str, Any]] = []
        self._asesores_visibles: list[dict[str, Any]] = []

        crear_encabezado_vista(
            self,
            titulo="Gestión de proveedores",
            subtitulo="Empresas proveedoras, detalle comercial y asesores",
            color_acento=self._color_seccion,
        )

        barra_acciones = tk.Frame(self, bg=COLORES["fondo"])
        barra_acciones.pack(fill="x", padx=24, pady=(2, 6))

        crear_boton(
            barra_acciones,
            "Nuevo proveedor",
            self.nuevo_proveedor,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=5,
        ).pack(side="left", padx=(0, 8))

        for texto, comando in (
            ("Editar empresa", self.editar_proveedor),
            ("Eliminar empresa", self.eliminar_proveedor),
            ("Asesores", self.abrir_panel_asesores),
        ):
            crear_boton(
                barra_acciones,
                texto,
                comando,
                variante="secundario",
                color_seccion=self._color_seccion,
                padx=10,
                pady=5,
            ).pack(side="left", padx=(0, 8))

        busqueda = tk.Frame(
            self,
            bg=COLORES["superficie"],
            highlightthickness=1,
            highlightbackground=COLORES["borde"],
            padx=12,
            pady=8,
        )
        busqueda.pack(fill="x", padx=24, pady=(0, 10))

        tk.Label(
            busqueda,
            text="Buscar empresa:",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).pack(side="left")

        self.busqueda_var = tk.StringVar()
        self.busqueda_entry = ttk.Entry(
            busqueda,
            textvariable=self.busqueda_var,
            width=36,
            style=self._estilo_entry,
        )
        self.busqueda_entry.pack(side="left", padx=8)
        self.busqueda_entry.bind("<Return>", lambda _event: self.refresh_table())

        crear_boton(
            busqueda,
            "Buscar",
            self.refresh_table,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=4,
        ).pack(side="left", padx=4)

        crear_boton(
            busqueda,
            "Limpiar",
            self.limpiar_busqueda,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=4,
        ).pack(side="left", padx=4)

        self._cuerpo = tk.Frame(self, bg=COLORES["fondo"])
        self._cuerpo.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        self._cuerpo.columnconfigure(0, weight=1)
        self._cuerpo.columnconfigure(1, weight=0)
        self._cuerpo.rowconfigure(0, weight=1)

        panel_izquierdo = tk.Frame(
            self._cuerpo,
            bg=COLORES["superficie"],
            highlightthickness=1,
            highlightbackground=COLORES["borde"],
        )
        panel_izquierdo.grid(row=0, column=0, sticky="nsew")

        self.tabla = ttk.Treeview(
            panel_izquierdo,
            columns=("nombre",),
            show="headings",
            selectmode="browse",
        )
        self.tabla.heading("nombre", text="Empresa proveedora")
        self.tabla.column("nombre", anchor="w", width=520)
        self.tabla.pack(fill="both", expand=True, padx=8, pady=8)
        self.tabla.bind("<<TreeviewSelect>>", self._on_seleccion_empresa)
        self.tabla.bind("<Double-1>", lambda _event: self.abrir_panel_asesores())

        self._panel_derecho = tk.Frame(
            self._cuerpo,
            bg=COLORES["superficie"],
            highlightthickness=1,
            highlightbackground=COLORES["borde"],
            padx=14,
            pady=12,
        )
        self._construir_panel_derecho()

        self.refresh_table()

    def _construir_panel_derecho(self) -> None:
        """Construye el panel lateral derecho con detalle y gestión de asesores."""
        cabecera = tk.Frame(self._panel_derecho, bg=COLORES["superficie"])
        cabecera.pack(fill="x")

        self._lbl_panel_titulo = tk.Label(
            cabecera,
            text="Asesores",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_SUBTITULO,
            anchor="w",
        )
        self._lbl_panel_titulo.pack(side="left", fill="x", expand=True)

        crear_boton(
            cabecera,
            "✕",
            self.ocultar_panel_lateral,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=6,
            pady=2,
        ).pack(side="right")

        marco_detalle = tk.Frame(
            self._panel_derecho,
            bg=COLORES["fondo"],
            highlightthickness=1,
            highlightbackground=COLORES["borde"],
            padx=8,
            pady=6,
        )
        marco_detalle.pack(fill="x", pady=(8, 10))

        self._lbl_detalle_empresa = tk.Label(
            marco_detalle,
            text="Selecciona una empresa para ver su detalle.",
            bg=COLORES["fondo"],
            fg=COLORES["texto"],
            font=FUENTE_CUERPO,
            justify="left",
            anchor="nw",
            wraplength=420,
        )
        self._lbl_detalle_empresa.pack(fill="x")

        barra_filtro_asesores = tk.Frame(self._panel_derecho, bg=COLORES["superficie"])
        barra_filtro_asesores.pack(fill="x", pady=(0, 6))

        tk.Label(
            barra_filtro_asesores,
            text="Todos los asesores",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).pack(side="left")

        self._btn_alcance_asesores = crear_boton(
            barra_filtro_asesores,
            "Solo empresa actual",
            self._alternar_alcance_asesores,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=8,
            pady=2,
        )
        self._btn_alcance_asesores.pack(side="right")

        self.tabla_asesores = ttk.Treeview(
            self._panel_derecho,
            columns=("nombre", "empresa", "telefono", "cargo", "estado"),
            show="headings",
            selectmode="browse",
            height=9,
        )
        self.tabla_asesores.heading("nombre", text="Asesor")
        self.tabla_asesores.column("nombre", width=125, anchor="w")

        self.tabla_asesores.heading("empresa", text="Empresa asignada")
        self.tabla_asesores.column("empresa", width=125, anchor="w")

        self.tabla_asesores.heading("telefono", text="Teléfono")
        self.tabla_asesores.column("telefono", width=95, anchor="w")

        self.tabla_asesores.heading("cargo", text="Cargo / zona")
        self.tabla_asesores.column("cargo", width=105, anchor="w")

        self.tabla_asesores.heading("estado", text="Estado")
        self.tabla_asesores.column("estado", width=65, anchor="center")

        self.tabla_asesores.pack(fill="both", expand=True, pady=(0, 8))
        self.tabla_asesores.bind("<Double-1>", lambda _event: self._editar_asesor())

        fila_acciones_1 = tk.Frame(self._panel_derecho, bg=COLORES["superficie"])
        fila_acciones_1.pack(fill="x", pady=(0, 6))

        crear_boton(
            fila_acciones_1,
            "Crear asesor",
            self._crear_asesor,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=4,
        ).pack(side="left", padx=(0, 6))

        crear_boton(
            fila_acciones_1,
            "Editar",
            self._editar_asesor,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=4,
        ).pack(side="left", padx=(0, 6))

        crear_boton(
            fila_acciones_1,
            "Eliminar",
            self._eliminar_asesor,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=4,
        ).pack(side="left")

        fila_acciones_2 = tk.Frame(self._panel_derecho, bg=COLORES["superficie"])
        fila_acciones_2.pack(fill="x")

        crear_boton(
            fila_acciones_2,
            "Asignar a empresa",
            self._asignar_asesor_a_empresa,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=4,
        ).pack(side="left", padx=(0, 6))

        crear_boton(
            fila_acciones_2,
            "Activar / desactivar",
            self._alternar_estado_asesor,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=4,
        ).pack(side="left")

    def abrir_panel_asesores(self) -> None:
        """Abre el panel lateral derecho, carga todos los asesores y muestra detalle."""
        self._mostrar_panel_lateral()
        self._on_seleccion_empresa()
        self._cargar_asesores()

    def _mostrar_panel_lateral(self) -> None:
        """Despliega el panel lateral derecho ocupando espacio junto a la tabla."""
        if not self._panel_abierto:
            self._cuerpo.columnconfigure(0, weight=2)
            self._cuerpo.columnconfigure(1, weight=3)
            self._panel_derecho.grid(row=0, column=1, sticky="nsew", padx=(12, 0))
            self._panel_abierto = True

    def ocultar_panel_lateral(self) -> None:
        """Oculta el panel lateral derecho y devuelve el ancho completo a la tabla."""
        if self._panel_abierto:
            self._panel_derecho.grid_remove()
            self._cuerpo.columnconfigure(0, weight=1)
            self._cuerpo.columnconfigure(1, weight=0)
            self._panel_abierto = False

    def _alternar_alcance_asesores(self) -> None:
        """Alterna entre ver todos los asesores o filtrar por la empresa seleccionada."""
        self._mostrar_solo_empresa = not self._mostrar_solo_empresa
        self._btn_alcance_asesores.configure(
            text="Ver todos" if self._mostrar_solo_empresa else "Solo empresa actual"
        )
        self._cargar_asesores()

    def _on_seleccion_empresa(self, _event: object | None = None) -> None:
        """Actualiza el detalle de la empresa seleccionada y refresca asesores."""
        seleccion = self.tabla.selection()
        if not seleccion:
            self._proveedor_actual = None
            self._lbl_panel_titulo.configure(text="Asesores (todas las empresas)")
            self._lbl_detalle_empresa.configure(
                text="Selecciona una empresa si deseas ver su detalle o asignar un asesor."
            )
            if self._panel_abierto:
                self._cargar_asesores()
            return

        try:
            proveedor = ProveedorController.obtener(int(seleccion[0]))
        except Exception as exc:
            messagebox.showerror("Error", f"No se pudo cargar la empresa: {exc}")
            return

        self._proveedor_actual = proveedor
        if proveedor is not None:
            self._lbl_panel_titulo.configure(text=f"Asesores · {proveedor['nombre']}")
            detalle = (proveedor.get("detalle_empresa") or "").strip()
            self._lbl_detalle_empresa.configure(
                text=detalle if detalle else "No hay detalle registrado para esta empresa."
            )
        if self._panel_abierto:
            self._cargar_asesores()

    def _obtener_todos_los_asesores(self) -> list[dict[str, Any]]:
        """Obtiene todos los asesores del sistema junto con el nombre de su empresa."""
        listar_global = getattr(ProveedorController, "listar_todos_asesores", None)
        if callable(listar_global):
            return list(listar_global())

        resultado: list[dict[str, Any]] = []
        for prov in ProveedorController.listar():
            for asesor in ProveedorController.listar_asesores(prov["id"]):
                item = dict(asesor)
                item.setdefault("nombre_proveedor", prov["nombre"])
                item.setdefault("id_proveedor", prov["id"])
                resultado.append(item)
        return resultado

    def _cargar_asesores(self) -> None:
        """Carga todos los asesores (o los de la empresa actual) en la tabla lateral."""
        try:
            self._todos_asesores = self._obtener_todos_los_asesores()
        except Exception as exc:
            messagebox.showerror("Error", f"No se pudieron cargar los asesores: {exc}")
            return

        if self._mostrar_solo_empresa and self._proveedor_actual is not None:
            prov_id = self._proveedor_actual["id"]
            self._asesores_visibles = [
                a for a in self._todos_asesores if a.get("id_proveedor") == prov_id
            ]
        else:
            self._asesores_visibles = list(self._todos_asesores)

        self.tabla_asesores.delete(*self.tabla_asesores.get_children())
        for asesor in self._asesores_visibles:
            self.tabla_asesores.insert(
                "",
                "end",
                iid=str(asesor["id"]),
                values=(
                    asesor["nombre"],
                    asesor.get("nombre_proveedor") or "",
                    asesor["telefono"],
                    asesor.get("cargo_o_zona") or "",
                    "Activo" if asesor.get("activo") else "Inactivo",
                ),
            )

    def _asesor_seleccionado(self) -> dict[str, Any] | None:
        """Devuelve el asesor seleccionado en la tabla del panel lateral."""
        seleccion = self.tabla_asesores.selection()
        if not seleccion:
            messagebox.showwarning(
                "Sin selección",
                "Selecciona un asesor en el panel lateral para continuar.",
            )
            return None
        asesor_id = int(seleccion[0])
        return next(
            (a for a in self._asesores_visibles if a["id"] == asesor_id),
            None,
        )

    def _crear_asesor(self) -> None:
        """Abre el diálogo para crear un asesor y asignarlo a una empresa."""
        try:
            proveedores = ProveedorController.listar()
        except Exception as exc:
            messagebox.showerror("Error", f"No se pudieron cargar las empresas: {exc}")
            return
        if not proveedores:
            messagebox.showwarning(
                "Sin empresas",
                "Crea primero una empresa proveedora para asignarle asesores.",
            )
            return
        self._abrir_editor_asesor(
            proveedores=proveedores,
            proveedor_inicial=self._proveedor_actual,
        )

    def _editar_asesor(self) -> None:
        """Abre el diálogo para editar el asesor seleccionado."""
        asesor = self._asesor_seleccionado()
        if asesor is None:
            return
        try:
            proveedores = ProveedorController.listar()
        except Exception as exc:
            messagebox.showerror("Error", f"No se pudieron cargar las empresas: {exc}")
            return
        self._abrir_editor_asesor(proveedores=proveedores, asesor=asesor)

    def _asignar_asesor_a_empresa(self) -> None:
        """Asigna o reasigna el asesor seleccionado a una empresa proveedora."""
        asesor = self._asesor_seleccionado()
        if asesor is None:
            return
        try:
            proveedores = ProveedorController.listar()
        except Exception as exc:
            messagebox.showerror("Error", f"No se pudieron cargar las empresas: {exc}")
            return
        if not proveedores:
            messagebox.showwarning("Sin empresas", "No hay empresas disponibles.")
            return

        ventana = tk.Toplevel(self)
        ventana.title("Asignar asesor a empresa")
        ventana.configure(bg=COLORES["fondo"])
        ventana.transient(self.winfo_toplevel())
        ventana.resizable(False, False)

        form = ttk.Frame(ventana, padding=16)
        form.pack(fill="both", expand=True)

        ttk.Label(form, text="Asesor:").grid(
            row=0, column=0, sticky="w", padx=(0, 10), pady=5
        )
        ttk.Label(form, text=asesor["nombre"]).grid(
            row=0, column=1, sticky="w", pady=5
        )

        ttk.Label(form, text="Empresa *").grid(
            row=1, column=0, sticky="w", padx=(0, 10), pady=5
        )
        nombres_prov = [p["nombre"] for p in proveedores]
        combo = ttk.Combobox(
            form,
            state="readonly",
            width=34,
            values=nombres_prov,
            style=self._estilo_combo,
        )
        combo.grid(row=1, column=1, sticky="ew", pady=5)

        actual_idx = next(
            (i for i, p in enumerate(proveedores) if p["id"] == asesor.get("id_proveedor")),
            0,
        )
        combo.current(actual_idx)

        def confirmar_asignacion() -> None:
            """Actualiza la asignación de empresa del asesor seleccionado."""
            idx = combo.current()
            if idx < 0:
                return
            nuevo_prov_id = proveedores[idx]["id"]
            asignar_fn = getattr(ProveedorController, "asignar_asesor", None)
            try:
                if callable(asignar_fn):
                    asignar_fn(asesor["id"], nuevo_prov_id)
                else:
                    messagebox.showinfo(
                        "Asignación",
                        "Agrega el método 'asignar_asesor' en ProveedorController para reasignar asesores entre empresas.",
                        parent=ventana,
                    )
                    return
            except Exception as exc:
                messagebox.showerror("Error", str(exc), parent=ventana)
                return
            ventana.destroy()
            self._cargar_asesores()

        acciones = ttk.Frame(form)
        acciones.grid(row=2, column=0, columnspan=2, sticky="e", pady=(12, 0))
        crear_boton(
            acciones,
            "Cancelar",
            ventana.destroy,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=5,
        ).pack(side="right", padx=(8, 0))
        crear_boton(
            acciones,
            "Asignar",
            confirmar_asignacion,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=5,
        ).pack(side="right")
        ventana.grab_set()

    def _alternar_estado_asesor(self) -> None:
        """Activa o desactiva el asesor seleccionado."""
        asesor = self._asesor_seleccionado()
        if asesor is None:
            return
        try:
            ProveedorController.actualizar_asesor(
                asesor["id"],
                activo=not asesor.get("activo", True),
            )
            self._cargar_asesores()
        except Exception as exc:
            messagebox.showerror("No se pudo cambiar el estado", str(exc))

    def _eliminar_asesor(self) -> None:
        """Confirma y elimina el asesor seleccionado."""
        asesor = self._asesor_seleccionado()
        if asesor is None:
            return
        empresa = asesor.get("nombre_proveedor") or "su empresa"
        if not messagebox.askyesno(
            "Eliminar asesor",
            f"¿Eliminar a {asesor['nombre']} ({empresa})?",
        ):
            return
        try:
            if not ProveedorController.eliminar_asesor(asesor["id"]):
                raise ValueError("El asesor ya no existe.")
            self._cargar_asesores()
        except Exception as exc:
            messagebox.showerror("No se pudo eliminar el asesor", str(exc))

    def _abrir_editor_asesor(
        self,
        proveedores: list[dict[str, Any]],
        asesor: dict[str, Any] | None = None,
        proveedor_inicial: dict[str, Any] | None = None,
    ) -> None:
        """Abre formulario modal para crear o editar un asesor y asignarlo a una empresa."""
        ventana = tk.Toplevel(self)
        ventana.title("Editar asesor" if asesor else "Crear asesor")
        ventana.configure(bg=COLORES["fondo"])
        ventana.transient(self.winfo_toplevel())
        ventana.resizable(False, False)

        form = ttk.Frame(ventana, padding=16)
        form.pack(fill="both", expand=True)

        ttk.Label(form, text="Empresa asignada *").grid(
            row=0, column=0, sticky="w", padx=(0, 10), pady=5
        )
        selector = ttk.Combobox(
            form,
            state="readonly",
            width=36,
            values=[p["nombre"] for p in proveedores],
            style=self._estilo_combo,
        )
        selector.grid(row=0, column=1, sticky="ew", pady=5)

        objetivo_prov_id = (
            asesor.get("id_proveedor")
            if asesor is not None
            else (proveedor_inicial["id"] if proveedor_inicial is not None else None)
        )
        idx_inicial = next(
            (i for i, p in enumerate(proveedores) if p["id"] == objetivo_prov_id),
            0,
        )
        if proveedores:
            selector.current(idx_inicial)

        valores = asesor or {}
        campos = (
            ("Nombre *", "nombre"),
            ("Teléfono *", "telefono"),
            ("Cargo / zona", "cargo_o_zona"),
        )
        variables: dict[str, tk.StringVar] = {}
        for idx, (etiqueta, clave) in enumerate(campos, start=1):
            variable = tk.StringVar(value=valores.get(clave, "") or "")
            variables[clave] = variable
            ttk.Label(form, text=etiqueta).grid(
                row=idx, column=0, sticky="w", padx=(0, 10), pady=5
            )
            ttk.Entry(
                form,
                textvariable=variable,
                width=38,
                style=self._estilo_entry,
            ).grid(row=idx, column=1, sticky="ew", pady=5)

        fila_notas = len(campos) + 1
        ttk.Label(form, text="Notas").grid(
            row=fila_notas, column=0, sticky="nw", padx=(0, 10), pady=5
        )
        notas = tk.Text(
            form,
            width=38,
            height=3,
            wrap="word",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_CUERPO,
        )
        notas.grid(row=fila_notas, column=1, sticky="ew", pady=5)
        notas.insert("1.0", valores.get("notas", "") or "")

        def guardar() -> None:
            """Valida y guarda el asesor con su empresa asignada."""
            nombre = variables["nombre"].get().strip()
            telefono = variables["telefono"].get().strip()
            idx_prov = selector.current()
            if idx_prov < 0:
                messagebox.showwarning(
                    "Empresa requerida",
                    "Selecciona la empresa asignada al asesor.",
                    parent=ventana,
                )
                return
            if not nombre or not telefono:
                messagebox.showwarning(
                    "Datos incompletos",
                    "El nombre y el teléfono del asesor son obligatorios.",
                    parent=ventana,
                )
                return

            prov_id = proveedores[idx_prov]["id"]
            try:
                if asesor is not None:
                    ProveedorController.actualizar_asesor(
                        asesor["id"],
                        nombre=nombre,
                        telefono=telefono,
                        cargo_o_zona=variables["cargo_o_zona"].get(),
                        notas=notas.get("1.0", "end").strip(),
                    )
                    if asesor.get("id_proveedor") != prov_id:
                        asignar_fn = getattr(ProveedorController, "asignar_asesor", None)
                        if callable(asignar_fn):
                            asignar_fn(asesor["id"], prov_id)
                else:
                    ProveedorController.crear_asesor(
                        prov_id,
                        nombre,
                        telefono,
                        cargo_o_zona=variables["cargo_o_zona"].get(),
                        notas=notas.get("1.0", "end").strip(),
                    )
            except ValueError as exc:
                messagebox.showerror("Error de validación", str(exc), parent=ventana)
                return
            except Exception as exc:  # pragma: no cover
                messagebox.showerror(
                    "Error",
                    f"No se pudo guardar el asesor: {exc}",
                    parent=ventana,
                )
                return

            ventana.destroy()
            self._cargar_asesores()

        acciones = ttk.Frame(form)
        acciones.grid(
            row=fila_notas + 1,
            column=0,
            columnspan=2,
            sticky="e",
            pady=(12, 0),
        )
        crear_boton(
            acciones,
            "Cancelar",
            ventana.destroy,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=5,
        ).pack(side="right", padx=(8, 0))
        crear_boton(
            acciones,
            "Guardar",
            guardar,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=5,
        ).pack(side="right")
        ventana.grab_set()

    def limpiar_busqueda(self) -> None:
        """Limpia el filtro y recarga la tabla."""
        self.busqueda_var.set("")
        self.refresh_table()

    def _proveedor_seleccionado(self) -> dict[str, Any] | None:
        """Obtiene el proveedor seleccionado o muestra aviso si no hay selección."""
        seleccion = self.tabla.selection()
        if not seleccion:
            messagebox.showwarning(
                "Sin selección",
                "Selecciona una empresa para continuar.",
            )
            return None
        try:
            return ProveedorController.obtener(int(seleccion[0]))
        except Exception as exc:
            messagebox.showerror("Error", f"No se pudo cargar la empresa: {exc}")
            return None

    def nuevo_proveedor(self) -> None:
        """Abre el alta conjunta de empresa y su primer asesor."""
        self._abrir_editor_proveedor()

    def _abrir_editor_proveedor(
        self,
        proveedor: dict[str, Any] | None = None,
    ) -> None:
        """Abre el formulario de empresa y, al crearla, su primer asesor."""
        es_nuevo = proveedor is None
        ventana = tk.Toplevel(self)
        ventana.title("Nuevo proveedor" if es_nuevo else "Editar empresa")
        ventana.configure(bg=COLORES["fondo"])
        ventana.transient(self.winfo_toplevel())
        ventana.resizable(False, False)

        form = ttk.Frame(ventana, padding=16)
        form.pack(fill="both", expand=True)

        nombre_inicial = proveedor["nombre"] if proveedor is not None else ""
        nombre_var = tk.StringVar(value=nombre_inicial)
        ttk.Label(form, text="Nombre de la empresa *").grid(
            row=0, column=0, sticky="w", padx=(0, 10), pady=5
        )
        ttk.Entry(
            form,
            textvariable=nombre_var,
            width=42,
            style=self._estilo_entry,
        ).grid(row=0, column=1, sticky="ew", pady=5)

        ttk.Label(form, text="Detalle de la empresa (opcional)").grid(
            row=1, column=0, sticky="nw", padx=(0, 10), pady=5
        )
        detalle = tk.Text(
            form,
            width=42,
            height=3,
            wrap="word",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_CUERPO,
        )
        detalle.grid(row=1, column=1, sticky="ew", pady=5)
        if proveedor is not None and proveedor.get("detalle_empresa"):
            detalle.insert("1.0", proveedor["detalle_empresa"])

        asesor_vars: dict[str, tk.StringVar] = {}
        if es_nuevo:
            grupo_asesor = ttk.LabelFrame(
                form,
                text="Primer asesor (obligatorio)",
                padding=10,
            )
            grupo_asesor.grid(
                row=2,
                column=0,
                columnspan=2,
                sticky="ew",
                pady=(10, 0),
            )
            for fila, (etiqueta, clave) in enumerate(
                (
                    ("Nombre *", "nombre"),
                    ("Teléfono *", "telefono"),
                    ("Cargo / zona", "cargo"),
                )
            ):
                variable = tk.StringVar()
                asesor_vars[clave] = variable
                ttk.Label(grupo_asesor, text=etiqueta).grid(
                    row=fila,
                    column=0,
                    sticky="w",
                    padx=(0, 10),
                    pady=4,
                )
                ttk.Entry(
                    grupo_asesor,
                    textvariable=variable,
                    width=36,
                    style=self._estilo_entry,
                ).grid(row=fila, column=1, sticky="ew", pady=4)

        def guardar() -> None:
            """Valida y guarda la empresa y, al crearla, su primer asesor."""
            nombre = nombre_var.get().strip()
            detalle_empresa = detalle.get("1.0", "end").strip()
            if not nombre:
                messagebox.showwarning(
                    "Datos incompletos",
                    "El nombre de la empresa es obligatorio.",
                    parent=ventana,
                )
                return
            try:
                if es_nuevo:
                    nombre_asesor = asesor_vars["nombre"].get().strip()
                    telefono_asesor = asesor_vars["telefono"].get().strip()
                    if not nombre_asesor or not telefono_asesor:
                        messagebox.showwarning(
                            "Datos incompletos",
                            "El nombre y el teléfono del primer asesor son obligatorios.",
                            parent=ventana,
                        )
                        return
                    creado = ProveedorController.crear(
                        nombre,
                        detalle_empresa,
                        nombre_asesor=nombre_asesor,
                        telefono_asesor=telefono_asesor,
                        cargo_o_zona_asesor=asesor_vars["cargo"].get(),
                    )
                    seleccion_id = (
                        str(creado["id"])
                        if isinstance(creado, dict) and "id" in creado
                        else None
                    )
                else:
                    if proveedor is None:
                        return
                    ProveedorController.editar(
                        proveedor["id"],
                        nombre=nombre,
                        detalle_empresa=detalle_empresa,
                        actualizar_detalle=True,
                    )
                    seleccion_id = str(proveedor["id"])
            except ValueError as exc:
                messagebox.showerror("Error de validación", str(exc), parent=ventana)
                return
            except Exception as exc:  # pragma: no cover
                messagebox.showerror(
                    "Error",
                    f"No se pudo guardar la empresa: {exc}",
                    parent=ventana,
                )
                return

            ventana.destroy()
            self.refresh_table(seleccionar_id=seleccion_id)
            messagebox.showinfo(
                "Proveedor guardado",
                "La empresa y sus datos se guardaron correctamente.",
            )

        acciones = ttk.Frame(form)
        acciones.grid(
            row=3 if es_nuevo else 2,
            column=0,
            columnspan=2,
            sticky="e",
            pady=(12, 0),
        )
        crear_boton(
            acciones,
            "Cancelar",
            ventana.destroy,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=5,
        ).pack(side="right", padx=(8, 0))
        crear_boton(
            acciones,
            "Guardar",
            guardar,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=5,
        ).pack(side="right")
        ventana.grab_set()

    def editar_proveedor(self) -> None:
        """Abre el formulario para editar la empresa seleccionada."""
        proveedor = self._proveedor_seleccionado()
        if proveedor is not None:
            self._abrir_editor_proveedor(proveedor)

    def eliminar_proveedor(self) -> None:
        """Confirma y elimina la empresa seleccionada."""
        proveedor = self._proveedor_seleccionado()
        if proveedor is None:
            return
        if not messagebox.askyesno(
            "Confirmar eliminación",
            f"¿Deseas eliminar la empresa {proveedor['nombre']}?",
        ):
            return
        try:
            if not ProveedorController.eliminar(proveedor["id"]):
                raise ValueError("La empresa ya no existe.")
        except Exception as exc:
            messagebox.showerror("Error", f"No se pudo eliminar la empresa: {exc}")
            return
        self.refresh_table()

    def refresh_table(self, seleccionar_id: str | None = None) -> None:
        """Repuebla la tabla de empresas con el filtro actual."""
        try:
            proveedores = ProveedorController.buscar(self.busqueda_var.get().strip())
        except Exception as exc:
            messagebox.showerror(
                "Error",
                f"No se pudieron cargar los proveedores: {exc}",
            )
            return

        self.tabla.delete(*self.tabla.get_children())
        for proveedor in proveedores:
            self.tabla.insert(
                "",
                "end",
                iid=str(proveedor["id"]),
                values=(proveedor["nombre"],),
            )

        if seleccionar_id and self.tabla.exists(seleccionar_id):
            self.tabla.selection_set(seleccionar_id)
            self._on_seleccion_empresa()
        elif self._panel_abierto:
            self._on_seleccion_empresa()
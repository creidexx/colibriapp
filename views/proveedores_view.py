"""Vista para gestionar proveedores y sus asesores comerciales."""

import tkinter as tk
from tkinter import messagebox, ttk

from controllers.proveedor_controller import ProveedorController
from views.theme import (
    COLORES,
    COLORES_MODULOS,
    FUENTE_CUERPO,
    FUENTE_ETIQUETA,
    FUENTE_SUBTITULO,
    estilo_campo_seccion,
)

from views.components import crear_boton, crear_encabezado_vista
from views.theme import COLORES, COLORES_MODULOS, estilo_campo_seccion


class ProveedoresView(tk.Frame):
    """Gestiona empresas proveedoras y despliega un panel lateral bajo demanda para detalle y asesores."""

    def __init__(self, parent: tk.Misc) -> None:
        """Construye la vista principal de proveedores y prepara el panel lateral oculto.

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
        self._proveedor_actual: dict | None = None
        self._asesores_actuales: list[dict] = []

        crear_encabezado_vista(
            self,
            titulo="Gestión de proveedores",
            subtitulo="Empresas proveedoras, detalle comercial y asesores asignados",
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
            ("Ver detalle / Asesores", self.ver_detalle_y_asesores),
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
        self.tabla.column("nombre", anchor="w", width=600)
        self.tabla.pack(fill="both", expand=True, padx=8, pady=8)
        self.tabla.bind("<<TreeviewSelect>>", self._on_seleccion_cambiada)
        self.tabla.bind("<Double-1>", lambda _event: self.ver_detalle_y_asesores())

        self._panel_derecho = tk.Frame(
            self._cuerpo,
            bg=COLORES["superficie"],
            highlightthickness=1,
            highlightbackground=COLORES["borde"],
            padx=14,
            pady=12,
            width=410,
        )
        self._construir_panel_derecho()

        self.refresh_table()

    def _construir_panel_derecho(self) -> None:
        """Crea el contenido del panel lateral derecho (detalle + subsección de asesores)."""
        cabecera = tk.Frame(self._panel_derecho, bg=COLORES["superficie"])
        cabecera.pack(fill="x")

        self._lbl_empresa_titulo = tk.Label(
            cabecera,
            text="Detalle y asesores",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_SUBTITULO,
            anchor="w",
        )
        self._lbl_empresa_titulo.pack(side="left", fill="x", expand=True)

        crear_boton(
            cabecera,
            "✕",
            self.ocultar_panel_lateral,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=6,
            pady=2,
        ).pack(side="right")

        tk.Label(
            self._panel_derecho,
            text="Descripción / detalle de la empresa",
            bg=COLORES["superficie"],
            fg=COLORES["texto_secundario"],
            font=FUENTE_ETIQUETA,
            anchor="w",
        ).pack(fill="x", pady=(10, 4))

        marco_detalle = tk.Frame(
            self._panel_derecho,
            bg=COLORES["fondo"],
            highlightthickness=1,
            highlightbackground=COLORES["borde"],
            padx=8,
            pady=6,
        )
        marco_detalle.pack(fill="x")

        self._lbl_detalle_empresa = tk.Label(
            marco_detalle,
            text="",
            bg=COLORES["fondo"],
            fg=COLORES["texto"],
            font=FUENTE_CUERPO,
            justify="left",
            anchor="nw",
            wraplength=360,
        )
        self._lbl_detalle_empresa.pack(fill="x")

        encabezado_asesores = tk.Frame(self._panel_derecho, bg=COLORES["superficie"])
        encabezado_asesores.pack(fill="x", pady=(14, 4))

        tk.Label(
            encabezado_asesores,
            text="Asesores asignados",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).pack(side="left")

        tk.Label(
            encabezado_asesores,
            text="(siempre debe quedar 1 activo)",
            bg=COLORES["superficie"],
            fg=COLORES["texto_secundario"],
            font=FUENTE_CUERPO,
        ).pack(side="left", padx=(6, 0))

        self.tabla_asesores = ttk.Treeview(
            self._panel_derecho,
            columns=("nombre", "telefono", "cargo", "estado"),
            show="headings",
            selectmode="browse",
            height=7,
        )
        self.tabla_asesores.heading("nombre", text="Asesor")
        self.tabla_asesores.heading("telefono", text="Teléfono")
        self.tabla_asesores.heading("cargo", text="Cargo / zona")
        self.tabla_asesores.heading("estado", text="Estado")
        self.tabla_asesores.column("nombre", width=115, anchor="w")
        self.tabla_asesores.column("telefono", width=95, anchor="w")
        self.tabla_asesores.column("cargo", width=110, anchor="w")
        self.tabla_asesores.column("estado", width=70, anchor="center")
        self.tabla_asesores.pack(fill="both", expand=True, pady=(0, 8))
        self.tabla_asesores.bind("<Double-1>", lambda _event: self._editar_asesor())

        fila_acciones_1 = tk.Frame(self._panel_derecho, bg=COLORES["superficie"])
        fila_acciones_1.pack(fill="x", pady=(0, 6))

        crear_boton(
            fila_acciones_1,
            "+ Nuevo asesor",
            self._nuevo_asesor,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=4,
        ).pack(side="left", padx=(0, 6))

        crear_boton(
            fila_acciones_1,
            "Editar asesor",
            self._editar_asesor,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=4,
        ).pack(side="left")

        fila_acciones_2 = tk.Frame(self._panel_derecho, bg=COLORES["superficie"])
        fila_acciones_2.pack(fill="x")

        crear_boton(
            fila_acciones_2,
            "Activar / desactivar",
            self._alternar_estado_asesor,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=4,
        ).pack(side="left", padx=(0, 6))

        crear_boton(
            fila_acciones_2,
            "Eliminar asesor",
            self._eliminar_asesor,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=4,
        ).pack(side="left")

    def ver_detalle_y_asesores(self) -> None:
        """Abre o actualiza el panel lateral derecho para la empresa seleccionada."""
        proveedor = self._proveedor_seleccionado()
        if proveedor is None:
            return
        self._mostrar_panel_lateral()
        self._cargar_panel_empresa(proveedor)

    def _mostrar_panel_lateral(self) -> None:
        """Muestra el panel lateral derecho junto a la tabla principal."""
        if not self._panel_abierto:
            self._cuerpo.columnconfigure(1, weight=1)
            self._panel_derecho.grid(row=0, column=1, sticky="nsew", padx=(12, 0))
            self._panel_abierto = True

    def ocultar_panel_lateral(self) -> None:
        """Oculta el panel lateral derecho y devuelve todo el ancho a la tabla."""
        if self._panel_abierto:
            self._panel_derecho.grid_remove()
            self._cuerpo.columnconfigure(1, weight=0)
            self._panel_abierto = False

    def _on_seleccion_cambiada(self, _event: object | None = None) -> None:
        """Si el panel lateral está abierto, sincroniza su contenido con la selección."""
        if not self._panel_abierto:
            return
        seleccion = self.tabla.selection()
        if not seleccion:
            self.ocultar_panel_lateral()
            return
        try:
            proveedor = ProveedorController.obtener(int(seleccion[0]))
        except Exception as exc:
            messagebox.showerror("Error", f"No se pudo cargar la empresa: {exc}")
            self.ocultar_panel_lateral()
            return
        self._cargar_panel_empresa(proveedor)

    def _cargar_panel_empresa(self, proveedor: dict | None) -> None:
        """Carga el detalle y la lista de asesores de la empresa en el panel lateral."""
        self._proveedor_actual = proveedor
        self.tabla_asesores.delete(*self.tabla_asesores.get_children())
        self._asesores_actuales = []

        if proveedor is None:
            self.ocultar_panel_lateral()
            return

        self._lbl_empresa_titulo.configure(text=proveedor["nombre"])
        detalle = (proveedor.get("detalle_empresa") or "").strip()
        self._lbl_detalle_empresa.configure(
            text=detalle if detalle else "No hay detalle registrado para esta empresa."
        )

        try:
            asesores = ProveedorController.listar_asesores(proveedor["id"])
        except Exception as exc:
            messagebox.showerror("Error", f"No se pudieron cargar los asesores: {exc}")
            return

        self._asesores_actuales = list(asesores)
        for asesor in self._asesores_actuales:
            self.tabla_asesores.insert(
                "",
                "end",
                iid=str(asesor["id"]),
                values=(
                    asesor["nombre"],
                    asesor["telefono"],
                    asesor.get("cargo_o_zona") or "",
                    "Activo" if asesor.get("activo") else "Inactivo",
                ),
            )

    def limpiar_busqueda(self) -> None:
        """Limpia el filtro y recarga la tabla."""
        self.busqueda_var.set("")
        self.refresh_table()

    def _proveedor_seleccionado(self) -> dict | None:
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

    def _asesor_seleccionado(self) -> dict | None:
        """Obtiene el asesor seleccionado en el panel lateral."""
        if self._proveedor_actual is None:
            messagebox.showwarning(
                "Sin empresa",
                "Selecciona primero una empresa proveedora.",
            )
            return None
        seleccion = self.tabla_asesores.selection()
        if not seleccion:
            messagebox.showwarning(
                "Sin selección",
                "Selecciona un asesor para continuar.",
            )
            return None
        asesor_id = int(seleccion[0])
        return next(
            (actual for actual in self._asesores_actuales if actual["id"] == asesor_id),
            None,
        )

    def nuevo_proveedor(self) -> None:
        """Abre el alta conjunta de empresa y su primer asesor."""
        self._abrir_editor_proveedor()

    def _abrir_editor_proveedor(self, proveedor: dict | None = None) -> None:
        """Abre el formulario de empresa y, al crearla, su primer asesor."""
        es_nuevo = proveedor is None
        ventana = tk.Toplevel(self)
        ventana.title("Nuevo proveedor" if es_nuevo else "Editar empresa")
        ventana.configure(bg=COLORES["fondo"])
        ventana.transient(self.winfo_toplevel())
        ventana.resizable(False, False)

        form = ttk.Frame(ventana, padding=16)
        form.pack(fill="both", expand=True)

        nombre_var = tk.StringVar(value=proveedor["nombre"] if proveedor else "")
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
        if proveedor and proveedor.get("detalle_empresa"):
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
                    ProveedorController.editar(
                        proveedor["id"],
                        nombre=nombre,
                        detalle_empresa=detalle_empresa,
                        actualizar_detalle=True,
                    )
                    seleccion_id = str(proveedor["id"])
            except ValueError as exc:
                messagebox.showerror(
                    "Error de validación",
                    str(exc),
                    parent=ventana,
                )
                return
            except Exception as exc:  # pragma: no cover
                messagebox.showerror(
                    "Error",
                    f"No se pudo guardar la empresa: {exc}",
                    parent=ventana,
                )
                return

            ventana.destroy()
            self.refresh_table(
                seleccionar_id=seleccion_id,
                mantener_panel=self._panel_abierto,
            )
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
        self.refresh_table(mantener_panel=self._panel_abierto)

    def _nuevo_asesor(self) -> None:
        """Abre el formulario para crear un asesor en la empresa actual."""
        if self._proveedor_actual is None:
            return
        self._abrir_editor_asesor(self._proveedor_actual)

    def _editar_asesor(self) -> None:
        """Abre el formulario para editar el asesor seleccionado."""
        if self._proveedor_actual is None:
            return
        asesor = self._asesor_seleccionado()
        if asesor is not None:
            self._abrir_editor_asesor(self._proveedor_actual, asesor=asesor)

    def _alternar_estado_asesor(self) -> None:
        """Activa o desactiva el asesor seleccionado."""
        if self._proveedor_actual is None:
            return
        asesor = self._asesor_seleccionado()
        if asesor is None:
            return
        try:
            ProveedorController.actualizar_asesor(
                asesor["id"],
                activo=not asesor.get("activo", True),
            )
            self._cargar_panel_empresa(self._proveedor_actual)
        except Exception as exc:
            messagebox.showerror("No se pudo cambiar el estado", str(exc))

    def _eliminar_asesor(self) -> None:
        """Confirma y elimina el asesor seleccionado de la empresa actual."""
        if self._proveedor_actual is None:
            return
        asesor = self._asesor_seleccionado()
        if asesor is None:
            return
        if not messagebox.askyesno(
            "Eliminar asesor",
            f"¿Eliminar a {asesor['nombre']} de {self._proveedor_actual['nombre']}?",
        ):
            return
        try:
            if not ProveedorController.eliminar_asesor(asesor["id"]):
                raise ValueError("El asesor ya no existe.")
            self._cargar_panel_empresa(self._proveedor_actual)
        except Exception as exc:
            messagebox.showerror("No se pudo eliminar el asesor", str(exc))

    def _abrir_editor_asesor(
        self,
        proveedor: dict,
        asesor: dict | None = None,
    ) -> None:
        """Abre el formulario modal para crear o editar un asesor de la empresa."""
        ventana = tk.Toplevel(self)
        ventana.title("Editar asesor" if asesor else "Nuevo asesor")
        ventana.configure(bg=COLORES["fondo"])
        ventana.transient(self.winfo_toplevel())
        ventana.resizable(False, False)

        form = ttk.Frame(ventana, padding=16)
        form.pack(fill="both", expand=True)

        ttk.Label(form, text="Empresa asignada").grid(
            row=0, column=0, sticky="w", padx=(0, 10), pady=5
        )
        ttk.Label(form, text=proveedor["nombre"]).grid(
            row=0, column=1, sticky="w", pady=5
        )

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
            """Valida y guarda los datos del asesor."""
            nombre = variables["nombre"].get().strip()
            telefono = variables["telefono"].get().strip()
            if not nombre or not telefono:
                messagebox.showwarning(
                    "Datos incompletos",
                    "El nombre y el teléfono del asesor son obligatorios.",
                    parent=ventana,
                )
                return
            try:
                if asesor:
                    ProveedorController.actualizar_asesor(
                        asesor["id"],
                        nombre=nombre,
                        telefono=telefono,
                        cargo_o_zona=variables["cargo_o_zona"].get(),
                        notas=notas.get("1.0", "end").strip(),
                    )
                else:
                    ProveedorController.crear_asesor(
                        proveedor["id"],
                        nombre,
                        telefono,
                        cargo_o_zona=variables["cargo_o_zona"].get(),
                        notas=notas.get("1.0", "end").strip(),
                    )
            except ValueError as exc:
                messagebox.showerror(
                    "Error de validación",
                    str(exc),
                    parent=ventana,
                )
                return
            except Exception as exc:  # pragma: no cover
                messagebox.showerror(
                    "Error",
                    f"No se pudo guardar el asesor: {exc}",
                    parent=ventana,
                )
                return

            ventana.destroy()
            self._cargar_panel_empresa(self._proveedor_actual)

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

    def refresh_table(
        self,
        seleccionar_id: str | None = None,
        mantener_panel: bool = False,
    ) -> None:
        """Repuebla la tabla de empresas y abre o oculta el panel según corresponda."""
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

        if mantener_panel and self.tabla.selection():
            self._mostrar_panel_lateral()
            self._on_seleccion_cambiada()
        elif not mantener_panel:
            self.ocultar_panel_lateral()
"""Vista para gestionar proveedores y sus asesores comerciales."""

import tkinter as tk
from tkinter import messagebox, ttk

from controllers.proveedor_controller import ProveedorController
from views.theme import (
    COLORES,
    COLORES_MODULOS,
    crear_boton,
    crear_encabezado_vista,
    estilo_campo_seccion,
)


class ProveedoresView(tk.Frame):
    """Gestiona empresas proveedoras, asesores y sus datos de contacto."""

    def __init__(self, parent: tk.Misc) -> None:
        """Construye la lista de proveedores y sus acciones.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
        super().__init__(parent, bg=COLORES["fondo"])
        self._color_seccion = COLORES_MODULOS["proveedores"]
        self._estilo_entry = estilo_campo_seccion(
            self, self._color_seccion, clase_base="TEntry", prefijo="Proveedores"
        )
        self._estilo_combo = estilo_campo_seccion(
            self, self._color_seccion, clase_base="TCombobox", prefijo="Proveedores"
        )
        color_seccion = COLORES_MODULOS["proveedores"]

        crear_encabezado_vista(
            self,
            titulo="Gestión de proveedores",
            subtitulo="Empresas proveedoras, catálogos y asesores comerciales",
            color_acento=color_seccion,
        )

        acciones = ttk.Frame(self)
        acciones.pack(fill="x", padx=24, pady=5)
        for idx, (texto, comando) in enumerate(
            (
                ("Nuevo proveedor", self.nuevo_proveedor),
                ("Editar empresa", self.editar_proveedor),
                ("Eliminar empresa", self.eliminar_proveedor),
                ("Ver detalle", self.ver_detalle),
            )
        ):
            crear_boton(
                acciones,
                texto,
                comando,
                variante="primario" if idx == 0 else "secundario",
                color_seccion=self._color_seccion,
                padx=10,
                pady=5,
            ).pack(
                side="left",
                padx=(0, 8),
            )

        gestion = ttk.Frame(self)
        gestion.pack(fill="x", padx=24, pady=5)
        crear_boton(
            gestion,
            "Asesores y asignaciones",
            self.ver_asesores,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=5,
        ).pack(side="left", padx=(0, 8))
        crear_boton(
            gestion,
            "Gestionar asesores",
            self.gestionar_asesores,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=5,
        ).pack(side="left")

        busqueda = ttk.Frame(self)
        busqueda.pack(fill="x", padx=24, pady=(8, 0))
        ttk.Label(busqueda, text="Buscar empresa:").pack(side="left")
        self.busqueda_var = tk.StringVar()
        self.busqueda_entry = ttk.Entry(
            busqueda,
            textvariable=self.busqueda_var,
            width=35,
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

        contenedor = ttk.Frame(self)
        contenedor.pack(fill="both", expand=True, padx=24, pady=(10, 20))
        self.tabla = ttk.Treeview(
            contenedor,
            columns=("nombre",),
            show="headings",
            selectmode="browse",
        )
        self.tabla.heading("nombre", text="Empresa proveedora")
        self.tabla.column("nombre", anchor="w", width=600)
        self.tabla.pack(fill="both", expand=True)
        self.tabla.bind("<Double-1>", lambda _event: self.editar_proveedor())
        self.refresh_table()

    def limpiar_busqueda(self) -> None:
        """Limpia el filtro y recarga la tabla."""
        self.busqueda_var.set("")
        self.refresh_table()

    def _proveedor_seleccionado(self):
        """Obtiene el proveedor seleccionado sin exponer su identificador."""
        seleccion = self.tabla.selection()
        if not seleccion:
            messagebox.showwarning(
                "Sin selección",
                "Selecciona una empresa para continuar.",
            )
            return None
        try:
            proveedor = ProveedorController.obtener(int(seleccion[0]))
        except Exception as exc:
            messagebox.showerror("Error", f"No se pudo cargar la empresa: {exc}")
            return None
        if proveedor is None:
            messagebox.showerror(
                "Empresa no encontrada",
                "Actualiza la lista e inténtalo de nuevo.",
            )
            self.refresh_table()
        return proveedor

    def nuevo_proveedor(self) -> None:
        """Abre el alta conjunta de empresa y su primer asesor."""
        self._abrir_editor_proveedor()

    def _abrir_editor_proveedor(self, proveedor=None) -> None:
        """Abre el formulario de empresa y, al crearla, su primer asesor."""
        color_seccion = COLORES_MODULOS["proveedores"]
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
        ).grid(
            row=0, column=1, sticky="ew", pady=5
        )
        ttk.Label(form, text="Detalle de la empresa (opcional)").grid(
            row=1, column=0, sticky="nw", padx=(0, 10), pady=5
        )
        detalle = tk.Text(form, width=42, height=3, wrap="word")
        detalle.grid(row=1, column=1, sticky="ew", pady=5)
        if proveedor and proveedor["detalle_empresa"]:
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
                    ProveedorController.crear(
                        nombre,
                        detalle_empresa,
                        nombre_asesor=nombre_asesor,
                        telefono_asesor=telefono_asesor,
                        cargo_o_zona_asesor=asesor_vars["cargo"].get(),
                    )
                else:
                    ProveedorController.editar(
                        proveedor["id"],
                        nombre=nombre,
                        detalle_empresa=detalle_empresa,
                        actualizar_detalle=True,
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
                    f"No se pudo guardar la empresa: {exc}",
                    parent=ventana,
                )
                return
            ventana.destroy()
            self.refresh_table()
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
        ).pack(
            side="right",
            padx=(8, 0),
        )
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

    def ver_detalle(self) -> None:
        """Muestra el detalle opcional de la empresa seleccionada."""
        proveedor = self._proveedor_seleccionado()
        if proveedor is None:
            return
        detalle = proveedor["detalle_empresa"] or "No hay detalle registrado."
        messagebox.showinfo(
            f"Detalle de {proveedor['nombre']}",
            detalle,
        )

    def ver_asesores(self) -> None:
        """Muestra asesores asociados y permite activar o desactivar."""
        proveedor = self._proveedor_seleccionado()
        if proveedor is None:
            return

        color_seccion = COLORES_MODULOS["proveedores"]
        ventana = tk.Toplevel(self)
        ventana.title(f"Asesores de {proveedor['nombre']}")
        ventana.configure(bg=COLORES["fondo"])
        ventana.transient(self.winfo_toplevel())
        ventana.geometry("700x380")
        ttk.Label(
            ventana,
            text="Activa o desactiva asesores; siempre debe quedar uno activo.",
        ).pack(anchor="w", padx=12, pady=(12, 0))
        tabla = ttk.Treeview(
            ventana,
            columns=("nombre", "telefono", "cargo", "activo"),
            show="headings",
            selectmode="browse",
        )
        for columna, titulo in (
            ("nombre", "Asesor"),
            ("telefono", "Teléfono"),
            ("cargo", "Cargo / zona"),
            ("activo", "Estado"),
        ):
            tabla.heading(columna, text=titulo)
        tabla.column("nombre", width=180)
        tabla.column("telefono", width=130)
        tabla.column("cargo", width=220)
        tabla.column("activo", width=90, anchor="center")
        tabla.pack(fill="both", expand=True, padx=12, pady=12)
        asesores: list[dict] = []

        def cargar() -> None:
            """Recarga los asesores de la empresa seleccionada."""
            try:
                asesores[:] = ProveedorController.listar_asesores(proveedor["id"])
            except Exception as exc:
                messagebox.showerror(
                    "Error",
                    f"No se pudieron cargar los asesores: {exc}",
                    parent=ventana,
                )
                return
            tabla.delete(*tabla.get_children())
            for asesor in asesores:
                tabla.insert(
                    "",
                    "end",
                    iid=str(asesor["id"]),
                    values=(
                        asesor["nombre"],
                        asesor["telefono"],
                        asesor["cargo_o_zona"] or "",
                        "Activo" if asesor["activo"] else "Inactivo",
                    ),
                )

        def alternar() -> None:
            """Invierte el estado activo del asesor seleccionado."""
            seleccion = tabla.selection()
            if not seleccion:
                messagebox.showwarning(
                    "Sin selección",
                    "Selecciona un asesor para continuar.",
                    parent=ventana,
                )
                return
            asesor_id = int(seleccion[0])
            asesor = next(
                (actual for actual in asesores if actual["id"] == asesor_id),
                None,
            )
            if asesor is None:
                messagebox.showerror(
                    "Asesor no encontrado",
                    "Actualiza la lista e inténtalo de nuevo.",
                    parent=ventana,
                )
                cargar()
                return
            try:
                ProveedorController.actualizar_asesor(
                    asesor_id,
                    activo=not asesor["activo"],
                )
                cargar()
            except Exception as exc:
                messagebox.showerror(
                    "No se pudo cambiar el estado",
                    str(exc),
                    parent=ventana,
                )

        acciones = ttk.Frame(ventana)
        acciones.pack(fill="x", padx=12, pady=(0, 12))
        crear_boton(
            acciones,
            "Activar / desactivar",
            alternar,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=4,
        ).pack(side="left")
        crear_boton(
            acciones,
            "Actualizar lista",
            cargar,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=4,
        ).pack(side="left", padx=8)
        cargar()

    def gestionar_asesores(self) -> None:
        """Abre la administración global para crear, editar o eliminar asesores."""
        try:
            proveedores = ProveedorController.listar()
        except Exception as exc:
            messagebox.showerror("Error", f"No se pudieron cargar empresas: {exc}")
            return
        if not proveedores:
            messagebox.showwarning(
                "No hay empresas",
                "Crea primero un proveedor para poder asignarle asesores.",
            )
            return

        color_seccion = COLORES_MODULOS["proveedores"]
        ventana = tk.Toplevel(self)
        ventana.title("Gestión de asesores")
        ventana.configure(bg=COLORES["fondo"])
        ventana.transient(self.winfo_toplevel())
        ventana.geometry("760x480")

        filtro = ttk.Frame(ventana)
        filtro.pack(fill="x", padx=12, pady=12)
        ttk.Label(filtro, text="Empresa:").pack(side="left")
        selector = ttk.Combobox(
            filtro,
            state="readonly",
            width=38,
            values=("Todas", *(proveedor["nombre"] for proveedor in proveedores)),
            style=self._estilo_combo,
        )
        selector.current(0)
        selector.pack(side="left", padx=8)

        tabla = ttk.Treeview(
            ventana,
            columns=("nombre", "empresa", "telefono", "cargo", "activo"),
            show="headings",
            selectmode="browse",
        )
        for columna, titulo in (
            ("nombre", "Asesor"),
            ("empresa", "Empresa"),
            ("telefono", "Teléfono"),
            ("cargo", "Cargo / zona"),
            ("activo", "Estado"),
        ):
            tabla.heading(columna, text=titulo)
        tabla.column("nombre", width=150)
        tabla.column("empresa", width=160)
        tabla.column("telefono", width=105)
        tabla.column("cargo", width=150)
        tabla.column("activo", width=75, anchor="center")
        tabla.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        asesores: list[dict] = []

        def proveedor_filtrado():
            """Devuelve el proveedor seleccionado o None para todas las empresas."""
            indice = selector.current()
            if indice <= 0:
                return None
            return proveedores[indice - 1]

        def cargar() -> None:
            """Actualiza la lista de asesores según el filtro de empresa."""
            try:
                proveedor = proveedor_filtrado()
                if proveedor is None:
                    asesores[:] = ProveedorController.listar_todos_asesores()
                else:
                    asesores[:] = ProveedorController.listar_asesores(proveedor["id"])
            except Exception as exc:
                messagebox.showerror(
                    "Error",
                    f"No se pudieron cargar los asesores: {exc}",
                    parent=ventana,
                )
                return
            tabla.delete(*tabla.get_children())
            for asesor in asesores:
                tabla.insert(
                    "",
                    "end",
                    iid=str(asesor["id"]),
                    values=(
                        asesor["nombre"],
                        asesor["nombre_proveedor"],
                        asesor["telefono"],
                        asesor["cargo_o_zona"] or "",
                        "Activo" if asesor["activo"] else "Inactivo",
                    ),
                )

        def seleccionado():
            """Obtiene el asesor seleccionado o informa que falta selección."""
            seleccion = tabla.selection()
            if not seleccion:
                messagebox.showwarning(
                    "Sin selección",
                    "Selecciona un asesor para continuar.",
                    parent=ventana,
                )
                return None
            asesor_id = int(seleccion[0])
            return next(
                (asesor for asesor in asesores if asesor["id"] == asesor_id),
                None,
            )

        def crear() -> None:
            """Abre el formulario para registrar un asesor nuevo."""
            self._abrir_editor_asesor(
                ventana,
                proveedores,
                proveedor_inicial=proveedor_filtrado(),
                al_guardar=cargar,
            )

        def editar() -> None:
            """Abre el formulario del asesor seleccionado."""
            asesor = seleccionado()
            if asesor is not None:
                self._abrir_editor_asesor(
                    ventana,
                    proveedores,
                    asesor=asesor,
                    al_guardar=cargar,
                )

        def eliminar() -> None:
            """Confirma y elimina el asesor seleccionado."""
            asesor = seleccionado()
            if asesor is None:
                return
            if not messagebox.askyesno(
                "Eliminar asesor",
                f"¿Eliminar a {asesor['nombre']} de {asesor['nombre_proveedor']}?",
                parent=ventana,
            ):
                return
            try:
                if not ProveedorController.eliminar_asesor(asesor["id"]):
                    raise ValueError("El asesor ya no existe.")
                cargar()
            except Exception as exc:
                messagebox.showerror(
                    "No se pudo eliminar el asesor",
                    str(exc),
                    parent=ventana,
                )

        selector.bind("<<ComboboxSelected>>", lambda _event: cargar())
        acciones = ttk.Frame(ventana)
        acciones.pack(fill="x", padx=12, pady=(0, 12))
        crear_boton(
            acciones,
            "Nuevo asesor",
            crear,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=4,
        ).pack(
            side="left",
            padx=(0, 8),
        )
        crear_boton(
            acciones,
            "Editar asesor",
            editar,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=4,
        ).pack(
            side="left",
            padx=(0, 8),
        )
        crear_boton(
            acciones,
            "Eliminar asesor",
            eliminar,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=4,
        ).pack(
            side="left",
            padx=(0, 8),
        )
        crear_boton(
            acciones,
            "Actualizar",
            cargar,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=4,
        ).pack(side="left")
        cargar()

    def _abrir_editor_asesor(
        self,
        parent: tk.Misc,
        proveedores: list[dict],
        asesor: dict | None = None,
        proveedor_inicial: dict | None = None,
        al_guardar=None,
    ) -> None:
        """Abre un formulario para crear o editar un asesor comercial."""
        color_seccion = COLORES_MODULOS["proveedores"]
        ventana = tk.Toplevel(parent)
        ventana.title("Editar asesor" if asesor else "Nuevo asesor")
        ventana.configure(bg=COLORES["fondo"])
        ventana.transient(parent.winfo_toplevel())

        form = ttk.Frame(ventana, padding=16)
        form.pack(fill="both", expand=True)

        fila = 0
        if asesor:
            ttk.Label(form, text="Empresa asignada").grid(
                row=fila,
                column=0,
                sticky="w",
                padx=(0, 10),
                pady=5,
            )
            ttk.Label(form, text=asesor["nombre_proveedor"]).grid(
                row=fila,
                column=1,
                sticky="w",
                pady=5,
            )
            fila += 1
        else:
            ttk.Label(form, text="Asignar a empresa *").grid(
                row=fila,
                column=0,
                sticky="w",
                padx=(0, 10),
                pady=5,
            )
            selector = ttk.Combobox(
                form,
                state="readonly",
                width=36,
                values=tuple(proveedor["nombre"] for proveedor in proveedores),
                style=self._estilo_combo,
            )
            selector.grid(row=fila, column=1, sticky="ew", pady=5)
            if proveedor_inicial in proveedores:
                selector.current(proveedores.index(proveedor_inicial))
            elif proveedores:
                selector.current(0)
            fila += 1

        valores = asesor or {}
        campos = (
            ("Nombre *", "nombre"),
            ("Teléfono *", "telefono"),
            ("Cargo / zona", "cargo_o_zona"),
        )
        variables: dict[str, tk.StringVar] = {}
        for etiqueta, clave in campos:
            variable = tk.StringVar(value=valores.get(clave, "") or "")
            variables[clave] = variable
            ttk.Label(form, text=etiqueta).grid(
                row=fila,
                column=0,
                sticky="w",
                padx=(0, 10),
                pady=5,
            )
            ttk.Entry(
                form,
                textvariable=variable,
                width=38,
                style=self._estilo_entry,
            ).grid(
                row=fila,
                column=1,
                sticky="ew",
                pady=5,
            )
            fila += 1

        ttk.Label(form, text="Notas").grid(
            row=fila,
            column=0,
            sticky="nw",
            padx=(0, 10),
            pady=5,
        )
        notas = tk.Text(form, width=38, height=4, wrap="word")
        notas.grid(row=fila, column=1, sticky="ew", pady=5)
        notas.insert("1.0", valores.get("notas", "") or "")
        fila += 1

        def guardar() -> None:
            """Valida y guarda los datos del asesor y su empresa."""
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
                    indice = selector.current()
                    if indice < 0:
                        messagebox.showwarning(
                            "Empresa requerida",
                            "Selecciona la empresa a la que pertenece el asesor.",
                            parent=ventana,
                        )
                        return
                    ProveedorController.crear_asesor(
                        proveedores[indice]["id"],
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
            if al_guardar is not None:
                al_guardar()

        acciones = ttk.Frame(form)
        acciones.grid(
            row=fila,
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
        ).pack(
            side="right",
            padx=(8, 0),
        )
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

    def refresh_table(self) -> None:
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
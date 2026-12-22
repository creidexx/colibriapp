"""Vista para gestionar proveedores y sus asesores comerciales."""

import tkinter as tk
from tkinter import messagebox, ttk

from controllers.proveedor_controller import ProveedorController


class ProveedoresView(tk.Frame):
    """Gestiona empresas proveedoras, asesores y sus datos de contacto."""

    def __init__(self, parent):
        """Construye el formulario, las acciones y la tabla de proveedores.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
        super().__init__(parent, bg="white")
        self.controller = ProveedorController()

        tk.Label(
            self,
            text="Gestión de proveedores",
            font=("Arial", 18, "bold"),
        ).pack(pady=(20, 10))

        form = tk.LabelFrame(
            self,
            text="Datos de la empresa",
            bg="white",
            padx=12,
            pady=8,
        )
        form.pack(fill="x", padx=20, pady=(0, 10))
        tk.Label(form, text="Nombre de la empresa *", bg="white").grid(
            row=0, column=0, sticky="w", padx=(0, 10), pady=5
        )
        self.nombre_var = tk.StringVar()
        tk.Entry(form, textvariable=self.nombre_var, width=45).grid(
            row=0, column=1, sticky="w", pady=5
        )
        tk.Label(form, text="Detalle de lo que hace la empresa", bg="white").grid(
            row=1, column=0, sticky="nw", padx=(0, 10), pady=5
        )
        self.detalle_text = tk.Text(form, width=45, height=3, wrap="word")
        self.detalle_text.grid(row=1, column=1, sticky="w", pady=5)

        botones = tk.Frame(self, bg="white")
        botones.pack(fill="x", padx=20, pady=5)
        ttk.Button(
            botones,
            text="Insertar proveedor",
            command=self.insertar_proveedor,
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            botones,
            text="Limpiar",
            command=self.limpiar_formulario,
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            botones,
            text="Editar seleccionado",
            command=self.editar_proveedor,
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            botones,
            text="Eliminar seleccionado",
            command=self.eliminar_proveedor,
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            botones,
            text="+ Agregar asesor",
            command=self.agregar_asesor,
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            botones,
            text="Ver / Editar asesores",
            command=self.ver_asesores,
        ).pack(side="left")

        busqueda = tk.Frame(self, bg="white")
        busqueda.pack(fill="x", padx=20, pady=(5, 0))
        tk.Label(
            busqueda,
            text="Buscar proveedor (ID, nombre o detalle):",
            bg="white",
        ).pack(side="left")
        self.busqueda_var = tk.StringVar()
        self.busqueda_entry = tk.Entry(
            busqueda,
            textvariable=self.busqueda_var,
            width=30,
        )
        self.busqueda_entry.pack(side="left", padx=8)
        self.busqueda_entry.bind("<Return>", lambda _event: self.refresh_table())
        ttk.Button(
            busqueda,
            text="Buscar",
            command=self.refresh_table,
        ).pack(side="left", padx=4)
        ttk.Button(
            busqueda,
            text="Limpiar",
            command=self.limpiar_busqueda,
        ).pack(side="left", padx=4)

        tabla_contenedor = tk.Frame(self, bg="white")
        tabla_contenedor.pack(fill="both", expand=True, padx=20, pady=(10, 20))
        self.tabla = ttk.Treeview(
            tabla_contenedor,
            columns=("id", "nombre", "detalle"),
            show="headings",
        )
        self.tabla.heading("id", text="ID")
        self.tabla.heading("nombre", text="Empresa")
        self.tabla.heading("detalle", text="Detalle")
        self.tabla.column("id", width=60, anchor="center")
        self.tabla.column("nombre", width=220)
        self.tabla.column("detalle", width=500)
        self.tabla.pack(fill="both", expand=True)
        self.tabla.bind("<Double-1>", lambda _event: self.editar_proveedor())
        self.refresh_table()

    def limpiar_formulario(self):
        """Vacía los campos de nombre y detalle de empresa."""
        self.nombre_var.set("")
        self.detalle_text.delete("1.0", "end")

    def limpiar_busqueda(self):
        """Limpia el filtro y recarga la tabla."""
        self.busqueda_var.set("")
        self.refresh_table()

    def insertar_proveedor(self):
        """Valida el nombre y crea un proveedor desde el formulario."""
        nombre = self.nombre_var.get().strip()
        detalle = self.detalle_text.get("1.0", "end").strip()
        if not nombre:
            messagebox.showwarning(
                "Datos incompletos",
                "El nombre de la empresa es obligatorio.",
            )
            return
        try:
            self.controller.crear(nombre, detalle)
            self.refresh_table()
            self.limpiar_formulario()
            messagebox.showinfo(
                "Proveedor insertado",
                "Proveedor creado correctamente.",
            )
        except ValueError as exc:
            messagebox.showerror("Error de validación", str(exc))
        except Exception as exc:  # pragma: no cover
            messagebox.showerror("Error", f"No se pudo insertar el proveedor: {exc}")

    def _proveedor_seleccionado(self):
        """Resuelve el proveedor resaltado en la tabla.

        Returns:
            Diccionario del proveedor o ``None`` cuando no hay una selección
            válida; muestra un aviso o error en esos casos.
        """
        seleccion = self.tabla.selection()
        if not seleccion:
            messagebox.showwarning(
                "Sin selección",
                "Selecciona un proveedor para continuar.",
            )
            return None
        proveedor_id = int(self.tabla.item(seleccion[0], "values")[0])
        proveedor = self.controller.obtener(proveedor_id)
        if proveedor is None:
            messagebox.showerror(
                "Proveedor no encontrado",
                "Actualiza la lista e inténtalo de nuevo.",
            )
            self.refresh_table()
        return proveedor

    def editar_proveedor(self):
        """Abre un formulario modal para actualizar el proveedor seleccionado."""
        proveedor = self._proveedor_seleccionado()
        if proveedor is None:
            return

        ventana = tk.Toplevel(self)
        ventana.title("Editar proveedor")
        ventana.transient(self.winfo_toplevel())
        ventana.resizable(False, False)
        ventana.grab_set()
        form = tk.Frame(ventana, padx=18, pady=16)
        form.pack(fill="both", expand=True)
        nombre_var = tk.StringVar(value=proveedor["nombre"])
        tk.Label(form, text="Nombre de la empresa *").grid(
            row=0, column=0, sticky="w", pady=5, padx=(0, 10)
        )
        tk.Entry(form, textvariable=nombre_var, width=40).grid(
            row=0, column=1, pady=5
        )
        tk.Label(form, text="Detalle de la empresa").grid(
            row=1, column=0, sticky="nw", pady=5, padx=(0, 10)
        )
        detalle_text = tk.Text(form, width=40, height=4, wrap="word")
        detalle_text.grid(row=1, column=1, pady=5)
        detalle_text.insert("1.0", proveedor["detalle_empresa"])

        def guardar():
            """Envía los cambios del proveedor y cierra el diálogo si se guardan."""
            try:
                actualizado = self.controller.editar(
                    proveedor["id"],
                    nombre=nombre_var.get(),
                    detalle_empresa=detalle_text.get("1.0", "end").strip(),
                    actualizar_detalle=True,
                )
                if actualizado is None:
                    raise ValueError("El proveedor ya no existe.")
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
                    f"No se pudo actualizar el proveedor: {exc}",
                    parent=ventana,
                )
                return
            ventana.destroy()
            self.refresh_table()
            messagebox.showinfo(
                "Proveedor actualizado",
                "Proveedor actualizado correctamente.",
            )

        acciones = tk.Frame(form)
        acciones.grid(row=2, column=0, columnspan=2, sticky="e", pady=(12, 0))
        ttk.Button(acciones, text="Cancelar", command=ventana.destroy).pack(
            side="right", padx=(8, 0)
        )
        ttk.Button(acciones, text="Guardar cambios", command=guardar).pack(
            side="right"
        )

    def eliminar_proveedor(self):
        """Solicita confirmación y elimina el proveedor seleccionado."""
        proveedor = self._proveedor_seleccionado()
        if proveedor is None:
            return
        confirmacion = messagebox.askyesno(
            "Confirmar eliminación",
            f"¿Deseas eliminar la empresa {proveedor['nombre']}?",
        )
        if not confirmacion:
            return
        try:
            self.controller.eliminar(proveedor["id"])
            self.refresh_table()
            self.limpiar_formulario()
            messagebox.showinfo(
                "Proveedor eliminado",
                "Proveedor eliminado correctamente.",
            )
        except Exception as exc:  # pragma: no cover
            messagebox.showerror("Error", f"No se pudo eliminar el proveedor: {exc}")

    def agregar_asesor(self):
        """Abre el editor para agregar un asesor al proveedor seleccionado."""
        proveedor = self._proveedor_seleccionado()
        if proveedor is not None:
            self._abrir_editor_asesor(proveedor)

    def ver_asesores(self):
        """Abre la lista de asesores del proveedor y sus acciones de edición."""
        proveedor = self._proveedor_seleccionado()
        if proveedor is None:
            return

        ventana = tk.Toplevel(self)
        ventana.title(f"Asesores de {proveedor['nombre']}")
        ventana.transient(self.winfo_toplevel())
        ventana.geometry("760x360")
        self.asesores = []
        self.asesores_tabla = ttk.Treeview(
            ventana,
            columns=("id", "nombre", "telefono", "cargo", "activo"),
            show="headings",
        )
        for columna, titulo in (
            ("id", "ID"),
            ("nombre", "Nombre"),
            ("telefono", "Teléfono"),
            ("cargo", "Cargo / Zona"),
            ("activo", "Activo"),
        ):
            self.asesores_tabla.heading(columna, text=titulo)
        self.asesores_tabla.column("id", width=55, anchor="center")
        self.asesores_tabla.column("nombre", width=180)
        self.asesores_tabla.column("telefono", width=130)
        self.asesores_tabla.column("cargo", width=220)
        self.asesores_tabla.column("activo", width=70, anchor="center")
        self.asesores_tabla.pack(fill="both", expand=True, padx=12, pady=12)
        self.asesores_tabla.bind(
            "<Double-1>",
            lambda _event: self._editar_asesor_seleccionado(
                proveedor,
                ventana,
            ),
        )

        acciones = ttk.Frame(ventana)
        acciones.pack(fill="x", padx=12, pady=(0, 12))
        ttk.Button(
            acciones,
            text="+ Agregar asesor",
            command=lambda: self._abrir_editor_asesor(
                proveedor,
                al_guardar=lambda: self._cargar_asesores(proveedor["id"]),
            ),
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            acciones,
            text="Editar seleccionado",
            command=lambda: self._editar_asesor_seleccionado(proveedor, ventana),
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            acciones,
            text="Activar / Desactivar",
            command=lambda: self._alternar_asesor(proveedor["id"]),
        ).pack(side="left")
        ttk.Button(
            acciones,
            text="Eliminar asesor",
            command=lambda: self._eliminar_asesor_seleccionado(proveedor["id"]),
        ).pack(side="left", padx=(8, 0))
        self._cargar_asesores(proveedor["id"])

    def _cargar_asesores(self, id_proveedor):
        """Recarga las filas de asesores si su tabla sigue disponible.

        Args:
            id_proveedor: Identificador del proveedor cuyos asesores se listan.
        """
        if not hasattr(self, "asesores_tabla") or not self.asesores_tabla.winfo_exists():
            return
        self.asesores = self.controller.listar_asesores(id_proveedor)
        for item in self.asesores_tabla.get_children():
            self.asesores_tabla.delete(item)
        for asesor in self.asesores:
            self.asesores_tabla.insert(
                "",
                "end",
                values=(
                    asesor["id"],
                    asesor["nombre"],
                    asesor["telefono"],
                    asesor["cargo_o_zona"],
                    "Sí" if asesor["activo"] else "No",
                ),
            )

    def _asesor_seleccionado(self):
        """Busca el asesor seleccionado dentro de los datos cargados.

        Returns:
            Diccionario del asesor o ``None`` si no hay una fila seleccionada.
        """
        if not hasattr(self, "asesores_tabla"):
            return None
        seleccion = self.asesores_tabla.selection()
        if not seleccion:
            messagebox.showwarning(
                "Sin selección",
                "Selecciona un asesor para continuar.",
            )
            return None
        asesor_id = int(self.asesores_tabla.item(seleccion[0], "values")[0])
        return next(
            (asesor for asesor in self.asesores if asesor["id"] == asesor_id),
            None,
        )

    def _editar_asesor_seleccionado(self, proveedor, ventana):
        """Abre el editor para el asesor seleccionado.

        Args:
            proveedor: Diccionario del proveedor asociado.
            ventana: Ventana que contiene la lista de asesores.
        """
        asesor = self._asesor_seleccionado()
        if asesor is not None:
            self._abrir_editor_asesor(
                proveedor,
                asesor=asesor,
                al_guardar=lambda: self._cargar_asesores(proveedor["id"]),
            )

    def _alternar_asesor(self, id_proveedor):
        """Invierte el estado activo del asesor seleccionado y recarga la lista.

        Args:
            id_proveedor: Identificador del proveedor de la lista actual.
        """
        asesor = self._asesor_seleccionado()
        if asesor is None:
            return
        try:
            self.controller.actualizar_asesor(
                asesor["id"],
                activo=not asesor["activo"],
            )
            self._cargar_asesores(id_proveedor)
        except Exception as exc:  # pragma: no cover
            messagebox.showerror("Error", f"No se pudo actualizar el asesor: {exc}")

    def _eliminar_asesor_seleccionado(self, id_proveedor):
        """Confirma y elimina el asesor seleccionado.

        Args:
            id_proveedor: Identificador del proveedor de la lista actual.
        """
        asesor = self._asesor_seleccionado()
        if asesor is None:
            return
        confirmado = messagebox.askyesno(
            "Eliminar asesor",
            f"¿Eliminar a {asesor['nombre']} de este proveedor?",
        )
        if not confirmado:
            return
        try:
            if not self.controller.eliminar_asesor(asesor["id"]):
                raise ValueError("El asesor ya no existe.")
            self._cargar_asesores(id_proveedor)
        except Exception as exc:  # pragma: no cover
            messagebox.showerror("Error", f"No se pudo eliminar el asesor: {exc}")

    def _abrir_editor_asesor(self, proveedor, asesor=None, al_guardar=None):
        """Abre el formulario modal para crear o actualizar un asesor.

        Args:
            proveedor: Diccionario del proveedor al que pertenece el asesor.
            asesor: Datos del asesor existente; ``None`` inicia un alta.
            al_guardar: Función opcional invocada tras guardar correctamente.
        """
        ventana = tk.Toplevel(self)
        ventana.title("Editar asesor" if asesor else "Agregar asesor")
        ventana.transient(self.winfo_toplevel())
        ventana.resizable(False, False)
        ventana.grab_set()
        form = tk.Frame(ventana, padx=18, pady=16)
        form.pack(fill="both", expand=True)

        valores = asesor or {}
        nombre_var = tk.StringVar(value=valores.get("nombre", ""))
        telefono_var = tk.StringVar(value=valores.get("telefono", ""))
        cargo_var = tk.StringVar(value=valores.get("cargo_o_zona", ""))
        activo_var = tk.BooleanVar(value=valores.get("activo", True))
        campos = (
            ("Nombre *", nombre_var),
            ("Teléfono *", telefono_var),
            ("Cargo / Zona", cargo_var),
        )
        for fila, (etiqueta, variable) in enumerate(campos):
            tk.Label(form, text=etiqueta).grid(
                row=fila, column=0, sticky="w", pady=5, padx=(0, 10)
            )
            tk.Entry(form, textvariable=variable, width=38).grid(
                row=fila, column=1, pady=5
            )

        tk.Label(form, text="Notas").grid(
            row=3, column=0, sticky="nw", pady=5, padx=(0, 10)
        )
        notas_text = tk.Text(form, width=38, height=4, wrap="word")
        notas_text.grid(row=3, column=1, pady=5)
        notas_text.insert("1.0", valores.get("notas", ""))
        if asesor:
            ttk.Checkbutton(
                form,
                text="Activo",
                variable=activo_var,
            ).grid(row=4, column=1, sticky="w", pady=5)

        def guardar():
            """Valida y registra o actualiza el asesor del proveedor."""
            nombre = nombre_var.get().strip()
            telefono = telefono_var.get().strip()
            if not nombre or not telefono:
                messagebox.showwarning(
                    "Datos incompletos",
                    "El nombre y el teléfono del asesor son obligatorios.",
                    parent=ventana,
                )
                return
            try:
                if asesor:
                    resultado = self.controller.actualizar_asesor(
                        asesor["id"],
                        nombre=nombre,
                        telefono=telefono,
                        cargo_o_zona=cargo_var.get(),
                        notas=notas_text.get("1.0", "end").strip(),
                        activo=activo_var.get(),
                    )
                else:
                    resultado = self.controller.crear_asesor(
                        proveedor["id"],
                        nombre,
                        telefono,
                        cargo_o_zona=cargo_var.get(),
                        notas=notas_text.get("1.0", "end").strip(),
                    )
                if resultado is None:
                    raise ValueError("El asesor ya no existe.")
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
            if al_guardar:
                al_guardar()

        acciones = tk.Frame(form)
        acciones.grid(row=5, column=0, columnspan=2, sticky="e", pady=(12, 0))
        ttk.Button(acciones, text="Cancelar", command=ventana.destroy).pack(
            side="right", padx=(8, 0)
        )
        ttk.Button(acciones, text="Guardar", command=guardar).pack(side="right")

    def refresh_table(self):
        """Repuebla la tabla de proveedores con el filtro actual."""
        for row in self.tabla.get_children():
            self.tabla.delete(row)
        termino = self.busqueda_var.get().strip().casefold()
        for proveedor in self.controller.buscar(termino):
            self.tabla.insert(
                "",
                "end",
                values=(
                    proveedor["id"],
                    proveedor["nombre"],
                    proveedor["detalle_empresa"],
                ),
            )

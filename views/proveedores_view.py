"""Vista para gestionar proveedores y sus asesores comerciales."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any

from controllers.proveedor_controller import ProveedorController
from views.components import (
    AccionBoton,
    crear_barra_busqueda,
    crear_boton,
    crear_campo_entrada,
    crear_encabezado_vista,
    crear_etiqueta,
    crear_fila_acciones,
    crear_tabla_datos,
    crear_ventana_modal,
    insertar_filas_alternadas,
    obtener_iid_seleccionado,
)
from views.theme import COLORES, COLORES_MODULOS, FUENTE_CUERPO, FUENTE_SUBTITULO
from views.ui_helpers import (
    buscar_por_id,
    ejecutar_accion,
    parsear_entero,
    requerir_id_seleccionado,
)


class ProveedoresView(tk.Frame):
    """Gestiona empresas proveedoras y despliega un panel lateral bajo demanda."""

    _PREFIJO_ESTILO = "Proveedores"

    def __init__(self, parent: tk.Misc) -> None:
        """Construye la vista principal de proveedores y prepara el panel lateral oculto.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
        super().__init__(parent, bg=COLORES["fondo"])
        self._color_seccion = COLORES_MODULOS["proveedores"]
        self._panel_abierto = False
        self._proveedor_actual: dict[str, Any] | None = None
        self._asesores_actuales: list[dict[str, Any]] = []

        crear_encabezado_vista(
            self,
            titulo="Gestión de proveedores",
            subtitulo="Empresas proveedoras, detalle comercial y asesores asignados",
            color_acento=self._color_seccion,
            etiqueta_seccion="Proveedores",
        )

        acciones: list[AccionBoton] = [
            ("Nuevo proveedor", self.nuevo_proveedor, "primario", "left"),
            ("Editar empresa", self.editar_proveedor, "secundario", "left"),
            ("Eliminar empresa", self.eliminar_proveedor, "secundario", "left"),
            (
                "Ver detalle / Asesores",
                self.ver_detalle_y_asesores,
                "secundario",
                "left",
            ),
        ]
        crear_fila_acciones(
            self,
            acciones=acciones,
            color_seccion=self._color_seccion,
            padx=24,
            pady=(2, 6),
            separacion=8,
        )

        _, self.busqueda_var, self.busqueda_entry = crear_barra_busqueda(
            self,
            etiqueta="Buscar empresa:",
            al_buscar=self.refresh_table,
            al_limpiar=self.limpiar_busqueda,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho_entrada=36,
            padx=24,
            pady=(0, 10),
        )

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

        cont_tabla, self.tabla = crear_tabla_datos(
            panel_izquierdo,
            espec_columnas=(("nombre", "Empresa proveedora", 600, "w"),),
            color_seccion=self._color_seccion,
            prefijo_estilo=f"{self._PREFIJO_ESTILO}Empresas",
            selectmode="browse",
        )
        cont_tabla.pack(fill="both", expand=True, padx=8, pady=8)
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
        """Crea el contenido del panel lateral derecho (detalle y asesores)."""
        cabecera = tk.Frame(self._panel_derecho, bg=COLORES["superficie"])
        cabecera.pack(fill="x")

        self._lbl_empresa_titulo = crear_etiqueta(
            cabecera,
            "Detalle y asesores",
            superficie=True,
            fuente=FUENTE_SUBTITULO,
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

        crear_etiqueta(
            self._panel_derecho,
            "Descripción / detalle de la empresa",
            superficie=True,
            secundaria=True,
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

        self._lbl_detalle_empresa = crear_etiqueta(
            marco_detalle,
            "",
            fuente=FUENTE_CUERPO,
        )
        self._lbl_detalle_empresa.configure(justify="left", anchor="nw", wraplength=360)
        self._lbl_detalle_empresa.pack(fill="x")

        encabezado_asesores = tk.Frame(self._panel_derecho, bg=COLORES["superficie"])
        encabezado_asesores.pack(fill="x", pady=(14, 4))

        crear_etiqueta(
            encabezado_asesores,
            "Asesores asignados",
            superficie=True,
        ).pack(side="left")

        crear_etiqueta(
            encabezado_asesores,
            "(siempre debe quedar 1 activo)",
            superficie=True,
            secundaria=True,
            fuente=FUENTE_CUERPO,
        ).pack(side="left", padx=(6, 0))

        cont_asesores, self.tabla_asesores = crear_tabla_datos(
            self._panel_derecho,
            espec_columnas=(
                ("nombre", "Asesor", 115, "w"),
                ("telefono", "Teléfono", 95, "w"),
                ("cargo", "Cargo / zona", 110, "w"),
                ("estado", "Estado", 70, "center"),
            ),
            color_seccion=self._color_seccion,
            prefijo_estilo=f"{self._PREFIJO_ESTILO}Asesores",
            altura=7,
            selectmode="browse",
        )
        cont_asesores.pack(fill="both", expand=True, pady=(0, 8))
        self.tabla_asesores.bind("<Double-1>", lambda _event: self._editar_asesor())

        crear_fila_acciones(
            self._panel_derecho,
            acciones=[
                ("+ Nuevo asesor", self._nuevo_asesor, "primario", "left"),
                ("Editar asesor", self._editar_asesor, "secundario", "left"),
            ],
            color_seccion=self._color_seccion,
            bg=COLORES["superficie"],
            padx=0,
            pady=(0, 6),
            separacion=6,
        )

        crear_fila_acciones(
            self._panel_derecho,
            acciones=[
                (
                    "Activar / desactivar",
                    self._alternar_estado_asesor,
                    "secundario",
                    "left",
                ),
                ("Eliminar asesor", self._eliminar_asesor, "secundario", "left"),
            ],
            color_seccion=self._color_seccion,
            bg=COLORES["superficie"],
            padx=0,
            pady=0,
            separacion=6,
        )

    def ver_detalle_y_asesores(self) -> None:
        """Abre o actualiza el panel lateral derecho para la empresa seleccionada."""
        proveedor = self._proveedor_seleccionado()
        if proveedor is None:
            return
        self._mostrar_panel_lateral()
        self._cargar_panel_empresa(proveedor)

    def _mostrar_panel_lateral(self) -> None:
        """Muestra el panel lateral derecho junto a la tabla principal."""
        if self._panel_abierto:
            return
        self._cuerpo.columnconfigure(1, weight=1)
        self._panel_derecho.grid(row=0, column=1, sticky="nsew", padx=(12, 0))
        self._panel_abierto = True

    def ocultar_panel_lateral(self) -> None:
        """Oculta el panel lateral derecho y devuelve todo el ancho a la tabla."""
        if not self._panel_abierto:
            return
        self._panel_derecho.grid_remove()
        self._cuerpo.columnconfigure(1, weight=0)
        self._panel_abierto = False

    def _on_seleccion_cambiada(self, _event: object | None = None) -> None:
        """Sincroniza el panel lateral con la selección cuando está abierto."""
        if not self._panel_abierto:
            return
        iid = obtener_iid_seleccionado(self.tabla)
        if iid is None:
            self.ocultar_panel_lateral()
            return
        ejecutar_accion(
            self,
            lambda: ProveedorController.obtener(
                parsear_entero(iid, "El identificador del proveedor")
            ),
            mensaje_error_inesperado="No se pudo cargar la empresa.",
            on_exito=self._cargar_panel_empresa,
            on_error=lambda _exc: self.ocultar_panel_lateral(),
        )

    def _cargar_panel_empresa(self, proveedor: dict[str, Any] | None) -> None:
        """Carga el detalle y la lista de asesores de la empresa en el panel lateral."""
        self._proveedor_actual = proveedor
        self._asesores_actuales = []

        if proveedor is None:
            insertar_filas_alternadas(self.tabla_asesores, [])
            self.ocultar_panel_lateral()
            return

        self._lbl_empresa_titulo.configure(text=proveedor["nombre"])
        detalle = (proveedor.get("detalle_empresa") or "").strip()
        self._lbl_detalle_empresa.configure(
            text=detalle if detalle else "No hay detalle registrado para esta empresa."
        )

        insertar_filas_alternadas(self.tabla_asesores, [])
        ejecutar_accion(
            self,
            lambda: ProveedorController.listar_asesores(proveedor["id"]),
            mensaje_error_inesperado="No se pudieron cargar los asesores.",
            on_exito=lambda asesores: self._mostrar_asesores(list(asesores or [])),
        )

    def _mostrar_asesores(self, asesores: list[dict[str, Any]]) -> None:
        """Presenta los asesores de la empresa actualmente seleccionada."""
        self._asesores_actuales = asesores
        filas = [
            [
                asesor["nombre"],
                asesor["telefono"],
                asesor.get("cargo_o_zona") or "",
                "Activo" if asesor.get("activo") else "Inactivo",
            ]
            for asesor in self._asesores_actuales
        ]
        iids = [str(asesor["id"]) for asesor in self._asesores_actuales]
        insertar_filas_alternadas(self.tabla_asesores, filas, iids=iids)

    def limpiar_busqueda(self) -> None:
        """Limpia el filtro y recarga la tabla."""
        self.busqueda_var.set("")
        self.refresh_table()

    def _proveedor_seleccionado(self) -> dict[str, Any] | None:
        """Obtiene el proveedor seleccionado o muestra aviso si no hay selección."""
        proveedor_id = requerir_id_seleccionado(
            self,
            self.tabla,
            mensaje="Selecciona una empresa para continuar.",
        )
        if proveedor_id is None:
            return None

        resultado: dict[str, Any] | None = None

        def guardar_resultado(proveedor: dict[str, Any] | None) -> None:
            """Conserva el proveedor consultado para devolverlo al llamador."""
            nonlocal resultado
            resultado = proveedor

        ejecutar_accion(
            self,
            lambda: ProveedorController.obtener(proveedor_id),
            mensaje_error_inesperado="No se pudo cargar la empresa.",
            on_exito=guardar_resultado,
        )
        return resultado

    def _asesor_seleccionado(self) -> dict[str, Any] | None:
        """Obtiene el asesor seleccionado en el panel lateral."""
        if self._proveedor_actual is None:
            messagebox.showwarning(
                "Sin empresa",
                "Selecciona primero una empresa proveedora.",
                parent=self,
            )
            return None
        asesor_id = requerir_id_seleccionado(
            self,
            self.tabla_asesores,
            mensaje="Selecciona un asesor para continuar.",
        )
        if asesor_id is None:
            return None
        asesor = buscar_por_id(self._asesores_actuales, asesor_id)
        return asesor if isinstance(asesor, dict) else None

    def nuevo_proveedor(self) -> None:
        """Abre el alta conjunta de empresa y su primer asesor."""
        self._abrir_editor_proveedor()

    def _abrir_editor_proveedor(self, proveedor: dict[str, Any] | None = None) -> None:
        """Abre el formulario de empresa y, al crearla, su primer asesor."""
        es_nuevo = proveedor is None
        ventana = crear_ventana_modal(
            self,
            "Nuevo proveedor" if es_nuevo else "Editar empresa",
            color_seccion=self._color_seccion,
            redimensionable=False,
            modal=True,
        )

        form = ttk.Frame(ventana, padding=16)
        form.pack(fill="both", expand=True)

        nombre_var = tk.StringVar(value=proveedor["nombre"] if proveedor else "")
        ttk.Label(form, text="Nombre de la empresa *").grid(
            row=0, column=0, sticky="w", padx=(0, 10), pady=5
        )
        crear_campo_entrada(
            form,
            textvariable=nombre_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=42,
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
            grupo_asesor.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0))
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
                    row=fila, column=0, sticky="w", padx=(0, 10), pady=4
                )
                crear_campo_entrada(
                    grupo_asesor,
                    textvariable=variable,
                    color_seccion=self._color_seccion,
                    prefijo_estilo=self._PREFIJO_ESTILO,
                    ancho=36,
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

            def guardar_empresa() -> str | None:
                """Crea o actualiza la empresa y devuelve su ID."""
                if es_nuevo:
                    nombre_asesor = asesor_vars["nombre"].get().strip()
                    telefono_asesor = asesor_vars["telefono"].get().strip()
                    if not nombre_asesor or not telefono_asesor:
                        raise ValueError(
                            "El nombre y el teléfono del primer asesor son obligatorios."
                        )
                    creado = ProveedorController.crear(
                        nombre,
                        detalle_empresa,
                        nombre_asesor=nombre_asesor,
                        telefono_asesor=telefono_asesor,
                        cargo_o_zona_asesor=asesor_vars["cargo"].get(),
                    )
                    return (
                        str(creado["id"])
                        if isinstance(creado, dict) and "id" in creado
                        else None
                    )
                if proveedor is None:
                    raise ValueError("No se encontró la empresa que se desea editar.")
                ProveedorController.editar(
                    proveedor["id"],
                    nombre=nombre,
                    detalle_empresa=detalle_empresa,
                    actualizar_detalle=True,
                )
                return str(proveedor["id"])

            def al_guardar_empresa(seleccion_id: str | None) -> None:
                """Cierra el editor y refresca la lista tras guardar."""
                ventana.destroy()
                self.refresh_table(
                    seleccionar_id=seleccion_id,
                    mantener_panel=self._panel_abierto,
                )
                messagebox.showinfo(
                    "Proveedor guardado",
                    "La empresa y sus datos se guardaron correctamente.",
                    parent=self,
                )

            ejecutar_accion(
                ventana,
                guardar_empresa,
                titulo_error_validacion="Error de validación",
                mensaje_error_inesperado="No se pudo guardar la empresa.",
                on_exito=al_guardar_empresa,
            )

        fila_acciones = ttk.Frame(form)
        fila_acciones.grid(
            row=3 if es_nuevo else 2,
            column=0,
            columnspan=2,
            sticky="ew",
            pady=(12, 0),
        )
        crear_fila_acciones(
            fila_acciones,
            acciones=[
                ("Guardar", guardar, "primario", "right"),
                ("Cancelar", ventana.destroy, "secundario", "right"),
            ],
            color_seccion=self._color_seccion,
            bg=COLORES["fondo"],
            padx=0,
            pady=0,
            separacion=8,
        )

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
            parent=self,
        ):
            return

        def eliminar() -> bool:
            """Elimina la empresa o informa que ya no estaba disponible."""
            if not ProveedorController.eliminar(proveedor["id"]):
                raise ValueError("La empresa ya no existe.")
            return True

        ejecutar_accion(
            self,
            eliminar,
            titulo_error_validacion="No se pudo eliminar",
            mensaje_error_inesperado="No se pudo eliminar la empresa.",
            on_exito=lambda _resultado: self.refresh_table(
                mantener_panel=self._panel_abierto
            ),
        )

    def _nuevo_asesor(self) -> None:
        """Abre el formulario para crear un asesor en la empresa actual."""
        if self._proveedor_actual is not None:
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
        ejecutar_accion(
            self,
            lambda: ProveedorController.actualizar_asesor(
                asesor["id"],
                activo=not asesor.get("activo", True),
            ),
            titulo_error_validacion="No se pudo cambiar el estado",
            mensaje_error_inesperado="No se pudo cambiar el estado del asesor.",
            on_exito=lambda _resultado: self._cargar_panel_empresa(
                self._proveedor_actual
            ),
        )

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
            parent=self,
        ):
            return

        def eliminar() -> bool:
            """Elimina el asesor y valida que siga disponible."""
            if not ProveedorController.eliminar_asesor(asesor["id"]):
                raise ValueError("El asesor ya no existe.")
            return True

        ejecutar_accion(
            self,
            eliminar,
            titulo_error_validacion="No se pudo eliminar el asesor",
            mensaje_error_inesperado="No se pudo eliminar el asesor.",
            on_exito=lambda _resultado: self._cargar_panel_empresa(
                self._proveedor_actual
            ),
        )

    def _abrir_editor_asesor(
        self,
        proveedor: dict[str, Any],
        asesor: dict[str, Any] | None = None,
    ) -> None:
        """Abre el formulario modal para crear o editar un asesor de la empresa."""
        ventana = crear_ventana_modal(
            self,
            "Editar asesor" if asesor else "Nuevo asesor",
            color_seccion=self._color_seccion,
            redimensionable=False,
            modal=True,
        )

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
            crear_campo_entrada(
                form,
                textvariable=variable,
                color_seccion=self._color_seccion,
                prefijo_estilo=self._PREFIJO_ESTILO,
                ancho=38,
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

            def guardar_asesor() -> None:
                """Crea o actualiza el asesor asociado a la empresa."""
                texto_notas = notas.get("1.0", "end").strip()
                cargo_zona = variables["cargo_o_zona"].get()
                if asesor:
                    ProveedorController.actualizar_asesor(
                        asesor["id"],
                        nombre=nombre,
                        telefono=telefono,
                        cargo_o_zona=cargo_zona,
                        notas=texto_notas,
                    )
                    return
                ProveedorController.crear_asesor(
                    proveedor["id"],
                    nombre,
                    telefono,
                    cargo_o_zona=cargo_zona,
                    notas=texto_notas,
                )

            def al_guardar_asesor(_resultado: object) -> None:
                """Cierra el editor y refresca los asesores del proveedor."""
                ventana.destroy()
                self._cargar_panel_empresa(self._proveedor_actual)

            ejecutar_accion(
                ventana,
                guardar_asesor,
                titulo_error_validacion="Error de validación",
                mensaje_error_inesperado="No se pudo guardar el asesor.",
                on_exito=al_guardar_asesor,
            )

        fila_acciones = ttk.Frame(form)
        fila_acciones.grid(
            row=fila_notas + 1,
            column=0,
            columnspan=2,
            sticky="ew",
            pady=(12, 0),
        )
        crear_fila_acciones(
            fila_acciones,
            acciones=[
                ("Guardar", guardar, "primario", "right"),
                ("Cancelar", ventana.destroy, "secundario", "right"),
            ],
            color_seccion=self._color_seccion,
            bg=COLORES["fondo"],
            padx=0,
            pady=0,
            separacion=8,
        )

    def refresh_table(
        self,
        seleccionar_id: str | None = None,
        mantener_panel: bool = False,
    ) -> None:
        """Repuebla la tabla de empresas y abre o oculta el panel según corresponda."""
        termino = self.busqueda_var.get().strip()
        ejecutar_accion(
            self,
            lambda: ProveedorController.buscar(termino),
            mensaje_error_inesperado="No se pudieron cargar los proveedores.",
            on_exito=lambda proveedores: self._mostrar_proveedores(
                list(proveedores or []),
                seleccionar_id,
                mantener_panel,
            ),
        )

    def _mostrar_proveedores(
        self,
        proveedores: list[dict[str, Any]],
        seleccionar_id: str | None,
        mantener_panel: bool,
    ) -> None:
        """Presenta proveedores y conserva la selección solicitada."""
        filas = [[proveedor["nombre"]] for proveedor in proveedores]
        iids = [str(proveedor["id"]) for proveedor in proveedores]
        insertar_filas_alternadas(self.tabla, filas, iids=iids)

        if seleccionar_id and self.tabla.exists(seleccionar_id):
            self.tabla.selection_set(seleccionar_id)

        if mantener_panel and self.tabla.selection():
            self._mostrar_panel_lateral()
            self._on_seleccion_cambiada()
        elif not mantener_panel:
            self.ocultar_panel_lateral()
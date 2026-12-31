"""Vista para administrar categorías y atributos de selección de productos."""

from __future__ import annotations

import re
import tkinter as tk
from tkinter import messagebox
from typing import Any

from comun.enums import TipoDatoAtributo
from comun.errores import DatosInvalidosError
from comun.normalizacion import normalizar_entero, normalizar_texto_obligatorio
from controllers.categoria_controller import CategoriaController
from views.components import (
    AccionBoton,
    crear_boton,
    crear_campo_entrada,
    crear_encabezado_vista,
    crear_etiqueta,
    crear_fila_acciones,
    crear_seccion_formulario,
    crear_tabla_datos,
    crear_ventana_modal,
    insertar_filas_alternadas,
    obtener_iid_seleccionado,
)
from views.theme import COLORES, COLORES_MODULOS, FUENTE_TARJETA_TITULO
from views.ui_helpers import buscar_por_id, ejecutar_accion


def _normalizar_clave_atributo(etiqueta: str) -> str:
    """Genera una clave técnica en minúsculas con guiones bajos a partir de la etiqueta."""
    clave = re.sub(
        r"[^a-zA-Z0-9]+",
        "_",
        (etiqueta or "").strip().lower(),
    ).strip("_")
    return clave or "atributo"


def _parsear_opciones(texto_opciones: str) -> list[str]:
    """Convierte un texto separado por comas en una lista limpia de opciones sin duplicados."""
    opciones: list[str] = []
    vistas: set[str] = set()
    for crudo in (texto_opciones or "").split(","):
        limpia = crudo.strip()
        clave = limpia.casefold()
        if limpia and clave not in vistas:
            vistas.add(clave)
            opciones.append(limpia)
    return opciones


class CategoriasConfigView(tk.Frame):
    """Gestiona categorías y las opciones dinámicas que se solicitan al crear productos."""

    _PREFIJO_ESTILO = "Categorias"

    def __init__(self, parent: tk.Misc) -> None:
        """Construye los paneles de categorías y atributos e invoca la carga inicial.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
        super().__init__(parent, bg=COLORES["fondo"])
        self._color_seccion: str = COLORES_MODULOS["categorias"]
        self.categorias: list[dict[str, Any]] = []
        self.atributos: list[dict[str, Any]] = []
        self.atributo_editando_id: int | None = None

        crear_encabezado_vista(
            self,
            titulo="Categorías y atributos",
            subtitulo="Configura categorías y campos desplegables por tipo de producto",
            color_acento=self._color_seccion,
            etiqueta_seccion="Categorías",
        )

        contenido = tk.Frame(self, bg=COLORES["fondo"])
        contenido.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        contenido.columnconfigure(0, weight=1)
        contenido.columnconfigure(1, weight=2)
        contenido.rowconfigure(0, weight=1)

        self._construir_panel_categorias(contenido)
        self._construir_panel_atributos(contenido)
        self.refrescar_categorias()

    def _construir_panel_categorias(self, contenido: tk.Misc) -> None:
        """Construye el panel izquierdo de categorías, formulario de alta y acciones."""
        panel = crear_seccion_formulario(
            contenido,
            titulo="1. Categorías",
            color_seccion=self._color_seccion,
            padx=12,
            pady=12,
        )
        panel.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        panel.rowconfigure(0, weight=1)
        panel.columnconfigure(0, weight=1)

        cont_tabla, self.lista_categorias = crear_tabla_datos(
            panel,
            espec_columnas=(("nombre", "Nombre de categoría", 220, "w"),),
            color_seccion=self._color_seccion,
            prefijo_estilo=f"{self._PREFIJO_ESTILO}Lista",
            altura=12,
            selectmode="browse",
        )
        cont_tabla.grid(row=0, column=0, sticky="nsew")
        self.lista_categorias.bind(
            "<<TreeviewSelect>>",
            lambda _event: self.cargar_atributos(),
        )

        form_cat = crear_seccion_formulario(
            panel,
            titulo="Crear categoría",
            color_seccion=self._color_seccion,
            padx=10,
            pady=8,
        )
        form_cat.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        form_cat.columnconfigure(0, weight=1)

        crear_etiqueta(form_cat, "Nombre *", superficie=True).grid(
            row=0, column=0, sticky="w"
        )
        self.nueva_categoria = tk.StringVar()
        crear_campo_entrada(
            form_cat,
            textvariable=self.nueva_categoria,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            al_enter=self.crear_categoria,
        ).grid(row=1, column=0, sticky="ew", pady=(3, 8))

        crear_boton(
            form_cat,
            "Crear categoría",
            self.crear_categoria,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=5,
        ).grid(row=2, column=0, sticky="ew")

        acciones_cat: list[AccionBoton] = [
            ("Renombrar seleccionada", self.editar_categoria, "secundario", "left"),
            ("Eliminar seleccionada", self.eliminar_categoria, "secundario", "left"),
        ]
        contenedor_acciones_cat = tk.Frame(panel, bg=COLORES["superficie"])
        contenedor_acciones_cat.grid(row=2, column=0, sticky="ew", pady=(8, 0))
        crear_fila_acciones(
            contenedor_acciones_cat,
            acciones=acciones_cat,
            color_seccion=self._color_seccion,
            bg=COLORES["superficie"],
            padx=0,
            pady=0,
            separacion=8,
        )

    def _construir_panel_atributos(self, contenido: tk.Misc) -> None:
        """Construye el panel derecho para gestionar campos por categoría."""
        panel = crear_seccion_formulario(
            contenido,
            titulo="2. Campos del producto",
            color_seccion=self._color_seccion,
            padx=12,
            pady=12,
        )
        panel.grid(row=0, column=1, sticky="nsew")
        panel.rowconfigure(2, weight=1)
        panel.columnconfigure(0, weight=1)

        self.titulo_atributos = tk.StringVar(value="Selecciona una categoría")
        tk.Label(
            panel,
            textvariable=self.titulo_atributos,
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_TARJETA_TITULO,
        ).grid(row=0, column=0, sticky="w")

        crear_etiqueta(
            panel,
            "Cada campo se mostrará como una lista desplegable al crear o "
            "editar un producto de la categoría seleccionada.",
            superficie=True,
            secundaria=True,
        ).grid(row=1, column=0, sticky="nw", pady=(3, 8))

        cont_tabla, self.tabla_atributos = crear_tabla_datos(
            panel,
            espec_columnas=(
                ("etiqueta", "Etiqueta visible", 180, "w"),
                ("opciones", "Opciones de selección", 320, "w"),
            ),
            color_seccion=self._color_seccion,
            prefijo_estilo=f"{self._PREFIJO_ESTILO}Atributos",
            altura=8,
            selectmode="browse",
        )
        cont_tabla.grid(row=2, column=0, sticky="nsew")
        self.tabla_atributos.bind(
            "<<TreeviewSelect>>",
            lambda _event: self.cargar_atributo_seleccionado(),
        )
        self.tabla_atributos.bind(
            "<Double-1>",
            lambda _event: self.cargar_atributo_seleccionado(),
        )

        form_attr = crear_seccion_formulario(
            panel,
            titulo="Agregar o editar campo",
            color_seccion=self._color_seccion,
            padx=10,
            pady=8,
        )
        form_attr.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        form_attr.columnconfigure(0, weight=1)

        crear_etiqueta(
            form_attr,
            "Etiqueta que verá el usuario *",
            superficie=True,
        ).grid(row=0, column=0, sticky="w")
        self.etiqueta_var = tk.StringVar()
        crear_campo_entrada(
            form_attr,
            textvariable=self.etiqueta_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
        ).grid(row=1, column=0, sticky="ew", pady=(3, 7))

        crear_etiqueta(
            form_attr,
            "Opciones * (separadas por comas; por ejemplo: 30 ml, 50 ml, 100 ml)",
            superficie=True,
        ).grid(row=2, column=0, sticky="w")
        self.opciones_var = tk.StringVar()
        crear_campo_entrada(
            form_attr,
            textvariable=self.opciones_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            al_enter=self.guardar_atributo,
        ).grid(row=3, column=0, sticky="ew", pady=(3, 8))

        acciones_attr = tk.Frame(form_attr, bg=COLORES["superficie"])
        acciones_attr.grid(row=4, column=0, sticky="ew")
        for col in range(3):
            acciones_attr.columnconfigure(col, weight=1)

        self.guardar_atributo_btn = crear_boton(
            acciones_attr,
            "Agregar campo",
            self.guardar_atributo,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=5,
        )
        self.guardar_atributo_btn.grid(row=0, column=0, sticky="ew", padx=(0, 4))

        crear_boton(
            acciones_attr,
            "Limpiar",
            self.limpiar_formulario_atributo,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=5,
        ).grid(row=0, column=1, sticky="ew", padx=4)

        crear_boton(
            acciones_attr,
            "Eliminar seleccionado",
            self.eliminar_atributo,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=5,
        ).grid(row=0, column=2, sticky="ew", padx=(4, 0))

    def refrescar_categorias(self, categoria_id: int | None = None) -> None:
        """Recarga las categorías y conserva la selección indicada si aún existe."""
        ejecutar_accion(
            self,
            CategoriaController.listar,
            mensaje_error_inesperado="No se pudieron cargar las categorías.",
            on_exito=lambda categorias: self._mostrar_categorias(
                list(categorias), categoria_id
            ),
        )

    def _mostrar_categorias(
        self,
        categorias: list[dict[str, Any]],
        categoria_id: int | None,
    ) -> None:
        """Actualiza la lista de categorías tras una consulta exitosa."""
        self.categorias = categorias
        filas = [[cat["nombre"]] for cat in self.categorias]
        iids = [str(cat["id"]) for cat in self.categorias]
        insertar_filas_alternadas(self.lista_categorias, filas, iids=iids)

        ids_set = set(iids)
        seleccion = str(categoria_id) if categoria_id is not None else None
        if seleccion not in ids_set:
            seleccion = next(iter(ids_set), None)
        if seleccion is None:
            self.limpiar_atributos()
            return

        self.lista_categorias.selection_set(seleccion)
        self.lista_categorias.focus(seleccion)
        self.cargar_atributos()

    def categoria_seleccionada(self) -> dict[str, Any] | None:
        """Devuelve la categoría seleccionada o ``None`` si no hay selección."""
        iid = obtener_iid_seleccionado(self.lista_categorias)
        if iid is None:
            return None
        categoria_id = normalizar_entero(iid, "El identificador de categoría")
        resultado = buscar_por_id(self.categorias, categoria_id)
        return resultado if isinstance(resultado, dict) else None

    def crear_categoria(self) -> None:
        """Crea una categoría mediante ``CategoriaController`` y refresca la lista."""
        nombre = normalizar_texto_obligatorio(
            self.nueva_categoria.get(), "nombre de categoría"
        )

        def al_crear(categoria: dict[str, Any]) -> None:
            """Limpia el campo de entrada y selecciona la categoría creada."""
            self.nueva_categoria.set("")
            self.refrescar_categorias(categoria["id"])

        ejecutar_accion(
            self,
            lambda: CategoriaController.crear(nombre),
            titulo_error_validacion="No se pudo crear",
            mensaje_error_inesperado="No se pudo crear la categoría.",
            on_exito=al_crear,
        )

    def editar_categoria(self) -> None:
        """Abre un diálogo modal para renombrar la categoría seleccionada."""
        categoria = self.categoria_seleccionada()
        if categoria is None:
            messagebox.showwarning(
                "Selecciona una categoría",
                "Elige la categoría que quieres renombrar.",
                parent=self,
            )
            return

        nombre_var = tk.StringVar(value=categoria["nombre"])
        ventana = crear_ventana_modal(
            self,
            "Renombrar categoría",
            color_seccion=self._color_seccion,
            redimensionable=False,
            modal=True,
        )

        form = tk.Frame(ventana, bg=COLORES["fondo"], padx=16, pady=16)
        form.pack(fill="both", expand=True)
        crear_etiqueta(form, "Nombre de la categoría *").grid(
            row=0, column=0, sticky="w"
        )

        def al_editar(_resultado: object) -> None:
            """Cierra el diálogo y conserva seleccionada la categoría editada."""
            ventana.destroy()
            self.refrescar_categorias(categoria["id"])

        def guardar() -> None:
            """Actualiza el nombre de la categoría y refresca la lista."""
            ejecutar_accion(
                ventana,
                lambda: CategoriaController.editar(
                    categoria["id"], nombre=nombre_var.get()
                ),
                titulo_error_validacion="No se pudo renombrar",
                mensaje_error_inesperado="No se pudo renombrar la categoría.",
                on_exito=al_editar,
            )

        entrada_nombre = crear_campo_entrada(
            form,
            textvariable=nombre_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=36,
            al_enter=guardar,
        )
        entrada_nombre.grid(row=1, column=0, sticky="ew", pady=(4, 12))
        entrada_nombre.focus_set()

        acciones: list[AccionBoton] = [
            ("Guardar cambios", guardar, "primario", "right"),
            ("Cancelar", ventana.destroy, "secundario", "right"),
        ]
        contenedor_acciones = tk.Frame(form, bg=COLORES["fondo"])
        contenedor_acciones.grid(row=2, column=0, sticky="e")
        crear_fila_acciones(
            contenedor_acciones,
            acciones=acciones,
            color_seccion=self._color_seccion,
            bg=COLORES["fondo"],
            padx=0,
            pady=0,
            separacion=8,
        )

    def eliminar_categoria(self) -> None:
        """Elimina la categoría seleccionada previa confirmación si no tiene productos."""
        categoria = self.categoria_seleccionada()
        if categoria is None:
            messagebox.showwarning(
                "Selecciona una categoría",
                "Elige la categoría que quieres eliminar.",
                parent=self,
            )
            return

        confirmar = messagebox.askyesno(
            "Eliminar categoría",
            f"¿Eliminar '{categoria['nombre']}' y sus campos configurados? "
            "No se eliminan productos. La categoría no se puede borrar si tiene productos asociados.",
            parent=self,
        )
        if not confirmar:
            return

        def eliminar() -> bool:
            """Elimina la categoría y señala si estaba presente."""
            if not CategoriaController.eliminar(categoria["id"]):
                raise DatosInvalidosError("La categoría ya no existe.")
            return True

        ejecutar_accion(
            self,
            eliminar,
            titulo_error_validacion="No se pudo eliminar",
            mensaje_error_inesperado="No se pudo eliminar la categoría.",
            on_exito=lambda _resultado: self.refrescar_categorias(),
        )

    def cargar_atributos(self) -> None:
        """Carga los campos configurados para la categoría seleccionada."""
        categoria = self.categoria_seleccionada()
        if categoria is None:
            self.limpiar_atributos()
            return

        self.titulo_atributos.set(f"Campos de «{categoria['nombre']}»")
        ejecutar_accion(
            self,
            lambda: CategoriaController.listar_atributos(categoria["id"]),
            mensaje_error_inesperado="No se pudieron cargar los campos de categoría.",
            on_exito=lambda atributos: self._mostrar_atributos(list(atributos)),
        )

    def _mostrar_atributos(self, atributos: list[dict[str, Any]]) -> None:
        """Presenta los campos dinámicos de la categoría seleccionada."""
        self.atributos = atributos
        filas = [
            [
                attr["etiqueta_amigable"],
                ", ".join(str(op) for op in (attr.get("opciones_json") or [])),
            ]
            for attr in self.atributos
        ]
        iids = [str(attr["id"]) for attr in self.atributos]
        insertar_filas_alternadas(self.tabla_atributos, filas, iids=iids)
        self.limpiar_formulario_atributo()

    def limpiar_atributos(self) -> None:
        """Limpia el panel de atributos cuando no hay una categoría seleccionada."""
        self.titulo_atributos.set("Selecciona una categoría")
        self.atributos = []
        if hasattr(self, "tabla_atributos"):
            insertar_filas_alternadas(self.tabla_atributos, [])
            self.limpiar_formulario_atributo()

    def cargar_atributo_seleccionado(self) -> None:
        """Carga en el formulario la etiqueta y las opciones del campo seleccionado."""
        iid = obtener_iid_seleccionado(self.tabla_atributos)
        if iid is None:
            return
        atributo_id = normalizar_entero(iid, "El identificador del campo")
        encontrado = buscar_por_id(self.atributos, atributo_id)
        atributo = encontrado if isinstance(encontrado, dict) else None
        if atributo is None:
            return

        self.atributo_editando_id = atributo_id
        self.etiqueta_var.set(atributo["etiqueta_amigable"])
        opciones = atributo.get("opciones_json") or []
        self.opciones_var.set(", ".join(str(op) for op in opciones))
        self.guardar_atributo_btn.configure(text="Guardar cambios")

    def limpiar_formulario_atributo(self) -> None:
        """Vacía los campos del formulario y vuelve al modo de creación."""
        self.atributo_editando_id = None
        self.etiqueta_var.set("")
        self.opciones_var.set("")
        if hasattr(self, "guardar_atributo_btn"):
            self.guardar_atributo_btn.configure(text="Agregar campo")

    def guardar_atributo(self) -> None:
        """Crea o edita un campo de selección en la categoría activa."""
        categoria = self.categoria_seleccionada()
        if categoria is None:
            messagebox.showwarning(
                "Selecciona una categoría",
                "Elige primero dónde se agregará el campo.",
                parent=self,
            )
            return

        etiqueta = self.etiqueta_var.get().strip()
        opciones = _parsear_opciones(self.opciones_var.get())
        if not etiqueta:
            messagebox.showwarning(
                "Etiqueta requerida",
                "Escribe la etiqueta que verá el usuario en el formulario de productos.",
                parent=self,
            )
            return
        if not opciones:
            messagebox.showwarning(
                "Opciones requeridas",
                "Escribe al menos una opción, separando las opciones con comas.",
                parent=self,
            )
            return

        clave_tecnica = _normalizar_clave_atributo(etiqueta)

        def guardar() -> None:
            """Persiste el alta o la edición y recarga la lista de campos."""
            if self.atributo_editando_id is None:
                CategoriaController.crear_atributo(
                    categoria["id"],
                    clave_tecnica,
                    etiqueta,
                    TipoDatoAtributo.SELECCION.value,
                    opciones_json=opciones,
                )
                return

            CategoriaController.editar_atributo(
                self.atributo_editando_id,
                nombre_atributo=clave_tecnica,
                etiqueta_amigable=etiqueta,
                tipo_dato=TipoDatoAtributo.SELECCION.value,
                opciones_json=opciones,
            )

        ejecutar_accion(
            self,
            guardar,
            titulo_error_validacion="No se pudo guardar el campo",
            mensaje_error_inesperado="No se pudo guardar el campo de categoría.",
            on_exito=lambda _resultado: self.cargar_atributos(),
        )

    def eliminar_atributo(self) -> None:
        """Elimina la configuración del campo sin borrar valores ya guardados."""
        iid = obtener_iid_seleccionado(self.tabla_atributos)
        if iid is None:
            messagebox.showwarning(
                "Selecciona un campo",
                "Elige el campo que quieres eliminar.",
                parent=self,
            )
            return

        atributo_id = normalizar_entero(iid, "El identificador del campo")
        encontrado = buscar_por_id(self.atributos, atributo_id)
        atributo = encontrado if isinstance(encontrado, dict) else None
        if atributo is None:
            return

        confirmar = messagebox.askyesno(
            "Eliminar campo",
            f"¿Eliminar «{atributo['etiqueta_amigable']}» de esta categoría? "
            "Los valores existentes en productos se conservarán, pero dejarán de mostrarse como campo.",
            parent=self,
        )
        if not confirmar:
            return

        def eliminar() -> bool:
            """Elimina el campo o informa que ya no estaba disponible."""
            if not CategoriaController.eliminar_atributo(atributo["id"]):
                raise DatosInvalidosError("El campo ya no existe.")
            return True

        ejecutar_accion(
            self,
            eliminar,
            titulo_error_validacion="No se pudo eliminar el campo",
            mensaje_error_inesperado="No se pudo eliminar el campo de categoría.",
            on_exito=lambda _resultado: self.cargar_atributos(),
        )
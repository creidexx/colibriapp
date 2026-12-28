"""Vista para administrar categorías y atributos de selección de productos."""

import re
import tkinter as tk
from tkinter import messagebox, ttk

from comun.enums import TipoDatoAtributo
from controllers.categoria_controller import CategoriaController
from views.components import crear_boton
from views.theme import (
    COLORES,
    COLORES_MODULOS,
    FUENTE_CUERPO,
    FUENTE_SUBTITULO,
    FUENTE_TITULO,
    estilo_campo_seccion,
)


def _normalizar_clave_atributo(etiqueta: str) -> str:
    """Genera una clave técnica en minúsculas con guiones bajos a partir de la etiqueta.

    Args:
        etiqueta: Texto legible ingresado para el atributo.

    Returns:
        Clave técnica normalizada con caracteres alfanuméricos y guiones bajos.
    """
    clave = re.sub(r"[^a-zA-Z0-9]+", "_", (etiqueta or "").strip().lower()).strip("_")
    return clave or "atributo"


def _parsear_opciones(texto_opciones: str) -> list[str]:
    """Convierte un texto separado por comas en una lista limpia de opciones sin duplicados.

    Args:
        texto_opciones: Cadena con opciones separadas por coma.

    Returns:
        Lista ordenada de opciones limpias sin duplicados insensibles a mayúsculas.
    """
    opciones: list[str] = []
    vistas: set[str] = set()
    for crudo in (texto_opciones or "").split(","):
        limpia = crudo.strip()
        clave = limpia.lower()
        if limpia and clave not in vistas:
            vistas.add(clave)
            opciones.append(limpia)
    return opciones


class CategoriasConfigView(tk.Frame):
    """Gestiona categorías y las opciones dinámicas que se solicitan al crear productos."""

    def __init__(self, parent: tk.Misc) -> None:
        """Construye los paneles de categorías y atributos e invoca la carga inicial.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
        super().__init__(parent, bg=COLORES["fondo"])
        self._color_seccion: str = COLORES_MODULOS["categorias"]
        self._estilo_entry: str = estilo_campo_seccion(
            self,
            self._color_seccion,
            clase_base="TEntry",
            prefijo="Categorias",
        )
        self._estilo_combo: str = estilo_campo_seccion(
            self,
            self._color_seccion,
            clase_base="TCombobox",
            prefijo="Categorias",
        )
        self.categorias: list[dict] = []
        self.atributos: list[dict] = []
        self.atributo_editando_id: int | None = None

        self._construir_encabezado()

        contenido = ttk.Frame(self)
        contenido.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        contenido.columnconfigure(0, weight=1)
        contenido.columnconfigure(1, weight=2)
        contenido.rowconfigure(0, weight=1)

        panel_categorias = ttk.LabelFrame(
            contenido,
            text="1. Categorías",
            padding=10,
        )
        panel_categorias.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        panel_categorias.rowconfigure(0, weight=1)
        panel_categorias.columnconfigure(0, weight=1)

        self.lista_categorias = ttk.Treeview(
            panel_categorias,
            columns=("nombre",),
            show="headings",
            selectmode="browse",
            height=12,
        )
        self.lista_categorias.heading("nombre", text="Nombre de categoría")
        self.lista_categorias.column("nombre", anchor="w", width=220)
        self.lista_categorias.grid(row=0, column=0, sticky="nsew")
        self.lista_categorias.bind(
            "<<TreeviewSelect>>",
            lambda _event: self.cargar_atributos(),
        )

        categoria_form = ttk.LabelFrame(
            panel_categorias,
            text="Crear categoría",
            padding=8,
        )
        categoria_form.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        categoria_form.columnconfigure(0, weight=1)
        ttk.Label(categoria_form, text="Nombre *").grid(
            row=0, column=0, sticky="w"
        )
        self.nueva_categoria = tk.StringVar()
        entrada_categoria = ttk.Entry(
            categoria_form,
            textvariable=self.nueva_categoria,
            style=self._estilo_entry,
        )
        entrada_categoria.grid(row=1, column=0, sticky="ew", pady=(3, 8))
        entrada_categoria.bind("<Return>", lambda _event: self.crear_categoria())

        crear_boton(
            categoria_form,
            "Crear categoría",
            self.crear_categoria,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=5,
        ).grid(row=2, column=0, sticky="ew")

        categoria_acciones = ttk.Frame(panel_categorias)
        categoria_acciones.grid(row=2, column=0, sticky="ew", pady=(8, 0))
        categoria_acciones.columnconfigure(0, weight=1)
        categoria_acciones.columnconfigure(1, weight=1)
        crear_boton(
            categoria_acciones,
            "Renombrar seleccionada",
            self.editar_categoria,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=5,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 4))
        crear_boton(
            categoria_acciones,
            "Eliminar seleccionada",
            self.eliminar_categoria,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=5,
        ).grid(row=0, column=1, sticky="ew", padx=(4, 0))

        panel_atributos = ttk.LabelFrame(
            contenido,
            text="2. Campos del producto",
            padding=10,
        )
        panel_atributos.grid(row=0, column=1, sticky="nsew")
        panel_atributos.rowconfigure(2, weight=1)
        panel_atributos.columnconfigure(0, weight=1)

        self.titulo_atributos = tk.StringVar(value="Selecciona una categoría")
        ttk.Label(
            panel_atributos,
            textvariable=self.titulo_atributos,
            font=("Segoe UI", 11, "bold"),
        ).grid(row=0, column=0, sticky="w")
        ttk.Label(
            panel_atributos,
            text=(
                "Cada campo se mostrará como una lista desplegable al crear o "
                "editar un producto de la categoría seleccionada."
            ),
            wraplength=520,
        ).grid(row=1, column=0, sticky="nw", pady=(3, 8))

        self.tabla_atributos = ttk.Treeview(
            panel_atributos,
            columns=("etiqueta", "opciones"),
            show="headings",
            selectmode="browse",
            height=8,
        )
        self.tabla_atributos.heading("etiqueta", text="Etiqueta visible")
        self.tabla_atributos.heading("opciones", text="Opciones de selección")
        self.tabla_atributos.column("etiqueta", anchor="w", width=180)
        self.tabla_atributos.column("opciones", anchor="w", width=320)
        self.tabla_atributos.grid(row=2, column=0, sticky="nsew")
        self.tabla_atributos.bind(
            "<<TreeviewSelect>>",
            lambda _event: self.cargar_atributo_seleccionado(),
        )
        self.tabla_atributos.bind(
            "<Double-1>",
            lambda _event: self.cargar_atributo_seleccionado(),
        )

        atributo_form = ttk.LabelFrame(
            panel_atributos,
            text="Agregar o editar campo",
            padding=8,
        )
        atributo_form.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        atributo_form.columnconfigure(0, weight=1)
        ttk.Label(atributo_form, text="Etiqueta que verá el usuario *").grid(
            row=0, column=0, sticky="w"
        )
        self.etiqueta_var = tk.StringVar()
        ttk.Entry(
            atributo_form,
            textvariable=self.etiqueta_var,
            style=self._estilo_entry,
        ).grid(row=1, column=0, sticky="ew", pady=(3, 7))

        ttk.Label(
            atributo_form,
            text="Opciones * (separadas por comas; por ejemplo: 30 ml, 50 ml, 100 ml)",
        ).grid(row=2, column=0, sticky="w")
        self.opciones_var = tk.StringVar()
        entrada_opciones = ttk.Entry(
            atributo_form,
            textvariable=self.opciones_var,
            style=self._estilo_entry,
        )
        entrada_opciones.grid(row=3, column=0, sticky="ew", pady=(3, 8))
        entrada_opciones.bind("<Return>", lambda _event: self.guardar_atributo())

        acciones_atributo = ttk.Frame(atributo_form)
        acciones_atributo.grid(row=4, column=0, sticky="ew")
        for columna in range(3):
            acciones_atributo.columnconfigure(columna, weight=1)

        self.guardar_atributo_btn = crear_boton(
            acciones_atributo,
            "Agregar campo",
            self.guardar_atributo,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=5,
        )
        self.guardar_atributo_btn.grid(
            row=0, column=0, sticky="ew", padx=(0, 4)
        )
        crear_boton(
            acciones_atributo,
            "Limpiar",
            self.limpiar_formulario_atributo,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=5,
        ).grid(row=0, column=1, sticky="ew", padx=4)
        crear_boton(
            acciones_atributo,
            "Eliminar seleccionado",
            self.eliminar_atributo,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=5,
        ).grid(row=0, column=2, sticky="ew", padx=(4, 0))

        self.refrescar_categorias()

    def _construir_encabezado(self) -> None:
        """Construye el encabezado superior de la vista con barra de acento."""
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
            text="Categorías y atributos",
            bg=COLORES["fondo"],
            fg=COLORES["texto"],
            font=FUENTE_TITULO,
        ).pack(anchor="w")

        tk.Label(
            textos,
            text="Configura categorías y campos desplegables por tipo de producto",
            bg=COLORES["fondo"],
            fg=COLORES["texto_secundario"],
            font=FUENTE_SUBTITULO if "FUENTE_SUBTITULO" in globals() else FUENTE_CUERPO,
        ).pack(anchor="w", pady=(2, 0))

    def refrescar_categorias(self, categoria_id: int | None = None) -> None:
        """Recarga las categorías y conserva la selección indicada si aún existe.

        Args:
            categoria_id: Identificador opcional de la categoría a mantener seleccionada.
        """
        self.categorias = list(CategoriaController.listar() or [])
        for item in self.lista_categorias.get_children():
            self.lista_categorias.delete(item)
        for categoria in self.categorias:
            self.lista_categorias.insert(
                "",
                "end",
                iid=str(categoria["id"]),
                values=(categoria["nombre"],),
            )
        ids = {str(categoria["id"]) for categoria in self.categorias}
        seleccion = str(categoria_id) if categoria_id is not None else None
        if seleccion not in ids:
            seleccion = next(iter(ids), None)
        if seleccion is None:
            self.limpiar_atributos()
            return
        self.lista_categorias.selection_set(seleccion)
        self.lista_categorias.focus(seleccion)
        self.cargar_atributos()

    def categoria_seleccionada(self) -> dict | None:
        """Devuelve la categoría seleccionada o ``None`` si no hay selección.

        Returns:
            Diccionario de la categoría activa o ``None``.
        """
        seleccion = self.lista_categorias.selection()
        if not seleccion:
            return None
        categoria_id = int(seleccion[0])
        return next(
            (
                categoria
                for categoria in self.categorias
                if categoria["id"] == categoria_id
            ),
            None,
        )

    def crear_categoria(self) -> None:
        """Crea una categoría mediante ``CategoriaController`` y refresca la lista."""
        nombre = self.nueva_categoria.get().strip()
        if not nombre:
            messagebox.showwarning(
                "Nombre requerido",
                "Escribe el nombre de la categoría antes de crearla.",
                parent=self,
            )
            return
        try:
            categoria = CategoriaController.crear(nombre)
            self.nueva_categoria.set("")
            self.refrescar_categorias(categoria["id"])
        except ValueError as exc:
            messagebox.showerror("No se pudo crear", str(exc), parent=self)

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

        ventana = tk.Toplevel(self)
        ventana.title("Renombrar categoría")
        ventana.configure(bg=COLORES["fondo"])
        ventana.transient(self.winfo_toplevel())
        ventana.resizable(False, False)
        ventana.grab_set()

        form = ttk.Frame(ventana, padding=16)
        form.pack(fill="both", expand=True)
        ttk.Label(form, text="Nombre de la categoría *").grid(
            row=0, column=0, sticky="w"
        )
        nombre_var = tk.StringVar(value=categoria["nombre"])
        entrada_nombre = ttk.Entry(
            form,
            textvariable=nombre_var,
            width=36,
            style=self._estilo_entry,
        )
        entrada_nombre.grid(row=1, column=0, sticky="ew", pady=(4, 12))
        entrada_nombre.focus_set()

        def guardar() -> None:
            """Actualiza el nombre de la categoría y refresca la lista."""
            try:
                CategoriaController.editar(
                    categoria["id"],
                    nombre=nombre_var.get(),
                )
            except ValueError as exc:
                messagebox.showerror(
                    "No se pudo renombrar",
                    str(exc),
                    parent=ventana,
                )
                return
            ventana.destroy()
            self.refrescar_categorias(categoria["id"])

        entrada_nombre.bind("<Return>", lambda _event: guardar())

        acciones = ttk.Frame(form)
        acciones.grid(row=2, column=0, sticky="e")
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
            "Guardar cambios",
            guardar,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=5,
        ).pack(side="right")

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
        try:
            if not CategoriaController.eliminar(categoria["id"]):
                raise ValueError("La categoría ya no existe.")
            self.refrescar_categorias()
        except ValueError as exc:
            messagebox.showerror("No se pudo eliminar", str(exc), parent=self)

    def cargar_atributos(self) -> None:
        """Carga los campos configurados para la categoría seleccionada."""
        categoria = self.categoria_seleccionada()
        if categoria is None:
            self.limpiar_atributos()
            return
        self.titulo_atributos.set(f"Campos de «{categoria['nombre']}»")
        self.atributos = list(CategoriaController.listar_atributos(categoria["id"]) or [])
        for item in self.tabla_atributos.get_children():
            self.tabla_atributos.delete(item)
        for atributo in self.atributos:
            opciones = atributo.get("opciones_json") or []
            self.tabla_atributos.insert(
                "",
                "end",
                iid=str(atributo["id"]),
                values=(
                    atributo["etiqueta_amigable"],
                    ", ".join(str(op) for op in opciones),
                ),
            )
        self.limpiar_formulario_atributo()

    def limpiar_atributos(self) -> None:
        """Limpia el panel de atributos cuando no hay una categoría seleccionada."""
        self.titulo_atributos.set("Selecciona una categoría")
        self.atributos = []
        if hasattr(self, "tabla_atributos"):
            for item in self.tabla_atributos.get_children():
                self.tabla_atributos.delete(item)
            self.limpiar_formulario_atributo()

    def cargar_atributo_seleccionado(self) -> None:
        """Carga en el formulario la etiqueta y las opciones del campo seleccionado."""
        seleccion = self.tabla_atributos.selection()
        if not seleccion:
            return
        atributo_id = int(seleccion[0])
        atributo = next(
            (item for item in self.atributos if item["id"] == atributo_id),
            None,
        )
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
        try:
            if self.atributo_editando_id is None:
                CategoriaController.crear_atributo(
                    categoria["id"],
                    clave_tecnica,
                    etiqueta,
                    TipoDatoAtributo.SELECCION,
                    opciones_json=opciones,
                )
            else:
                CategoriaController.editar_atributo(
                    self.atributo_editando_id,
                    nombre_atributo=clave_tecnica,
                    etiqueta_amigable=etiqueta,
                    tipo_dato=TipoDatoAtributo.SELECCION,
                    opciones_json=opciones,
                )
            self.cargar_atributos()
        except ValueError as exc:
            messagebox.showerror("No se pudo guardar el campo", str(exc), parent=self)

    def eliminar_atributo(self) -> None:
        """Elimina la configuración del campo sin borrar valores ya guardados."""
        seleccion = self.tabla_atributos.selection()
        if not seleccion:
            messagebox.showwarning(
                "Selecciona un campo",
                "Elige el campo que quieres eliminar.",
                parent=self,
            )
            return
        atributo = next(
            (
                item
                for item in self.atributos
                if item["id"] == int(seleccion[0])
            ),
            None,
        )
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
        try:
            if not CategoriaController.eliminar_atributo(atributo["id"]):
                raise ValueError("El campo ya no existe.")
            self.cargar_atributos()
        except ValueError as exc:
            messagebox.showerror("No se pudo eliminar el campo", str(exc), parent=self)
"""Vista para administrar categorías y sus atributos dinámicos."""

import tkinter as tk
from tkinter import messagebox, ttk

from controllers.categoria_controller import CategoriaController


class CategoriasConfigView(tk.Frame):
    """Gestiona categorías y configura atributos mediante el controlador."""

    def __init__(self, parent):
        """Construye los paneles y carga las categorías existentes.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
        super().__init__(parent, bg="white")
        self.controller = CategoriaController()

        tk.Label(
            self,
            text="Categorías y atributos dinámicos",
            font=("Arial", 18, "bold"),
            bg="white",
        ).pack(pady=(16, 10))

        layout = tk.Frame(self, bg="white")
        layout.pack(fill="both", expand=True, padx=16, pady=8)
        layout.columnconfigure(0, weight=1)
        layout.columnconfigure(1, weight=2)
        layout.rowconfigure(0, weight=1)

        izquierda = tk.LabelFrame(layout, text="Categorías", bg="white", padx=8, pady=8)
        izquierda.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self.lista_categorias = tk.Listbox(izquierda)
        self.lista_categorias.pack(fill="both", expand=True)
        self.lista_categorias.bind("<<ListboxSelect>>", lambda _event: self.cargar_atributos())

        categoria_acciones = tk.Frame(izquierda, bg="white")
        categoria_acciones.pack(fill="x", pady=(8, 0))
        self.nueva_categoria = tk.StringVar()
        tk.Entry(categoria_acciones, textvariable=self.nueva_categoria).pack(
            side="left", fill="x", expand=True
        )
        tk.Button(categoria_acciones, text="Crear", command=self.crear_categoria).pack(
            side="right", padx=(5, 0)
        )

        derecha = tk.LabelFrame(layout, text="Atributos", bg="white", padx=8, pady=8)
        derecha.grid(row=0, column=1, sticky="nsew")
        self.tabla = ttk.Treeview(
            derecha,
            columns=("clave", "etiqueta", "tipo", "opciones"),
            show="headings",
        )
        for columna, titulo in (
            ("clave", "Clave técnica"),
            ("etiqueta", "Etiqueta"),
            ("tipo", "Tipo"),
            ("opciones", "Opciones"),
        ):
            self.tabla.heading(columna, text=titulo)
        self.tabla.pack(fill="both", expand=True)

        form = tk.Frame(derecha, bg="white")
        form.pack(fill="x", pady=(8, 0))
        self.clave_var = tk.StringVar()
        self.etiqueta_var = tk.StringVar()
        self.tipo_var = tk.StringVar(value="texto")
        self.opciones_var = tk.StringVar()
        tk.Entry(form, textvariable=self.clave_var, width=18).grid(row=0, column=0, padx=(0, 5))
        tk.Entry(form, textvariable=self.etiqueta_var, width=18).grid(row=0, column=1, padx=(0, 5))
        ttk.Combobox(
            form,
            textvariable=self.tipo_var,
            state="readonly",
            values=["texto", "numero", "seleccion", "opciones"],
            width=12,
        ).grid(row=0, column=2, padx=(0, 5))
        tk.Button(form, text="Agregar atributo", command=self.crear_atributo).grid(
            row=0, column=3, rowspan=2
        )
        tk.Label(form, text="Opciones (separadas por coma):").grid(
            row=1, column=0, sticky="w", pady=(5, 0)
        )
        tk.Entry(form, textvariable=self.opciones_var, width=48).grid(
            row=1, column=1, columnspan=2, sticky="ew", pady=(5, 0)
        )
        self.categorias = []
        self.refrescar_categorias()

    def refrescar_categorias(self):
        """Recarga las categorías y selecciona la primera si existe."""
        self.categorias = self.controller.listar()
        self.lista_categorias.delete(0, tk.END)
        for categoria in self.categorias:
            self.lista_categorias.insert(
                tk.END, f"{categoria['id']} - {categoria['nombre']}"
            )
        if self.categorias:
            self.lista_categorias.selection_set(0)
            self.cargar_atributos()

    def categoria_seleccionada(self):
        """Devuelve la categoría correspondiente a la selección de la lista.

        Returns:
            Diccionario de categoría o ``None`` si no hay selección.
        """
        seleccion = self.lista_categorias.curselection()
        if not seleccion:
            return None
        return self.categorias[seleccion[0]]

    def crear_categoria(self):
        """Crea la categoría escrita y muestra errores de validación en un diálogo."""
        try:
            self.controller.crear(self.nueva_categoria.get())
            self.nueva_categoria.set("")
            self.refrescar_categorias()
        except ValueError as exc:
            messagebox.showerror("Error de validación", str(exc), parent=self)

    def cargar_atributos(self):
        """Muestra los atributos configurados para la categoría seleccionada."""
        for fila in self.tabla.get_children():
            self.tabla.delete(fila)
        categoria = self.categoria_seleccionada()
        if categoria is None:
            return
        for atributo in self.controller.listar_atributos(categoria["id"]):
            self.tabla.insert(
                "",
                "end",
                values=(
                    atributo["nombre_atributo"],
                    atributo["etiqueta_amigable"],
                    atributo["tipo_dato"],
                    ", ".join(atributo["opciones_json"] or []),
                ),
            )

    def crear_atributo(self):
        """Valida la categoría activa, prepara opciones y registra un atributo.

        Las opciones de tipo selección se obtienen separando el texto por comas;
        los errores de validación se presentan mediante un diálogo.
        """
        categoria = self.categoria_seleccionada()
        if categoria is None:
            messagebox.showwarning("Categoría requerida", "Selecciona una categoría.", parent=self)
            return
        try:
            tipo_dato = self.tipo_var.get()
            opciones = (
                [
                    opcion.strip()
                    for opcion in self.opciones_var.get().split(",")
                    if opcion.strip()
                ]
                if tipo_dato in {"seleccion", "opciones"}
                else None
            )
            self.controller.crear_atributo(
                categoria["id"],
                self.clave_var.get(),
                self.etiqueta_var.get(),
                tipo_dato,
                opciones_json=opciones,
            )
            self.clave_var.set("")
            self.etiqueta_var.set("")
            self.opciones_var.set("")
            self.cargar_atributos()
        except ValueError as exc:
            messagebox.showerror("Error de validación", str(exc), parent=self)

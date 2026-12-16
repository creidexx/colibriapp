"""Vista de búsqueda de productos con filtros dinámicos por categoría."""

import tkinter as tk
from tkinter import ttk

from controllers.categoria_controller import CategoriaController
from controllers.producto_controller import ProductoController


class BusquedaInteligenteView(tk.Frame):
    """Permite filtrar productos por texto, categoría y atributos configurados."""

    def __init__(self, parent):
        """Crea los controles, carga categorías y enlaza las acciones de búsqueda.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
        super().__init__(parent, bg="white")
        self.controller = CategoriaController()
        self.producto_controller = ProductoController()
        self.categorias = self.controller.listar()
        self.filtros = {}

        tk.Label(
            self,
            text="Buscador inteligente",
            font=("Arial", 18, "bold"),
            bg="white",
        ).pack(pady=(16, 10))

        superior = tk.Frame(self, bg="white")
        superior.pack(fill="x", padx=16)
        tk.Label(superior, text="Nombre / marca", bg="white").grid(row=0, column=0, sticky="w")
        self.termino_var = tk.StringVar()
        tk.Entry(superior, textvariable=self.termino_var, width=28).grid(row=0, column=1, padx=8)
        tk.Label(superior, text="Categoría", bg="white").grid(row=0, column=2, sticky="w")
        self.categoria_var = tk.StringVar()
        self.categoria_combo = ttk.Combobox(
            superior,
            textvariable=self.categoria_var,
            state="readonly",
            values=["Todas"] + [categoria["nombre"] for categoria in self.categorias],
            width=24,
        )
        self.categoria_combo.grid(row=0, column=3, padx=8)
        self.categoria_combo.bind("<<ComboboxSelected>>", lambda _event: self.redibujar_filtros())
        tk.Button(superior, text="Buscar", command=self.buscar).grid(row=0, column=4)

        self.filtros_frame = tk.LabelFrame(
            self,
            text="Filtros por categoría",
            bg="white",
            padx=8,
            pady=8,
        )
        self.filtros_frame.pack(fill="x", padx=16, pady=8)

        self.tabla = ttk.Treeview(
            self,
            columns=("id", "nombre", "marca", "categoria", "precio"),
            show="headings",
        )
        for columna, titulo in (
            ("id", "ID"),
            ("nombre", "Nombre"),
            ("marca", "Marca"),
            ("categoria", "Categoría"),
            ("precio", "Precio"),
        ):
            self.tabla.heading(columna, text=titulo)
        self.tabla.pack(fill="both", expand=True, padx=16, pady=(0, 16))

    def categoria_seleccionada(self):
        """Resuelve la categoría seleccionada en el desplegable.

        Returns:
            Diccionario de la categoría seleccionada o ``None`` para «Todas».
        """
        nombre = self.categoria_var.get()
        if not nombre or nombre == "Todas":
            return None
        return next(
            (
                categoria
                for categoria in self.categorias
                if categoria["nombre"] == nombre
            ),
            None,
        )

    def redibujar_filtros(self):
        """Dibuja los controles correspondientes a los atributos de la categoría.

        La selección del desplegable activa este método y las variables creadas
        se guardan en ``self.filtros`` bajo la clave técnica de cada atributo.
        """
        for widget in self.filtros_frame.winfo_children():
            widget.destroy()
        self.filtros = {}
        categoria = self.categoria_seleccionada()
        if categoria is None:
            return
        for indice, atributo in enumerate(
            self.controller.listar_atributos(categoria["id"])
        ):
            variable = tk.StringVar()
            self.filtros[atributo["nombre_atributo"]] = variable
            tk.Label(
                self.filtros_frame,
                text=atributo["etiqueta_amigable"],
                bg="white",
            ).grid(row=0, column=indice * 2, sticky="w", padx=(0, 5))
            if atributo["tipo_dato"] in {"seleccion", "opciones"}:
                ttk.Combobox(
                    self.filtros_frame,
                    textvariable=variable,
                    state="readonly",
                    width=16,
                    values=[""] + (atributo["opciones_json"] or []),
                ).grid(row=0, column=indice * 2 + 1, padx=(0, 12))
            else:
                tk.Entry(
                    self.filtros_frame,
                    textvariable=variable,
                    width=18,
                ).grid(row=0, column=indice * 2 + 1, padx=(0, 12))

    def buscar(self):
        """Consulta el controlador y representa los resultados en la tabla.

        Recoge los filtros visibles, envía texto, categoría y valores de
        atributos al controlador, y muestra el nombre de categoría y el precio.
        """
        for fila in self.tabla.get_children():
            self.tabla.delete(fila)
        categoria = self.categoria_seleccionada()
        filtros = {
            clave: variable.get().strip()
            for clave, variable in self.filtros.items()
        }
        resultados = self.producto_controller.buscar_inteligente(
            self.termino_var.get(),
            categoria_id=categoria["id"] if categoria else None,
            filtros_atributos=filtros,
        )
        for producto in resultados:
            categoria_nombre = next(
                (
                    categoria["nombre"]
                    for categoria in self.categorias
                    if categoria["id"] == producto["categoria_id"]
                ),
                "",
            )
            self.tabla.insert(
                "",
                "end",
                values=(
                    producto["id"],
                    producto["nombre"],
                    producto["marca"] or "",
                    categoria_nombre,
                    f"${producto['precio_venta']:.2f}",
                ),
            )

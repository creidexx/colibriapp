"""Vista de búsqueda de productos con filtros dinámicos por categoría."""

import tkinter as tk
from tkinter import messagebox, ttk

from controllers.categoria_controller import CategoriaController
from controllers.producto_controller import ProductoController
from views.theme import (
    COLORES,
    COLORES_MODULOS,
    FUENTE_ETIQUETA,
    crear_boton,
    crear_encabezado_vista,
    estilo_campo_seccion,
    mezclar_color,
)


class BusquedaInteligenteView(tk.Frame):
    """Permite filtrar productos por texto, categoría y atributos configurados."""

    def __init__(self, parent: tk.Misc) -> None:
        """Crea los controles, carga categorías y enlaza las acciones de búsqueda.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
        super().__init__(parent, bg=COLORES["fondo"])
        self._color_seccion = COLORES_MODULOS["buscador"]
        self._estilo_entry = estilo_campo_seccion(
            self, self._color_seccion, clase_base="TEntry", prefijo="Buscador"
        )
        self._estilo_combo = estilo_campo_seccion(
            self, self._color_seccion, clase_base="TCombobox", prefijo="Buscador"
        )
        self.controller = CategoriaController()
        self.producto_controller = ProductoController()
        self.categorias = self.controller.listar()
        self.filtros: dict[str, tk.StringVar] = {}
        color_seccion = self._color_seccion

        crear_encabezado_vista(
            self,
            titulo="Búsqueda inteligente",
            subtitulo="Filtra productos por nombre, marca, categoría y atributos",
            color_acento=color_seccion,
        )

        superior = tk.Frame(
            self,
            bg=COLORES["superficie"],
            highlightthickness=1,
            highlightbackground=COLORES["borde"],
            padx=14,
            pady=10,
        )
        superior.pack(fill="x", padx=24)

        tk.Label(
            superior,
            text="Nombre / marca",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).grid(row=0, column=0, sticky="w")
        self.termino_var = tk.StringVar()
        entry_termino = ttk.Entry(
            superior,
            textvariable=self.termino_var,
            width=28,
            style=self._estilo_entry,
        )
        entry_termino.grid(row=0, column=1, padx=8)
        entry_termino.bind("<Return>", lambda _event: self.buscar())

        tk.Label(
            superior,
            text="Categoría",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).grid(row=0, column=2, sticky="w")
        self.categoria_var = tk.StringVar()
        self.categoria_combo = ttk.Combobox(
            superior,
            textvariable=self.categoria_var,
            state="readonly",
            values=["Todas"] + [categoria["nombre"] for categoria in self.categorias],
            width=24,
            style=self._estilo_combo,
        )
        self.categoria_combo.grid(row=0, column=3, padx=8)
        self.categoria_combo.bind(
            "<<ComboboxSelected>>", lambda _event: self.redibujar_filtros()
        )

        crear_boton(
            superior,
            "Buscar",
            self.buscar,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=14,
            pady=5,
        ).grid(row=0, column=4, padx=(4, 0))

        self.filtros_frame = tk.LabelFrame(
            self,
            text="Filtros por categoría",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
            highlightbackground=COLORES["borde"],
            padx=12,
            pady=10,
        )
        self.filtros_frame.pack(fill="x", padx=24, pady=10)

        self.resultados_var = tk.StringVar(value="Selecciona filtros y busca productos.")
        ttk.Label(
            self,
            textvariable=self.resultados_var,
            background=COLORES["fondo"],
            foreground=COLORES["texto_secundario"],
            font=FUENTE_ETIQUETA,
        ).pack(anchor="w", padx=24, pady=(0, 6))

        self.tabla = ttk.Treeview(
            self,
            columns=("tipo", "id", "nombre", "marca", "categoria", "stock", "precio"),
            show="headings",
        )
        for columna, titulo in (
            ("tipo", "Resultado"),
            ("id", "ID"),
            ("nombre", "Nombre"),
            ("marca", "Marca"),
            ("categoria", "Categoría"),
            ("stock", "Stock"),
            ("precio", "Precio"),
        ):
            self.tabla.heading(columna, text=titulo)
        self.tabla.column("id", width=65, anchor="center")
        self.tabla.column("tipo", width=140)
        self.tabla.column("stock", width=75, anchor="center")
        self.tabla.column("precio", width=110, anchor="e")
        self.tabla.tag_configure(
            "exacto",
            background=mezclar_color(
                self._color_seccion, COLORES["superficie"], 0.90
            ),
        )
        self.tabla.tag_configure("parecido", foreground=COLORES["texto_secundario"])
        self.tabla.pack(fill="both", expand=True, padx=24, pady=(0, 20))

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

    def redibujar_filtros(self) -> None:
        """Dibuja los controles correspondientes a los atributos de la categoría."""
        categoria = self.categoria_seleccionada()
        if categoria is None:
            for widget in self.filtros_frame.winfo_children():
                widget.destroy()
            self.filtros = {}
            return
        try:
            atributos = self.controller.listar_atributos(categoria["id"])
        except Exception as exc:
            messagebox.showerror(
                "No se pudieron cargar los atributos",
                str(exc),
                parent=self,
            )
            return
        for widget in self.filtros_frame.winfo_children():
            widget.destroy()
        self.filtros = {}
        for indice, atributo in enumerate(atributos):
            variable = tk.StringVar()
            self.filtros[atributo["nombre_atributo"]] = variable
            tk.Label(
                self.filtros_frame,
                text=atributo["etiqueta_amigable"],
                bg=COLORES["superficie"],
                fg=COLORES["texto"],
                font=FUENTE_ETIQUETA,
            ).grid(row=0, column=indice * 2, sticky="w", padx=(0, 5))
            ttk.Combobox(
                self.filtros_frame,
                textvariable=variable,
                state="readonly",
                width=16,
                values=[""] + (atributo["opciones_json"] or []),
                style=self._estilo_combo,
            ).grid(row=0, column=indice * 2 + 1, padx=(0, 12))

    def buscar(self) -> None:
        """Consulta el controlador y representa los resultados en la tabla."""
        categoria = self.categoria_seleccionada()
        filtros = {
            clave: variable.get().strip()
            for clave, variable in self.filtros.items()
        }
        try:
            resultados = self.producto_controller.buscar_inteligente(
                self.termino_var.get(),
                categoria_id=categoria["id"] if categoria else None,
                filtros_atributos=filtros,
            )
        except Exception as exc:
            messagebox.showerror(
                "No se pudo realizar la búsqueda",
                str(exc),
                parent=self,
            )
            return
        self.tabla.delete(*self.tabla.get_children())
        parecidos = sum(bool(producto["es_parecido"]) for producto in resultados)
        exactos = len(resultados) - parecidos
        self.resultados_var.set(
            f"{exactos} coincidencia(s) exacta(s), {parecidos} sugerencia(s) parecida(s)"
            if resultados
            else "No se encontraron coincidencias ni sugerencias."
        )
        for producto in resultados:
            categoria_nombre = next(
                (
                    cat["nombre"]
                    for cat in self.categorias
                    if cat["id"] == producto["categoria_id"]
                ),
                "",
            )
            parecido = bool(producto["es_parecido"])
            self.tabla.insert(
                "",
                "end",
                tags=("parecido" if parecido else "exacto",),
                values=(
                    "Parecido" if parecido else "Coincidencia exacta",
                    producto["id"],
                    producto["nombre"],
                    producto["marca"] or "",
                    categoria_nombre,
                    producto["stock_actual"],
                    f"${producto['precio_venta']:.2f}",
                ),
            )
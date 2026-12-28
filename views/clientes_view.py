"""Vista para crear, buscar, editar y consultar clientes."""

import tkinter as tk
from tkinter import messagebox, ttk

from comun.errores import ErrorColibri
from controllers.clientes_controller import ClienteController
from views.components import crear_boton
from views.theme import (
    COLORES,
    COLORES_MODULOS,
    FUENTE_ETIQUETA,
    estilo_campo_seccion,
)


class ClientesView(tk.Frame):
    """Gestiona clientes y permite consultar su historial de compras."""

    def __init__(self, parent: tk.Misc) -> None:
        """Construye el formulario, la búsqueda y la tabla de clientes.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
        super().__init__(parent, bg=COLORES["fondo"])
        self._color_seccion: str = COLORES_MODULOS["clientes"]
        self._estilo_entry: str = estilo_campo_seccion(
            self,
            self._color_seccion,
            clase_base="TEntry",
            prefijo="Clientes",
        )
        self._estilo_combo: str = estilo_campo_seccion(
            self,
            self._color_seccion,
            clase_base="TCombobox",
            prefijo="Clientes",
        )

        self._construir_encabezado()

        form = tk.LabelFrame(
            self,
            text="Nuevo cliente",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
            highlightbackground=COLORES["borde"],
            padx=14,
            pady=10,
        )
        form.pack(fill="x", padx=24, pady=(0, 10))

        tk.Label(
            form,
            text="Nombre *",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).grid(row=0, column=0, sticky="w", padx=(0, 10), pady=5)
        self.nombre_var = tk.StringVar()
        entrada_nombre = ttk.Entry(
            form,
            textvariable=self.nombre_var,
            width=35,
            style=self._estilo_entry,
        )
        entrada_nombre.grid(row=0, column=1, sticky="w", pady=5)

        tk.Label(
            form,
            text="Teléfono *",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).grid(row=1, column=0, sticky="w", padx=(0, 10), pady=5)
        self.telefono_var = tk.StringVar()
        entrada_telefono = ttk.Entry(
            form,
            textvariable=self.telefono_var,
            width=35,
            style=self._estilo_entry,
        )
        entrada_telefono.grid(row=1, column=1, sticky="w", pady=5)
        entrada_telefono.bind("<Return>", lambda _event: self.insertar_cliente())

        buttons = tk.Frame(self, bg=COLORES["fondo"])
        buttons.pack(fill="x", padx=24, pady=5)

        crear_boton(
            buttons,
            "Insertar cliente",
            self.insertar_cliente,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=5,
        ).pack(side="left", padx=(0, 8))
        crear_boton(
            buttons,
            "Limpiar",
            self.limpiar_formulario,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=5,
        ).pack(side="left", padx=(0, 8))
        crear_boton(
            buttons,
            "Editar seleccionado",
            self.editar_cliente,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=5,
        ).pack(side="left", padx=(0, 8))
        crear_boton(
            buttons,
            "Eliminar seleccionado",
            self.eliminar_cliente,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=5,
        ).pack(side="left")
        crear_boton(
            buttons,
            "Historial de compras",
            self.ver_historial_cliente,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=5,
        ).pack(side="left", padx=(8, 0))

        busqueda = tk.Frame(self, bg=COLORES["fondo"])
        busqueda.pack(fill="x", padx=24, pady=(8, 0))
        tk.Label(
            busqueda,
            text="Buscar cliente (ID, nombre o teléfono):",
            bg=COLORES["fondo"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).pack(side="left")
        self.busqueda_var = tk.StringVar()
        self.busqueda_entry = ttk.Entry(
            busqueda,
            textvariable=self.busqueda_var,
            width=30,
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
            "Limpiar búsqueda",
            self.limpiar_busqueda,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=10,
            pady=4,
        ).pack(side="left", padx=4)

        table_container = tk.Frame(self, bg=COLORES["fondo"])
        table_container.pack(fill="both", expand=True, padx=24, pady=(10, 20))

        self.tabla = ttk.Treeview(
            table_container,
            columns=("id", "nombre", "telefono"),
            show="headings",
        )
        self.tabla.heading("id", text="ID")
        self.tabla.heading("nombre", text="Nombre")
        self.tabla.heading("telefono", text="Teléfono")
        self.tabla.column("id", width=60, anchor="center")
        self.tabla.column("nombre", width=180)
        self.tabla.column("telefono", width=150)
        self.tabla.pack(fill="both", expand=True)
        self.tabla.bind("<Double-1>", lambda _event: self.editar_cliente())

        self.refresh_table()

    def _construir_encabezado(self) -> None:
        """Construye la cabecera superior de la vista con acento de sección."""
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
            text="Gestión de clientes",
            bg=COLORES["fondo"],
            fg=COLORES["texto"],
            font=("Segoe UI", 16, "bold"),
        ).pack(anchor="w")

        tk.Label(
            textos,
            text="Registro, búsqueda e historial de compras",
            bg=COLORES["fondo"],
            fg=COLORES["texto_secundario"],
            font=FUENTE_ETIQUETA,
        ).pack(anchor="w", pady=(2, 0))

    def limpiar_formulario(self) -> None:
        """Vacía los campos de nombre y teléfono del formulario."""
        self.nombre_var.set("")
        self.telefono_var.set("")

    def limpiar_busqueda(self) -> None:
        """Limpia el término de búsqueda y actualiza la tabla de clientes."""
        self.busqueda_var.set("")
        self.refresh_table()

    def insertar_cliente(self) -> None:
        """Valida y crea un cliente con nombre y teléfono obligatorios."""
        nombre = self.nombre_var.get().strip()
        telefono = self.telefono_var.get().strip()

        if not nombre or not telefono:
            messagebox.showwarning(
                "Datos incompletos",
                "El nombre y el teléfono del cliente son obligatorios.",
                parent=self,
            )
            return

        try:
            ClienteController.crear(nombre, telefono)
            self.refresh_table()
            self.limpiar_formulario()
            messagebox.showinfo(
                "Cliente insertado",
                "Cliente creado correctamente.",
                parent=self,
            )
        except (ValueError, ErrorColibri) as exc:
            messagebox.showerror("Error de validación", str(exc), parent=self)
        except Exception as exc:  # pragma: no cover
            messagebox.showerror(
                "Error",
                f"No se pudo insertar el cliente: {exc}",
                parent=self,
            )

    def editar_cliente(self) -> None:
        """Abre un formulario modal para editar nombre y teléfono del cliente seleccionado."""
        selected = self.tabla.selection()
        if not selected:
            messagebox.showwarning(
                "Sin selección",
                "Selecciona un cliente para editar.",
                parent=self,
            )
            return

        cliente_id = int(self.tabla.item(selected[0], "values")[0])
        try:
            cliente = ClienteController.obtener_por_id(cliente_id)
        except (ErrorColibri, ValueError) as exc:
            messagebox.showerror("Cliente no encontrado", str(exc), parent=self)
            self.refresh_table()
            return

        if not cliente:
            messagebox.showerror(
                "Cliente no encontrado",
                "Actualiza la lista e inténtalo de nuevo.",
                parent=self,
            )
            self.refresh_table()
            return

        ventana = tk.Toplevel(self)
        ventana.title("Editar cliente")
        ventana.configure(bg=COLORES["fondo"])
        ventana.transient(self.winfo_toplevel())
        ventana.resizable(False, False)
        ventana.grab_set()

        form = tk.Frame(ventana, bg=COLORES["superficie"], padx=18, pady=16)
        form.pack(fill="both", expand=True)

        variables: dict[str, tk.StringVar] = {
            "Nombre": tk.StringVar(value=str(cliente.get("nombre") or "")),
            "Teléfono": tk.StringVar(value=str(cliente.get("telefono") or "")),
        }
        for fila, (etiqueta, variable) in enumerate(variables.items()):
            tk.Label(
                form,
                text=f"{etiqueta} *",
                bg=COLORES["superficie"],
                fg=COLORES["texto"],
                font=FUENTE_ETIQUETA,
            ).grid(row=fila, column=0, sticky="w", pady=5, padx=(0, 10))
            ttk.Entry(
                form,
                textvariable=variable,
                width=34,
                style=self._estilo_entry,
            ).grid(row=fila, column=1, pady=5)

        def guardar_cambios() -> None:
            """Guarda los datos editados del cliente y refresca la tabla."""
            nuevo_nombre = variables["Nombre"].get().strip()
            nuevo_telefono = variables["Teléfono"].get().strip()
            if not nuevo_nombre or not nuevo_telefono:
                messagebox.showwarning(
                    "Datos incompletos",
                    "El nombre y el teléfono del cliente son obligatorios.",
                    parent=ventana,
                )
                return

            try:
                ClienteController.actualizar(
                    cliente_id,
                    nombre=nuevo_nombre,
                    telefono=nuevo_telefono,
                )
            except (ValueError, ErrorColibri) as exc:
                messagebox.showerror("Error de validación", str(exc), parent=ventana)
                return
            except Exception as exc:  # pragma: no cover
                messagebox.showerror(
                    "Error",
                    f"No se pudo actualizar el cliente: {exc}",
                    parent=ventana,
                )
                return

            ventana.destroy()
            self.refresh_table()
            messagebox.showinfo(
                "Cliente actualizado",
                "Cliente actualizado correctamente.",
                parent=self,
            )

        acciones = tk.Frame(form, bg=COLORES["superficie"])
        acciones.grid(
            row=len(variables),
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
            "Guardar cambios",
            guardar_cambios,
            variante="primario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=5,
        ).pack(side="right")

    def eliminar_cliente(self) -> None:
        """Solicita confirmación y elimina el cliente seleccionado."""
        selected = self.tabla.selection()
        if not selected:
            messagebox.showwarning(
                "Sin selección",
                "Selecciona un cliente antes de eliminar.",
                parent=self,
            )
            return
        cliente_id = int(self.tabla.item(selected[0], "values")[0])

        confirmacion = messagebox.askyesno(
            "Confirmar eliminación",
            f"¿Deseas eliminar al cliente ID {cliente_id}?",
            parent=self,
        )
        if not confirmacion:
            return

        try:
            ClienteController.eliminar(cliente_id)
            self.refresh_table()
            self.limpiar_formulario()
            messagebox.showinfo(
                "Cliente eliminado",
                "Cliente eliminado correctamente.",
                parent=self,
            )
        except (ValueError, ErrorColibri) as exc:
            messagebox.showerror("No se pudo eliminar", str(exc), parent=self)
        except Exception as exc:  # pragma: no cover
            messagebox.showerror(
                "Error",
                f"No se pudo eliminar el cliente: {exc}",
                parent=self,
            )

    def ver_historial_cliente(self) -> None:
        """Muestra en una ventana el historial de ventas del cliente seleccionado."""
        selected = self.tabla.selection()
        if not selected:
            messagebox.showwarning(
                "Sin selección",
                "Selecciona un cliente para consultar su historial.",
                parent=self,
            )
            return

        cliente_id = int(self.tabla.item(selected[0], "values")[0])
        try:
            historial = ClienteController.historial_compras(cliente_id)
        except (ValueError, ErrorColibri) as exc:
            messagebox.showerror("Error de consulta", str(exc), parent=self)
            return
        except Exception as exc:  # pragma: no cover
            messagebox.showerror(
                "Error",
                f"No se pudo cargar el historial: {exc}",
                parent=self,
            )
            return

        ventana = tk.Toplevel(self)
        ventana.title("Historial de compras del cliente")
        ventana.configure(bg=COLORES["fondo"])
        ventana.transient(self.winfo_toplevel())
        ventana.geometry("900x360")

        tabla = ttk.Treeview(
            ventana,
            columns=("ticket", "fecha", "productos", "total"),
            show="headings",
        )
        for columna, titulo in (
            ("ticket", "Ticket"),
            ("fecha", "Fecha"),
            ("productos", "Productos"),
            ("total", "Total"),
        ):
            tabla.heading(columna, text=titulo)
        tabla.column("ticket", width=90, anchor="center")
        tabla.column("fecha", width=180)
        tabla.column("productos", width=500)
        tabla.column("total", width=100, anchor="e")
        tabla.pack(fill="both", expand=True, padx=12, pady=12)

        for venta in historial:
            productos = ", ".join(
                f"{detalle['producto']} x {detalle['cantidad']}"
                for detalle in venta.get("productos") or []
            )
            total = float(venta.get("total") or 0.0)
            tabla.insert(
                "",
                "end",
                values=(
                    f"#{venta['venta_id']}",
                    venta.get("fecha") or "",
                    productos,
                    f"${total:.2f}",
                ),
            )
        if not historial:
            messagebox.showinfo(
                "Sin compras",
                "Este cliente todavía no tiene compras registradas.",
                parent=ventana,
            )

    def refresh_table(self) -> None:
        """Limpia y repuebla la tabla con la búsqueda actual de clientes."""
        for row in self.tabla.get_children():
            self.tabla.delete(row)

        termino = self.busqueda_var.get().strip()
        for cliente in ClienteController.buscar(termino):
            self.tabla.insert(
                "",
                "end",
                values=(
                    cliente["id"],
                    cliente["nombre"],
                    cliente["telefono"],
                ),
            )
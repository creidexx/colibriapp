"""Vista para crear, buscar, editar y consultar clientes."""

import tkinter as tk
from tkinter import messagebox, ttk

from controllers.clientes_controller import ClienteController
from views.theme import (
    COLORES,
    COLORES_MODULOS,
    FUENTE_ETIQUETA,
    crear_boton,
    crear_encabezado_vista,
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
        self._color_seccion = COLORES_MODULOS["clientes"]
        self._estilo_entry = estilo_campo_seccion(
            self, self._color_seccion, clase_base="TEntry", prefijo="Clientes"
        )
        self._estilo_combo = estilo_campo_seccion(
            self, self._color_seccion, clase_base="TCombobox", prefijo="Clientes"
        )
        self.controller = ClienteController()
        color_seccion = COLORES_MODULOS["clientes"]

        crear_encabezado_vista(
            self,
            titulo="Gestión de clientes",
            subtitulo="Registro, búsqueda e historial de compras",
            color_acento=color_seccion,
        )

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
        ttk.Entry(
            form,
            textvariable=self.nombre_var,
            width=35,
            style=self._estilo_entry,
        ).grid(row=0, column=1, sticky="w", pady=5)

        tk.Label(
            form,
            text="Teléfono *",
            bg=COLORES["superficie"],
            fg=COLORES["texto"],
            font=FUENTE_ETIQUETA,
        ).grid(row=1, column=0, sticky="w", padx=(0, 10), pady=5)
        self.telefono_var = tk.StringVar()
        ttk.Entry(
            form,
            textvariable=self.telefono_var,
            width=35,
            style=self._estilo_entry,
        ).grid(row=1, column=1, sticky="w", pady=5)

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
        self.tabla.column("nombre", width=160)
        self.tabla.column("telefono", width=140)
        self.tabla.pack(fill="both", expand=True)
        self.tabla.bind("<Double-1>", lambda _event: self.editar_cliente())

        self.refresh_table()

    def limpiar_formulario(self) -> None:
        """Vacía los campos de nombre y teléfono."""
        self.nombre_var.set("")
        self.telefono_var.set("")

    def limpiar_busqueda(self) -> None:
        """Limpia el término de búsqueda y actualiza la tabla."""
        self.busqueda_var.set("")
        self.refresh_table()

    def insertar_cliente(self) -> None:
        """Valida y crea un cliente con los campos del formulario."""
        nombre = self.nombre_var.get().strip()
        telefono = self.telefono_var.get().strip()

        if not nombre or not telefono:
            messagebox.showwarning(
                "Datos incompletos",
                "El nombre y el teléfono del cliente son obligatorios.",
            )
            return

        try:
            self.controller.crear(nombre, telefono)
            self.refresh_table()
            self.limpiar_formulario()
            messagebox.showinfo("Cliente insertado", "Cliente creado correctamente.")
        except ValueError as exc:
            messagebox.showerror("Error de validación", str(exc))
        except Exception as exc:  # pragma: no cover
            messagebox.showerror("Error", f"No se pudo insertar el cliente: {exc}")

    def editar_cliente(self) -> None:
        """Abre un formulario modal para editar el cliente seleccionado."""
        selected = self.tabla.selection()
        if not selected:
            messagebox.showwarning("Sin selección", "Selecciona un cliente para editar.")
            return

        cliente_id = int(self.tabla.item(selected[0], "values")[0])
        cliente = self.controller.obtener_por_id(cliente_id)
        if cliente is None:
            messagebox.showerror("Cliente no encontrado", "Actualiza la lista e inténtalo de nuevo.")
            self.refresh_table()
            return

        color_seccion = COLORES_MODULOS["clientes"]
        ventana = tk.Toplevel(self)
        ventana.title("Editar cliente")
        ventana.configure(bg=COLORES["fondo"])
        ventana.transient(self.winfo_toplevel())
        ventana.resizable(False, False)
        ventana.grab_set()
        form = tk.Frame(ventana, bg=COLORES["superficie"], padx=18, pady=16)
        form.pack(fill="both", expand=True)
        variables = {
            "Nombre": tk.StringVar(value=cliente["nombre"]),
            "Teléfono": tk.StringVar(value=cliente["telefono"]),
        }
        for fila, (etiqueta, variable) in enumerate(variables.items()):
            tk.Label(form, text=etiqueta, bg=COLORES["superficie"], fg=COLORES["texto"]).grid(
                row=fila, column=0, sticky="w", pady=5, padx=(0, 10)
            )
            ttk.Entry(
                form,
                textvariable=variable,
                width=34,
                style=self._estilo_entry,
            ).grid(row=fila, column=1, pady=5)

        def guardar_cambios() -> None:
            """Guarda los datos editados y actualiza la tabla de clientes."""
            try:
                actualizado = self.controller.actualizar(
                    cliente_id,
                    nombre=variables["Nombre"].get(),
                    telefono=variables["Teléfono"].get(),
                )
                if actualizado is None:
                    raise ValueError("El cliente ya no existe.")
            except ValueError as exc:
                messagebox.showerror("Error de validación", str(exc), parent=ventana)
                return
            except Exception as exc:  # pragma: no cover
                messagebox.showerror("Error", f"No se pudo actualizar el cliente: {exc}", parent=ventana)
                return

            ventana.destroy()
            self.refresh_table()
            messagebox.showinfo("Cliente actualizado", "Cliente actualizado correctamente.")

        acciones = tk.Frame(form, bg=COLORES["superficie"])
        acciones.grid(row=len(variables), column=0, columnspan=2, sticky="e", pady=(12, 0))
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
            messagebox.showwarning("Sin selección", "Selecciona un cliente antes de eliminar.")
            return
        cliente_id = int(self.tabla.item(selected[0], "values")[0])

        confirmacion = messagebox.askyesno(
            "Confirmar eliminación",
            f"¿Deseas eliminar al cliente ID {cliente_id}?",
        )
        if not confirmacion:
            return

        try:
            self.controller.eliminar(cliente_id)
            self.refresh_table()
            self.limpiar_formulario()
            messagebox.showinfo("Cliente eliminado", "Cliente eliminado correctamente.")
        except Exception as exc:  # pragma: no cover
            messagebox.showerror("Error", f"No se pudo eliminar el cliente: {exc}")

    def ver_historial_cliente(self) -> None:
        """Muestra en una ventana el historial de ventas del cliente seleccionado."""
        selected = self.tabla.selection()
        if not selected:
            messagebox.showwarning(
                "Sin selección",
                "Selecciona un cliente para consultar su historial.",
            )
            return

        cliente_id = int(self.tabla.item(selected[0], "values")[0])
        try:
            historial = self.controller.historial_compras(cliente_id)
        except Exception as exc:  # pragma: no cover
            messagebox.showerror("Error", f"No se pudo cargar el historial: {exc}")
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
                for detalle in venta["productos"]
            )
            tabla.insert(
                "",
                "end",
                values=(
                    f"#{venta['venta_id']}",
                    venta["fecha"] or "",
                    productos,
                    f"${venta['total']:.2f}",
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

        termino = self.busqueda_var.get().strip().casefold()
        for cliente in self.controller.buscar(termino):
            self.tabla.insert(
                "",
                "end",
                values=(
                    cliente["id"],
                    cliente["nombre"],
                    cliente["telefono"],
                ),
            )
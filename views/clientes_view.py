import tkinter as tk
from tkinter import messagebox, ttk

from controllers.clientes_controller import ClienteController


class ClientesView(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="white")
        self.controller = ClienteController()

        tk.Label(self, text="Gestión de clientes", font=("Arial", 18, "bold")).pack(pady=(20, 10))

        form = tk.LabelFrame(self, text="Nuevo cliente", bg="white", padx=12, pady=8)
        form.pack(fill="x", padx=20, pady=(0, 10))

        tk.Label(form, text="Nombre", bg="white").grid(row=0, column=0, sticky="w", padx=(0, 10), pady=5)
        self.nombre_var = tk.StringVar()
        tk.Entry(form, textvariable=self.nombre_var, width=35).grid(row=0, column=1, sticky="w", pady=5)

        tk.Label(form, text="Teléfono", bg="white").grid(row=1, column=0, sticky="w", padx=(0, 10), pady=5)
        self.telefono_var = tk.StringVar()
        tk.Entry(form, textvariable=self.telefono_var, width=35).grid(row=1, column=1, sticky="w", pady=5)

        tk.Label(form, text="WhatsApp", bg="white").grid(row=2, column=0, sticky="w", padx=(0, 10), pady=5)
        self.whatsapp_var = tk.StringVar()
        tk.Entry(form, textvariable=self.whatsapp_var, width=35).grid(row=2, column=1, sticky="w", pady=5)

        tk.Label(form, text="Correo electrónico", bg="white").grid(row=3, column=0, sticky="w", padx=(0, 10), pady=5)
        self.correo_var = tk.StringVar()
        tk.Entry(form, textvariable=self.correo_var, width=35).grid(row=3, column=1, sticky="w", pady=5)

        buttons = tk.Frame(self, bg="white")
        buttons.pack(fill="x", padx=20, pady=5)

        ttk.Button(buttons, text="Insertar cliente", command=self.insertar_cliente).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(buttons, text="Limpiar", command=self.limpiar_formulario).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(buttons, text="Editar seleccionado", command=self.editar_cliente).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(buttons, text="Eliminar seleccionado", command=self.eliminar_cliente).pack(
            side="left"
        )

        busqueda = tk.Frame(self, bg="white")
        busqueda.pack(fill="x", padx=20, pady=(5, 0))
        tk.Label(busqueda, text="Buscar cliente (ID, nombre o contacto):", bg="white").pack(
            side="left"
        )
        self.busqueda_var = tk.StringVar()
        self.busqueda_entry = tk.Entry(busqueda, textvariable=self.busqueda_var, width=30)
        self.busqueda_entry.pack(side="left", padx=8)
        self.busqueda_entry.bind("<Return>", lambda _event: self.refresh_table())
        ttk.Button(busqueda, text="Buscar", command=self.refresh_table).pack(side="left", padx=4)
        ttk.Button(busqueda, text="Limpiar búsqueda", command=self.limpiar_busqueda).pack(
            side="left", padx=4
        )

        table_container = tk.Frame(self, bg="white")
        table_container.pack(fill="both", expand=True, padx=20, pady=(10, 20))

        self.tabla = ttk.Treeview(
            table_container,
            columns=("id", "nombre", "telefono", "whatsapp", "correo"),
            show="headings",
        )
        self.tabla.heading("id", text="ID")
        self.tabla.heading("nombre", text="Nombre")
        self.tabla.heading("telefono", text="Teléfono")
        self.tabla.heading("whatsapp", text="WhatsApp")
        self.tabla.heading("correo", text="Correo electrónico")
        self.tabla.column("id", width=60, anchor="center")
        self.tabla.column("nombre", width=160)
        self.tabla.column("telefono", width=120)
        self.tabla.column("whatsapp", width=120)
        self.tabla.column("correo", width=180)
        self.tabla.pack(fill="both", expand=True)
        self.tabla.bind("<Double-1>", lambda _event: self.editar_cliente())

        self.refresh_table()

    def limpiar_formulario(self):
        self.nombre_var.set("")
        self.telefono_var.set("")
        self.whatsapp_var.set("")
        self.correo_var.set("")

    def limpiar_busqueda(self):
        self.busqueda_var.set("")
        self.refresh_table()

    def insertar_cliente(self):
        nombre = self.nombre_var.get().strip()
        telefono = self.telefono_var.get().strip()
        whatsapp = self.whatsapp_var.get().strip()
        correo = self.correo_var.get().strip()

        if not nombre:
            messagebox.showwarning(
                "Datos incompletos", "El nombre del cliente es obligatorio."
            )
            return

        try:
            self.controller.crear(nombre, telefono, whatsapp, correo)
            self.refresh_table()
            self.limpiar_formulario()
            messagebox.showinfo("Cliente insertado", "Cliente creado correctamente.")
        except ValueError as exc:
            messagebox.showerror("Error de validación", str(exc))
        except Exception as exc:  # pragma: no cover
            messagebox.showerror("Error", f"No se pudo insertar el cliente: {exc}")

    def editar_cliente(self):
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

        ventana = tk.Toplevel(self)
        ventana.title("Editar cliente")
        ventana.transient(self.winfo_toplevel())
        ventana.resizable(False, False)
        ventana.grab_set()
        form = tk.Frame(ventana, padx=18, pady=16)
        form.pack(fill="both", expand=True)
        variables = {
            "Nombre": tk.StringVar(value=cliente.nombre),
            "Teléfono": tk.StringVar(value=cliente.telefono or ""),
            "WhatsApp": tk.StringVar(value=cliente.whatsapp or ""),
            "Correo electrónico": tk.StringVar(value=cliente.correo_electronico or ""),
        }
        for fila, (etiqueta, variable) in enumerate(variables.items()):
            tk.Label(form, text=etiqueta).grid(row=fila, column=0, sticky="w", pady=5, padx=(0, 10))
            tk.Entry(form, textvariable=variable, width=34).grid(row=fila, column=1, pady=5)

        def guardar_cambios():
            try:
                actualizado = self.controller.actualizar(
                    cliente_id,
                    nombre=variables["Nombre"].get(),
                    telefono=variables["Teléfono"].get(),
                    whatsapp=variables["WhatsApp"].get(),
                    correo_electronico=variables["Correo electrónico"].get(),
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

        acciones = tk.Frame(form)
        acciones.grid(row=len(variables), column=0, columnspan=2, sticky="e", pady=(12, 0))
        ttk.Button(acciones, text="Cancelar", command=ventana.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(acciones, text="Guardar cambios", command=guardar_cambios).pack(side="right")

    def eliminar_cliente(self):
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

    def refresh_table(self):
        for row in self.tabla.get_children():
            self.tabla.delete(row)

        termino = self.busqueda_var.get().strip().casefold()
        for cliente in self.controller.buscar(termino):
            self.tabla.insert(
                "",
                "end",
                values=(
                    cliente.id,
                    cliente.nombre,
                    cliente.telefono,
                    cliente.whatsapp,
                    cliente.correo_electronico,
                ),
            )

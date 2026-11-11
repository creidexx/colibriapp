import tkinter as tk
from tkinter import messagebox, ttk

from controllers.clientes_controller import ClienteController


class ClientesView(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="white")
        self.controller = ClienteController()
        self.selected_cliente_id = None

        tk.Label(self, text="Gestión de clientes", font=("Arial", 18, "bold")).pack(pady=(20, 10))

        form = tk.Frame(self, bg="white")
        form.pack(fill="x", padx=20, pady=(0, 10))

        tk.Label(form, text="Nombre", bg="white").grid(row=0, column=0, sticky="w", padx=(0, 10), pady=5)
        self.nombre_var = tk.StringVar()
        tk.Entry(form, textvariable=self.nombre_var, width=35).grid(row=0, column=1, sticky="w", pady=5)

        tk.Label(form, text="Correo", bg="white").grid(row=1, column=0, sticky="w", padx=(0, 10), pady=5)
        self.correo_var = tk.StringVar()
        tk.Entry(form, textvariable=self.correo_var, width=35).grid(row=1, column=1, sticky="w", pady=5)

        buttons = tk.Frame(self, bg="white")
        buttons.pack(fill="x", padx=20, pady=5)

        tk.Button(buttons, text="Guardar", command=self.guardar_cliente, width=12).pack(side="left", padx=(0, 10))
        tk.Button(buttons, text="Limpiar", command=self.limpiar_formulario, width=12).pack(side="left", padx=(0, 10))
        tk.Button(buttons, text="Eliminar seleccionado", command=self.eliminar_cliente, width=18).pack(side="left")

        table_container = tk.Frame(self, bg="white")
        table_container.pack(fill="both", expand=True, padx=20, pady=(10, 20))

        self.tabla = ttk.Treeview(table_container, columns=("id", "nombre", "correo"), show="headings")
        self.tabla.heading("id", text="ID")
        self.tabla.heading("nombre", text="Nombre")
        self.tabla.heading("correo", text="Correo")
        self.tabla.column("id", width=60, anchor="center")
        self.tabla.column("nombre", width=200)
        self.tabla.column("correo", width=260)
        self.tabla.pack(fill="both", expand=True)
        self.tabla.bind("<<TreeviewSelect>>", self.cargar_cliente_seleccionado)

        self.refresh_table()

    def limpiar_formulario(self):
        self.selected_cliente_id = None
        self.nombre_var.set("")
        self.correo_var.set("")
        self.tabla.selection_remove(self.tabla.selection())

    def guardar_cliente(self):
        nombre = self.nombre_var.get().strip()
        correo = self.correo_var.get().strip()

        if not nombre or not correo:
            messagebox.showwarning("Datos incompletos", "Nombre y correo son obligatorios.")
            return

        try:
            if self.selected_cliente_id is None:
                self.controller.crear(nombre, correo)
                messagebox.showinfo("Cliente guardado", "Cliente creado correctamente.")
            else:
                self.controller.actualizar(self.selected_cliente_id, nombre=nombre, correo=correo)
                messagebox.showinfo("Cliente actualizado", "Cliente actualizado correctamente.")
            self.refresh_table()
            self.limpiar_formulario()
        except ValueError as exc:
            messagebox.showerror("Error de validación", str(exc))
        except Exception as exc:  # pragma: no cover
            messagebox.showerror("Error", f"No se pudo guardar el cliente: {exc}")

    def cargar_cliente_seleccionado(self, event):
        selected = self.tabla.selection()
        if not selected:
            return

        item = self.tabla.item(selected[0])
        self.selected_cliente_id = int(item["values"][0])
        self.nombre_var.set(item["values"][1])
        self.correo_var.set(item["values"][2])

    def eliminar_cliente(self):
        if self.selected_cliente_id is None:
            messagebox.showwarning("Sin selección", "Selecciona un cliente antes de eliminar.")
            return

        confirmacion = messagebox.askyesno(
            "Confirmar eliminación",
            f"¿Deseas eliminar al cliente ID {self.selected_cliente_id}?",
        )
        if not confirmacion:
            return

        try:
            self.controller.eliminar(self.selected_cliente_id)
            self.refresh_table()
            self.limpiar_formulario()
            messagebox.showinfo("Cliente eliminado", "Cliente eliminado correctamente.")
        except Exception as exc:  # pragma: no cover
            messagebox.showerror("Error", f"No se pudo eliminar el cliente: {exc}")

    def refresh_table(self):
        for row in self.tabla.get_children():
            self.tabla.delete(row)

        for cliente in self.controller.listar():
            self.tabla.insert(
                "",
                "end",
                values=(cliente.id, cliente.nombre, cliente.correo_electronico),
            )

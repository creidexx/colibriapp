import tkinter as tk
from tkinter import messagebox, ttk

from controllers.proveedor_controller import ProveedorController


class ProveedoresView(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="white")
        self.controller = ProveedorController()
        self.selected_proveedor_id = None

        tk.Label(self, text="Gestión de proveedores", font=("Arial", 18, "bold")).pack(pady=(20, 10))

        form = tk.Frame(self, bg="white")
        form.pack(fill="x", padx=20, pady=(0, 10))

        tk.Label(form, text="Nombre", bg="white").grid(row=0, column=0, sticky="w", padx=(0, 10), pady=5)
        self.nombre_var = tk.StringVar()
        tk.Entry(form, textvariable=self.nombre_var, width=35).grid(row=0, column=1, sticky="w", pady=5)

        tk.Label(form, text="Asesor", bg="white").grid(row=1, column=0, sticky="w", padx=(0, 10), pady=5)
        self.asesor_var = tk.StringVar()
        tk.Entry(form, textvariable=self.asesor_var, width=35).grid(row=1, column=1, sticky="w", pady=5)

        tk.Label(form, text="Teléfono del asesor", bg="white").grid(row=2, column=0, sticky="w", padx=(0, 10), pady=5)
        self.telefono_var = tk.StringVar()
        tk.Entry(form, textvariable=self.telefono_var, width=35).grid(row=2, column=1, sticky="w", pady=5)

        tk.Label(form, text="WhatsApp del asesor", bg="white").grid(row=3, column=0, sticky="w", padx=(0, 10), pady=5)
        self.whatsapp_var = tk.StringVar()
        tk.Entry(form, textvariable=self.whatsapp_var, width=35).grid(row=3, column=1, sticky="w", pady=5)

        buttons = tk.Frame(self, bg="white")
        buttons.pack(fill="x", padx=20, pady=5)

        tk.Button(buttons, text="Guardar", command=self.guardar_proveedor, width=12).pack(side="left", padx=(0, 10))
        tk.Button(buttons, text="Limpiar", command=self.limpiar_formulario, width=12).pack(side="left", padx=(0, 10))
        tk.Button(buttons, text="Eliminar seleccionado", command=self.eliminar_proveedor, width=18).pack(side="left")

        table_container = tk.Frame(self, bg="white")
        table_container.pack(fill="both", expand=True, padx=20, pady=(10, 20))

        self.tabla = ttk.Treeview(
            table_container, columns=("id", "nombre", "asesor", "telefono", "whatsapp"), show="headings"
        )
        self.tabla.heading("id", text="ID")
        self.tabla.heading("nombre", text="Nombre")
        self.tabla.heading("asesor", text="Asesor")
        self.tabla.heading("telefono", text="Teléfono")
        self.tabla.heading("whatsapp", text="WhatsApp")
        self.tabla.column("id", width=60, anchor="center")
        self.tabla.column("nombre", width=200)
        self.tabla.column("asesor", width=180)
        self.tabla.column("telefono", width=140)
        self.tabla.column("whatsapp", width=140)
        self.tabla.pack(fill="both", expand=True)
        self.tabla.bind("<<TreeviewSelect>>", self.cargar_proveedor_seleccionado)

        self.refresh_table()

    def limpiar_formulario(self):
        self.selected_proveedor_id = None
        self.nombre_var.set("")
        self.asesor_var.set("")
        self.telefono_var.set("")
        self.whatsapp_var.set("")
        self.tabla.selection_remove(self.tabla.selection())

    def guardar_proveedor(self):
        nombre = self.nombre_var.get().strip()
        asesor = self.asesor_var.get().strip()
        telefono = self.telefono_var.get().strip()
        whatsapp = self.whatsapp_var.get().strip()

        if not nombre or not asesor or not telefono or not whatsapp:
            messagebox.showwarning(
                "Datos incompletos",
                "Nombre del proveedor, asesor, teléfono y WhatsApp son obligatorios.",
            )
            return

        try:
            if self.selected_proveedor_id is None:
                self.controller.crear(nombre, asesor, telefono, whatsapp)
                messagebox.showinfo("Proveedor guardado", "Proveedor creado correctamente.")
            else:
                self.controller.actualizar(
                    self.selected_proveedor_id,
                    nombre=nombre,
                    asesor_nombre=asesor,
                    telefono=telefono,
                    whatsapp=whatsapp,
                )
                messagebox.showinfo("Proveedor actualizado", "Proveedor actualizado correctamente.")
            self.refresh_table()
            self.limpiar_formulario()
        except ValueError as exc:
            messagebox.showerror("Error de validación", str(exc))
        except Exception as exc:  # pragma: no cover
            messagebox.showerror("Error", f"No se pudo guardar el proveedor: {exc}")

    def cargar_proveedor_seleccionado(self, event):
        selected = self.tabla.selection()
        if not selected:
            return

        item = self.tabla.item(selected[0])
        self.selected_proveedor_id = int(item["values"][0])
        self.nombre_var.set(item["values"][1])
        self.asesor_var.set(item["values"][2] or "")
        self.telefono_var.set(item["values"][3] or "")
        self.whatsapp_var.set(item["values"][4] or "")

    def eliminar_proveedor(self):
        if self.selected_proveedor_id is None:
            messagebox.showwarning("Sin selección", "Selecciona un proveedor antes de eliminar.")
            return

        confirmacion = messagebox.askyesno(
            "Confirmar eliminación",
            f"¿Deseas eliminar el proveedor ID {self.selected_proveedor_id}?",
        )
        if not confirmacion:
            return

        try:
            self.controller.eliminar(self.selected_proveedor_id)
            self.refresh_table()
            self.limpiar_formulario()
            messagebox.showinfo("Proveedor eliminado", "Proveedor eliminado correctamente.")
        except Exception as exc:  # pragma: no cover
            messagebox.showerror("Error", f"No se pudo eliminar el proveedor: {exc}")

    def refresh_table(self):
        for row in self.tabla.get_children():
            self.tabla.delete(row)

        for proveedor in self.controller.listar():
            self.tabla.insert(
                "",
                "end",
                values=(
                    proveedor.id,
                    proveedor.nombre,
                    proveedor.asesor_nombre,
                    proveedor.telefono,
                    proveedor.whatsapp,
                ),
            )

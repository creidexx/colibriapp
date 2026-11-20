import tkinter as tk
from tkinter import messagebox, ttk

from controllers.venta_controller import VentaController


class VentasHistorialWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.controller = VentaController()
        self.title("Historial de ventas")
        self.withdraw()
        self.geometry("850x600")
        self.minsize(700, 440)
        self.transient(parent.winfo_toplevel())
        self.resizable(True, True)
        self.update_idletasks()
        self._centrar()
        self.bind("<Escape>", lambda _event: self.destroy())

        acciones = tk.Frame(self, padx=16, pady=10)
        acciones.pack(fill="x")
        self.resultados_var = tk.StringVar()
        tk.Label(acciones, textvariable=self.resultados_var).pack(side="left")
        ttk.Button(acciones, text="Actualizar", command=self.actualizar).pack(side="right")
        ttk.Button(
            acciones, text="Ver detalle", command=self.mostrar_detalle
        ).pack(side="right", padx=(0, 8))
        ttk.Button(
            acciones, text="Cerrar", command=self.destroy
        ).pack(side="right", padx=(0, 8))

        contenedor = tk.Frame(self, padx=16)
        contenedor.pack(fill="both", expand=True, pady=(0, 16))
        paneles = ttk.Panedwindow(contenedor, orient="vertical")
        paneles.pack(fill="both", expand=True)
        maestro = ttk.Frame(paneles)
        detalle = ttk.Frame(paneles)
        paneles.add(maestro, weight=3)
        paneles.add(detalle, weight=2)

        columnas = ("id", "fecha", "cliente", "total")
        self.tabla = ttk.Treeview(maestro, columns=columnas, show="headings")
        for columna, titulo in zip(
            columnas, ("Venta", "Fecha", "Cliente", "Total")
        ):
            self.tabla.heading(columna, text=titulo)
        self.tabla.column("id", width=75, anchor="center")
        self.tabla.column("fecha", width=170)
        self.tabla.column("cliente", width=260)
        self.tabla.column("total", width=120, anchor="e")
        self.tabla.pack(fill="both", expand=True)
        self.tabla.bind("<<TreeviewSelect>>", self.mostrar_detalle)
        self.tabla.bind("<Double-1>", self.mostrar_detalle)

        self.detalle_encabezado_var = tk.StringVar(value="Detalle de la venta")
        ttk.Label(
            detalle,
            textvariable=self.detalle_encabezado_var,
            font=("Arial", 10, "bold"),
        ).pack(anchor="w", pady=(6, 4))
        columnas_detalle = ("producto", "cantidad", "precio", "subtotal")
        self.tabla_detalle = ttk.Treeview(
            detalle, columns=columnas_detalle, show="headings", height=6
        )
        for columna, titulo in zip(
            columnas_detalle,
            ("Producto", "Cantidad", "Precio unitario", "Subtotal"),
        ):
            self.tabla_detalle.heading(columna, text=titulo)
        self.tabla_detalle.column("producto", width=300)
        self.tabla_detalle.column("cantidad", width=90, anchor="center")
        self.tabla_detalle.column("precio", width=130, anchor="e")
        self.tabla_detalle.column("subtotal", width=130, anchor="e")
        self.tabla_detalle.pack(fill="both", expand=True)
        self.total_detalle_var = tk.StringVar()
        ttk.Label(
            detalle, textvariable=self.total_detalle_var, font=("Arial", 10, "bold")
        ).pack(anchor="e", pady=(4, 0))

        self.actualizar()

    def mostrar_primero(self):
        self.update_idletasks()
        self._centrar()
        self.deiconify()
        self.lift()
        self.focus_force()
        try:
            self.grab_set()
        except tk.TclError:
            pass

    def actualizar(self):
        try:
            ventas = self.controller.listar()
            filas = [
                (
                    venta,
                    venta.fecha.strftime("%Y-%m-%d %H:%M") if venta.fecha else "",
                    venta.cliente.nombre if venta.cliente else "Venta mostrador",
                )
                for venta in ventas
            ]
        except Exception as exc:
            messagebox.showerror(
                "No se pudo consultar el historial", str(exc), parent=self
            )
            return

        self.tabla.delete(*self.tabla.get_children())
        self.tabla_detalle.delete(*self.tabla_detalle.get_children())
        self.detalle_encabezado_var.set("Detalle de la venta")
        self.total_detalle_var.set("")
        for venta, fecha, cliente in filas:
            self.tabla.insert(
                "",
                "end",
                iid=str(venta.id),
                values=(venta.id, fecha, cliente, f"${venta.total:.2f}"),
            )
        self.resultados_var.set(f"{len(filas)} venta(s)")

    def mostrar_detalle(self, _event=None):
        seleccion = self.tabla.selection()
        self.tabla_detalle.delete(*self.tabla_detalle.get_children())
        self.detalle_encabezado_var.set("Detalle de la venta")
        self.total_detalle_var.set("")
        if not seleccion:
            if _event is None:
                messagebox.showwarning(
                    "Sin selección",
                    "Selecciona una venta para consultar su detalle.",
                    parent=self,
                )
            return

        try:
            venta = self.controller.obtener_por_id(int(seleccion[0]))
        except Exception as exc:
            messagebox.showerror(
                "No se pudo consultar la venta", str(exc), parent=self
            )
            return
        if venta is None:
            messagebox.showerror(
                "Venta no encontrada", "Actualiza el historial e inténtalo de nuevo.", parent=self
            )
            self.actualizar()
            return

        cliente = venta.cliente.nombre if venta.cliente else "Venta mostrador"
        fecha = venta.fecha.strftime("%Y-%m-%d %H:%M") if venta.fecha else ""
        self.detalle_encabezado_var.set(
            f"Venta #{venta.id}  |  {fecha}  |  {cliente}"
        )

        for linea in venta.detalles:
            self.tabla_detalle.insert(
                "",
                "end",
                values=(
                    linea.producto.nombre,
                    linea.cantidad_vendida,
                    f"${linea.precio_unitario:.2f}",
                    f"${linea.subtotal:.2f}",
                ),
            )
        self.total_detalle_var.set(f"Total: ${venta.total:.2f}")

    def _centrar(self):
        padre = self.master.winfo_toplevel()
        px = padre.winfo_rootx()
        py = padre.winfo_rooty()
        pw = padre.winfo_width()
        ph = padre.winfo_height()
        ancho = self.winfo_width()
        alto = self.winfo_height()
        self.geometry(
            f"+{px + max(0, (pw - ancho) // 2)}"
            f"+{py + max(0, (ph - alto) // 2)}"
        )

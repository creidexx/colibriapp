import tkinter as tk
from tkinter import messagebox, ttk

from controllers.venta_controller import VentaController


class VentasHistorialWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.controller = VentaController()
        self.title("Historial de ventas")
        self.geometry("760x440")
        self.minsize(620, 340)
        self.transient(parent.winfo_toplevel())

        acciones = tk.Frame(self, padx=16, pady=10)
        acciones.pack(fill="x")
        self.resultados_var = tk.StringVar()
        tk.Label(acciones, textvariable=self.resultados_var).pack(side="left")
        ttk.Button(acciones, text="Actualizar", command=self.actualizar).pack(side="right")
        ttk.Button(
            acciones, text="Ver detalle", command=self.mostrar_detalle
        ).pack(side="right", padx=(0, 8))

        contenedor = tk.Frame(self, padx=16, pady=(0, 16))
        contenedor.pack(fill="both", expand=True)
        columnas = ("id", "fecha", "cliente", "total")
        self.tabla = ttk.Treeview(contenedor, columns=columnas, show="headings")
        for columna, titulo in zip(
            columnas, ("Venta", "Fecha", "Cliente", "Total")
        ):
            self.tabla.heading(columna, text=titulo)
        self.tabla.column("id", width=75, anchor="center")
        self.tabla.column("fecha", width=170)
        self.tabla.column("cliente", width=260)
        self.tabla.column("total", width=120, anchor="e")
        self.tabla.pack(fill="both", expand=True)
        self.tabla.bind("<Double-1>", self.mostrar_detalle)

        self.actualizar()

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
        if not seleccion:
            messagebox.showwarning(
                "Sin selección", "Selecciona una venta para consultar su detalle.", parent=self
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

        detalle = tk.Toplevel(self)
        detalle.title(f"Detalle de venta #{venta.id}")
        detalle.geometry("620x340")
        detalle.minsize(500, 260)
        detalle.transient(self)

        cliente = venta.cliente.nombre if venta.cliente else "Venta mostrador"
        fecha = venta.fecha.strftime("%Y-%m-%d %H:%M") if venta.fecha else ""
        tk.Label(
            detalle,
            text=f"Venta #{venta.id}  |  {fecha}  |  {cliente}",
            font=("Arial", 11, "bold"),
            anchor="w",
        ).pack(fill="x", padx=16, pady=(14, 8))

        columnas = ("producto", "cantidad", "precio", "subtotal")
        tabla = ttk.Treeview(detalle, columns=columnas, show="headings")
        for columna, titulo in zip(
            columnas, ("Producto", "Cantidad", "Precio unitario", "Subtotal")
        ):
            tabla.heading(columna, text=titulo)
        tabla.column("producto", width=250)
        tabla.column("cantidad", width=80, anchor="center")
        tabla.column("precio", width=120, anchor="e")
        tabla.column("subtotal", width=120, anchor="e")
        tabla.pack(fill="both", expand=True, padx=16, pady=(0, 8))

        for linea in venta.detalles:
            tabla.insert(
                "",
                "end",
                values=(
                    linea.producto.nombre,
                    linea.cantidad_vendida,
                    f"${linea.precio_unitario:.2f}",
                    f"${linea.subtotal:.2f}",
                ),
            )
        tk.Label(
            detalle,
            text=f"Total: ${venta.total:.2f}",
            font=("Arial", 12, "bold"),
            anchor="e",
        ).pack(fill="x", padx=16, pady=(0, 14))

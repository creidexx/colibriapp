import tkinter as tk
from tkinter import messagebox, ttk

from controllers.compra_controller import CompraController


class ComprasHistorialWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.controller = CompraController()
        self.title("Historial de compras")
        self.geometry("800x460")
        self.minsize(640, 340)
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
        columnas = ("id", "fecha", "proveedor", "total")
        self.tabla = ttk.Treeview(contenedor, columns=columnas, show="headings")
        for columna, titulo in zip(
            columnas, ("Compra", "Fecha", "Proveedor", "Total")
        ):
            self.tabla.heading(columna, text=titulo)
        self.tabla.column("id", width=75, anchor="center")
        self.tabla.column("fecha", width=170)
        self.tabla.column("proveedor", width=280)
        self.tabla.column("total", width=120, anchor="e")
        self.tabla.pack(fill="both", expand=True)
        self.tabla.bind("<Double-1>", self.mostrar_detalle)

        self.actualizar()

    def actualizar(self):
        try:
            compras = self.controller.listar()
            filas = [
                (
                    compra,
                    compra.fecha.strftime("%Y-%m-%d %H:%M") if compra.fecha else "",
                    compra.proveedor.nombre if compra.proveedor else "Proveedor eliminado",
                )
                for compra in compras
            ]
        except Exception as exc:
            messagebox.showerror(
                "No se pudo consultar el historial", str(exc), parent=self
            )
            return

        self.tabla.delete(*self.tabla.get_children())
        for compra, fecha, proveedor in filas:
            self.tabla.insert(
                "",
                "end",
                iid=str(compra.id),
                values=(compra.id, fecha, proveedor, f"${compra.total:.2f}"),
            )
        self.resultados_var.set(f"{len(filas)} compra(s)")

    def mostrar_detalle(self, _event=None):
        seleccion = self.tabla.selection()
        if not seleccion:
            messagebox.showwarning(
                "Sin selección", "Selecciona una compra para consultar su detalle.", parent=self
            )
            return

        try:
            compra = self.controller.obtener_por_id(int(seleccion[0]))
        except Exception as exc:
            messagebox.showerror(
                "No se pudo consultar la compra", str(exc), parent=self
            )
            return
        if compra is None:
            messagebox.showerror(
                "Compra no encontrada",
                "Actualiza el historial e inténtalo de nuevo.",
                parent=self,
            )
            self.actualizar()
            return

        detalle = tk.Toplevel(self)
        detalle.title(f"Detalle de compra #{compra.id}")
        detalle.geometry("640x360")
        detalle.minsize(520, 280)
        detalle.transient(self)

        proveedor = compra.proveedor.nombre if compra.proveedor else "Proveedor eliminado"
        fecha = compra.fecha.strftime("%Y-%m-%d %H:%M") if compra.fecha else ""
        tk.Label(
            detalle,
            text=f"Compra #{compra.id}  |  {fecha}  |  {proveedor}",
            font=("Arial", 11, "bold"),
            anchor="w",
        ).pack(fill="x", padx=16, pady=(14, 8))

        columnas = ("producto", "cantidad", "costo", "subtotal")
        tabla = ttk.Treeview(detalle, columns=columnas, show="headings")
        for columna, titulo in zip(
            columnas, ("Producto", "Cantidad", "Costo unitario", "Subtotal")
        ):
            tabla.heading(columna, text=titulo)
        tabla.column("producto", width=270)
        tabla.column("cantidad", width=80, anchor="center")
        tabla.column("costo", width=120, anchor="e")
        tabla.column("subtotal", width=120, anchor="e")
        tabla.pack(fill="both", expand=True, padx=16, pady=(0, 8))

        for linea in compra.detalles:
            tabla.insert(
                "",
                "end",
                values=(
                    linea.producto.nombre,
                    linea.cantidad,
                    f"${linea.costo_unitario:.2f}",
                    f"${linea.subtotal:.2f}",
                ),
            )
        tk.Label(
            detalle,
            text=f"Total: ${compra.total:.2f}",
            font=("Arial", 12, "bold"),
            anchor="e",
        ).pack(fill="x", padx=16, pady=(0, 14))

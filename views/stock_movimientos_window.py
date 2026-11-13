import tkinter as tk
from tkinter import messagebox, ttk

from controllers.stock_controller import StockController


class StockMovimientosWindow(tk.Toplevel):
    TIPOS = {
        "compra": "Compra",
        "inventario_inicial": "Inventario inicial",
        "entrada_extra": "Entrada extra",
    }

    def __init__(self, parent):
        super().__init__(parent)
        self.title("Movimientos de inventario")
        self.geometry("900x480")
        self.minsize(680, 350)
        self.transient(parent.winfo_toplevel())
        self.entradas = []

        acciones = tk.Frame(self, padx=16, pady=10)
        acciones.pack(fill="x")
        tk.Label(
            acciones, text="Buscar por movimiento, producto o motivo:"
        ).pack(side="left")
        self.busqueda_var = tk.StringVar()
        entrada_busqueda = tk.Entry(
            acciones, textvariable=self.busqueda_var, width=28
        )
        entrada_busqueda.pack(side="left", padx=8)
        entrada_busqueda.bind("<Return>", lambda _event: self.buscar())
        ttk.Button(acciones, text="Buscar", command=self.buscar).pack(
            side="left", padx=(0, 4)
        )
        ttk.Button(acciones, text="Limpiar", command=self.limpiar_busqueda).pack(
            side="left"
        )
        ttk.Button(acciones, text="Actualizar", command=self.actualizar).pack(
            side="right"
        )
        self.resultados_var = tk.StringVar()
        tk.Label(self, textvariable=self.resultados_var, anchor="w").pack(
            fill="x", padx=16, pady=(0, 6)
        )

        contenedor = tk.Frame(self, padx=16, pady=(0, 16))
        contenedor.pack(fill="both", expand=True)
        columnas = ("id", "fecha", "producto", "tipo", "ingresado", "disponible", "motivo")
        self.tabla = ttk.Treeview(contenedor, columns=columnas, show="headings")
        for columna, titulo in zip(
            columnas,
            ("Movimiento", "Fecha", "Producto", "Tipo", "Ingresado", "Disponible", "Motivo"),
        ):
            self.tabla.heading(columna, text=titulo)
        self.tabla.column("id", width=80, anchor="center")
        self.tabla.column("fecha", width=145)
        self.tabla.column("producto", width=190)
        self.tabla.column("tipo", width=130)
        self.tabla.column("ingresado", width=90, anchor="center")
        self.tabla.column("disponible", width=90, anchor="center")
        self.tabla.column("motivo", width=180)
        self.tabla.pack(fill="both", expand=True)

        self.actualizar()

    def actualizar(self):
        try:
            self.entradas = StockController.listar_entradas()
        except Exception as exc:
            messagebox.showerror(
                "No se pudieron consultar los movimientos", str(exc), parent=self
            )
            return
        self.buscar()

    def buscar(self):
        termino = self.busqueda_var.get().strip().casefold()
        self.tabla.delete(*self.tabla.get_children())
        resultados = [
            entrada
            for entrada in self.entradas
            if not termino
            or any(
                termino in str(valor or "").casefold()
                for valor in (
                    entrada.id,
                    entrada.producto_id,
                    entrada.producto.nombre,
                    entrada.tipo,
                    entrada.motivo,
                )
            )
        ]
        for entrada in resultados:
            fecha = entrada.fecha.strftime("%Y-%m-%d %H:%M") if entrada.fecha else ""
            self.tabla.insert(
                "",
                "end",
                iid=str(entrada.id),
                values=(
                    entrada.id,
                    fecha,
                    f"{entrada.producto_id} - {entrada.producto.nombre}",
                    self.TIPOS.get(entrada.tipo, entrada.tipo),
                    entrada.cantidad_ingresada,
                    entrada.cantidad_restante,
                    entrada.motivo or "",
                ),
            )
        self.resultados_var.set(f"{len(resultados)} movimiento(s)")

    def limpiar_busqueda(self):
        self.busqueda_var.set("")
        self.buscar()

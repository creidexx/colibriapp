import tkinter as tk
from tkinter import messagebox, ttk

from controllers.producto_controller import ProductoController
from controllers.stock_controller import StockController


class EntradasExtraView(tk.Frame):
    TIPOS = (
        ("Inventario inicial", "inventario_inicial"),
        ("Entrada extra", "entrada_extra"),
        ("Salida extra / merma", "salida_extra"),
    )

    def __init__(self, parent):
        super().__init__(parent, bg="white")
        tk.Label(
            self, text="Ajustes manuales de inventario", font=("Arial", 18, "bold")
        ).pack(pady=(18, 8))
        tk.Label(
            self,
            text=(
                "Registra existencias iniciales, entradas extra o salidas/mermas "
                "que no corresponden a una compra o venta."
            ),
            bg="white",
            wraplength=760,
        ).pack(anchor="w", padx=20, pady=(0, 12))

        formulario = tk.LabelFrame(self, text="Registrar movimiento", bg="white", padx=12, pady=10)
        formulario.pack(fill="x", padx=20, pady=(0, 12))

        tk.Label(formulario, text="Producto", bg="white").grid(row=0, column=0, sticky="w")
        self.productos = ProductoController.listar()
        self.productos_por_texto = {
            f"{producto.id} - {producto.nombre}": producto
            for producto in self.productos
        }
        self.producto_var = tk.StringVar()
        self.producto_combo = ttk.Combobox(
            formulario,
            textvariable=self.producto_var,
            state="readonly",
            width=35,
            values=list(self.productos_por_texto),
        )
        self.producto_combo.grid(row=0, column=1, sticky="w", padx=(8, 18), pady=4)
        if self.productos:
            self.producto_combo.current(0)

        tk.Label(formulario, text="Tipo", bg="white").grid(row=0, column=2, sticky="w")
        self.tipo_por_texto = {etiqueta: valor for etiqueta, valor in self.TIPOS}
        self.tipo_var = tk.StringVar(value=self.TIPOS[0][0])
        ttk.Combobox(
            formulario,
            textvariable=self.tipo_var,
            state="readonly",
            width=22,
            values=list(self.tipo_por_texto),
        ).grid(row=0, column=3, sticky="w", padx=(8, 18), pady=4)

        tk.Label(formulario, text="Cantidad", bg="white").grid(row=1, column=0, sticky="w")
        self.cantidad_var = tk.StringVar()
        tk.Entry(formulario, textvariable=self.cantidad_var, width=12).grid(
            row=1, column=1, sticky="w", padx=(8, 18), pady=4
        )
        tk.Label(formulario, text="Motivo (obligatorio para salidas)", bg="white").grid(
            row=1, column=2, sticky="w"
        )
        self.motivo_var = tk.StringVar()
        tk.Entry(formulario, textvariable=self.motivo_var, width=32).grid(
            row=1, column=3, sticky="w", padx=(8, 18), pady=4
        )

        tk.Button(
            formulario,
            text="Registrar movimiento",
            command=self.registrar,
        ).grid(row=0, column=4, rowspan=2, padx=8)

        acciones = tk.Frame(self, bg="white")
        acciones.pack(fill="x", padx=20, pady=(0, 6))
        self.resultados_var = tk.StringVar()
        tk.Label(acciones, textvariable=self.resultados_var, bg="white").pack(side="left")
        tk.Button(acciones, text="Actualizar", command=self.actualizar).pack(side="right")

        contenedor = tk.Frame(self, bg="white")
        contenedor.pack(fill="both", expand=True, padx=20, pady=(0, 16))
        columnas = ("id", "fecha", "producto", "tipo", "impacto", "motivo")
        self.tabla = ttk.Treeview(contenedor, columns=columnas, show="headings")
        for columna, titulo in zip(
            columnas,
            ("ID", "Fecha", "Producto", "Tipo", "Impacto en stock", "Motivo"),
        ):
            self.tabla.heading(columna, text=titulo)
        self.tabla.column("id", width=55, anchor="center")
        self.tabla.column("fecha", width=145)
        self.tabla.column("producto", width=180)
        self.tabla.column("tipo", width=135)
        self.tabla.column("impacto", width=110, anchor="center")
        self.tabla.column("motivo", width=180)
        contenedor.rowconfigure(0, weight=1)
        contenedor.columnconfigure(0, weight=1)
        self.tabla.grid(row=0, column=0, sticky="nsew")
        desplazamiento = ttk.Scrollbar(
            contenedor, orient="horizontal", command=self.tabla.xview
        )
        desplazamiento.grid(row=1, column=0, sticky="ew")
        self.tabla.configure(xscrollcommand=desplazamiento.set)
        self.actualizar()

    def registrar(self):
        producto = self.productos_por_texto.get(self.producto_var.get())
        tipo = self.tipo_por_texto.get(self.tipo_var.get())
        if producto is None or tipo is None:
            messagebox.showwarning(
                "Datos incompletos", "Selecciona un producto y un tipo de movimiento."
            )
            return

        try:
            if tipo == "salida_extra":
                entrada = StockController.registrar_salida_extra(
                    producto.id,
                    self.cantidad_var.get(),
                    self.motivo_var.get(),
                )
            else:
                entrada = StockController.registrar_entrada_extra(
                    producto.id,
                    self.cantidad_var.get(),
                    tipo,
                    self.motivo_var.get(),
                )
        except ValueError as exc:
            messagebox.showerror("No se pudo registrar el movimiento", str(exc))
            return
        except Exception as exc:  # pragma: no cover
            messagebox.showerror(
                "Error", f"No se pudo registrar el movimiento de inventario: {exc}"
            )
            return

        messagebox.showinfo(
            "Movimiento registrado",
            f"Movimiento #{entrada.id} registrado correctamente.",
        )
        self.cantidad_var.set("")
        self.motivo_var.set("")
        self.actualizar()

    def actualizar(self):
        self.tabla.delete(*self.tabla.get_children())
        entradas = StockController.listar_entradas_extra()
        for entrada, producto in entradas:
            fecha = entrada.fecha
            fecha_texto = fecha.strftime("%Y-%m-%d %H:%M") if fecha else ""
            tipo = dict((valor, etiqueta) for etiqueta, valor in self.TIPOS).get(
                entrada.tipo, entrada.tipo
            )
            self.tabla.insert(
                "",
                "end",
                values=(
                    entrada.id,
                    fecha_texto,
                    producto.nombre,
                    tipo,
                    (
                        -entrada.cantidad_ingresada
                        if entrada.tipo == "salida_extra"
                        else entrada.cantidad_ingresada
                    ),
                    entrada.motivo or "",
                ),
            )
        self.resultados_var.set(f"{len(entradas)} movimiento(s) manual(es)")

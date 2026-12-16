"""Vista para registrar y consultar ajustes manuales de existencias."""

import tkinter as tk
from tkinter import messagebox, ttk

from controllers.producto_controller import ProductoController
from controllers.stock_controller import StockController


class EntradasExtraView(tk.Frame):
    """Permite registrar inventario inicial, entradas extra y salidas por merma."""

    TIPOS = (
        ("Inventario inicial", "inventario_inicial"),
        ("Entrada extra", "entrada_extra"),
        ("Salida extra / merma", "salida_extra"),
    )

    def __init__(self, parent):
        """Construye el formulario y la tabla de movimientos manuales.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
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
        error_carga_productos = False
        try:
            self.productos = ProductoController.listar()
        except Exception as exc:
            self.productos = []
            error_carga_productos = True
            messagebox.showerror(
                "No se pudieron cargar los productos", str(exc), parent=self
            )
        self.productos_por_texto = {
            f'{producto["id"]} - {producto["nombre"]}': producto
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

        self.boton_registrar = tk.Button(
            formulario,
            text="Registrar movimiento",
            command=self.registrar,
        )
        self.boton_registrar.grid(row=0, column=4, rowspan=2, padx=8)
        self.aviso_productos_var = tk.StringVar()
        tk.Label(
            formulario,
            textvariable=self.aviso_productos_var,
            bg="white",
            fg="#8a4b08",
        ).grid(row=2, column=0, columnspan=5, sticky="w", pady=(4, 0))
        if self.productos:
            self.producto_combo.current(0)
        else:
            self.boton_registrar.configure(state="disabled")
            if error_carga_productos:
                self.aviso_productos_var.set(
                    "No se pudieron cargar los productos. Vuelve a abrir la vista para reintentar."
                )
            else:
                self.aviso_productos_var.set(
                    "No hay productos registrados. Crea un producto antes de ajustar existencias."
                )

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
        """Valida la selección y registra una entrada o salida manual.

        La selección del tipo determina qué método de ``StockController`` se
        llama; los errores se muestran en diálogos y el formulario se limpia
        después de un registro correcto.
        """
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
                    producto["id"],
                    self.cantidad_var.get(),
                    self.motivo_var.get(),
                )
            else:
                entrada = StockController.registrar_entrada_extra(
                    producto["id"],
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
        """Recarga la tabla con los ajustes manuales devueltos por el controlador."""
        try:
            movimientos = StockController.listar_entradas_extra()
        except Exception as exc:
            messagebox.showerror(
                "No se pudieron cargar los ajustes de inventario",
                str(exc),
                parent=self,
            )
            return

        self.tabla.delete(*self.tabla.get_children())
        for movimiento in movimientos:
            fecha = movimiento["fecha"]
            fecha_texto = fecha.strftime("%Y-%m-%d %H:%M") if fecha else ""
            tipo = (
                "Salida extra / merma"
                if movimiento["tipo"] == "AJUSTE_SALIDA"
                else "Entrada / inventario inicial"
            )
            self.tabla.insert(
                "",
                "end",
                values=(
                    movimiento["id"],
                    fecha_texto,
                    movimiento["producto"],
                    tipo,
                    movimiento["cantidad"],
                    movimiento["motivo"],
                ),
            )
        if movimientos:
            self.resultados_var.set(
                f"{len(movimientos)} movimiento(s) manual(es)"
            )
        else:
            self.resultados_var.set("No hay movimientos manuales registrados.")

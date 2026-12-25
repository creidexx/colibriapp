"""Vista para registrar y consultar ajustes manuales de existencias."""

import tkinter as tk
from tkinter import messagebox, ttk

from controllers.stock_controller import StockController
from views.theme import (
    COLORES,
    COLORES_MODULOS,
    FUENTE_ETIQUETA,
    crear_boton,
    crear_encabezado_vista,
    estilo_campo_seccion,
)


class EntradasExtraView(tk.Frame):
    """Permite registrar y consultar ajustes manuales de existencias."""

    TIPOS = (
        ("Inventario inicial", "inventario_inicial"),
        ("Entrada extra", "entrada_extra"),
        ("Salida extra / merma", "salida_extra"),
    )

    def __init__(self, parent: tk.Misc) -> None:
        """Construye la cabecera y la tabla de movimientos manuales.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
        super().__init__(parent, bg=COLORES["fondo"])
        self._color_seccion = COLORES_MODULOS["stock"]
        self._estilo_entry = estilo_campo_seccion(
            self, self._color_seccion, clase_base="TEntry", prefijo="Stock"
        )
        self._estilo_combo = estilo_campo_seccion(
            self, self._color_seccion, clase_base="TCombobox", prefijo="Stock"
        )
        self.productos_por_texto: dict[str, dict] = {}
        self.tipo_por_texto: dict[str, str] = dict(self.TIPOS)
        self.producto_var = tk.StringVar()
        self.tipo_var = tk.StringVar()
        self.cantidad_var = tk.StringVar()
        self.motivo_var = tk.StringVar()
        color_seccion = COLORES_MODULOS["stock"]

        crear_encabezado_vista(
            self,
            titulo="Ajustes de inventario",
            subtitulo="Entradas iniciales, ajustes extras y salidas por merma",
            color_acento=color_seccion,
        )

        acciones = tk.Frame(self, bg=COLORES["fondo"])
        acciones.pack(fill="x", padx=24, pady=(0, 8))
        self.resultados_var = tk.StringVar()
        tk.Label(
            acciones,
            textvariable=self.resultados_var,
            bg=COLORES["fondo"],
            fg=COLORES["texto_secundario"],
            font=FUENTE_ETIQUETA,
        ).pack(side="left")
        crear_boton(
            acciones,
            "Actualizar",
            self.actualizar,
            variante="secundario",
            color_seccion=self._color_seccion,
            padx=12,
            pady=4,
        ).pack(side="right")

        contenedor = tk.Frame(self, bg=COLORES["fondo"])
        contenedor.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        columnas = (
            "id",
            "fecha",
            "producto",
            "tipo",
            "impacto",
            "stock_anterior",
            "stock_nuevo",
            "motivo",
        )
        self.tabla = ttk.Treeview(contenedor, columns=columnas, show="headings")
        for columna, titulo in zip(
            columnas,
            (
                "ID",
                "Fecha",
                "Producto",
                "Tipo",
                "Impacto en stock",
                "Stock anterior",
                "Stock nuevo",
                "Motivo",
            ),
        ):
            self.tabla.heading(columna, text=titulo)
        self.tabla.column("id", width=55, anchor="center")
        self.tabla.column("fecha", width=145)
        self.tabla.column("producto", width=180)
        self.tabla.column("tipo", width=135)
        self.tabla.column("impacto", width=110, anchor="center")
        self.tabla.column("stock_anterior", width=110, anchor="center")
        self.tabla.column("stock_nuevo", width=110, anchor="center")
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

    def registrar(self) -> None:
        """Valida la selección y registra una entrada o salida manual."""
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
            f"Movimiento #{entrada['id']} registrado correctamente.",
        )
        self.cantidad_var.set("")
        self.motivo_var.set("")
        self.actualizar()

    def actualizar(self) -> None:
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
            fecha_texto = (
                fecha.replace("T", " ")[:16]
                if isinstance(fecha, str)
                else fecha.strftime("%Y-%m-%d %H:%M") if fecha else ""
            )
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
                    movimiento["stock_anterior"],
                    movimiento["stock_nuevo"],
                    movimiento["motivo"],
                ),
            )
        if movimientos:
            self.resultados_var.set(
                f"{len(movimientos)} movimiento(s) manual(es)"
            )
        else:
            self.resultados_var.set("No hay movimientos manuales registrados.")
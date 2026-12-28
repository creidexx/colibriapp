"""Vista para crear, buscar, editar y consultar clientes."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox
from typing import Any

from controllers.clientes_controller import ClienteController
from views.components import (
    AccionBoton,
    crear_barra_busqueda,
    crear_campo_entrada,
    crear_encabezado_vista,
    crear_etiqueta,
    crear_fila_acciones,
    crear_seccion_formulario,
    crear_tabla_datos,
    crear_ventana_modal,
    insertar_filas_alternadas,
)
from views.theme import COLORES, COLORES_MODULOS
from views.ui_helpers import (
    ejecutar_accion,
    formatear_fecha,
    formatear_moneda,
    requerir_id_seleccionado,
)


class ClientesView(tk.Frame):
    """Gestiona clientes y permite consultar su historial de compras."""

    _PREFIJO_ESTILO = "Clientes"

    def __init__(self, parent: tk.Misc) -> None:
        """Construye el formulario, la búsqueda y la tabla de clientes.

        Args:
            parent: Widget Tkinter que contendrá esta vista.
        """
        super().__init__(parent, bg=COLORES["fondo"])
        self._color_seccion: str = COLORES_MODULOS["clientes"]

        crear_encabezado_vista(
            self,
            titulo="Gestión de clientes",
            subtitulo="Registro, búsqueda e historial de compras",
            color_acento=self._color_seccion,
            etiqueta_seccion="Clientes",
        )

        form = crear_seccion_formulario(
            self,
            titulo="Nuevo cliente",
            color_seccion=self._color_seccion,
            padx=14,
            pady=10,
        )
        form.pack(fill="x", padx=24, pady=(0, 10))

        crear_etiqueta(form, "Nombre *", superficie=True).grid(
            row=0, column=0, sticky="w", padx=(0, 10), pady=5
        )
        self.nombre_var = tk.StringVar()
        entrada_nombre = crear_campo_entrada(
            form,
            textvariable=self.nombre_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=35,
            al_enter=self.insertar_cliente,
        )
        entrada_nombre.grid(row=0, column=1, sticky="w", pady=5)

        crear_etiqueta(form, "Teléfono *", superficie=True).grid(
            row=1, column=0, sticky="w", padx=(0, 10), pady=5
        )
        self.telefono_var = tk.StringVar()
        entrada_telefono = crear_campo_entrada(
            form,
            textvariable=self.telefono_var,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho=35,
            al_enter=self.insertar_cliente,
        )
        entrada_telefono.grid(row=1, column=1, sticky="w", pady=5)

        acciones: list[AccionBoton] = [
            ("Insertar cliente", self.insertar_cliente, "primario", "left"),
            ("Limpiar", self.limpiar_formulario, "secundario", "left"),
            ("Editar seleccionado", self.editar_cliente, "secundario", "left"),
            ("Eliminar seleccionado", self.eliminar_cliente, "secundario", "left"),
            ("Historial de compras", self.ver_historial_cliente, "secundario", "left"),
        ]
        crear_fila_acciones(
            self,
            acciones=acciones,
            color_seccion=self._color_seccion,
            padx=24,
            pady=5,
            separacion=8,
        )

        _, self.busqueda_var, self.busqueda_entry = crear_barra_busqueda(
            self,
            etiqueta="Buscar cliente (ID, nombre o teléfono):",
            al_buscar=self.refresh_table,
            al_limpiar=self.limpiar_busqueda,
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            ancho_entrada=30,
            padx=24,
            pady=(8, 0),
        )

        contenedor, self.tabla = crear_tabla_datos(
            self,
            espec_columnas=(
                ("id", "ID", 60, "center"),
                ("nombre", "Nombre", 180, "w"),
                ("telefono", "Teléfono", 150, "w"),
            ),
            color_seccion=self._color_seccion,
            prefijo_estilo=self._PREFIJO_ESTILO,
            selectmode="browse",
        )
        contenedor.pack(fill="both", expand=True, padx=24, pady=(10, 20))
        self.tabla.bind("<Double-1>", lambda _event: self.editar_cliente())

        self.refresh_table()

    def _cliente_id_seleccionado(self) -> int | None:
        """Devuelve el ID entero del cliente seleccionado o ``None``."""
        return requerir_id_seleccionado(
            self,
            self.tabla,
            mensaje="Selecciona un cliente para continuar.",
        )

    def limpiar_formulario(self) -> None:
        """Vacía los campos de nombre y teléfono del formulario."""
        self.nombre_var.set("")
        self.telefono_var.set("")

    def limpiar_busqueda(self) -> None:
        """Limpia el término de búsqueda y actualiza la tabla de clientes."""
        self.busqueda_var.set("")
        self.refresh_table()

    def insertar_cliente(self) -> None:
        """Valida y crea un cliente con nombre y teléfono obligatorios."""
        nombre = self.nombre_var.get().strip()
        telefono = self.telefono_var.get().strip()

        if not nombre or not telefono:
            messagebox.showwarning(
                "Datos incompletos",
                "El nombre y el teléfono del cliente son obligatorios.",
                parent=self,
            )
            return

        def al_crear(_resultado: object) -> None:
            """Refresca el listado y confirma el alta completada."""
            self.refresh_table()
            self.limpiar_formulario()
            messagebox.showinfo(
                "Cliente insertado",
                "Cliente creado correctamente.",
                parent=self,
            )

        ejecutar_accion(
            self,
            lambda: ClienteController.crear(nombre, telefono),
            titulo_error_validacion="Error de validación",
            mensaje_error_inesperado="No se pudo insertar el cliente.",
            on_exito=al_crear,
        )

    def editar_cliente(self) -> None:
        """Abre un formulario modal para editar nombre y teléfono del cliente seleccionado."""
        cliente_id = self._cliente_id_seleccionado()
        if cliente_id is None:
            return

        ejecutar_accion(
            self,
            lambda: ClienteController.obtener_por_id(cliente_id),
            titulo_error_validacion="Cliente no encontrado",
            mensaje_error_inesperado="No se pudo consultar el cliente.",
            on_exito=lambda cliente: self._abrir_edicion_cliente(
                cliente_id, cliente
            ),
        )

    def _abrir_edicion_cliente(
        self,
        cliente_id: int,
        cliente: dict[str, Any] | None,
    ) -> None:
        """Abre el formulario de edición para el cliente ya consultado."""
        if not cliente:
            messagebox.showerror(
                "Cliente no encontrado",
                "Actualiza la lista e inténtalo de nuevo.",
                parent=self,
            )
            self.refresh_table()
            return

        ventana = crear_ventana_modal(
            self,
            "Editar cliente",
            color_seccion=self._color_seccion,
            redimensionable=False,
            modal=True,
        )

        form = tk.Frame(ventana, bg=COLORES["superficie"], padx=18, pady=16)
        form.pack(fill="both", expand=True)

        nombre_var = tk.StringVar(value=str(cliente.get("nombre") or ""))
        telefono_var = tk.StringVar(value=str(cliente.get("telefono") or ""))

        def guardar_cambios() -> None:
            """Guarda los datos editados del cliente y refresca la tabla."""
            nuevo_nombre = nombre_var.get().strip()
            nuevo_telefono = telefono_var.get().strip()
            if not nuevo_nombre or not nuevo_telefono:
                messagebox.showwarning(
                    "Datos incompletos",
                    "El nombre y el teléfono del cliente son obligatorios.",
                    parent=ventana,
                )
                return

            def al_actualizar(_resultado: object) -> None:
                """Cierra el formulario y refresca tras guardar correctamente."""
                ventana.destroy()
                self.refresh_table()
                messagebox.showinfo(
                    "Cliente actualizado",
                    "Cliente actualizado correctamente.",
                    parent=self,
                )

            ejecutar_accion(
                ventana,
                lambda: ClienteController.actualizar(
                    cliente_id,
                    nombre=nuevo_nombre,
                    telefono=nuevo_telefono,
                ),
                titulo_error_validacion="Error de validación",
                mensaje_error_inesperado="No se pudo actualizar el cliente.",
                on_exito=al_actualizar,
            )

        for fila, (etiqueta, variable) in enumerate(
            (("Nombre", nombre_var), ("Teléfono", telefono_var))
        ):
            crear_etiqueta(form, f"{etiqueta} *", superficie=True).grid(
                row=fila, column=0, sticky="w", pady=5, padx=(0, 10)
            )
            entrada = crear_campo_entrada(
                form,
                textvariable=variable,
                color_seccion=self._color_seccion,
                prefijo_estilo=self._PREFIJO_ESTILO,
                ancho=34,
                al_enter=guardar_cambios,
            )
            entrada.grid(row=fila, column=1, pady=5)

        acciones: list[AccionBoton] = [
            ("Guardar cambios", guardar_cambios, "primario", "right"),
            ("Cancelar", ventana.destroy, "secundario", "right"),
        ]
        crear_fila_acciones(
            form,
            acciones=acciones,
            color_seccion=self._color_seccion,
            bg=COLORES["superficie"],
            padx=0,
            pady=(12, 0),
            separacion=8,
        ).grid(row=2, column=0, columnspan=2, sticky="e")

    def eliminar_cliente(self) -> None:
        """Solicita confirmación y elimina el cliente seleccionado."""
        cliente_id = self._cliente_id_seleccionado()
        if cliente_id is None:
            return

        confirmacion = messagebox.askyesno(
            "Confirmar eliminación",
            f"¿Deseas eliminar al cliente ID {cliente_id}?",
            parent=self,
        )
        if not confirmacion:
            return

        def al_eliminar(_resultado: object) -> None:
            """Actualiza la vista tras eliminar correctamente el cliente."""
            self.refresh_table()
            self.limpiar_formulario()
            messagebox.showinfo(
                "Cliente eliminado",
                "Cliente eliminado correctamente.",
                parent=self,
            )

        ejecutar_accion(
            self,
            lambda: ClienteController.eliminar(cliente_id),
            titulo_error_validacion="No se pudo eliminar",
            mensaje_error_inesperado="No se pudo eliminar el cliente.",
            on_exito=al_eliminar,
        )

    def ver_historial_cliente(self) -> None:
        """Muestra en una ventana el historial de ventas del cliente seleccionado."""
        cliente_id = self._cliente_id_seleccionado()
        if cliente_id is None:
            return

        ejecutar_accion(
            self,
            lambda: list(ClienteController.historial_compras(cliente_id) or []),
            titulo_error_validacion="Error de consulta",
            mensaje_error_inesperado="No se pudo cargar el historial del cliente.",
            on_exito=self._mostrar_historial_cliente,
        )

    def _mostrar_historial_cliente(self, historial: list[dict[str, Any]]) -> None:
        """Construye la ventana con las compras devueltas por el controlador."""
        ventana = crear_ventana_modal(
            self,
            "Historial de compras del cliente",
            color_seccion=self._color_seccion,
            redimensionable=True,
            modal=False,
            geometria="900x360",
        )

        contenedor, tabla_hist = crear_tabla_datos(
            ventana,
            espec_columnas=(
                ("ticket", "Ticket", 90, "center"),
                ("fecha", "Fecha", 180, "w"),
                ("productos", "Productos", 500, "w"),
                ("total", "Total", 100, "e"),
            ),
            color_seccion=self._color_seccion,
            prefijo_estilo=f"{self._PREFIJO_ESTILO}Historial",
            selectmode="browse",
        )
        contenedor.pack(fill="both", expand=True, padx=12, pady=12)

        filas_hist: list[list[object]] = []
        for venta in historial:
            productos = ", ".join(
                f"{detalle['producto']} x {detalle['cantidad']}"
                for detalle in venta.get("productos") or []
            )
            filas_hist.append(
                [
                    f"#{venta['venta_id']}",
                    formatear_fecha(venta.get("fecha")),
                    productos,
                    formatear_moneda(venta.get("total", 0.0)),
                ]
            )
        insertar_filas_alternadas(tabla_hist, filas_hist)

        if not historial:
            messagebox.showinfo(
                "Sin compras",
                "Este cliente todavía no tiene compras registradas.",
                parent=ventana,
            )

    def refresh_table(self) -> None:
        """Limpia y repuebla la tabla con la búsqueda actual de clientes."""
        termino = self.busqueda_var.get().strip()
        clientes = ClienteController.buscar(termino) or []
        filas = [
            [cliente["id"], cliente["nombre"], cliente["telefono"]]
            for cliente in clientes
        ]
        iids = [str(cliente["id"]) for cliente in clientes]
        insertar_filas_alternadas(self.tabla, filas, iids=iids)
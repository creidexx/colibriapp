"""Punto de entrada que inicializa la base y ejecuta la ventana principal."""

from consistencia.database import inicializar_base_datos

if __name__ == "__main__":
    inicializar_base_datos()
    from views.main_view import MainView

    app = MainView()
    app.mainloop()

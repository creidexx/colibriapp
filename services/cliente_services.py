from sqlalchemy.orm import Session

from consistencia.database import session
from consistencia.models import Venta
from cruds.crud_cliente import (
    crear_cliente as crud_crear_cliente,
    editar_cliente as crud_editar_cliente,
    eliminar_cliente as crud_eliminar_cliente,
    listar_clientes as crud_listar_clientes,
    obtener_cliente as crud_obtener_cliente,
)


def _get_db(db_session: Session | None = None) -> Session:
    return db_session if db_session is not None else session


def _validar_obligatorio(valor: str | None, campo: str) -> str:
    if valor is None or not str(valor).strip():
        raise ValueError(f"El campo {campo} es obligatorio.")
    return str(valor).strip()


def serializar_cliente(cliente) -> dict:
    return {
        "id": cliente.id,
        "nombre": cliente.nombre,
        "telefono": cliente.telefono,
    }


def crear_cliente(
    nombre: str | None,
    telefono: str | None,
    db_session: Session | None = None,
) -> dict:
    nombre_limpio = _validar_obligatorio(nombre, "nombre")
    telefono_limpio = _validar_obligatorio(telefono, "teléfono")
    cliente = crud_crear_cliente(
        nombre=nombre_limpio,
        telefono=telefono_limpio,
        db_session=_get_db(db_session),
    )
    return serializar_cliente(cliente)


def obtener_clientes(db_session: Session | None = None) -> list[dict]:
    clientes = crud_listar_clientes(db_session=_get_db(db_session))
    return [serializar_cliente(c) for c in clientes]


def obtener_cliente(cliente_id: int, db_session: Session | None = None) -> dict | None:
    cliente = crud_obtener_cliente(cliente_id, db_session=_get_db(db_session))
    if cliente is None:
        return None
    return serializar_cliente(cliente)


def editar_cliente(
    cliente_id: int,
    nombre: str | None = None,
    telefono: str | None = None,
    db_session: Session | None = None,
) -> dict:
    nombre_limpio = _validar_obligatorio(nombre, "nombre") if nombre is not None else None
    telefono_limpio = _validar_obligatorio(telefono, "teléfono") if telefono is not None else None

    cliente = crud_editar_cliente(
        cliente_id=cliente_id,
        nombre=nombre_limpio,
        telefono=telefono_limpio,
        db_session=_get_db(db_session),
    )
    if cliente is None:
        raise ValueError(f"El cliente con id {cliente_id} no existe.")
    return serializar_cliente(cliente)


def eliminar_cliente(cliente_id: int, db_session: Session | None = None) -> bool:
    return crud_eliminar_cliente(cliente_id, db_session=_get_db(db_session))


def buscar_clientes(termino: str | None, db_session: Session | None = None) -> list[dict]:
    clientes = obtener_clientes(db_session=_get_db(db_session))
    if not termino or not str(termino).strip():
        return clientes

    texto = str(termino).strip().lower()
    return [
        c
        for c in clientes
        if texto in str(c.get("nombre") or "").lower()
        or texto in str(c.get("telefono") or "").lower()
    ]


def obtener_historial_compras_cliente(
    cliente_id: int,
    db_session: Session | None = None,
) -> list[dict]:
    db = _get_db(db_session)
    ventas = (
        db.query(Venta)
        .filter(Venta.cliente_id == cliente_id)
        .order_by(Venta.fecha.desc(), Venta.id.desc())
        .all()
    )
    historial = []
    for venta in ventas:
        items = []
        for det in getattr(venta, "detalles", []) or []:
            prod_nombre = (
                det.producto.nombre
                if getattr(det, "producto", None) is not None
                else f"Producto #{det.producto_id}"
            )
            items.append(
                {
                    "producto_id": det.producto_id,
                    "producto": prod_nombre,
                    "cantidad": det.cantidad_vendida,
                    "precio_unitario": det.precio_unitario,
                    "subtotal": det.subtotal,
                }
            )
        historial.append(
            {
                "venta_id": venta.id,
                "fecha": venta.fecha,
                "metodo_pago": venta.metodo_pago,
                "anulada": bool(venta.anulada),
                "estado": venta.estado,
                "total": venta.total,
                "productos": items,
            }
        )
    return historial

    
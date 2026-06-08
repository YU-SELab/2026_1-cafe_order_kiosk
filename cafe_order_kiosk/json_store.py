from __future__ import annotations

import json
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path

from cafe_order_kiosk.kiosk_store import DEFAULT_MENU, KioskStore
from cafe_order_kiosk.models import MenuItem, Order, OrderItem, OrderStatus, Payment


class JsonKioskStore(KioskStore):
    def __init__(
        self,
        path: str | Path,
        menu_items: Iterable[MenuItem] | None = None,
    ) -> None:
        super().__init__(menu_items=menu_items)
        self._path = Path(path)
        if self._path.exists():
            self._load()

    @classmethod
    def with_default_menu(  # type: ignore[override]
        cls,
        path: str | Path = "orders.json",
    ) -> JsonKioskStore:
        return cls(path=path, menu_items=DEFAULT_MENU)

    def create_order(self, note: str | None = None) -> Order:
        order = super().create_order(note=note)
        self._save()
        return order

    def add_item(
        self,
        order_id: int,
        menu_item_id: int,
        quantity: int,
        options: list[str] | None = None,
    ) -> Order:
        order = super().add_item(order_id, menu_item_id, quantity, options)
        self._save()
        return order

    def remove_item(self, order_id: int, line_index: int) -> Order:
        order = super().remove_item(order_id, line_index)
        self._save()
        return order

    def cancel_order(self, order_id: int) -> Order:
        order = super().cancel_order(order_id)
        self._save()
        return order

    def pay_order(self, order_id: int, method: str, amount: int) -> Order:
        order = super().pay_order(order_id, method, amount)
        self._save()
        return order

    def _save(self) -> None:
        data = {
            "next_order_id": self._next_order_id,
            "orders": [_serialize_order(o) for o in self._orders.values()],
        }
        tmp = self._path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self._path)

    def _load(self) -> None:
        raw: dict = json.loads(self._path.read_text(encoding="utf-8"))
        self._next_order_id = raw["next_order_id"]
        self._orders = {
            order.id: order
            for order in (_deserialize_order(d) for d in raw["orders"])
        }


def _serialize_order(order: Order) -> dict:  # type: ignore[type-arg]
    return {
        "id": order.id,
        "status": order.status.value,
        "items": [
            {
                "menu_item_id": item.menu_item_id,
                "name": item.name,
                "unit_price": item.unit_price,
                "quantity": item.quantity,
                "options": item.options,
            }
            for item in order.items
        ],
        "created_at": order.created_at.isoformat(),
        "paid_at": order.paid_at.isoformat() if order.paid_at else None,
        "canceled_at": order.canceled_at.isoformat() if order.canceled_at else None,
        "note": order.note,
        "payment": {
            "method": order.payment.method,
            "amount": order.payment.amount,
            "paid_at": order.payment.paid_at.isoformat(),
        }
        if order.payment
        else None,
    }


def _deserialize_order(data: dict) -> Order:  # type: ignore[type-arg]
    payment: Payment | None = None
    if data["payment"] is not None:
        p = data["payment"]
        payment = Payment(
            method=p["method"],
            amount=p["amount"],
            paid_at=datetime.fromisoformat(p["paid_at"]),
        )
    return Order(
        id=data["id"],
        status=OrderStatus(data["status"]),
        items=[
            OrderItem(
                menu_item_id=item["menu_item_id"],
                name=item["name"],
                unit_price=item["unit_price"],
                quantity=item["quantity"],
                options=item["options"],
            )
            for item in data["items"]
        ],
        created_at=datetime.fromisoformat(data["created_at"]),
        paid_at=datetime.fromisoformat(data["paid_at"]) if data["paid_at"] else None,
        canceled_at=datetime.fromisoformat(data["canceled_at"])
        if data["canceled_at"]
        else None,
        note=data["note"],
        payment=payment,
    )

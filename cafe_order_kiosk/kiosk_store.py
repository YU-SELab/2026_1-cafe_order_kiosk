from __future__ import annotations

from collections.abc import Iterable

from cafe_order_kiosk.models import MenuItem, Order, OrderItem, OrderStatus, Payment
from cafe_order_kiosk.utils import utc_now

import json
from pathlib import Path
from dataclasses import asdict, replace

DEFAULT_MENU: tuple[MenuItem, ...] = (
    MenuItem(id=1, name="Americano", price=3500, category="coffee"),
    MenuItem(id=2, name="Latte", price=4000, category="coffee"),
    MenuItem(id=3, name="Cappuccino", price=4200, category="coffee"),
    MenuItem(id=4, name="Cold Brew", price=4500, category="coffee"),
    MenuItem(id=5, name="Matcha Latte", price=4800, category="tea"),
    MenuItem(id=6, name="Chamomile Tea", price=3800, category="tea"),
    MenuItem(id=7, name="Lemonade", price=4200, category="juice"),
    MenuItem(id=8, name="Butter Croissant", price=3500, category="bakery"),
    MenuItem(id=9, name="Blueberry Muffin", price=3200, category="bakery"),
    MenuItem(id=10, name="Cheesecake", price=5200, category="dessert"),
)

BASE_DIR = Path(__file__).parent
# 사용자 정의 메뉴를 저장하는 파일
# 최초 실행 시 기본 메뉴를 저장하고,
# 이후에는 이 파일을 읽어 메뉴 정보를 복원한다.
MENU_FILE = BASE_DIR / "data" / "menu_items.json"

class KioskStore:
    def __init__(self, menu_items: Iterable[MenuItem] | None = None) -> None:
        self._menu: dict[int, MenuItem] = {item.id: item for item in (menu_items or [])}
        self._orders: dict[int, Order] = {}
        self._next_order_id = 1

    # 최초 실행 시 기본 메뉴를 JSON 파일로 저장한다.
    # 저장된 메뉴 파일을 읽어 현재 메뉴 목록을 구성한다.
    @classmethod
    def with_default_menu(cls) -> "KioskStore":
        if not MENU_FILE.exists():
            MENU_FILE.parent.mkdir(parents=True, exist_ok=True)
            with MENU_FILE.open("w", encoding="utf-8") as file:
                json.dump(
                    [asdict(item) for item in DEFAULT_MENU],
                    file,
                    ensure_ascii=False,
                    indent=2,
                )
        with MENU_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)
        menu_items = [
            MenuItem(
                id=item["id"],
                name=item["name"],
                price=item["price"],
                category=item.get("category"),
                description=item.get("description"),
                is_available=item.get("is_available", True),
            )
            for item in data
        ]
        return cls(menu_items=menu_items)

    def list_menu(self, only_available: bool = True) -> list[MenuItem]:
        items: Iterable[MenuItem] = self._menu.values()
        if only_available:
            items = [item for item in items if item.is_available]
        return sorted(items, key=lambda item: item.id)

    def get_menu_item(self, menu_item_id: int) -> MenuItem | None:
        return self._menu.get(menu_item_id)

    def create_order(self, note: str | None = None) -> Order:
        order_id = self._next_order_id
        self._next_order_id += 1

        order = Order(id=order_id, note=note)
        self._orders[order_id] = order
        return order

    def list_orders(self, status: OrderStatus | None = None) -> list[Order]:
        orders: Iterable[Order] = self._orders.values()
        if status is not None:
            orders = [order for order in orders if order.status == status]
        return sorted(orders, key=lambda order: order.id)

    def get_order(self, order_id: int) -> Order | None:
        return self._orders.get(order_id)

    def add_item(
        self,
        order_id: int,
        menu_item_id: int,
        quantity: int,
        options: list[str] | None = None,
    ) -> Order:
        order = self._require_order(order_id)
        if order.status is not OrderStatus.OPEN:
            raise ValueError("Order is not open")
        if quantity < 1:
            raise ValueError("Quantity must be at least 1")

        menu_item = self._menu.get(menu_item_id)
        if menu_item is None:
            raise ValueError("Menu item not found")
        if not menu_item.is_available:
            raise ValueError("Menu item is not available")

        order_item = OrderItem(
            menu_item_id=menu_item.id,
            name=menu_item.name,
            unit_price=menu_item.price,
            quantity=quantity,
            options=options or [],
        )
        order.items.append(order_item)
        return order

    def remove_item(self, order_id: int, line_index: int) -> Order:
        order = self._require_order(order_id)
        if order.status is not OrderStatus.OPEN:
            raise ValueError("Order is not open")
        if line_index < 1 or line_index > len(order.items):
            raise ValueError("Line item not found")

        order.items.pop(line_index - 1)
        return order

    def cancel_order(self, order_id: int) -> Order:
        order = self._require_order(order_id)
        if order.status is OrderStatus.CANCELED:
            return order
        if order.status is OrderStatus.PAID:
            raise ValueError("Paid order cannot be canceled")

        order.status = OrderStatus.CANCELED
        order.canceled_at = utc_now()
        return order

    def pay_order(self, order_id: int, method: str, amount: int) -> Order:
        order = self._require_order(order_id)
        if order.status is not OrderStatus.OPEN:
            raise ValueError("Order is not open")
        if not order.items:
            raise ValueError("Order has no items")
        if amount != order.total:
            raise ValueError("Payment amount does not match total")

        order.status = OrderStatus.PAID
        order.paid_at = utc_now()
        order.payment = Payment(method=method, amount=amount, paid_at=order.paid_at)
        return order

    def _require_order(self, order_id: int) -> Order:
        order = self._orders.get(order_id)
        if order is None:
            raise ValueError("Order not found")
        return order
    
    def get_popular_menu_statistics(self) -> list[tuple[str, int]]:
        statistics: dict[str, int] = {}
        for order in self._orders.values():
            if order.status is not OrderStatus.PAID:
                continue
            for item in order.items:
                statistics[item.name] = (statistics.get(item.name, 0)+ item.quantity)
        result = list(statistics.items())
        result.sort(key=lambda item: (-item[1], item[0]))
        return result

    # 메뉴 추가/수정/삭제 후 현재 상태를 파일에 저장한다.
    def _save_menu(self) -> None:
        MENU_FILE.parent.mkdir(parents=True, exist_ok=True)
        with MENU_FILE.open("w", encoding="utf-8") as file:
            json.dump(
                [asdict(item) for item in self.list_menu(False)],
                file,
                ensure_ascii=False,
                indent=2,
            )
    
    # 기존 메뉴 ID 중 가장 큰 값 다음 번호를 사용한다.
    # 메뉴 변경 사항을 파일에 저장하여 프로그램 재실행 후에도 유지되도록 한다.
    def add_menu_item(self,name: str,price: int, category: str | None = None, description: str | None = None, ) -> MenuItem:
        next_id = max(self._menu.keys(), default=0) + 1
        menu_item = MenuItem(
            id=next_id,
            name=name,
            price=price,
            category=category,
            description=description,
        )
        self._menu[next_id] = menu_item
        self._save_menu()
        return menu_item
    
    # MenuItem은 frozen dataclass 이므로 replace()를 사용하여 수정된 객체를 생성한다.
    def update_menu_item(self, menu_id: int, name: str, price: int, category: str | None = None, description: str | None = None,) -> MenuItem:
        menu_item = self.get_menu_item(menu_id)
        if menu_item is None:
            raise ValueError("Menu item not found")
        updated = replace(
            menu_item,
            name=name,
            price=price,
            category=category,
            description=description,
        )
        self._menu[menu_id] = updated
        self._save_menu()
        return updated
    
    # 기존 주문 내역 보호를 위해 실제 삭제 대신 판매 중지 상태로 변경한다.
    def delete_menu_item(self, menu_id: int) -> MenuItem:
        menu_item = self.get_menu_item(menu_id)
        if menu_item is None:
            raise ValueError("Menu item not found")
        deleted = replace(menu_item, is_available=False, )
        self._menu[menu_id] = deleted
        self._save_menu()
        return deleted
    
    # 판매 중지된 메뉴를 다시 판매 가능 상태로 복구한다.
    def restore_menu_item(self, menu_id: int) -> MenuItem:
        menu_item = self.get_menu_item(menu_id)
        if menu_item is None:
            raise ValueError("Menu item not found")
        restored = replace( menu_item, is_available=True, )
        self._menu[menu_id] = restored
        self._save_menu()
        return restored
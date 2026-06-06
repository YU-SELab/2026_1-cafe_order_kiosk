from __future__ import annotations

from collections.abc import Iterable

from cafe_order_kiosk.models import MenuItem, Order, OrderItem, OrderStatus, Payment
from cafe_order_kiosk.utils import utc_now


DEFAULT_MENU: tuple[MenuItem, ...] = (
    MenuItem(
        id=1,
        name="Americano",
        price=3500,
        category="coffee",
        allergens=(),
    ),
    MenuItem(
        id=2,
        name="Latte",
        price=4000,
        category="coffee",
        # 변경: 알레르기 안내 기능을 위해 우유 성분 정보를 기본 메뉴에 기록했습니다.
        allergens=("milk",),
    ),
    MenuItem(
        id=3,
        name="Cappuccino",
        price=4200,
        category="coffee",
        allergens=("milk",),
    ),
    MenuItem(
        id=4,
        name="Cold Brew",
        price=4500,
        category="coffee",
        allergens=(),
    ),
    MenuItem(
        id=5,
        name="Matcha Latte",
        price=4800,
        category="tea",
        allergens=("milk",),
    ),
    MenuItem(
        id=6,
        name="Chamomile Tea",
        price=3800,
        category="tea",
        allergens=(),
    ),
    MenuItem(
        id=7,
        name="Lemonade",
        price=4200,
        category="juice",
        allergens=(),
    ),
    MenuItem(
        id=8,
        name="Butter Croissant",
        price=3500,
        category="bakery",
        allergens=("milk", "wheat"),
    ),
    MenuItem(
        id=9,
        name="Blueberry Muffin",
        price=3200,
        category="bakery",
        allergens=("egg", "milk", "wheat"),
    ),
    MenuItem(
        id=10,
        name="Cheesecake",
        price=5200,
        category="dessert",
        allergens=("egg", "milk", "wheat"),
    ),
)


class KioskStore:
    def __init__(self, menu_items: Iterable[MenuItem] | None = None) -> None:
        self._menu: dict[int, MenuItem] = {item.id: item for item in (menu_items or [])}
        self._orders: dict[int, Order] = {}
        self._next_order_id = 1

    @classmethod
    def with_default_menu(cls) -> KioskStore:
        return cls(menu_items=DEFAULT_MENU)

    def list_menu(self, only_available: bool = True) -> list[MenuItem]:
        items: Iterable[MenuItem] = self._menu.values()
        if only_available:
            items = [item for item in items if item.is_available]
        return sorted(items, key=lambda item: item.id)

    def get_menu_item(self, menu_item_id: int) -> MenuItem | None:
        return self._menu.get(menu_item_id)

    # 변경: 전체 메뉴에 등록된 알레르기 성분 목록을 조회하는 기능을 추가했습니다.
    def list_allergens(self) -> list[str]:
        allergens = {
            allergen
            for item in self._menu.values()
            for allergen in item.allergens
        }
        return sorted(allergens)

    # 변경: 특정 알레르기 성분이 포함된 메뉴를 검색하는 기능을 추가했습니다.
    def find_menu_by_allergen(self, allergen: str) -> list[MenuItem]:
        keyword = allergen.strip().lower()
        if not keyword:
            return []
        matched_items = [
            item
            for item in self._menu.values()
            if any(keyword in saved.lower() for saved in item.allergens)
        ]
        return sorted(matched_items, key=lambda item: item.id)

    # 변경: 현재 주문에 포함된 알레르기 성분을 결제 전 확인할 수 있게 했습니다.
    def get_order_allergen_summary(self, order_id: int) -> dict[str, list[str]]:
        order = self._require_order(order_id)
        summary: dict[str, list[str]] = {}
        for order_item in order.items:
            menu_item = self._menu.get(order_item.menu_item_id)
            if menu_item is None:
                continue
            for allergen in menu_item.allergens:
                summary.setdefault(allergen, []).append(order_item.name)
        return {
            allergen: sorted(set(names))
            for allergen, names in sorted(summary.items())
        }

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

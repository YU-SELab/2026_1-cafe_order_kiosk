from __future__ import annotations

from collections.abc import Iterable

from cafe_order_kiosk.models import MenuItem, Order, OrderItem, OrderStatus, Payment
from cafe_order_kiosk.utils import utc_now

DEFAULT_MENU: tuple[MenuItem, ...] = (
    MenuItem(id=1, name="김치찌개", price=8000, category="한식"),
    MenuItem(id=2, name="된장찌개", price=7500, category="한식"),
    MenuItem(id=3, name="비빔밥", price=9000, category="한식"),
    MenuItem(id=4, name="불고기", price=12000, category="한식"),
    MenuItem(id=5, name="짜장면", price=6000, category="중식"),
    MenuItem(id=6, name="짬뽕", price=7000, category="중식"),
    MenuItem(id=7, name="탕수육", price=15000, category="중식"),
    MenuItem(id=8, name="마파두부", price=8000, category="중식"),
    MenuItem(id=9, name="초밥", price=15000, category="일식"),
    MenuItem(id=10, name="라멘", price=9000, category="일식"),
    MenuItem(id=11, name="우동", price=8000, category="일식"),
    MenuItem(id=12, name="돈카츠", price=10000, category="일식"),
)

CUISINE_RECOMMENDATIONS: dict[str, list[tuple[int, ...]]] = {
    "한식": [
        (1, 2),  # 김치찌개 + 된장찌개
        (3, 4),  # 비빔밥 + 불고기
        (1, 4),  # 김치찌개 + 불고기
    ],
    "중식": [
        (5, 7),  # 짜장면 + 탕수육
        (6, 7),  # 짬뽕 + 탕수육
        (5, 8),  # 짜장면 + 마파두부
    ],
    "일식": [
        (9, 10),  # 초밥 + 라멘
        (11, 12),  # 우동 + 돈카츠
        (10, 12),  # 라멘 + 돈카츠
    ],
}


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

    def get_recommendations(self, cuisine: str) -> list[list[MenuItem]]:
        """특정 요리 카테고리의 메뉴 조합을 추천합니다."""
        cuisine_normalized = cuisine.lower()

        recommendations = CUISINE_RECOMMENDATIONS.get(cuisine_normalized)
        if recommendations is None:
            return []

        result = []
        for combo in recommendations:
            combo_items = []
            for menu_id in combo:
                item = self._menu.get(menu_id)
                if item and item.is_available:
                    combo_items.append(item)
            if len(combo_items) == len(combo):
                result.append(combo_items)

        return result

    def _require_order(self, order_id: int) -> Order:
        order = self._orders.get(order_id)
        if order is None:
            raise ValueError("Order not found")
        return order

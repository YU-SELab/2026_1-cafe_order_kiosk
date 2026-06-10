from __future__ import annotations

from collections.abc import Iterable
import json                      # JSON 파일 처리
from dataclasses import asdict   # 데이터클래스를 딕셔너리로 변환
from datetime import datetime    # 시간 데이터 확인용
from enum import Enum            # 상태 데이터 확인용

from cafe_order_kiosk.models import MenuItem, Order, OrderItem, OrderStatus, Payment, OptionItem
from cafe_order_kiosk.utils import utc_now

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

DEFAULT_OPTIONS: tuple[OptionItem, ...] = (
    OptionItem(id=1, name="Extra Shot", price=500),
    OptionItem(id=2, name="Size Up", price=1000),
    OptionItem(id=3, name="Hazelnut Syrup", price=500),
    OptionItem(id=4, name="Vanilla Syrup", price=500),
    OptionItem(id=5, name="Decaf", price=300),
    OptionItem(id=6, name="Extra Ice", price=0),
    OptionItem(id=7, name="Light", price=0),
)

class KioskEncoder(json.JSONEncoder):
    """datetime과 Enum 객체를 JSON 문자열로 변환해주는 전용 인코더"""
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        if isinstance(obj, Enum):
            return obj.value
        return super().default(obj)

class KioskStore:
    def __init__(self, menu_items: Iterable[MenuItem] | None = None,
                 option_items: Iterable[OptionItem] | None = None) -> None:
        self._menu: dict[int, MenuItem] = {item.id: item for item in (menu_items or [])}
        self._options: dict[int, OptionItem] = {item.id: item for item in (option_items or [])}
        self._orders: dict[int, Order] = {}
        self._next_order_id = 1

    @classmethod
    def with_default_menu(cls) -> KioskStore:
        return cls(menu_items=DEFAULT_MENU, option_items=DEFAULT_OPTIONS)

    def list_options(self) -> list[OptionItem]:
        return sorted(self._options.values(), key=lambda item: item.id)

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

        # 결제된 주문들을 모아서 orders.json에 저장
    def _save_orders_to_json(self) -> None:
        try:
            with open("orders.json", "w", encoding="utf-8") as f:
                # 상태가 PAID(결제완료)인 주문만 골라서 딕셔너리로 변환
                paid_orders = [
                    asdict(order) for order in self._orders.values()
                    if order.status == OrderStatus.PAID
                ]
                # 변환한 데이터를 파일에 저장
                json.dump(paid_orders, f, ensure_ascii=False, indent=2, cls=KioskEncoder)
        except Exception as e:
            print(f"파일 저장 중 오류가 발생했습니다: {e}")

    def add_item(
            self,
            order_id: int,
            menu_item_id: int,
            quantity: int,
            option_names: list[str] | None = None,  # 인자 이름 명확하게 변경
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

        valid_option_names = option_names or []
        if valid_option_names and menu_item.category != "coffee":
            raise ValueError(f"해당 옵션은 커피(coffee) 메뉴에만 추가할 수 있습니다. (선택한 메뉴: {menu_item.name}, 카테고리: {menu_item.category})")

        selected_options = []
        option_name_map = {opt.name: opt for opt in self._options.values()}

        for opt_name in valid_option_names:
            if opt_name not in option_name_map:
                raise ValueError(f"지원하지 않는 옵션입니다: '{opt_name}'")
            selected_options.append(option_name_map[opt_name])

        order_item = OrderItem(
            menu_item_id=menu_item.id,
            name=menu_item.name,
            unit_price=menu_item.price,
            quantity=quantity,
            options=selected_options,
        )
        order.items.append(order_item)
        return order

    def get_order(self, order_id: int) -> Order | None:
        return self._orders.get(order_id)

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

        if amount < order.total:
            raise ValueError("결제 금액이 부족합니다.")

        order.status = OrderStatus.PAID
        order.paid_at = utc_now()
        order.payment = Payment(method=method, amount=amount, paid_at=order.paid_at)

        # 결제 성공 시 JSON 파일 저장 메서드 호출
        self._save_orders_to_json()

        return order

    def _require_order(self, order_id: int) -> Order:
        order = self._orders.get(order_id)
        if order is None:
            raise ValueError("Order not found")
        return order

from __future__ import annotations

from collections.abc import Iterable

from cafe_order_kiosk.models import MenuItem, Order, OrderItem, OrderStatus, Payment
from cafe_order_kiosk.utils import utc_now

# 키오스크에서 기본으로 제공하는 메뉴 목록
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


class KioskStore:
    """메뉴와 주문을 인메모리로 관리하는 키오스크 저장소."""

    def __init__(self, menu_items: Iterable[MenuItem] | None = None) -> None:
        """메뉴 항목을 받아 저장소를 초기화한다. 주문 ID는 1부터 시작한다."""
        # 메뉴를 id 기준 딕셔너리로 저장해 O(1) 조회를 가능하게 함
        self._menu: dict[int, MenuItem] = {item.id: item for item in (menu_items or [])}
        self._orders: dict[int, Order] = {}
        self._next_order_id = 1

    @classmethod
    def with_default_menu(cls) -> KioskStore:
        """기본 메뉴가 등록된 KioskStore 인스턴스를 반환한다."""
        return cls(menu_items=DEFAULT_MENU)

    def list_menu(self, only_available: bool = True) -> list[MenuItem]:
        """메뉴 목록을 id 오름차순으로 반환한다. only_available=True면 판매 중인 항목만 포함한다."""
        items: Iterable[MenuItem] = self._menu.values()
        if only_available:
            # 품절 등으로 비활성화된 메뉴는 목록에서 제외
            items = [item for item in items if item.is_available]
        return sorted(items, key=lambda item: item.id)

    def get_menu_item(self, menu_item_id: int) -> MenuItem | None:
        """메뉴 id로 단일 MenuItem을 조회한다. 없으면 None을 반환한다."""
        return self._menu.get(menu_item_id)

    def create_order(self, note: str | None = None) -> Order:
        """새 주문을 생성하고 저장소에 등록한 뒤 반환한다."""
        order_id = self._next_order_id
        self._next_order_id += 1  # 다음 주문을 위해 ID 미리 증가

        order = Order(id=order_id, note=note)
        self._orders[order_id] = order
        return order

    def list_orders(self, status: OrderStatus | None = None) -> list[Order]:
        """주문 목록을 id 오름차순으로 반환한다. status를 지정하면 해당 상태만 필터링한다."""
        orders: Iterable[Order] = self._orders.values()
        if status is not None:
            orders = [order for order in orders if order.status == status]
        return sorted(orders, key=lambda order: order.id)

    def get_order(self, order_id: int) -> Order | None:
        """주문 id로 단일 Order를 조회한다. 없으면 None을 반환한다."""
        return self._orders.get(order_id)

    def add_item(
        self,
        order_id: int,
        menu_item_id: int,
        quantity: int,
        options: list[str] | None = None,
    ) -> Order:
        """진행 중인 주문에 메뉴 항목을 추가한다.

        결제 완료 또는 취소된 주문에는 추가할 수 없으며,
        존재하지 않거나 판매 중지된 메뉴도 추가할 수 없다.
        """
        order = self._require_order(order_id)
        # 진행 중(OPEN) 상태의 주문에만 항목 추가 가능
        if order.status is not OrderStatus.OPEN:
            raise ValueError("Order is not open")
        if quantity < 1:
            raise ValueError("Quantity must be at least 1")

        menu_item = self._menu.get(menu_item_id)
        if menu_item is None:
            raise ValueError("Menu item not found")
        # 품절 등으로 비활성화된 메뉴는 주문 불가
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
        """진행 중인 주문에서 특정 라인 번호(1부터 시작)의 항목을 삭제한다."""
        order = self._require_order(order_id)
        if order.status is not OrderStatus.OPEN:
            raise ValueError("Order is not open")
        # line_index는 사용자에게 보이는 1-based 번호이므로 범위 검증
        if line_index < 1 or line_index > len(order.items):
            raise ValueError("Line item not found")

        order.items.pop(line_index - 1)  # 내부 리스트는 0-based이므로 1 감산
        return order

    def clear_items(self, order_id: int) -> Order:
        """진행 중인 주문의 모든 항목을 한번에 제거한다."""
        order = self._require_order(order_id)
        # 결제 완료 또는 취소된 주문은 초기화 불가
        if order.status is not OrderStatus.OPEN:
            raise ValueError("Order is not open")
        order.items.clear()
        return order

    def cancel_order(self, order_id: int) -> Order:
        """주문을 취소 상태로 변경한다. 이미 취소된 주문은 그대로 반환하고, 결제 완료 주문은 취소할 수 없다."""
        order = self._require_order(order_id)
        # 이미 취소된 경우 멱등 처리
        if order.status is OrderStatus.CANCELED:
            return order
        # 결제가 완료된 주문은 취소 불가
        if order.status is OrderStatus.PAID:
            raise ValueError("Paid order cannot be canceled")

        order.status = OrderStatus.CANCELED
        order.canceled_at = utc_now()
        return order

    def pay_order(self, order_id: int, method: str, amount: int) -> Order:
        """주문을 결제 완료 상태로 변경한다. 금액이 합계와 다르거나 항목이 없으면 결제할 수 없다."""
        order = self._require_order(order_id)
        if order.status is not OrderStatus.OPEN:
            raise ValueError("Order is not open")
        # 빈 주문은 결제 불가
        if not order.items:
            raise ValueError("Order has no items")
        # 입력 금액이 실제 합계와 일치해야 결제 처리
        if amount != order.total:
            raise ValueError("Payment amount does not match total")

        order.status = OrderStatus.PAID
        order.paid_at = utc_now()
        order.payment = Payment(method=method, amount=amount, paid_at=order.paid_at)
        return order

    def _require_order(self, order_id: int) -> Order:
        """order_id로 주문을 조회하고, 없으면 ValueError를 발생시킨다."""
        order = self._orders.get(order_id)
        if order is None:
            raise ValueError("Order not found")
        return order

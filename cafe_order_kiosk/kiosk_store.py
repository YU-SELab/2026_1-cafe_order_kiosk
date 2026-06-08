from __future__ import annotations

from collections.abc import Iterable

from cafe_order_kiosk.models import MenuItem, Order, OrderItem, OrderStatus, Payment
from cafe_order_kiosk.utils import utc_now

DEFAULT_MENU: tuple[MenuItem, ...] = (
    MenuItem(id=1,  name="Americano",       price=3500, category="coffee",  stock=10),
    MenuItem(id=2,  name="Latte",           price=4000, category="coffee",  stock=8),
    MenuItem(id=3,  name="Cappuccino",      price=4200, category="coffee",  stock=5),
    MenuItem(id=4,  name="Cold Brew",       price=4500, category="coffee",  stock=6),
    MenuItem(id=5,  name="Matcha Latte",    price=4800, category="tea",     stock=4),
    MenuItem(id=6,  name="Chamomile Tea",   price=3800, category="tea",     stock=7),
    MenuItem(id=7,  name="Lemonade",        price=4200, category="juice",   stock=5),
    MenuItem(id=8,  name="Butter Croissant",price=3500, category="bakery",  stock=3),
    MenuItem(id=9,  name="Blueberry Muffin",price=3200, category="bakery",  stock=0),  # 품절 예시
    MenuItem(id=10, name="Cheesecake",      price=5200, category="dessert", stock=2),
)


class KioskStore:
    def __init__(self, menu_items: Iterable[MenuItem] | None = None) -> None:
        self._menu: dict[int, MenuItem] = {item.id: item for item in (menu_items or [])}
        self._orders: dict[int, Order] = {}
        self._next_order_id = 1

    @classmethod
    def with_default_menu(cls) -> KioskStore:
        return cls(menu_items=DEFAULT_MENU)

    # ------------------------------------------------------------------ #
    #  메뉴 조회
    # ------------------------------------------------------------------ #

    def list_menu(self, only_available: bool = True) -> list[MenuItem]:
        """
        메뉴 목록을 반환합니다.
        only_available=True 이면 is_available=True 인 항목만 반환합니다.
        품절(stock=0)인 항목은 is_available 과 무관하게 항상 포함되지만
        MenuItem.is_sold_out 속성으로 구별할 수 있습니다.
        """
        items: Iterable[MenuItem] = self._menu.values()
        if only_available:
            items = [item for item in items if item.is_available]
        return sorted(items, key=lambda item: item.id)

    def get_menu_item(self, menu_item_id: int) -> MenuItem | None:
        return self._menu.get(menu_item_id)

    # ------------------------------------------------------------------ #
    #  재고 관리
    # ------------------------------------------------------------------ #

    def restock(self, menu_item_id: int, quantity: int) -> MenuItem:
        """
        특정 메뉴 아이템의 재고를 보충합니다.

        Args:
            menu_item_id: 재고를 보충할 메뉴 아이템 ID
            quantity: 추가할 재고 수량 (1 이상)

        Returns:
            업데이트된 MenuItem

        Raises:
            ValueError: 메뉴 아이템이 없거나 수량이 1 미만인 경우
        """
        if quantity < 1:
            raise ValueError("보충 수량은 1 이상이어야 합니다")

        menu_item = self._menu.get(menu_item_id)
        if menu_item is None:
            raise ValueError("메뉴 아이템을 찾을 수 없습니다")

        menu_item.stock += quantity
        return menu_item

    def set_stock(self, menu_item_id: int, stock: int) -> MenuItem:
        """
        특정 메뉴 아이템의 재고를 직접 지정합니다. (관리자용)

        Args:
            menu_item_id: 재고를 설정할 메뉴 아이템 ID
            stock: 설정할 재고 수량 (0 이상, 0이면 품절 처리)

        Returns:
            업데이트된 MenuItem

        Raises:
            ValueError: 메뉴 아이템이 없거나 수량이 0 미만인 경우
        """
        if stock < 0:
            raise ValueError("재고 수량은 0 이상이어야 합니다")

        menu_item = self._menu.get(menu_item_id)
        if menu_item is None:
            raise ValueError("메뉴 아이템을 찾을 수 없습니다")

        menu_item.stock = stock
        return menu_item

    def list_sold_out(self) -> list[MenuItem]:
        """품절된 메뉴 아이템 목록을 반환합니다."""
        return [item for item in self._menu.values() if item.is_sold_out]

    # ------------------------------------------------------------------ #
    #  주문 생성 / 조회
    # ------------------------------------------------------------------ #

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

    # ------------------------------------------------------------------ #
    #  주문 아이템 추가 / 제거
    # ------------------------------------------------------------------ #

    def add_item(
        self,
        order_id: int,
        menu_item_id: int,
        quantity: int,
        options: list[str] | None = None,
    ) -> Order:
        """
        주문에 메뉴 아이템을 추가합니다.
        재고가 부족하면 ValueError 를 발생시키고, 성공하면 재고를 차감합니다.
        """
        order = self._require_order(order_id)
        if order.status is not OrderStatus.OPEN:
            raise ValueError("주문이 열려 있지 않습니다")
        if quantity < 1:
            raise ValueError("수량은 1 이상이어야 합니다")

        menu_item = self._menu.get(menu_item_id)
        if menu_item is None:
            raise ValueError("메뉴 아이템을 찾을 수 없습니다")
        if not menu_item.is_available:
            raise ValueError("판매하지 않는 메뉴입니다")

        # ★ 재고 검사
        if menu_item.is_sold_out:
            raise ValueError(f"'{menu_item.name}'은(는) 품절된 메뉴입니다")
        if menu_item.stock < quantity:
            raise ValueError(
                f"'{menu_item.name}'의 재고가 부족합니다 "
                f"(요청 {quantity}개 / 남은 재고 {menu_item.stock}개)"
            )

        # ★ 재고 차감
        menu_item.stock -= quantity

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
        """
        주문에서 아이템을 제거합니다.
        제거된 수량만큼 재고를 복원합니다.
        """
        order = self._require_order(order_id)
        if order.status is not OrderStatus.OPEN:
            raise ValueError("주문이 열려 있지 않습니다")
        if line_index < 1 or line_index > len(order.items):
            raise ValueError("해당 주문 항목을 찾을 수 없습니다")

        removed_item = order.items.pop(line_index - 1)

        # ★ 재고 복원
        menu_item = self._menu.get(removed_item.menu_item_id)
        if menu_item is not None:
            menu_item.stock += removed_item.quantity

        return order

    # ------------------------------------------------------------------ #
    #  주문 취소 / 결제
    # ------------------------------------------------------------------ #

    def cancel_order(self, order_id: int) -> Order:
        """
        주문을 취소합니다.
        취소 시 주문에 담긴 모든 아이템의 재고를 복원합니다.
        """
        order = self._require_order(order_id)
        if order.status is OrderStatus.CANCELED:
            return order
        if order.status is OrderStatus.PAID:
            raise ValueError("결제 완료된 주문은 취소할 수 없습니다")

        # ★ 재고 복원
        for item in order.items:
            menu_item = self._menu.get(item.menu_item_id)
            if menu_item is not None:
                menu_item.stock += item.quantity

        order.status = OrderStatus.CANCELED
        order.canceled_at = utc_now()
        return order

    def pay_order(self, order_id: int, method: str, amount: int) -> Order:
        order = self._require_order(order_id)
        if order.status is not OrderStatus.OPEN:
            raise ValueError("주문이 열려 있지 않습니다")
        if not order.items:
            raise ValueError("주문 항목이 없습니다")
        if amount != order.total:
            raise ValueError("결제 금액이 주문 총액과 다릅니다")

        order.status = OrderStatus.PAID
        order.paid_at = utc_now()
        order.payment = Payment(method=method, amount=amount, paid_at=order.paid_at)
        return order

    # ------------------------------------------------------------------ #
    #  내부 헬퍼
    # ------------------------------------------------------------------ #

    def _require_order(self, order_id: int) -> Order:
        order = self._orders.get(order_id)
        if order is None:
            raise ValueError("주문을 찾을 수 없습니다")
        return order

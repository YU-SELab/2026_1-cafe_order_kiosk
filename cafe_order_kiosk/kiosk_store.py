from __future__ import annotations

from collections.abc import Iterable

from cafe_order_kiosk.models import MenuItem, Order, OrderItem, OrderStatus, Payment, Member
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


class KioskStore:
    def __init__(self, menu_items: Iterable[MenuItem] | None = None) -> None:
        self._menu: dict[int, MenuItem] = {item.id: item for item in (menu_items or [])}
        self._orders: dict[int, Order] = {}
        self._next_order_id = 1
        self._members: dict[str, Member] = {}
    # 회원 등록   
    def register_member(self, name: str, password: str) -> None:
        if name in self._members:
            raise ValueError("이미 등록된 회원 이름입니다.")
        self._members[name] = Member(name=name, password=password)
    #회원 등록 확인
    def check_member(self, name: str) -> Member | None:
        return self._members.get(name)
    # 회원 탈퇴
    def remove_member(self, name: str, password: str) -> None:
        member = self._members.get(name)
        if not member:
            raise ValueError("존재하지 않는 회원 이름입니다.")
        if member.password != password:
            raise ValueError("비밀번호가 일치하지 않습니다.")
        self._members.pop(name)

    # 카테고리별 할인 적용
    def calculate_discounted_total(self, order: Order) -> int:
        discounted_total = 0
        for item in order.items:
            menu_item = self.get_menu_item(item.menu_item_id)
            category = menu_item.category if menu_item else ""

            # 음료 5%, 베이커리 10%, 디저트 15%
            if category in {"coffee", "tea", "juice"}:
                rate = 0.05
            elif category == "bakery":
                rate = 0.10
            elif category == "dessert":
                rate = 0.15
            else:
                rate = 0.0

            discounted_price = int(item.unit_price * (1 - rate))
            discounted_total += discounted_price * item.quantity
        return discounted_total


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
            raise ValueError("주문이 진행중인지 확인하십시오.")
        if quantity < 1:
            raise ValueError("1 이상의 수량을 입력하십시오.")

        menu_item = self._menu.get(menu_item_id)
        if menu_item is None:
            raise ValueError("메뉴를 찾을 수 없습니다.")
        if not menu_item.is_available:
            raise ValueError("판매 가능한 메뉴가 아닙니다.")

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
            raise ValueError("주문이 진행중인지 확인하십시오.")
        if line_index < 1 or line_index > len(order.items):
            raise ValueError("라인 번호를 찾을 수 없습니다.")

        order.items.pop(line_index - 1)
        return order

    def cancel_order(self, order_id: int) -> Order:
        order = self._require_order(order_id)
        if order.status is OrderStatus.CANCELED:
            return order
        if order.status is OrderStatus.PAID:
            raise ValueError("결제가 완료되어 취소할 수 없습니다.")

        order.status = OrderStatus.CANCELED
        order.canceled_at = utc_now()
        return order

    def pay_order(self, order_id: int, method: str, amount: int, is_member: bool = False) -> Order:
        order = self._require_order(order_id)
        if order.status is not OrderStatus.OPEN:
            raise ValueError("주문이 진행중인지 확인하십시오.")
        if not order.items:
            raise ValueError("주문 내역이 없습니다.")
        
        expected_total = self.calculate_discounted_total(order) if is_member else order.total
        if amount != expected_total:
            raise ValueError("결제 금액이 일치하지 않습니다.")

        order.status = OrderStatus.PAID
        order.paid_at = utc_now()
        order.payment = Payment(method=method, amount=amount, paid_at=order.paid_at)
        return order

    def _require_order(self, order_id: int) -> Order:
        order = self._orders.get(order_id)
        if order is None:
            raise ValueError("주문을 찾을 수 없습니다.")
        return order
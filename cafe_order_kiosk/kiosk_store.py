from __future__ import annotations
 
from collections.abc import Iterable
from enum import Enum
 
from cafe_order_kiosk.models import MenuItem, Order, OrderItem, OrderStatus, Payment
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
 
 
class CustomerGrade(str, Enum):
    """단골 고객 등급."""
    NONE = "none"   # 등급 없음
    P = "P"         # 3회 이상 - 3% 할인
    I = "I"         # 5회 이상 - 5% 할인
    V = "V"         # 10회 이상 - 10% 할인
 
 
# 등급별 기준 방문 횟수와 할인율
GRADE_POLICY: list[tuple[int, CustomerGrade, float]] = [
    (10, CustomerGrade.V, 0.10),
    (5,  CustomerGrade.I, 0.05),
    (3,  CustomerGrade.P, 0.03),
]
 
 
def get_grade(visit_count: int) -> CustomerGrade:
    """방문 횟수에 따른 등급을 반환한다."""
    for threshold, grade, _ in GRADE_POLICY:
        if visit_count >= threshold:
            return grade
    return CustomerGrade.NONE
 
 
def get_discount_rate(grade: CustomerGrade) -> float:
    """등급에 해당하는 할인율을 반환한다."""
    for _, g, rate in GRADE_POLICY:
        if g == grade:
            return rate
    return 0.0
 
 
class KioskStore:
    def __init__(self, menu_items: Iterable[MenuItem] | None = None) -> None:
        self._menu: dict[int, MenuItem] = {item.id: item for item in (menu_items or [])}
        self._orders: dict[int, Order] = {}
        self._next_order_id = 1
        self._customers: dict[str, int] = {}  # name -> 결제 완료 횟수
 
    @classmethod
    def with_default_menu(cls) -> KioskStore:
        return cls(menu_items=DEFAULT_MENU)
 
    def list_menu(self, only_available: bool = True) -> list[MenuItem]:
        items: Iterable[MenuItem] = self._menu.values()
        if only_available:
            items = [item for item in items if item.is_available]
        return sorted(items, key=lambda item: item.id)
 
    def list_categories(self) -> list[str]:
        categories = {
            item.category
            for item in self._menu.values()
            if item.is_available and item.category is not None
        }
        return sorted(categories)
 
    def list_menu_by_category(
        self, category: str, only_available: bool = True
    ) -> list[MenuItem]:
        if not category or not category.strip():
            raise ValueError("Category must not be empty.")
        lower_category = category.strip().lower()
        items = [
            item
            for item in self._menu.values()
            if item.category is not None
            and item.category.lower() == lower_category
            and (not only_available or item.is_available)
        ]
        return sorted(items, key=lambda item: item.id)
 
    def get_menu_item(self, menu_item_id: int) -> MenuItem | None:
        return self._menu.get(menu_item_id)
 
    def register_customer(self, name: str) -> None:
        """고객을 단골 등급 시스템에 등록한다.
 
        이미 등록된 고객이면 아무 작업도 하지 않는다.
 
        Raises:
            ValueError: name이 빈 문자열인 경우.
        """
        if not name or not name.strip():
            raise ValueError("Customer name must not be empty.")
        name = name.strip()
        if name not in self._customers:
            self._customers[name] = 0
 
    def get_visit_count(self, name: str) -> int:
        """고객의 결제 완료 횟수를 반환한다.
 
        Raises:
            ValueError: 등록되지 않은 고객인 경우.
        """
        name = name.strip()
        if name not in self._customers:
            raise ValueError(f"'{name}' is not a registered customer.")
        return self._customers[name]
 
    def get_customer_grade(self, name: str) -> CustomerGrade:
        """고객의 현재 등급을 반환한다.
 
        Raises:
            ValueError: 등록되지 않은 고객인 경우.
        """
        return get_grade(self.get_visit_count(name))
 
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
 
    def calculate_total(
        self, order_id: int, customer_name: str | None = None
    ) -> int:
        """주문의 최종 결제 금액을 계산한다.
 
        등록된 고객이면 등급에 따라 할인이 적용된다.
        등급이 없으면 할인 없음.
 
        Returns:
            최종 결제 금액 (소수점 내림).
        """
        order = self._require_order(order_id)
        total = order.total
        if customer_name and customer_name.strip() in self._customers:
            grade = self.get_customer_grade(customer_name.strip())
            discount_rate = get_discount_rate(grade)
            total = int(total * (1 - discount_rate))
        return total
 
    def pay_order(
        self, order_id: int, method: str, amount: int,
        customer_name: str | None = None
    ) -> Order:
        """주문을 결제한다.
 
        customer_name을 전달하면 등급 할인이 적용된 금액으로 결제한다.
        결제 완료 후 해당 고객의 방문 횟수가 1 증가한다.
 
        Raises:
            ValueError: 주문이 열려 있지 않거나 금액이 맞지 않는 경우.
        """
        order = self._require_order(order_id)
        if order.status is not OrderStatus.OPEN:
            raise ValueError("Order is not open")
        if not order.items:
            raise ValueError("Order has no items")
        expected = self.calculate_total(order_id, customer_name)
        if amount != expected:
            raise ValueError("Payment amount does not match total")
        order.status = OrderStatus.PAID
        order.paid_at = utc_now()
        order.payment = Payment(method=method, amount=amount, paid_at=order.paid_at)
        if customer_name and customer_name.strip() in self._customers:
            self._customers[customer_name.strip()] += 1
        return order
 
    def _require_order(self, order_id: int) -> Order:
        order = self._orders.get(order_id)
        if order is None:
            raise ValueError("Order not found")
        return order
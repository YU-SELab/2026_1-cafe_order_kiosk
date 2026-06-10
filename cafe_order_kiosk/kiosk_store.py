from cafe_order_kiosk.models import MenuItem, Order, OrderItem, OrderStatus, Payment
from cafe_order_kiosk.utils import utc_now


DEFAULT_MENU: list[MenuItem] = [
    MenuItem(1, "Americano", 3500, "coffee", "Hot/Iced available"),
    MenuItem(2, "Cafe Latte", 4000, "coffee", "Espresso with milk"),
    MenuItem(3, "Vanilla Latte", 4500, "coffee", "Sweet vanilla flavor"),
    MenuItem(4, "Green Tea Latte", 4800, "tea", "Jeju green tea"),
    MenuItem(5, "Lemon Ade", 5000, "ade", "Fresh lemon sparkling ade"),
    MenuItem(6, "Strawberry Smoothie", 5500, "smoothie", "Sweet strawberry smoothie"),
    MenuItem(7, "Cheese Cake", 6000, "dessert", "Rich cheese cake"),
    MenuItem(8, "Butter Croissant", 3500, "dessert", "Fresh baked croissant"),
]


COUPON_DISCOUNTS: dict[str, int] = {
    "WELCOME10": 10,
    "TAKEOUT5": 5,
    "COFFEE15": 15,
}


class KioskStore:
    def __init__(self, menu_items: list[MenuItem] | None = None) -> None:
        self._menu_items = list(menu_items or DEFAULT_MENU)
        self._orders: dict[int, Order] = {}
        self._next_order_id = 1

    @classmethod
    def with_default_menu(cls) -> "KioskStore":
        return cls(DEFAULT_MENU)

    def list_menu(self) -> list[MenuItem]:
        return list(self._menu_items)

    def get_menu_item(self, menu_item_id: int) -> MenuItem | None:
        for item in self._menu_items:
            if item.id == menu_item_id:
                return item

        return None

    def create_order(self, note: str = "") -> Order:
        order = Order(id=self._next_order_id, note=note)
        self._orders[order.id] = order
        self._next_order_id += 1
        return order

    def list_orders(self) -> list[Order]:
        return list(self._orders.values())

    def get_order(self, order_id: int) -> Order | None:
        return self._orders.get(order_id)

    def add_item(
        self,
        order_id: int,
        menu_item_id: int,
        quantity: int = 1,
        options: list[str] | None = None,
    ) -> Order:
        order = self._require_order(order_id)

        if order.status is not OrderStatus.OPEN:
            raise ValueError("Order is not open")

        if quantity <= 0:
            raise ValueError("Quantity must be positive")

        menu_item = self.get_menu_item(menu_item_id)

        if menu_item is None:
            raise ValueError("Menu item not found")

        order.items.append(
            OrderItem(
                menu_item_id=menu_item.id,
                name=menu_item.name,
                price=menu_item.price,
                quantity=quantity,
                options=list(options or []),
            )
        )

        return order

    def remove_item(
        self,
        order_id: int,
        item_index: int | None = None,
        line_index: int | None = None,
    ) -> Order:
        order = self._require_order(order_id)

        if order.status is not OrderStatus.OPEN:
            raise ValueError("Order is not open")

        target_index = line_index if line_index is not None else item_index

        if target_index is None:
            raise ValueError("Invalid item index")

        if target_index < 1 or target_index > len(order.items):
            raise ValueError("Invalid item index")

        order.items.pop(target_index - 1)
        return order

    def apply_coupon(self, order_id: int, coupon_code: str) -> Order:
        order = self._require_order(order_id)

        if order.status is not OrderStatus.OPEN:
            raise ValueError("Order is not open")

        normalized_code = coupon_code.strip().upper()

        if not normalized_code:
            raise ValueError("Coupon code is required")

        discount_rate = COUPON_DISCOUNTS.get(normalized_code)

        if discount_rate is None:
            raise ValueError("Invalid coupon code")

        order.coupon_code = normalized_code
        order.discount_rate = discount_rate

        return order

    def pay_order(self, order_id: int, method: str, amount: int) -> Order:
        order = self._require_order(order_id)

        if order.status is not OrderStatus.OPEN:
            raise ValueError("Order is not open")

        if not order.items:
            raise ValueError("Order has no items")

        if amount <= 0:
            raise ValueError("Payment amount must be positive")

        if amount != order.total:
            raise ValueError("Payment amount does not match total")

        order.status = OrderStatus.PAID
        order.paid_at = utc_now()
        order.payment = Payment(method=method, amount=amount, paid_at=order.paid_at)

        return order

    def cancel_order(self, order_id: int) -> Order:
        order = self._require_order(order_id)

        if order.status is OrderStatus.PAID:
            raise ValueError("Paid order cannot be canceled")

        order.status = OrderStatus.CANCELED
        return order

    def _require_order(self, order_id: int) -> Order:
        order = self.get_order(order_id)

        if order is None:
            raise ValueError("Order not found")

        return order
from __future__ import annotations
from dataclasses import replace

from collections.abc import Iterable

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
            items = [item for item in items if not item.is_sold_out]
        return sorted(items, key=lambda item: item.id)

    def get_menu_item(self, menu_item_id: int) -> MenuItem | None:
        return self._menu.get(menu_item_id)
    
    #메뉴 추가 기능
    def add_menu_item(self, item: MenuItem) -> MenuItem:
        if item.id in self._menu:
            raise ValueError("Menu item already exists")
        self._validate_menu_item(item)
        self._menu[item.id] = item
        return item

    #메뉴 수정 기능
    def update_menu_item(
        self,
        menu_item_id: int,
        *,
        name: str,
        price: int,
        category: str | None,
        stock_quantity: int | None,
    ) -> MenuItem:
        current = self._require_menu_item(menu_item_id)
        updated = replace(
            current,
            name=name,
            price=price,
            category=category,
            stock_quantity=stock_quantity,
        )
        self._validate_menu_item(updated)
        self._menu[menu_item_id] = updated
        return updated

    #메뉴 삭제 기능
    def delete_menu_item(self, menu_item_id: int) -> MenuItem:
        item = self._require_menu_item(menu_item_id)
        del self._menu[menu_item_id]
        return item

    #메뉴 품절 기능
    def set_menu_sold_out(self, menu_item_id: int, sold_out: bool) -> MenuItem:
        current = self._require_menu_item(menu_item_id)
        if not sold_out and current.stock_quantity == 0:
            raise ValueError("Menu item has no stock")
        updated = replace(current, is_manually_sold_out=sold_out)
        self._menu[menu_item_id] = updated
        return updated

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
        if menu_item.is_sold_out:
            raise ValueError("Menu item is not available")

        #수량 제한이 있는 메뉴면 주문 수량만큼 차감
        self._decrease_stock(menu_item, quantity)

        #차감 후 최신 메뉴 정보 다시 가져오기
        menu_item = self._menu[menu_item_id]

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

        removed = order.items.pop(line_index - 1)

        #주문 항목 삭제 시 재고 복구
        self._restore_stock(removed.menu_item_id, removed.quantity)

        return order

    def cancel_order(self, order_id: int) -> Order:
        order = self._require_order(order_id)
        if order.status is OrderStatus.CANCELED:
            return order
        if order.status is OrderStatus.PAID:
            raise ValueError("Paid order cannot be canceled")
        
        #주문 취소 시 주문에 들어간 메뉴 수량 복구
        for item in order.items:
            self._restore_stock(item.menu_item_id, item.quantity)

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

    def _require_menu_item(self, menu_item_id: int) -> MenuItem:
        item = self._menu.get(menu_item_id)
        if item is None:
            raise ValueError("Menu item not found")
        return item


    def _decrease_stock(self, menu_item: MenuItem, quantity: int) -> None:
        if menu_item.stock_quantity is None:
            return

        if quantity > menu_item.stock_quantity:
            raise ValueError("Not enough stock")

        updated = replace(menu_item, stock_quantity=menu_item.stock_quantity - quantity)
        self._menu[menu_item.id] = updated


    def _restore_stock(self, menu_item_id: int, quantity: int) -> None:
        menu_item = self._menu.get(menu_item_id)

        if menu_item is None or menu_item.stock_quantity is None:
            return

        updated = replace(menu_item, stock_quantity=menu_item.stock_quantity + quantity)
        self._menu[menu_item.id] = updated


    def _validate_menu_item(self, item: MenuItem) -> None:
        if item.id < 1:
            raise ValueError("Menu item id must be positive")

        if not item.name.strip():
            raise ValueError("Menu item name is required")

        if item.price < 0:
            raise ValueError("Menu item price must be at least 0")

        if item.stock_quantity is not None and item.stock_quantity < 0:
            raise ValueError("Menu item stock quantity must be at least 0")
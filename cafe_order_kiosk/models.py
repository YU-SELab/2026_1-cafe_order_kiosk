from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from cafe_order_kiosk.utils import utc_now


class OrderStatus(str, Enum):
    OPEN = "open"
    PAID = "paid"
    CANCELED = "canceled"


@dataclass(frozen=True)
class MenuItem:
    id: int
    name: str
    price: int
    category: str | None = None
    description: str | None = None
    is_available: bool = True


@dataclass
class OrderItem:
    menu_item_id: int
    name: str
    unit_price: int
    quantity: int
    options: list[str] = field(default_factory=list)

    @property
    def line_total(self) -> int:
        return self.unit_price * self.quantity


@dataclass(frozen=True)
class Payment:
    method: str
    amount: int
    paid_at: datetime


@dataclass
class Order:
    id: int
    items: list[OrderItem] = field(default_factory=list)
    status: OrderStatus = OrderStatus.OPEN
    created_at: datetime = field(default_factory=utc_now)
    paid_at: datetime | None = None
    canceled_at: datetime | None = None
    note: str | None = None
    payment: Payment | None = None

    @property
    def total(self) -> int:
        return sum(item.line_total for item in self.items)


@dataclass(frozen=True)
class MenuSales:
    menu_item_id: int
    name: str
    quantity: int
    sales_amount: int


@dataclass(frozen=True)
class PaymentSales:
    method: str
    count: int
    sales_amount: int


@dataclass(frozen=True)
class SalesReport:
    paid_order_count: int
    open_order_count: int
    canceled_order_count: int
    total_sales: int
    total_items_sold: int
    menu_sales: list[MenuSales]
    payment_sales: list[PaymentSales]

    @property
    def average_order_amount(self) -> int:
        if self.paid_order_count == 0:
            return 0
        return self.total_sales // self.paid_order_count

    @property
    def best_seller(self) -> MenuSales | None:
        if not self.menu_sales:
            return None
        return self.menu_sales[0]

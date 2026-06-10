from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from cafe_order_kiosk.utils import utc_now


class OrderStatus(Enum):
    OPEN = "open"
    PAID = "paid"
    CANCELED = "canceled"


@dataclass(frozen=True)
class MenuItem:
    id: int
    name: str
    price: int
    category: str
    description: str = ""


@dataclass
class OrderItem:
    menu_item_id: int
    name: str
    price: int
    quantity: int = 1
    options: list[str] = field(default_factory=list)

    @property
    def line_total(self) -> int:
        return self.price * self.quantity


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
    note: str = ""
    created_at: datetime = field(default_factory=utc_now)
    paid_at: datetime | None = None
    payment: Payment | None = None
    coupon_code: str | None = None
    discount_rate: int = 0

    @property
    def subtotal(self) -> int:
        return sum(item.line_total for item in self.items)

    @property
    def discount_amount(self) -> int:
        if self.discount_rate <= 0:
            return 0

        return self.subtotal * self.discount_rate // 100

    @property
    def total(self) -> int:
        return self.subtotal - self.discount_amount
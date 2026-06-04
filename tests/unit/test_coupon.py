import random

import pytest

from cafe_order_kiosk.kiosk_store import COUPON_POOL, KioskStore
from cafe_order_kiosk.models import Coupon


class FixedRng(random.Random):
    """뽑기 결과를 고정하는 테스트용 rng. index 위치의 항목을 항상 반환합니다."""

    def __init__(self, index: int) -> None:
        super().__init__()
        self._index = index

    def choices(self, population, weights=None, *, cum_weights=None, k=1):
        return [population[self._index]] * k


def store_with_fixed_draw(index: int) -> KioskStore:
    return KioskStore.with_default_menu(rng=FixedRng(index))


def test_draw_coupon_returns_pool_entry_and_marks_drawn() -> None:
    store = KioskStore.with_default_menu(rng=random.Random(42))
    order = store.create_order()

    coupon = store.draw_coupon(order.id)

    assert coupon in [c for _, c in COUPON_POOL]
    order = store.get_order(order.id)
    assert order is not None
    assert order.coupon_drawn is True
    assert order.coupon == coupon


def test_draw_coupon_twice_is_error() -> None:
    store = store_with_fixed_draw(0)  # 꽝
    order = store.create_order()

    store.draw_coupon(order.id)

    with pytest.raises(ValueError, match="Coupon already drawn"):
        store.draw_coupon(order.id)


def test_draw_coupon_on_paid_order_is_error() -> None:
    store = store_with_fixed_draw(1)
    order = store.create_order()
    store.add_item(order.id, menu_item_id=1, quantity=1)
    store.pay_order(order.id, method="card", amount=3500)

    with pytest.raises(ValueError, match="Order is not open"):
        store.draw_coupon(order.id)


def test_losing_draw_has_no_discount() -> None:
    store = store_with_fixed_draw(0)  # 꽝
    order = store.create_order()
    store.add_item(order.id, menu_item_id=1, quantity=2)

    coupon = store.draw_coupon(order.id)

    assert coupon is None
    order = store.get_order(order.id)
    assert order is not None
    assert order.discount == 0
    assert order.total == order.subtotal == 7000


def test_winning_draw_applies_discount() -> None:
    store = store_with_fixed_draw(2)  # 20% 할인
    order = store.create_order()
    store.add_item(order.id, menu_item_id=1, quantity=2)  # 7,000원

    coupon = store.draw_coupon(order.id)

    assert coupon == Coupon(name="20% 할인", discount_rate=20)
    order = store.get_order(order.id)
    assert order is not None
    assert order.subtotal == 7000
    assert order.discount == 1400
    assert order.total == 5600


def test_discount_recalculates_when_items_change() -> None:
    store = store_with_fixed_draw(4)  # 50% 할인
    order = store.create_order()
    store.add_item(order.id, menu_item_id=1, quantity=1)  # 3,500원
    store.draw_coupon(order.id)

    store.add_item(order.id, menu_item_id=2, quantity=1)  # +4,000원

    order = store.get_order(order.id)
    assert order is not None
    assert order.subtotal == 7500
    assert order.discount == 3750
    assert order.total == 3750


def test_pay_order_uses_discounted_total() -> None:
    store = store_with_fixed_draw(1)  # 10% 할인
    order = store.create_order()
    store.add_item(order.id, menu_item_id=2, quantity=1)  # 4,000원
    store.draw_coupon(order.id)

    with pytest.raises(ValueError, match="Payment amount does not match total"):
        store.pay_order(order.id, method="card", amount=4000)

    store.pay_order(order.id, method="card", amount=3600)
    order = store.get_order(order.id)
    assert order is not None
    assert order.payment is not None
    assert order.payment.amount == 3600


def test_draw_distribution_roughly_matches_weights() -> None:
    store = KioskStore.with_default_menu(rng=random.Random(0))
    draws = 10_000

    counts: dict[int, int] = {}
    for _ in range(draws):
        order = store.create_order()
        coupon = store.draw_coupon(order.id)
        rate = 0 if coupon is None else coupon.discount_rate
        counts[rate] = counts.get(rate, 0) + 1

    total_weight = sum(weight for weight, _ in COUPON_POOL)
    for weight, coupon in COUPON_POOL:
        rate = 0 if coupon is None else coupon.discount_rate
        expected = draws * weight / total_weight
        assert abs(counts.get(rate, 0) - expected) < draws * 0.03

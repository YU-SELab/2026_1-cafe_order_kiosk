import pytest

from cafe_order_kiosk.kiosk_store import KioskStore
from cafe_order_kiosk.models import OrderStatus


def test_create_order_and_add_items_total() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order(note="hot")

    store.add_item(order.id, menu_item_id=1, quantity=2, options=["ice"])
    store.add_item(order.id, menu_item_id=2, quantity=1)

    order = store.get_order(order.id)
    assert order is not None
    assert order.total == 3500 * 2 + 4000
    assert order.status is OrderStatus.OPEN


def test_remove_item_updates_total() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()

    store.add_item(order.id, menu_item_id=1, quantity=1)
    store.add_item(order.id, menu_item_id=2, quantity=1)
    store.remove_item(order.id, line_index=1)

    order = store.get_order(order.id)
    assert order is not None
    assert order.total == 4000


def test_pay_order_success() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()

    store.add_item(order.id, menu_item_id=1, quantity=1)
    store.pay_order(order.id, method="card", amount=3500)

    order = store.get_order(order.id)
    assert order is not None
    assert order.status is OrderStatus.PAID
    assert order.payment is not None
    assert order.payment.method == "card"


def test_pay_order_amount_mismatch() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()

    store.add_item(order.id, menu_item_id=1, quantity=1)

    with pytest.raises(ValueError, match="Payment amount does not match total"):
        store.pay_order(order.id, method="card", amount=1000)


def test_cancel_paid_order_is_error() -> None:
    store = KioskStore.with_default_menu()
    order = store.create_order()

    store.add_item(order.id, menu_item_id=1, quantity=1)
    store.pay_order(order.id, method="card", amount=3500)

    with pytest.raises(ValueError, match="Paid order cannot be canceled"):
        store.cancel_order(order.id)

#대기번호 관련 테스트
def test_pay_order_assigns_queue_number() -> None:
    """결제 완료 시 대기번호가 자동 부여되는지 확인"""
    store = KioskStore.with_default_menu()
    order = store.create_order()

    store.add_item(order.id, menu_item_id=1, quantity=1)
    store.pay_order(order.id, method="card", amount=3500)

    order = store.get_order(order.id)
    assert order is not None
    assert order.queue_number == 1


def test_queue_number_increments() -> None:
    """두 번째 결제는 대기번호가 2번인지 확인"""
    store = KioskStore.with_default_menu()

    order1 = store.create_order()
    store.add_item(order1.id, menu_item_id=1, quantity=1)
    store.pay_order(order1.id, method="card", amount=3500)

    order2 = store.create_order()
    store.add_item(order2.id, menu_item_id=2, quantity=1)
    store.pay_order(order2.id, method="cash", amount=4000)

    assert store.get_order(order1.id).queue_number == 1
    assert store.get_order(order2.id).queue_number == 2


def test_get_waiting_orders() -> None:
    """결제 완료 주문이 대기 현황에 포함되는지 확인"""
    store = KioskStore.with_default_menu()
    order = store.create_order()

    store.add_item(order.id, menu_item_id=1, quantity=1)
    store.pay_order(order.id, method="card", amount=3500)

    waiting = store.get_waiting_orders()
    assert len(waiting) == 1
    assert waiting[0].queue_number == 1


def test_open_order_not_in_waiting() -> None:
    """결제 전 주문은 대기 현황에 포함되지 않는지 확인"""
    store = KioskStore.with_default_menu()
    order = store.create_order()
    store.add_item(order.id, menu_item_id=1, quantity=1)

    waiting = store.get_waiting_orders()
    assert len(waiting) == 0


def test_pickup_order_removes_from_waiting() -> None:
    """픽업 처리 후 대기 현황에서 제거되는지 확인"""
    store = KioskStore.with_default_menu()
    order = store.create_order()

    store.add_item(order.id, menu_item_id=1, quantity=1)
    store.pay_order(order.id, method="card", amount=3500)

    store.pickup_order(queue_number=1)

    waiting = store.get_waiting_orders()
    assert len(waiting) == 0


def test_pickup_order_returns_correct_order() -> None:
    """픽업 시 올바른 주문이 반환되는지 확인"""
    store = KioskStore.with_default_menu()
    order = store.create_order()

    store.add_item(order.id, menu_item_id=1, quantity=1)
    store.pay_order(order.id, method="card", amount=3500)

    picked = store.pickup_order(queue_number=1)
    assert picked.queue_number == 1
    assert picked.status is OrderStatus.PAID


def test_pickup_invalid_queue_number_raises() -> None:
    """존재하지 않는 대기번호로 픽업 시 에러 발생하는지 확인"""
    store = KioskStore.with_default_menu()

    with pytest.raises(ValueError, match="대기번호 99에 해당하는 주문이 없습니다."):
        store.pickup_order(queue_number=99)
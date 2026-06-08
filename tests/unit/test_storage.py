impimport pytest
 
from cafe_order_kiosk.kiosk_store import KioskStore, CustomerGrade, get_grade, get_discount_rate
from cafe_order_kiosk.models import MenuItem, OrderStatus
 
 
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
 
 
def test_get_grade_none_below_3() -> None:
    """3회 미만은 등급 없음이다."""
    assert get_grade(0) == CustomerGrade.NONE
    assert get_grade(2) == CustomerGrade.NONE
 
 
def test_get_grade_p_at_3() -> None:
    """3회 이상 5회 미만은 P 등급이다."""
    assert get_grade(3) == CustomerGrade.P
    assert get_grade(4) == CustomerGrade.P
 
 
def test_get_grade_i_at_5() -> None:
    """5회 이상 10회 미만은 I 등급이다."""
    assert get_grade(5) == CustomerGrade.I
    assert get_grade(9) == CustomerGrade.I
 
 
def test_get_grade_v_at_10() -> None:
    """10회 이상은 V 등급이다."""
    assert get_grade(10) == CustomerGrade.V
    assert get_grade(20) == CustomerGrade.V
 
 
def test_get_discount_rate_by_grade() -> None:
    """등급별 할인율이 정확해야 한다."""
    assert get_discount_rate(CustomerGrade.NONE) == 0.0
    assert get_discount_rate(CustomerGrade.P) == 0.03
    assert get_discount_rate(CustomerGrade.I) == 0.05
    assert get_discount_rate(CustomerGrade.V) == 0.10
 
 
def test_customer_grade_upgrades_with_visits() -> None:
    """방문 횟수 누적에 따라 등급이 올라간다."""
    store = KioskStore.with_default_menu()
    store.register_customer("Alice")
    assert store.get_customer_grade("Alice") == CustomerGrade.NONE
 
    for _ in range(3):
        order = store.create_order()
        store.add_item(order.id, menu_item_id=1, quantity=1)
        store.pay_order(order.id, method="card", amount=3500, customer_name="Alice")
    assert store.get_customer_grade("Alice") == CustomerGrade.P
 
    for _ in range(2):
        order = store.create_order()
        store.add_item(order.id, menu_item_id=1, quantity=1)
        store.pay_order(order.id, method="card", amount=int(3500 * 0.97), customer_name="Alice")
    assert store.get_customer_grade("Alice") == CustomerGrade.I
 
 
def test_v_grade_discount_applied() -> None:
    """V 등급 고객은 10% 할인된 금액으로 결제한다."""
    store = KioskStore.with_default_menu()
    store.register_customer("Bob")
    for _ in range(10):
        order = store.create_order()
        store.add_item(order.id, menu_item_id=1, quantity=1)
        discounted = store.calculate_total(order.id, customer_name="Bob")
        store.pay_order(order.id, method="card", amount=discounted, customer_name="Bob")
 
    order = store.create_order()
    store.add_item(order.id, menu_item_id=1, quantity=1)
    total = store.calculate_total(order.id, customer_name="Bob")
    assert total == int(3500 * 0.90)
 
 
def test_unregistered_customer_no_discount() -> None:
    """미등록 고객은 할인이 적용되지 않는다."""
    store = KioskStore.with_default_menu()
    order = store.create_order()
    store.add_item(order.id, menu_item_id=1, quantity=1)
    total = store.calculate_total(order.id, customer_name="Unknown")
    assert total == 3500
 
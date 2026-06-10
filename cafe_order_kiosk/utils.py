from __future__ import annotations

from datetime import datetime, timezone


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def format_money(amount: int) -> str:
    return f"{amount:,}"

PREPARATION_TIME_BY_CATEGORY = {
    "coffee": 3,
    "tea": 2,
    "juice": 3,
    "bakery": 1,
    "dessert": 1,
}


def calculate_estimated_prep_time(order, store) -> int:
    total_minutes = 0

    for item in order.items:
        menu_item = store.get_menu_item(item.menu_item_id)

        if menu_item is None:
            continue

        prep_time = PREPARATION_TIME_BY_CATEGORY.get(
            menu_item.category,
            2,
        )

        total_minutes += prep_time * item.quantity

    return total_minutes
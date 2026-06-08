from __future__ import annotations

import pytest

from cafe_order_kiosk.cli import handle_menu
from cafe_order_kiosk.kiosk_store import KioskStore


def test_handle_menu_filters_by_category(capsys: pytest.CaptureFixture[str]) -> None:
    store = KioskStore.with_default_menu()

    handle_menu(store, ["tea"])

    output = capsys.readouterr().out
    assert "Matcha Latte" in output
    assert "Chamomile Tea" in output
    assert "Americano" not in output

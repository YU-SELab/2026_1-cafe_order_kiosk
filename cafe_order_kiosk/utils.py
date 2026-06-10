from __future__ import annotations

import csv
import os
from datetime import datetime, timezone


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def format_money(amount: int) -> str:
    return f"{amount:,}"


def parse_order_file(filepath: str) -> list[dict]:
    """CSV 파일을 파싱하여 일괄 주문용 데이터를 반환합니다."""
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"파일을 찾을 수 없습니다: {filepath}")

    items_to_add = []
    with open(filepath, mode='r', encoding='utf-8') as f:
        reader = csv.reader(f)
        for row_num, row in enumerate(reader, start=1):
            if not row or not row[0].strip():
                continue
            try:
                menu_id = int(row[0].strip())
                quantity = int(row[1].strip())
                options = [opt.strip() for opt in row[2:] if opt.strip()]
                items_to_add.append({
                    "menu_id": menu_id,
                    "quantity": quantity,
                    "options": options
                })
            except (ValueError, IndexError):
                raise ValueError(f"{row_num}번째 줄의 형식이 잘못되었습니다. (형식: 메뉴ID,수량,옵션1...)")
    return items_to_add
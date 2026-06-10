from __future__ import annotations

from datetime import datetime, timezone


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def format_money(amount: int) -> str:
    return f"{amount:,}"


def get_welcome_banner() -> str:
    return """
    *****************************************
    *                                       *
    *             ☕ CAFE YU ☕             *
    *       Welcome to our Sweet Shop!      *
    *                                       *
    *****************************************
    """

def get_thank_you_art() -> str:
    return """
       .A__A    ✨🎂✨    A__A
      ( •⩊•)   _______   (•⩊• )
      (>🍰>)   | THANK |  (<☕<)
               |  YOU! |
    """

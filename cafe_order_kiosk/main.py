from __future__ import annotations

from cafe_order_kiosk.cli import run_cli


def main() -> int:
    return run_cli()


if __name__ == "__main__":
    main()

def choose_drink_option(menu_name, base_price):
    """
    주문한 메뉴에 샷 추가나 사이즈 업 옵션을 제공하고 최종 금액을 계산하는 기능
    """
    print(f"\n☕ [{menu_name}]의 세부 옵션을 선택해 주세요.")
    print("1. 기본 선택 (추가 금액 없음)")
    print("2. 샷 추가 (+500원)")
    print("3. 사이즈 업 (+1,000원)")
    
    option_choice = input("선택 (1~3): ").strip()
    
    if option_choice == "2":
        added_price = 500
        option_name = "샷 추가"
    elif option_choice == "3":
        added_price = 1000
        option_name = "사이즈 업"
    else:
        added_price = 0
        option_name = "기본"
        
    final_price = base_price + added_price
    print(f"📢 옵션 적용: [{option_name}]이(가) 선택되어 총 금액은 {final_price:,}원입니다.")
    return final_price
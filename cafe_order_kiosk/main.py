from __future__ import annotations

from cafe_order_kiosk.cli import run_cli


def main() -> int:
    try:
        return run_cli()
    except KeyboardInterrupt:
        # 사용자가 강제로 프로그램 종료(Ctrl+C)를 시도했을 때 프로그램이 깨지지 않고 안전하게 종료
        print("\n[시스템 알림] 키오스크 운영이 안전하게 종료되었습니다.")
        return 0
    except Exception as e:
        # 알 수 없는 치명적인 에러가 발생했을 때 프로그램이 강제 다운되는 것을 방어
        print(f"\n[시스템 오류] 예기치 못한 치명적 문제가 발생했습니다: {e}")
        return 1


if __name__ == "__main__":
    main()

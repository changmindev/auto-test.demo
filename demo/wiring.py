"""`python main.py --demo` 가 main.main() 에 넘기는 '가짜 접점' 묶음.

이 저장소가 바깥 세상에 닿는 곳은 두 군데다 — Appium 드라이버(driver.py)와 adb(utils/adb_helper.py).
데모는 그 둘만 바꿔 끼우고 나머지(loader → runner → actions → reporter → artifacts)는 실기기와
같은 코드를 탄다.

adb 는 모듈 함수라 드라이버처럼 인자로 넘길 자리가 없어 actions.keyboard 가 들고 있는 이름을
바꿔 끼운다. 바꾸지 않으면 개발 PC 에 기기가 붙어 있을 때 데모 실행이 그 기기에 keyevent 를
보낸다(hide_keyboard_aggressively → adb_keyevent).
"""
from pathlib import Path

import actions.keyboard
from config import BASE_DIR
from demo.fake_driver import FakeDevice, PLANTED_DEFECT

SAMPLE_EXCEL = BASE_DIR / "testcases.sample.xlsx"

REPORT_BANNER = (
    "데모 실행(가짜 기기) — 실기기·Appium 없이 demo/fake_driver.py 위에서 돌린 결과입니다. "
    f"학습 화면 진행도는 데모용으로 일부러 '{PLANTED_DEFECT[2]}' 로 심어 두었습니다"
    f"(정상 '{PLANTED_DEFECT[3]}'). 진행도 확인 TC 의 FAIL 은 의도된 결과입니다."
)


def start_logcat(run_dir: Path):
    """adb logcat 자리 채움 — 같은 경로에 설명 한 줄만 남긴다."""
    log_path = run_dir / "logs" / "adb_logcat.txt"
    log_path.write_text("데모 실행(가짜 기기): adb 를 호출하지 않아 logcat 이 없습니다.\n", encoding="utf-8")
    return None, log_path


def stop_logcat(proc):
    pass


def demo_kwargs() -> dict:
    actions.keyboard.is_keyboard_shown = lambda: False
    actions.keyboard.adb_keyevent = lambda key_code: None
    return {
        "excel_path": SAMPLE_EXCEL,
        "driver_factory": FakeDevice,
        "logcat": (start_logcat, stop_logcat),
        "report_banner": REPORT_BANNER,
    }

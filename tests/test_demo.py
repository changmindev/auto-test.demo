"""`python main.py --demo` — 기기 없이 견본 11건을 끝까지 돌려 리포트까지 만드는지.

실기기 경로와 같은 main.main() 을 타되, 접점 두 곳(드라이버·adb)만 demo/ 의 가짜로 바뀐다.
대기 시간(time.sleep)은 실기기용이라 여기서는 끈다 — 실제 데모는 9초쯤 걸린다.
"""
import json
import subprocess
import time

import pytest
from appium.webdriver.common.appiumby import AppiumBy
from selenium.common.exceptions import NoSuchElementException

import actions.keyboard
import core.artifacts
import main
from demo.fake_driver import PLANTED_DEFECT, FakeDevice
from demo.wiring import REPORT_BANNER


@pytest.fixture
def demo_run(monkeypatch, tmp_path):
    monkeypatch.setattr(time, "sleep", lambda s: None)
    monkeypatch.setattr(core.artifacts, "BASE_DIR", tmp_path)
    # 데모가 adb 나 Appium 에 손대면 바로 터지게 — 가짜 접점이 빠진 곳을 잡는다
    monkeypatch.setattr(subprocess, "run", _forbidden("subprocess.run"))
    monkeypatch.setattr(subprocess, "Popen", _forbidden("subprocess.Popen"))
    monkeypatch.setattr(main, "build_driver", _forbidden("build_driver"))
    # demo.wiring 이 바꿔 끼우는 adb 이름 두 개를 테스트 끝에 원래대로 되돌린다
    for name in ["is_keyboard_shown", "adb_keyevent"]:
        monkeypatch.setattr(actions.keyboard, name, getattr(actions.keyboard, name))
    run_dir = main.cli(["--demo"])
    return run_dir, json.loads((run_dir / "results.json").read_text(encoding="utf-8"))


def _forbidden(name):
    def _f(*a, **kw):
        raise AssertionError(f"데모 실행이 {name} 을 호출했다")
    return _f


# ─── 전체 실행 ───────────────────────────────────────────────────────────────

def test_demo_verdicts_come_from_the_real_runner(demo_run):
    _, results = demo_run
    assert {r["tc_id"]: r["status"] for r in results} == {
        "TC-001": "PASS", "TC-002": "PASS", "TC-003": "PASS", "TC-004": "PASS",
        "TC-005": "PASS", "TC-006": "PASS", "TC-007": "PASS", "TC-008": "PASS",
        "TC-009": "FAIL",                       # 심어 둔 결함(진행도 0/10)
        "TC-010": "SKIP", "TC-011": "SKIP",     # MANUAL · SKIP 은 실행하지 않고 기록만
    }
    fail = next(r for r in results if r["tc_id"] == "TC-009")
    assert f'"{PLANTED_DEFECT[3]}"' in fail["error"]
    assert [r["error"] for r in results if r["status"] == "SKIP"] == [
        "단말 물리 회전은 수동 확인", "실 결제가 발생하여 자동화 제외",
    ]


def test_demo_leaves_the_same_artifacts_as_a_device_run(demo_run):
    run_dir, results = demo_run
    fail = next(r for r in results if r["status"] == "FAIL")

    assert (run_dir / "report.html").is_file()
    assert (run_dir / "results.json").is_file()
    assert (run_dir / "logs" / "adb_logcat.txt").is_file()
    assert run_dir.with_suffix(".zip").is_file()

    png = run_dir / fail["screenshot"]
    xml = run_dir / fail["pagesource"]
    assert png.read_bytes().startswith(b"\x89PNG")
    assert PLANTED_DEFECT[2] in xml.read_text(encoding="utf-8")    # 덤프에 잘못된 값이 그대로 남는다
    # PASS 행은 증거 파일이 없다
    assert all(not r["screenshot"] for r in results if r["status"] != "FAIL")


def test_demo_report_is_marked_as_demo(demo_run):
    run_dir, _ = demo_run
    html = (run_dir / "report.html").read_text(encoding="utf-8")
    assert "데모 실행(가짜 기기)" in html
    assert REPORT_BANNER in html.replace("&#x27;", "'")
    assert "testcases.sample.xlsx" in html
    assert "PASS <b>8</b>" in html and "FAIL <b>1</b>" in html and "SKIP <b>2</b>" in html


def test_device_run_has_no_banner(tmp_path):
    from core.reporter import make_html_report
    html = make_html_report(tmp_path, []).read_text(encoding="utf-8")
    assert 'class="banner"' not in html
    assert "testcases.xlsx" in html


# ─── 가짜 기기 자체 ──────────────────────────────────────────────────────────

def test_fake_device_screens():
    d = FakeDevice()
    assert d.screen == "main"
    d.tap([(int(1080 * 0.93), int(2400 * 0.07))])      # tap_top_right 과 같은 좌표
    assert d.screen == "env"
    d.back()
    assert d.screen == "main"
    d.find_element(AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().text("Personal Settings")').click()
    assert d.screen == "personal"

    edit = d.find_elements(AppiumBy.CLASS_NAME, "android.widget.EditText")[0]
    edit.send_keys("TestUser")
    assert d.find_element(AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().textContains("TestUser")') is edit

    radios = d.find_elements(AppiumBy.CLASS_NAME, "android.widget.RadioButton")
    radios[1].click()
    radios[0].click()
    assert [r.checked for r in radios] == [True, False, False]
    assert d.find_element(AppiumBy.ID, "com.example.learningapp:id/radio1").get_attribute("checked") == "true"


def test_fake_device_study_screen_carries_the_planted_defect():
    d = FakeDevice()
    d.find_elements(AppiumBy.ANDROID_UIAUTOMATOR, "new UiSelector().clickable(true)")[0].click()
    assert d.screen == "study"
    with pytest.raises(NoSuchElementException):
        d.find_element(AppiumBy.ANDROID_UIAUTOMATOR, f'new UiSelector().textContains("{PLANTED_DEFECT[3]}")')
    assert d.find_element(AppiumBy.ANDROID_UIAUTOMATOR, f'new UiSelector().text("{PLANTED_DEFECT[2]}")')


def test_fake_device_rejects_unknown_selectors_loudly():
    d = FakeDevice()
    with pytest.raises(NotImplementedError):
        d.find_element(AppiumBy.ANDROID_UIAUTOMATOR,
                       'new UiSelector().text("a").fromParent(new UiSelector().clickable(true))')
    assert len(d.unsupported) == 1


def test_demo_run_meets_no_unknown_selector(demo_run):
    # main 이 만든 FakeDevice 는 잡을 수 없으니 같은 흐름을 따로 돌려 unsupported 가 비는지 본다
    from core.runner import run_step, assert_start_screen
    from core.loader import load_cases
    from demo.wiring import SAMPLE_EXCEL
    d = FakeDevice()
    assert_start_screen(d)
    for row in load_cases(SAMPLE_EXCEL, "automation_TC"):
        try:
            run_step(d, row)
        except Exception:
            pass
    assert d.unsupported == []

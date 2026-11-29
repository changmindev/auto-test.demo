"""runner 판정 로직 — 문장 → 액션 선택, 기대결과 → 검증 방식.

탭·입력처럼 기기에 직접 닿는 동작은 기록용 가짜 함수로 바꾸고,
'화면에 텍스트가 있는가' 판정은 FakeDriver 위에서 실제 actions.elements 코드로 돈다.
"""
import pytest

from core import runner
from core.runner import UnsupportedStep, assert_start_screen, post_assert, run_step
from tests.fakes import FakeDriver


@pytest.fixture
def calls(monkeypatch):
    log = []

    def rec(name):
        return lambda *a, **kw: log.append((name, a[1:], kw))

    monkeypatch.setattr(runner, "step_sleep", lambda *a, **kw: None)
    monkeypatch.setattr(runner.time, "sleep", lambda s: None)
    for name in ["tap_top_right", "tap_first_clickable", "tap_nth_image", "input_first_edit",
                 "tap_keyboard_button", "press_enter_key", "hide_keyboard_aggressively",
                 "tap_radio_by_index", "assert_radio_selected_by_index"]:
        monkeypatch.setattr(runner, name, rec(name))
    return log


def row(test_item, expected="", tc_id="TC-001", auto_flag="AUTO", reason=""):
    return {"tc_id": tc_id, "state": "", "test_item": test_item, "expected": expected,
            "auto_flag": auto_flag, "reason": reason, "memo": ""}


# ─── 실행 제외 ──────────────────────────────────────────────────────────────

@pytest.mark.parametrize("flag", ["SKIP", "MANUAL"])
def test_skip_and_manual_rows_are_never_executed(calls, flag):
    # 문장이 지원 패턴('버튼 탭')과 맞아도 실행되면 안 된다
    with pytest.raises(UnsupportedStep, match="결제"):
        run_step(FakeDriver(), row("[결제] 버튼 탭", auto_flag=flag, reason="실 결제 발생"))
    assert calls == []


def test_skip_reason_falls_back_to_flag_name(calls):
    with pytest.raises(UnsupportedStep, match="MANUAL으로 표시됨"):
        run_step(FakeDriver(), row("아무 문장", auto_flag="MANUAL"))


def test_unknown_sentence_is_skipped_not_failed(calls):
    with pytest.raises(UnsupportedStep, match="미구현 패턴"):
        run_step(FakeDriver(), row("기기를 흔든다"))


# ─── 문장 → 액션 ─────────────────────────────────────────────────────────────

def test_bracket_button_tap_clicks_that_text():
    d = FakeDriver(["저장", "저장되었습니다"])
    run_step(d, row("[저장] 버튼 탭", '"저장되었습니다" 문구가 보인다'))
    assert ("click", "저장") in d.calls


def test_button_tap_without_label_fails(calls):
    with pytest.raises(AssertionError, match="버튼 라벨 추출 실패"):
        run_step(FakeDriver(), row("저장 버튼 탭"))


def test_input_requires_quoted_value(calls):
    with pytest.raises(AssertionError, match="입력값 추출 실패"):
        run_step(FakeDriver(), row("입력창에 아무거나 입력"))


def test_input_append_mode(calls):
    run_step(FakeDriver(["UserA"]), row('기존 닉네임 끝에 입력창에 "A" 입력', '"UserA"'))
    assert calls[0] == ("input_first_edit", ("A",), {"append": True})


def test_nth_image(calls):
    run_step(FakeDriver(), row("9개 이미지 중 4번째 이미지 선택"))
    assert calls[0] == ("tap_nth_image", (4,), {})


def test_radio_index_priority_tc_map_over_sentence(calls):
    # RADIO_TC_MAP 에 고정된 TC 는 문장('두 번째')보다 매핑(1)이 우선
    run_step(FakeDriver(), row("라디오 버튼 선택 - 두 번째", tc_id="TC-006"))
    assert ("tap_radio_by_index", (1,), {}) in calls


def test_radio_index_from_label_word(calls):
    run_step(FakeDriver(), row("라디오 버튼 선택 - Advanced"))
    assert ("tap_radio_by_index", (3,), {}) in calls


def test_radio_without_any_index_fails(calls):
    with pytest.raises(AssertionError, match="라디오 인덱스 결정 실패"):
        run_step(FakeDriver(), row("라디오 버튼 선택 - 아무 항목"))


def test_keyboard_done_falls_back_to_enter(monkeypatch, calls):
    def always_fail(*a, **kw):
        raise AssertionError("no button")
    monkeypatch.setattr(runner, "tap_keyboard_button", always_fail)
    run_step(FakeDriver(), row("키패드 완료 버튼 탭"))
    assert [c[0] for c in calls] == ["press_enter_key", "hide_keyboard_aggressively"]


# ─── 확인형 문장 ─────────────────────────────────────────────────────────────

def test_text_check_passes_when_visible(calls):
    run_step(FakeDriver(["Welcome to LearnApp"]), row('"LearnApp" 텍스트 확인'))


def test_text_check_fails_when_missing(calls):
    with pytest.raises(AssertionError, match='텍스트 미노출: "LearnApp"'):
        run_step(FakeDriver(["다른 화면"]), row('"LearnApp" 텍스트 확인'))


def test_progress_check_uses_expected_value(calls):
    run_step(FakeDriver(["3/10"]), row("진행도 확인", '"3/10" 으로 표시된다'))
    with pytest.raises(AssertionError, match='"3/10"'):
        run_step(FakeDriver(["4/10"]), row("진행도 확인", '"3/10" 으로 표시된다'))


def test_button_visibility_check(calls):
    run_step(FakeDriver(["확인"]), row("[확인] 버튼 확인"))
    with pytest.raises(AssertionError, match="버튼 미노출"):
        run_step(FakeDriver(), row("[확인] 버튼 확인"))


# ─── 기대결과 검증(post_assert) ──────────────────────────────────────────────

def test_destination_mapping_checks_mapped_texts(calls):
    post_assert(FakeDriver(["Environment Settings"]), "환경설정 팝업이 열린다")
    with pytest.raises(AssertionError, match="화면 검증 실패"):
        post_assert(FakeDriver(["LearnApp"]), "환경설정 팝업이 열린다")


def test_correct_wrong_sum_must_be_ten(calls):
    post_assert(FakeDriver(["Correct", "7", "Incorrect", "3"]), "정답(7) 오답(3) 합 10")
    with pytest.raises(AssertionError, match="합 불일치"):
        post_assert(FakeDriver(), "정답(7) 오답(4) 합 11")
    with pytest.raises(AssertionError, match="파싱 실패"):
        post_assert(FakeDriver(), "정답() 오답() 합")


def test_expected_without_checkable_target_passes_without_check(calls):
    # 현재 동작 고정: 매핑·따옴표·숫자 어느 것도 없는 기대결과는 아무것도 검증하지 않고 통과한다.
    # (README '판정 한계' 참고 — 견본 TC-007 이 여기에 해당)
    post_assert(FakeDriver(), "학습 화면으로 진입한다")


# ─── 시작 화면 ───────────────────────────────────────────────────────────────

def test_start_screen():
    assert_start_screen(FakeDriver(["Environment Settings"]))
    with pytest.raises(AssertionError, match="시작 화면이 예상과 다릅니다"):
        assert_start_screen(FakeDriver(["엉뚱한 화면"]))


def test_switch_group_errors_are_skips():
    # actions/switch.py 가 던지는 UnsupportedStep 도 main 이 SKIP 으로 잡는 바로 그 클래스여야 한다
    from actions.switch import read_check_group
    with pytest.raises(UnsupportedStep, match="체크 그룹 미정의"):
        read_check_group(FakeDriver(), "없는 그룹")

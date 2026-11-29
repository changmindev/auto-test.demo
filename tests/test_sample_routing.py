"""견본 TC 11건이 각각 어떤 동작으로 실행되는지 고정한다.

견본 문장을 고쳤는데 runner 패턴과 어긋나 '미구현 패턴' SKIP 으로 빠지는 일을 기기 없이 잡는다.
"""
from pathlib import Path

import pytest

from core.loader import load_cases
from core.runner import UnsupportedStep, run_step
from tests.fakes import FakeDriver
from tests.test_runner import calls  # noqa: F401  (fixture 재사용)

SAMPLE = Path(__file__).resolve().parent.parent / "testcases.sample.xlsx"
CASES = {c["tc_id"]: c for c in load_cases(SAMPLE, "automation_TC")}

# tc_id → (화면에 보이게 둘 텍스트, 기대하는 동작 기록)
ROUTES = {
    "TC-001": (["LearnApp"], []),
    "TC-002": (["Environment Settings"], ["tap_top_right"]),
    "TC-003": (["LearnApp"], ["back"]),
    "TC-004": (["Personal Settings"], ["click:Personal Settings"]),
    "TC-005": (["TestUser"], ["input_first_edit"]),
    "TC-006": ([], ["hide_keyboard_aggressively", "tap_radio_by_index", "assert_radio_selected_by_index"]),
    "TC-007": (["LearnApp"], ["back"]),
    "TC-008": ([], ["tap_first_clickable"]),
    "TC-009": (["1/10"], []),
}


@pytest.mark.parametrize("tc_id", sorted(ROUTES))
def test_sample_case_dispatches_expected_action(calls, tc_id):  # noqa: F811
    texts, expected_actions = ROUTES[tc_id]
    d = FakeDriver(texts)
    run_step(d, CASES[tc_id])
    driver_actions = [c[0] if c[0] == "back" else f"{c[0]}:{c[1]}" for c in d.calls]
    assert [c[0] for c in calls] + driver_actions == expected_actions


def test_sample_radio_case_resolves_first_index(calls):  # noqa: F811
    run_step(FakeDriver(), CASES["TC-006"])
    assert ("tap_radio_by_index", (1,), {}) in calls


@pytest.mark.parametrize("tc_id", ["TC-010", "TC-011"])
def test_sample_manual_and_skip_cases_do_not_run(calls, tc_id):  # noqa: F811
    with pytest.raises(UnsupportedStep):
        run_step(FakeDriver(), CASES[tc_id])
    assert calls == []


def test_every_sample_case_is_covered():
    assert set(ROUTES) | {"TC-010", "TC-011"} == set(CASES)

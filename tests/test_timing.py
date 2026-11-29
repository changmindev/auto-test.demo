import pytest

from utils import timing


@pytest.mark.parametrize("tc_id, num", [
    ("TC-023", 23), ("TC-001", 1), ("7", 7), ("TC-", -1), ("", -1), (None, -1),
])
def test_get_tc_number(tc_id, num):
    assert timing.get_tc_number(tc_id) == num


@pytest.mark.parametrize("row, needs", [
    ({"tc_id": "TC-001", "test_item": "[저장] 버튼 탭"}, False),
    ({"tc_id": "TC-030", "test_item": "[저장] 버튼 탭"}, True),     # 30번 이후는 항상 추가 대기
    ({"tc_id": "TC-002", "expected": "Quiz 인트로 화면으로 이동"}, True),
    ({"tc_id": "TC-002", "state": "PRACTICE 화면"}, True),            # 대소문자 무시
])
def test_needs_extra_animation_wait(row, needs):
    assert timing.needs_extra_animation_wait(row) is needs


def test_step_sleep_adds_animation_wait(monkeypatch):
    slept = []
    monkeypatch.setattr(timing, "wait_ms", slept.append)
    timing.step_sleep({"tc_id": "TC-001", "test_item": "탭"}, base_ms=700)
    timing.step_sleep({"tc_id": "TC-001", "test_item": "퀴즈 시작"}, base_ms=700, extra_ms=100)
    assert slept == [700, 700 + 100 + 1400]

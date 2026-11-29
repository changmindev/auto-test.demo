import pytest

from actions.elements import parse_bounds
from actions.radio import extract_radio_index, get_radio_id_candidates
from config import APP_PACKAGE


@pytest.mark.parametrize("text, idx", [
    ("라디오 버튼 선택 - 첫 번째 (Beginner)", 1),
    ("라디오 버튼 선택 - 2번째", 2),
    ("라디오 버튼 선택 - 세 번째", 3),
    ("라디오 버튼 선택 - Radio 3", 3),
    ("라디오 버튼 선택 - Beginner", None),
])
def test_extract_radio_index(text, idx):
    assert extract_radio_index(text) == idx


def test_radio_id_candidates_put_parsed_index_first_and_dedupe():
    assert get_radio_id_candidates("2번째 항목") == [
        f"{APP_PACKAGE}:id/radio2", "radio2", f"{APP_PACKAGE}:id/radio3", "radio3",
    ]
    # 3번이면 fallback 과 겹치므로 중복 없이 두 개만
    assert get_radio_id_candidates("3번") == [f"{APP_PACKAGE}:id/radio3", "radio3"]


@pytest.mark.parametrize("bounds, parsed", [
    ("[0,10][200,110]", (0, 10, 200, 110)),
    ("0,10,200,110", None),
    (None, None),
])
def test_parse_bounds(bounds, parsed):
    assert parse_bounds(bounds) == parsed

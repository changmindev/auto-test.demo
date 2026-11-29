import pytest

from utils.parsers import (
    extract_bracket_label,
    extract_primary_text_from_expected,
    extract_quoted_text,
    find_header_col,
    normalize_header,
)


@pytest.mark.parametrize("s, expected", [
    ('입력창에 "TestUser" 입력', "TestUser"),
    ('"A" 다음 "B"', "A"),            # 첫 번째 것만 뽑는다
    ('"  공백  " 확인', "공백"),
    ("따옴표 없음", None),
    ('빈 따옴표 "" 는 무시', None),
    (None, None),
    (123, None),
])
def test_extract_quoted_text(s, expected):
    assert extract_quoted_text(s) == expected


@pytest.mark.parametrize("s, expected", [
    ("[저장] 버튼 탭", "저장"),
    ("[Personal Settings] 버튼 탭", "Personal Settings"),
    ("대괄호 없음 버튼 탭", None),
    (None, None),
])
def test_extract_bracket_label(s, expected):
    assert extract_bracket_label(s) == expected


@pytest.mark.parametrize("expected, target", [
    ('진행도가 "1/10" 으로 표시된다', "1/10"),
    ('"Quiz" 와 3/10 이 함께 보인다', "Quiz"),       # 따옴표가 숫자보다 우선
    ("문제 3 / 10", "3 / 10"),
    ("다음 화면으로 이동한다", None),
    (None, None),
])
def test_extract_primary_text_from_expected(expected, target):
    assert extract_primary_text_from_expected(expected) == target


def test_unquoted_fraction_swallows_following_word():
    # README 에 적어 둔 한계: 따옴표 없이 쓰면 뒤 단어까지 대상이 된다.
    # 화면에 "1/10" 만 있으면 이 TC 는 FAIL 이 나므로 숫자는 따옴표로 감싸야 한다.
    assert extract_primary_text_from_expected("진행률이 1/10 형태로 표시된다") == "1/10 형태로"


@pytest.mark.parametrize("raw, normalized", [
    ("No.", "No."),
    ("  테스트 항목 ", "테스트 항목"),
    ("비고\n(오류보고내역)", "비고(오류보고내역)"),
    ("﻿No.", "No."),
    (None, ""),
    (1, "1"),
])
def test_normalize_header(raw, normalized):
    assert normalize_header(raw) == normalized


def test_find_header_col_returns_first_matching_candidate():
    headers = {"No": 1, "테스트항목": 3}
    assert find_header_col(headers, "No.", "NO.", "No") == 1
    assert find_header_col(headers, "테스트 항목", "테스트항목") == 3
    assert find_header_col(headers, "기대결과") is None

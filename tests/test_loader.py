from pathlib import Path

import openpyxl
import pytest

from core import loader
from core.loader import load_cases

HEADER = ["No.", "전제조건", "테스트 항목", "기대결과", "자동화실행", "자동화사유", "자동화메모"]


def make_xlsx(tmp_path, rows, header=HEADER, sheet="automation_TC"):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = sheet
    ws.append(header)
    for r in rows:
        ws.append(r)
    p = tmp_path / "tc.xlsx"
    wb.save(p)
    return p


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_cases(tmp_path / "없음.xlsx", "automation_TC")


def test_missing_sheet_lists_available_sheets(tmp_path):
    p = make_xlsx(tmp_path, [], sheet="Sheet1")
    with pytest.raises(ValueError, match=r"Sheet1"):
        load_cases(p, "automation_TC")


def test_missing_required_columns(tmp_path):
    p = make_xlsx(tmp_path, [], header=["No.", "테스트 항목"])
    with pytest.raises(ValueError, match=r"필수 컬럼 없음: \['전제조건', '기대결과'\]"):
        load_cases(p, "automation_TC")


def test_header_aliases_and_newlines(tmp_path):
    p = make_xlsx(tmp_path, [["TC-001", "메인", "[저장] 버튼 탭", "저장된다"]],
                  header=["No", "기능", "테스트항목", "기대 결과"])
    cases = load_cases(p, "automation_TC")
    assert [c["tc_id"] for c in cases] == ["TC-001"]
    assert cases[0]["auto_flag"] == "AUTO"   # 자동화실행 컬럼이 없으면 AUTO


def test_rows_without_id_item_or_expected_are_dropped(tmp_path):
    p = make_xlsx(tmp_path, [
        ["TC-001", "메인", "[저장] 버튼 탭", "저장된다"],
        ["TC-002", "메인", None, "저장된다"],
        [None, "메인", "[저장] 버튼 탭", "저장된다"],
        ["TC-003", "메인", "[저장] 버튼 탭", None],
        ["TC-004", "메인", "  [취소] 버튼 탭  ", "닫힌다"],
    ])
    cases = load_cases(p, "automation_TC")
    assert [c["tc_id"] for c in cases] == ["TC-001", "TC-004"]
    assert cases[1]["test_item"] == "[취소] 버튼 탭"


def test_auto_flag_is_uppercased(tmp_path):
    p = make_xlsx(tmp_path, [["TC-001", "메인", "탭", "된다", " manual ", "수동"]])
    assert load_cases(p, "automation_TC")[0]["auto_flag"] == "MANUAL"


# ─── 실행 범위 ───────────────────────────────────────────────────────────────

ROWS = [{"tc_id": f"TC-00{i}"} for i in range(1, 6)]


@pytest.mark.parametrize("start, end, ids", [
    ("TC-002", "TC-004", ["TC-002", "TC-003", "TC-004"]),
    ("TC-004", "TC-050", ["TC-004", "TC-005"]),   # 끝 번호가 없으면 마지막 행까지
    ("", "TC-002", ["TC-001", "TC-002"]),
    ("", "", [r["tc_id"] for r in ROWS]),
    ("TC-099", "", []),                          # 시작 번호가 없으면 비어 있음 → main 이 오류로 멈춤
])
def test_filter_by_range(start, end, ids):
    assert [r["tc_id"] for r in loader._filter_by_range(ROWS, start, end)] == ids


# ─── 저장소에 들어 있는 견본 ─────────────────────────────────────────────────

SAMPLE = Path(__file__).resolve().parent.parent / "testcases.sample.xlsx"


def test_sample_file_loads_eleven_cases():
    cases = load_cases(SAMPLE, "automation_TC")
    assert [c["tc_id"] for c in cases] == [f"TC-{i:03}" for i in range(1, 12)]
    assert {c["tc_id"]: c["auto_flag"] for c in cases if c["auto_flag"] != "AUTO"} == {
        "TC-010": "MANUAL", "TC-011": "SKIP",
    }


# ─── 빈 셀 ──────────────────────────────────────────────────────────────────

def test_empty_optional_cells_are_empty_strings_not_none_text(tmp_path):
    # 회귀: 빈 셀이 str(None) 으로 "None" 이 되어 SKIP 사유·리포트에 찍혔다
    p = make_xlsx(tmp_path, [["TC-001", None, "[저장] 버튼 탭", "저장된다", None, None, None]])
    case = load_cases(p, "automation_TC")[0]
    assert case["state"] == ""
    assert case["reason"] == ""
    assert case["memo"] == ""
    assert case["auto_flag"] == "AUTO"   # 컬럼은 있지만 비어 있으면 기본값


def test_sample_file_has_no_none_text():
    for c in load_cases(SAMPLE, "automation_TC"):
        assert "None" not in c.values(), c["tc_id"]


# ─── 형식 오류 ───────────────────────────────────────────────────────────────

@pytest.mark.parametrize("flag", ["MANUL", "수동", "Y"])
def test_unknown_auto_flag_is_rejected(tmp_path, flag):
    # 오타 난 MANUAL·SKIP 을 AUTO 처럼 실행하면, 일부러 빼 둔 TC(실 결제 등)가 돌 수 있다
    p = make_xlsx(tmp_path, [
        ["TC-001", "메인", "[저장] 버튼 탭", "저장된다", "AUTO"],
        ["TC-002", "결제", "[결제] 버튼 탭", "결제된다", flag],
    ])
    with pytest.raises(ValueError, match=f'TC-002="{flag.upper()}"'):
        load_cases(p, "automation_TC")


def test_non_xlsx_file_gives_readable_error(tmp_path):
    p = tmp_path / "tc.xlsx"
    p.write_text("No.,전제조건\nTC-001,메인\n", encoding="utf-8")   # CSV 를 확장자만 바꾼 경우
    with pytest.raises(ValueError, match=r"엑셀\(\.xlsx\) 파일로 읽을 수 없습니다"):
        load_cases(p, "automation_TC")


def test_wrong_extension_gives_readable_error(tmp_path):
    p = tmp_path / "tc.csv"
    p.write_text("No.\n", encoding="utf-8")
    with pytest.raises(ValueError, match=r"\.xlsx"):
        load_cases(p, "automation_TC")

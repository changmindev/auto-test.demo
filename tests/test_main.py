"""main 의 실행 순서 — 엑셀 문제는 기기에 붙기 전에 멈춰야 한다."""
import pytest

import main


@pytest.fixture
def no_device(monkeypatch):
    touched = []

    def must_not_run(name):
        def _f(*a, **kw):
            touched.append(name)
            raise AssertionError(f"{name} 가 호출되면 안 된다")
        return _f

    for name in ["make_run_dir", "start_logcat", "build_driver"]:
        monkeypatch.setattr(main, name, must_not_run(name))
    return touched


def test_missing_excel_stops_before_device(monkeypatch, tmp_path, no_device):
    monkeypatch.setattr(main, "EXCEL_PATH", tmp_path / "없음.xlsx")
    with pytest.raises(FileNotFoundError):
        main.main()
    assert no_device == []


def test_empty_range_stops_before_device(monkeypatch, no_device):
    monkeypatch.setattr(main, "load_cases", lambda *a: [])
    with pytest.raises(RuntimeError, match="실행할 TC가 없습니다"):
        main.main()
    assert no_device == []

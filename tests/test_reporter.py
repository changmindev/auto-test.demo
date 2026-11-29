from core.reporter import make_html_report


def _result(status, **kw):
    base = {"tc_id": "TC-001", "state": "", "test_item": "", "expected": "",
            "status": status, "error": "", "screenshot": "", "pagesource": "", "duration_ms": 0}
    base.update(kw)
    return base


def test_report_counts_and_escapes(tmp_path):
    results = [
        _result("PASS"),
        _result("FAIL", error="<script>alert(1)</script>", screenshot="screenshots/a.png"),
        _result("SKIP"),
        _result("SKIP"),
    ]
    html = make_html_report(tmp_path, results).read_text(encoding="utf-8")

    assert "전체: <b>4</b>" in html
    assert "PASS <b>1</b>" in html
    assert "FAIL <b>1</b>" in html
    assert "SKIP <b>2</b>" in html
    # 엑셀·오류 문자열이 HTML 로 해석되지 않아야 한다
    assert "<script>" not in html
    assert "&lt;script&gt;" in html
    assert '<a href="screenshots/a.png">screenshot</a>' in html


def test_report_with_no_results(tmp_path):
    html = make_html_report(tmp_path, []).read_text(encoding="utf-8")
    assert "전체: <b>0</b>" in html

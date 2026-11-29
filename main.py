import argparse
import os
import json
import time
from pathlib import Path

from config import EXCEL_PATH, EXCEL_SHEET, CONTINUE_ON_FAIL, KEEP_SKIP_IN_REPORT
from driver import build_driver
from core.artifacts import make_run_dir, zip_artifacts
from core.loader import load_cases
from core.reporter import make_html_report
from core.runner import UnsupportedStep, assert_start_screen, collect_failure_artifacts, run_step
from utils.adb_helper import start_logcat, stop_logcat


def main(excel_path=None, driver_factory=None, logcat=None, report_banner=None):
    """
    기본값(None)이면 config·driver.py·adb 를 그대로 쓴다 — 실기기 실행.
    `--demo` 는 이 네 인자에 가짜 접점(demo/wiring.py)을 넘길 뿐, 아래 흐름은 같다.
    """
    excel_path = excel_path or EXCEL_PATH
    driver_factory = driver_factory or build_driver
    logcat_start, logcat_stop = logcat or (start_logcat, stop_logcat)

    # 엑셀은 기기에 붙기 전에 읽는다. 형식 오류를 Appium 연결·시작 화면 확인까지
    # 다 거친 뒤에야 알게 되면, 고치고 다시 앱을 시작 화면에 띄우는 일을 반복하게 된다.
    cases = load_cases(excel_path, EXCEL_SHEET)
    if not cases:
        raise RuntimeError(
            "실행할 TC가 없습니다. config.py의 START_TC_ID / END_TC_ID 또는 엑셀 파일을 확인하세요."
        )

    run_dir = make_run_dir()
    print(f"[RUN DIR] {run_dir}")

    logcat_proc, _ = logcat_start(run_dir)
    driver = driver_factory()
    results = []

    try:
        assert_start_screen(driver)

        for i, row in enumerate(cases, start=1):
            tc_id     = row["tc_id"]
            step_name = f"{i}_{row['test_item'][:30]}"
            print(f"[{i:03}] {tc_id} | {row['test_item']} => {row['expected']}")

            record = {
                "tc_id":       tc_id,
                "state":       row["state"],
                "test_item":   row["test_item"],
                "expected":    row["expected"],
                "status":      "PASS",
                "error":       "",
                "screenshot":  "",
                "pagesource":  "",
                "duration_ms": 0,
            }

            start_ts = time.time()
            try:
                run_step(driver, row)

            except UnsupportedStep as e:
                record["status"] = "SKIP"
                record["error"]  = str(e)

            except Exception as e:
                record["status"] = "FAIL"
                record["error"]  = repr(e)
                png_path, xml_path = collect_failure_artifacts(driver, run_dir, tc_id, step_name)
                record["screenshot"] = os.path.relpath(png_path, run_dir)
                record["pagesource"] = os.path.relpath(xml_path, run_dir)

                if not CONTINUE_ON_FAIL:
                    record["duration_ms"] = int((time.time() - start_ts) * 1000)
                    results.append(record)
                    raise

            record["duration_ms"] = int((time.time() - start_ts) * 1000)

            if record["status"] != "SKIP" or KEEP_SKIP_IN_REPORT:
                results.append(record)

        (run_dir / "results.json").write_text(
            json.dumps(results, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        report_path = make_html_report(
            run_dir, results, source_name=Path(excel_path).name, banner=report_banner,
        )
        print(f"[REPORT] {report_path}")

    finally:
        try:
            driver.quit()
        except Exception:
            pass
        logcat_stop(logcat_proc)

    zip_path = zip_artifacts(run_dir)
    print(f"[ZIP]    {zip_path}")
    return run_dir


def cli(argv=None):
    parser = argparse.ArgumentParser(
        description="엑셀 TC 를 읽어 Android 앱을 Appium 으로 실행하고 HTML 리포트를 만든다.",
    )
    parser.add_argument(
        "--demo", action="store_true",
        help="실기기·Appium·adb 없이 가짜 기기(demo/)로 견본 TC 를 돌려 리포트를 만든다",
    )
    args = parser.parse_args(argv)

    if args.demo:
        from demo.wiring import demo_kwargs
        return main(**demo_kwargs())
    return main()


if __name__ == "__main__":
    cli()

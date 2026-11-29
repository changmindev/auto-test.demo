# auto-test.demo

엑셀에 적은 테스트케이스 문장을 읽어 Android 앱을 Appium 으로 조작하고, 기대결과를 화면과 대조해
HTML 리포트로 남기는 자동화 도구입니다. 지원하는 문장 패턴 안에서는 코드를 고치지 않고
엑셀 행을 추가하는 것만으로 TC 를 늘리는 것이 목적입니다.

## 바로 돌려 보기 (기기 없이, 1분)

실제 실행에는 Android 기기와 Appium 서버가 필요하지만, 그게 없어도 전체 흐름을 볼 수 있습니다.

```bash
git clone https://github.com/changmindev/auto-test.demo.git
cd auto-test.demo
python3 -m venv .venv && source .venv/bin/activate   # 선택 (Windows: .venv\Scripts\activate)
pip install -r requirements.txt
python main.py --demo
```

10초 남짓 뒤 `artifacts/run_<시각>/report.html` 이 생깁니다(대기 시간은 실기기용 값 그대로). 견본 TC 11건을 가짜 기기 위에서 돌린 결과입니다.

![데모 리포트 — 11건 중 PASS 8 · FAIL 1 · SKIP 2](docs/demo-report.png)

| 리포트에서 볼 것 | 뜻 |
|---|---|
| PASS 8 | 텍스트 확인 → 설정 화면 이동 → 뒤로 가기 → 개인설정 입력·라디오 선택 → 학습 진입까지, 한 흐름으로 이어지는 TC |
| FAIL 1 (TC-009) | 가짜 기기에 **일부러 심어 둔 결함** (진행도가 `1/10` 이어야 하는데 `0/10`). 실패 행에 스크린샷·page source 링크가 붙는 모습을 보기 위한 것 |
| SKIP 2 (TC-010·011) | 엑셀에서 `MANUAL`(기기 회전)·`SKIP`(실결제)으로 표시한 TC. 실행하지 않고 사유만 기록 |

판정은 지어내지 않습니다. 실기기 때와 같은 `core/runner.py` 가 가짜 화면을 보고 PASS/FAIL 을 냅니다.
가짜인 것은 기기뿐입니다.

| 데모에서 | 진짜 코드 | 가짜 |
|---|---|---|
| 엑셀 로드 · 문장 → 동작 선택 · 기대결과 판정 · 리포트 · zip | `main.py` `core/` `actions/` `utils/parsers.py` `utils/timing.py` — 실기기와 같은 코드 | |
| 기기 | | `demo/fake_driver.py` — 메인 → 환경설정·개인설정·학습 4개 화면의 상태 기계. 실제 코드가 호출하는 `find_element(s)` `tap` `back` `get_window_size` `page_source` `save_screenshot` 만 흉내. 모르는 셀렉터는 "없음" 이 아니라 오류 |
| adb (logcat · 키 입력) | | 호출하지 않음 (`demo/wiring.py` 가 `actions/keyboard.py` 의 adb 함수 두 개를 빈 함수로 바꿈). `logs/adb_logcat.txt` 자리에 안내 한 줄 |
| 실패 스크린샷 | 저장 경로·리포트 링크는 실제 코드 | 글자 없는 와이어프레임 PNG |
| 심은 결함 | | 학습 화면 진행도 `0/10` (`fake_driver.py` 의 `PLANTED_DEFECT`) |

`demo/` 는 `--demo` 일 때만 import 됩니다. `core/`·`actions/` 가 `demo/` 를 가져다 쓰면 `tests/test_layering.py` 가 실패합니다.

**데모가 보여 주지 않는 것** — 셀렉터가 실제 앱에서 요소를 찾는지, 화면 전환 대기 시간이 충분한지,
키보드가 닫히는지는 기기에서만 확인됩니다. 데모는 "엑셀 한 행이 어떤 동작·판정·기록으로 이어지는가"
를 보여 주는 용도입니다. CI 에 에뮬레이터를 올리는 방법도 있지만, 대상 앱이 공개 저장소에 없는
예시 앱이라 올릴 APK 가 없고, 보여 주려는 것이 기기 동작이 아니라 판정과 리포트라서 택하지 않았습니다.

### 데모를 만들면서 드러난 것

견본 TC 를 처음부터 끝까지 한 흐름으로 돌려 보니, 개인설정 화면에서 라디오를 고른 다음 행이
"메인 화면에서 첫 번째 학습 항목 탭" 인데 그 사이에 메인으로 돌아가는 단계가 없었습니다.
실행기는 `전제조건` 칸을 읽기만 하고 화면을 맞춰 주지 않으므로, 이 행은 개인설정 화면의 입력창을
탭하고 다음 행은 엉뚱한 화면에서 `1/10` 을 찾다 FAIL 했습니다. 행마다 화면을 준비해 두고 돌리는
단위 테스트로는 보이지 않던 문제라, 견본에 `OS Back Key 수행` 행(TC-007)을 넣어 고쳤습니다.

---

## 실기기로 돌리기

| 항목 | 조건 |
|------|------|
| Python | 3.10 이상 |
| Appium | 2.x + UiAutomator2 드라이버 (Node.js 필요) |
| Android SDK | adb |
| 단말 | USB 디버깅 켠 Android 기기 |

```bash
pip install -r requirements.txt

# Appium — 버전 없이 설치하면 3.x 가 깔리므로 2 를 명시
npm install -g appium@2
appium driver install uiautomator2
appium                      # 별도 터미널

adb devices                 # 기기 확인
cp testcases.sample.xlsx testcases.xlsx   # 또는 자기 TC 파일
# 앱을 시작 화면에 띄운 뒤
python main.py
```

`config.py` 의 `EXCEL_PATH` 는 `testcases.xlsx` 를 가리키며 이 파일은 저장소에 없습니다
(실제 TC 에는 앱 정보가 섞이기 쉬워 `.gitignore`). 견본은 예시 앱 LearnApp 기준 문장이라
실제 앱에 돌리려면 화면 문구에 맞게 고쳐야 합니다.

엑셀은 기기에 붙기 전에 먼저 읽습니다. 파일·시트·필수 컬럼·`자동화실행` 값에 문제가 있거나
실행 범위에 TC 가 없으면 Appium 에 연결하지 않고 멈춥니다.

### TC 엑셀 형식

시트명 `automation_TC`, 1행이 헤더입니다.

| 컬럼 | 필수 | 설명 |
|---|:---:|---|
| `No.` | O | `TC-001` 형식. `config.py` 의 `START_TC_ID`~`END_TC_ID` 로 실행 범위를 자릅니다 |
| `전제조건` | O | 이 TC 가 시작되는 화면. **읽기만 하고 화면을 맞춰 주지는 않습니다** — 행 순서가 곧 흐름입니다 |
| `테스트 항목` | O | 수행할 동작. 이 문장을 파싱해 액션을 고릅니다 |
| `기대결과` | O | 검증 기준. `"큰따옴표"` 안 텍스트나 `1/10` 형태를 뽑아 화면과 대조합니다 |
| `자동화실행` | | `AUTO`(비어 있으면 기본) · `MANUAL` · `SKIP`. `MANUAL`·`SKIP` 은 실행하지 않고 SKIP 으로 기록. 그 밖의 값(오타 포함)은 로드 단계에서 TC 번호와 함께 오류 |
| `자동화사유` | | 자동화하지 않은 이유 (리포트의 오류 내용 칸에 표시) |
| `자동화메모` | | 비고 |

`테스트 항목` 문장이 곧 명령입니다. `[저장] 버튼 탭` · `입력창에 "TestUser" 입력` ·
`OS Back Key 수행` · `라디오 버튼 선택 - 첫 번째` 처럼 씁니다.
어느 패턴에도 맞지 않는 문장은 `미구현 패턴` 으로 SKIP 됩니다.

### 지원 액션

| 테스트 항목 키워드 | 동작 |
|-------------------|------|
| `노출된 키보드 "버튼명" 탭` | 소프트 키보드의 해당 버튼 탭 (기본 `Dismiss`) |
| `키패드 Enter 수행` | IME Enter 키 입력 |
| `키패드 완료 버튼 탭` | 완료/Done/OK 버튼 탭 |
| `라디오 버튼 선택` | 라디오 버튼 탭 + 선택 상태 검증. 순번은 `RADIO_TC_MAP` → 문장의 `첫 번째`·`2번` → `Child`·`Male`·`Female` 순으로 정함 |
| `OS Back Key 수행` | 시스템 Back 키 |
| `환경설정 아이콘 탭` / `우측 상단 환경설정 버튼 탭` | 우측 상단 좌표 탭 |
| `화면 내 첫 번째 학습 항목 탭` | 첫 번째 클릭 가능 요소 탭 |
| `9개 이미지 중 N번째 이미지 선택` | N번째 ImageView 탭 |
| `입력창에 "값" 입력` | 첫 번째 EditText 에 입력 |
| `[버튼명] 버튼 탭` | 텍스트로 버튼 탭 |
| `버튼 확인` | 버튼 노출 검증 |
| `텍스트 확인` / `문장 확인` 등 | 텍스트 노출 검증 |
| `진행도 확인` / `문제 번호 확인` 등 | 진행 번호 검증 |

새 액션은 `actions/` 에 함수를 만들고 `core/runner.py` 의 `run_step()` 에 문장 패턴 분기를 하나 추가합니다.

### 설정 (config.py)

| 항목 | 설명 |
|------|------|
| `APPIUM_SERVER` | Appium 서버 주소 |
| `EXCEL_PATH` / `EXCEL_SHEET` | TC 파일 경로 / 시트 이름 |
| `START_TC_ID` / `END_TC_ID` | 실행 TC 범위 |
| `APP_PACKAGE` | 앱 패키지명 (라디오 버튼 resource-id 에 사용) |
| `CONTINUE_ON_FAIL` | FAIL 뒤에도 계속 진행할지 |
| `KEEP_SKIP_IN_REPORT` | SKIP 을 리포트에 남길지 |
| `START_SCREEN_TEXTS` | 시작 화면 검증 텍스트 |
| `DESTINATION_ASSERT` | 화면 이동 검증 매핑 (화면명 → 있어야 할 텍스트) |
| `RADIO_TC_MAP` | TC ID → 라디오 버튼 순번 고정 매핑 |

### 실행 결과물

```
artifacts/run_YYYYMMDD_HHMMSS/      # 정상 종료 시 같은 이름의 .zip 도 생성
├── report.html        # HTML 리포트
├── results.json       # 원시 결과
├── screenshots/       # FAIL 시 스크린샷
├── pagesource/        # FAIL 시 XML page source
└── logs/adb_logcat.txt
```

---

## 판정 한계 (알고 있는 것)

- `기대결과` 에 `DESTINATION_ASSERT` 화면명·큰따옴표·`1/10` 형태가 하나도 없으면 **아무것도 검증하지 않고 PASS** 합니다.
  견본 TC-006(`Beginner 가 선택 상태로 바뀐다`)·TC-008(`학습 화면으로 진입한다`)이 여기에 해당합니다
  (TC-006 은 라디오 액션 자체가 선택 상태를 확인하므로 실제로는 검증됨).
- `전제조건` 은 화면을 맞춰 주지 않습니다. 행 사이에 화면 이동이 비면 다음 행이 엉뚱한 화면에서 돕니다(위 '드러난 것').
- `화면 내 첫 번째 학습 항목 탭` 은 UI 계층에서 첫 번째 클릭 가능 요소를 누릅니다. 툴바 버튼이 먼저 오는 앱이면 다른 것을 누릅니다.
- 따옴표 없는 숫자는 뒤 단어까지 대상이 됩니다(`1/10 형태로`). 숫자는 `"1/10"` 처럼 감싸 주세요.
- 실패 증거 파일명은 TC 번호와 행 번호만 남습니다(한글 테스트 항목은 `_` 로 치환).

---

## 테스트와 CI

```bash
pip install -r requirements-dev.txt
python -m pytest          # 131 passed
```

기기에 닿는 동작(탭·입력)은 기록용 가짜 함수로 바꾸고, 판정 로직은 실제 코드로 돌립니다.

| 파일 | 확인하는 것 |
|---|---|
| `test_loader.py` | 파일·시트·필수 컬럼 누락, 헤더 별칭, 빈 셀, `자동화실행` 허용값, 실행 범위, 견본 11건 |
| `test_runner.py` | MANUAL·SKIP 은 지원 패턴이어도 실행 안 함, 문장 → 동작 선택, 텍스트·진행도·화면 이동·정답/오답 합 판정 |
| `test_sample_routing.py` | 견본 11건이 각각 어떤 동작으로 가는지 |
| `test_demo.py` | `--demo` 전체 실행: 11건 판정(8 PASS · 1 FAIL · 2 SKIP), 리포트·zip·실패 증거 생성, 데모 배너, adb·Appium 미호출 |
| `test_parsers.py` · `test_timing.py` · `test_radio_index.py` | 따옴표·대괄호·숫자 추출, 애니메이션 대기, 라디오 순번 |
| `test_reporter.py` | 집계 숫자, 오류 문자열 HTML 이스케이프 |
| `test_main.py` | 엑셀 문제는 기기 연결 전에 멈춤 |
| `test_layering.py` | import 방향 `main → demo → core → actions → utils` |

실제 탭이 먹는지, 키보드가 닫히는지, 라디오 선택 상태 속성이 맞는지는 기기에서만 확인됩니다.

CI(GitHub Actions)는 push·PR 마다 Python 3.10·3.12 에서 위 테스트를 돌리고, 별도 job 에서
`python main.py --demo` 를 한 번 돌려 리포트 폴더를 artifact(`demo-report`)로 올립니다.

---

## 프로젝트 구조

```
main.py                  # 진입점. --demo 가 없으면 실기기
config.py                # 설정·매핑 (앱이 바뀌면 여기를 고침)
driver.py                # Appium 세션 (현재 화면에 붙음)
testcases.sample.xlsx    # TC 형식 견본 11건
core/                    # loader(엑셀) · runner(실행·판정) · reporter(HTML) · artifacts(폴더·zip)
actions/                 # elements · tap · input_actions · keyboard · radio · switch(미연결)
utils/                   # adb_helper · parsers · timing · errors
demo/                    # 가짜 기기(fake_driver) · --demo 접점 묶음(wiring)
tests/                   # 단위 테스트
docs/                    # README 이미지
```

의존은 `main → demo → core → actions → utils` 한 방향입니다(설정값은 모두 `config.py`).

## 주의사항

- `testcases.xlsx` 는 커밋하지 않습니다. 저장소에 올라가는 건 예시 앱 기준 `testcases.sample.xlsx` 뿐입니다.
- `APP_PACKAGE`·시작 화면 텍스트 기본값은 예시(`com.example.learningapp` · `LearnApp`)입니다.

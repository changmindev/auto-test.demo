"""가짜 기기 — Appium 드라이버 자리에 끼워 넣는 화면 상태 기계.

실제 코드(core/·actions/)는 한 줄도 바꾸지 않고, 그 코드가 드라이버에 요구하는 것만 흉내 낸다:
find_element / find_elements / tap / back / get_window_size / save_screenshot / page_source / quit.

화면은 네 개(메인 → 환경설정 · 개인설정 · 학습)이고, 요소 문구는 견본 엑셀(testcases.sample.xlsx)
에 나오는 LearnApp 문구만 쓴다. 엑셀에 없는 보조 라벨 두 개(라디오 2·3번 "Intermediate" ·
"Advanced")는 가짜 기기에만 있는 값이다.

★ 심어 둔 결함 — 학습 화면 진행도가 "1/10" 이어야 하는데 "0/10" 으로 표시된다(PLANTED_DEFECT).
  견본 TC-009(진행도 확인)가 이 때문에 FAIL 하고, 실패 스크린샷·page source 가 리포트에 남는다.
  리포트가 FAIL 을 어떻게 보여 주는지 확인하려고 일부러 넣은 것이며, 실제 코드 결함이 아니다.

지원하지 않는 셀렉터(fromParent 등)를 받으면 NotImplementedError 를 내고 unsupported 에 기록한다.
조용히 '없음' 으로 답하면 실제 코드가 그 요소를 못 찾은 것처럼 보여 판정이 흐려지기 때문이다.
"""
import re
import struct
import zlib
from pathlib import Path

from appium.webdriver.common.appiumby import AppiumBy
from selenium.common.exceptions import NoSuchElementException

from config import APP_PACKAGE

WINDOW = {"width": 1080, "height": 2400}

# (화면, 요소 id, 잘못 표시되는 값, 올바른 값)
PLANTED_DEFECT = ("study", "progress", "0/10", "1/10")

_UI_CALL = re.compile(r'\.(\w+)\((?:"([^"]*)"|(true|false))\)')


class FakeElement:
    def __init__(self, cls, *, text="", rid="", bounds=(0, 0, 0, 0),
                 clickable=False, checkable=False, desc="", on_click=None):
        self.cls = cls
        self.text = text
        self.rid = f"{APP_PACKAGE}:id/{rid}" if rid else ""
        self.bounds = bounds
        self.clickable = clickable
        self.checkable = checkable
        self.checked = False
        self.desc = desc
        self._on_click = on_click
        self.tag_name = cls

    # ── 실제 코드가 쓰는 WebElement 표면 ──
    def click(self):
        if self._on_click:
            self._on_click(self)

    def clear(self):
        self.text = ""

    def send_keys(self, value):
        self.text += value

    @property
    def rect(self):
        x1, y1, x2, y2 = self.bounds
        return {"x": x1, "y": y1, "width": x2 - x1, "height": y2 - y1}

    def get_attribute(self, name):
        x1, y1, x2, y2 = self.bounds
        return {
            "checked": str(self.checked).lower(),
            "selected": str(self.checked).lower(),
            "clickable": str(self.clickable).lower(),
            "bounds": f"[{x1},{y1}][{x2},{y2}]",
            "className": self.cls,
            "class": self.cls,
            "resourceId": self.rid,
            "resource-id": self.rid,
            "contentDescription": self.desc,
            "content-desc": self.desc,
            "text": self.text,
        }.get(name, "")

    def contains(self, x, y):
        x1, y1, x2, y2 = self.bounds
        return x1 <= x <= x2 and y1 <= y <= y2


class FakeDevice:
    """화면 상태 기계. 생성 직후 메인 화면에 있다(실기기 흐름의 '앱을 시작 화면에 띄운 뒤'에 해당)."""

    def __init__(self):
        self.screen = "main"
        self.unsupported = []       # 받아 본 적 없는 셀렉터 — 데모 끝에 보여 준다
        self.screens = self._build_screens()

    # ── 화면 정의 ──
    def _go(self, screen):
        def _f(_el):
            self.screen = screen
        return _f

    def _select_radio(self, el):
        for other in self.screens["personal"]["elements"]:
            if other.cls == "android.widget.RadioButton":
                other.checked = other is el

    def _build_screens(self):
        # 요소 순서 = UiAutomator 계층 순서. '첫 번째 클릭 가능 요소'(tap_first_clickable)가 무엇이 되는지
        # 이 순서가 정한다. 여기서는 학습 카드를 설정 버튼보다 앞에 두었다 — 실제 앱에서는 툴바가
        # 먼저 올 수 있어 이 액션은 앱 구조에 민감하다(README '판정 한계').
        main = [
            FakeElement("android.widget.TextView", text="LearnApp", rid="title", bounds=(48, 96, 600, 240)),
            FakeElement("android.widget.LinearLayout", text="학습 항목 1", rid="lesson_1",
                        bounds=(48, 900, 1032, 1200), clickable=True, on_click=self._go("study")),
            FakeElement("android.widget.Button", text="Personal Settings", rid="btn_personal",
                        bounds=(48, 1300, 1032, 1440), clickable=True, on_click=self._go("personal")),
            FakeElement("android.widget.ImageView", rid="btn_env", desc="Environment Settings",
                        bounds=(960, 96, 1056, 240), clickable=True, on_click=self._go("env")),
        ]
        env = [
            FakeElement("android.widget.TextView", text="Environment Settings", rid="title",
                        bounds=(48, 96, 900, 240)),
        ]
        personal = [
            FakeElement("android.widget.TextView", text="Personal Settings", rid="title",
                        bounds=(48, 96, 900, 240)),
            FakeElement("android.widget.EditText", rid="edit_nickname", bounds=(48, 400, 1032, 520),
                        clickable=True),
        ] + [
            FakeElement("android.widget.RadioButton", text=label, rid=f"radio{i}",
                        bounds=(48, 640 + 160 * i, 1032, 760 + 160 * i),
                        clickable=True, checkable=True, on_click=self._select_radio)
            for i, label in enumerate(["Beginner", "Intermediate", "Advanced"], start=1)
        ]
        study = [
            FakeElement("android.widget.TextView", text="학습 항목 1", rid="title", bounds=(48, 96, 900, 240)),
            # ★ 심어 둔 결함: 올바른 값은 PLANTED_DEFECT[3]("1/10")
            FakeElement("android.widget.TextView", text=PLANTED_DEFECT[2], rid=PLANTED_DEFECT[1],
                        bounds=(800, 96, 1032, 240)),
        ]
        return {
            "main":     {"elements": main,     "parent": None},
            "env":      {"elements": env,      "parent": "main"},
            "personal": {"elements": personal, "parent": "main"},
            "study":    {"elements": study,    "parent": "main"},
        }

    @property
    def elements(self):
        return self.screens[self.screen]["elements"]

    # ── 셀렉터 ──
    def _match(self, by, value):
        if by == AppiumBy.ID:
            return [e for e in self.elements if e.rid and (e.rid == value or e.rid.endswith("/" + value))]
        if by == AppiumBy.CLASS_NAME:
            return [e for e in self.elements if e.cls == value]
        if by == AppiumBy.ACCESSIBILITY_ID:
            return [e for e in self.elements if e.desc == value]
        if by == AppiumBy.ANDROID_UIAUTOMATOR:
            return self._match_uiselector(value)
        self.unsupported.append((by, value))
        raise NotImplementedError(f"가짜 기기가 모르는 탐색 방식: {by}")

    def _match_uiselector(self, value):
        if "fromParent" in value or not value.startswith("new UiSelector()"):
            self.unsupported.append((AppiumBy.ANDROID_UIAUTOMATOR, value))
            raise NotImplementedError(f"가짜 기기가 모르는 UiSelector: {value}")
        found = self.elements
        for name, s, b in _UI_CALL.findall(value):
            flag = b == "true"
            if name == "text":
                found = [e for e in found if e.text == s]
            elif name == "textContains":
                found = [e for e in found if s in e.text]
            elif name == "description":
                found = [e for e in found if e.desc == s]
            elif name == "descriptionContains":
                found = [e for e in found if s in e.desc]
            elif name == "className":
                found = [e for e in found if e.cls == s]
            elif name == "resourceId":
                found = [e for e in found if e.rid == s]
            elif name == "clickable":
                found = [e for e in found if e.clickable == flag]
            elif name == "checkable":
                found = [e for e in found if e.checkable == flag]
            else:
                self.unsupported.append((AppiumBy.ANDROID_UIAUTOMATOR, value))
                raise NotImplementedError(f"가짜 기기가 모르는 UiSelector 조건: {name}")
        return found

    def find_element(self, by, value):
        found = self._match(by, value)
        if not found:
            raise NoSuchElementException(f"{by}: {value} (화면={self.screen})")
        return found[0]

    def find_elements(self, by, value):
        return self._match(by, value)

    # ── 기기 조작 ──
    def tap(self, points):
        x, y = points[0]
        for e in self.elements:
            if e.clickable and e.contains(x, y):
                e.click()
                return

    def back(self):
        parent = self.screens[self.screen]["parent"]
        if parent:
            self.screen = parent

    def get_window_size(self):
        return dict(WINDOW)

    def hide_keyboard(self):
        pass

    def execute_script(self, script, *args):
        raise NotImplementedError(f"가짜 기기는 execute_script 를 지원하지 않음: {script}")

    def quit(self):
        pass

    # ── 실패 증거 ──
    @property
    def page_source(self):
        lines = [
            "<?xml version='1.0' encoding='UTF-8' standalone='yes' ?>",
            f"<!-- 가짜 기기(demo/fake_driver.py) 화면 덤프: screen={self.screen} -->",
            '<hierarchy rotation="0">',
            f'  <android.widget.FrameLayout package="{APP_PACKAGE}" bounds="[0,0][{WINDOW["width"]},{WINDOW["height"]}]">',
        ]
        for e in self.elements:
            lines.append(
                f'    <{e.cls} text="{_x(e.text)}" resource-id="{e.rid}" content-desc="{_x(e.desc)}" '
                f'class="{e.cls}" clickable="{str(e.clickable).lower()}" checkable="{str(e.checkable).lower()}" '
                f'checked="{str(e.checked).lower()}" bounds="{e.get_attribute("bounds")}" />'
            )
        lines += ["  </android.widget.FrameLayout>", "</hierarchy>"]
        return "\n".join(lines)

    def save_screenshot(self, path):
        """현재 화면을 와이어프레임 PNG 로 저장한다(글자는 없고 요소 상자만). 실기기 스크린샷 자리 채움."""
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_bytes(render_wireframe(self.elements))
        return True


def _x(s):
    return (s or "").replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")


# ── 글자 없는 PNG 렌더러 (추가 의존성 없이 표준 라이브러리만) ──

_SCALE = 4   # 1080x2400 → 270x600


def render_wireframe(elements) -> bytes:
    w, h = WINDOW["width"] // _SCALE, WINDOW["height"] // _SCALE
    px = [[(245, 245, 245)] * w for _ in range(h)]

    def fill(x1, y1, x2, y2, color, border):
        for y in range(y1, min(y2, h)):
            for x in range(x1, min(x2, w)):
                edge = x in (x1, x2 - 1) or y in (y1, y2 - 1)
                px[y][x] = border if edge else color

    for e in elements:
        x1, y1, x2, y2 = (v // _SCALE for v in e.bounds)
        if e.checkable:
            color = (144, 202, 249) if e.checked else (255, 255, 255)
        elif e.clickable:
            color = (232, 234, 246)
        else:
            color = (255, 255, 255)
        fill(x1, y1, x2, y2, color, (120, 120, 120))

    raw = b"".join(b"\x00" + bytes(c for p in row for c in p) for row in px)

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))

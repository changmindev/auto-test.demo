"""실기기 없이 runner·actions 를 돌리기 위한 가짜 Appium 드라이버.

UiAutomator 셀렉터 중 이 저장소가 쓰는 두 가지(text / textContains)만 흉내 낸다.
화면에 '보이는' 텍스트는 visible_texts 로 정해 두고, 조작은 calls 에 기록한다.
"""
import re

from selenium.common.exceptions import NoSuchElementException

_SELECTOR = re.compile(r'new UiSelector\(\)\.(text|textContains)\("(.*)"\)$')


class FakeElement:
    def __init__(self, driver, text):
        self._driver = driver
        self.text = text

    def click(self):
        self._driver.calls.append(("click", self.text))


class FakeDriver:
    def __init__(self, visible_texts=()):
        self.visible_texts = list(visible_texts)
        self.calls = []

    def find_element(self, by, value):
        m = _SELECTOR.match(value or "")
        if m:
            kind, target = m.groups()
            for t in self.visible_texts:
                if (kind == "text" and t == target) or (kind == "textContains" and target in t):
                    return FakeElement(self, t)
        raise NoSuchElementException(value)

    def find_elements(self, by, value):
        return []

    def back(self):
        self.calls.append(("back",))

    def get_window_size(self):
        return {"width": 1000, "height": 2000}

    def tap(self, points):
        self.calls.append(("tap", points))

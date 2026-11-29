class UnsupportedStep(Exception):
    """자동화 대상(AUTO)이지만 아직 구현되지 않은 액션 — 실행하지 않고 SKIP 으로 기록한다.

    core 와 actions 양쪽에서 던지므로 가장 아래 계층(utils)에 둔다.
    """

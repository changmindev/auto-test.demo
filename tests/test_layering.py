"""README '아키텍처 의존 방향' 이 실제 import 와 맞는지 확인한다.

main → demo → core → actions → utils 한 방향. 아래 계층이 위 계층을 import 하면 실패.
(demo 는 main 이 --demo 일 때만 불러오는 가짜 접점이라 main 바로 아래, core 위에 둔다 —
core·actions 가 demo 를 import 하면 실기기 경로에 가짜 코드가 섞인 것이다.)
함수 안에 숨긴 지연 import 도 ast.walk 로 함께 잡는다.
"""
import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
LAYERS = ["main", "demo", "core", "actions", "utils"]   # 위 → 아래


def _layer(module: str):
    top = module.split(".")[0]
    return LAYERS.index(top) if top in LAYERS else None


def _imports(path: Path):
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            yield from (a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            yield node.module


FILES = [ROOT / "main.py"] + sorted(p for d in LAYERS[1:] for p in (ROOT / d).glob("*.py"))


@pytest.mark.parametrize("path", FILES, ids=lambda p: str(p.relative_to(ROOT)))
def test_no_upward_imports(path):
    here = _layer(path.relative_to(ROOT).parts[0].removesuffix(".py"))
    upward = [m for m in _imports(path) if (_layer(m) is not None and _layer(m) < here)]
    assert upward == [], f"{path.relative_to(ROOT)} 가 위 계층을 import: {upward}"

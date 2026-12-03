# Part of ImGui Bundle - MIT License - Copyright (c) 2022-2026 Pascal Thomet - https://github.com/pthom/imgui_bundle

"""The Python twins of our libraries' C++ demos have the same sections, in the same order.

The ImGui Explorer runs a library's C++ demo, and shows its Python twin's code for the section under the mouse: the
sections are matched by their IMGUI_DEMO_MARKER. A section added, removed or renamed on one side only fails here.
A change inside a section is not seen: port it by hand.
The demo of Dear ImGui is not checked: its C++ demo is upstream's, and its port lags.
Run with: pytest tests/test_demo_python_twins.py
"""

import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
PYTHON_DEMOS = "bindings/imgui_bundle/demos_python/demos_imgui_explorer"
MARKER = re.compile(r'IMGUI_DEMO_MARKER\("([^"]*)"\)')

# (the C++ demo, its Python twin)
TWINS = [
    ("external/imgui_kit/imgui_kit/imgui_kit_demo.cpp", f"{PYTHON_DEMOS}/imgui_kit_demo.py"),
    ("external/imgui_touch/imgui_touch/imgui_touch_demo.cpp", f"{PYTHON_DEMOS}/imgui_touch_demo.py"),
    ("external/implot/implot/implot_demo.cpp", f"{PYTHON_DEMOS}/implot_demo.py"),
    ("external/implot3d/implot3d/implot3d_demo.cpp", f"{PYTHON_DEMOS}/implot3d_demo.py"),
]


def sections(path: str) -> list[str]:
    return MARKER.findall((REPO / path).read_text(encoding="utf-8"))


@pytest.mark.parametrize("cpp_demo, python_demo", TWINS)
def test_same_sections(cpp_demo: str, python_demo: str) -> None:
    cpp_sections = sections(cpp_demo)
    assert cpp_sections, f"no IMGUI_DEMO_MARKER in {cpp_demo}"
    assert sections(python_demo) == cpp_sections, f"{python_demo} and {cpp_demo} differ in their sections"

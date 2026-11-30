"""The demo tour: each demo with a module-level gui() runs a few frames (check A5 of devel_docs/release_validation.md).

The demos are found in the installed package's demos_python/: a new demo joins the tour by itself. Each one runs with
the add-ons its own file asks for (`with_markdown=True`, ...). A demo that needs a package which is not installed (an
optional one: opencv-python, pydantic, matplotlib...) is skipped.

To capture each demo in the dark and light themes: IMGUI_BUNDLE_DEMO_TOUR_CAPTURES=<folder> pytest <this file>
"""

import ast
import importlib
import importlib.util
import json
import os
import re
import sys
from pathlib import Path
from types import ModuleType
from typing import Callable

import pytest

from imgui_bundle import hello_imgui, imgui, immapp
from imgui_bundle.immapp import testing
from imgui_bundle.demos_python.demo_utils.api_demos import demos_python_folder

DEMOS_DIR = Path(demos_python_folder()).resolve()
NB_FRAMES = 10  # frames run before the end (or the captures): the first ones load fonts and textures
WINDOW_SIZE = (1200, 900)
EXCLUDED_FOLDERS = ("sandbox", "demo_packaging")  # not demos for the users
SKIPPED = {  # the demos whose gui() cannot run alone, and why
    "playground/examples/explorables/health_and_wealth.py": "its data comes from the network, in run_app()",
}
CAPTURES_DIR = os.environ.get("IMGUI_BUNDLE_DEMO_TOUR_CAPTURES")
ADD_ONS = ("markdown", "latex", "implot", "implot3d", "node_editor", "tex_inspect", "im_anim")


def browser_only_files() -> set[Path]:
    """The playground's examples marked "where": "browser" (WebGL, Web Audio...)"""
    examples_dir = DEMOS_DIR / "playground" / "examples"
    manifest = json.loads((examples_dir / "examples.json").read_text())
    return {(examples_dir / manifest["sources"][e.get("source", "examples")] / e["filename"]).resolve()
            for e in manifest["examples"] if e.get("where") == "browser"}


def find_demos() -> list[Path]:
    excluded = browser_only_files()
    demos = []
    for path in sorted(DEMOS_DIR.rglob("*.py")):
        relative = path.relative_to(DEMOS_DIR)
        if relative.parts[0] in EXCLUDED_FOLDERS or path in excluded:
            continue
        if re.search(r"^def gui\(\)", path.read_text(encoding="utf-8"), re.MULTILINE):
            demos.append(path)
    return demos


def import_demo(path: Path) -> ModuleType:
    """By its package name when its folders are packages, else by its path (a playground example, with its folder on
    sys.path for its sibling modules)"""
    relative = path.relative_to(DEMOS_DIR)
    if all((DEMOS_DIR / Path(*relative.parts[:i]) / "__init__.py").exists() for i in range(1, len(relative.parts))):
        return importlib.import_module("imgui_bundle.demos_python." + ".".join(relative.with_suffix("").parts))
    if str(path.parent) not in sys.path:
        sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(f"demo_tour_{path.stem}", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses look their module up there
    spec.loader.exec_module(module)
    return module


def runs_at_import(path: Path) -> bool:
    """A module-level `immapp.run(...)` (no `if __name__ == "__main__"`): importing the demo would start its app"""
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        call = node.value if isinstance(node, ast.Expr) else None
        if isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute) and call.func.attr.startswith("run"):
            return True
    return False


def add_ons_of(path: Path) -> immapp.AddOnsParams:
    """The add-ons the demo's file turns on: `with_markdown=True` in its main(), `add_ons.with_markdown = True`, or
    `immapp.run_with_markdown(...)`"""
    text = path.read_text(encoding="utf-8")
    add_ons = immapp.AddOnsParams()
    for name in ADD_ONS:
        if re.search(rf"with_{name}\s*=\s*True", text):
            setattr(add_ons, f"with_{name}", True)
    if "run_with_markdown(" in text or add_ons.with_latex:
        add_ons.with_markdown = True
    return add_ons


DEMOS = find_demos()


@pytest.mark.parametrize("path", DEMOS, ids=[p.relative_to(DEMOS_DIR).as_posix() for p in DEMOS])
def test_demo_tour(path: Path) -> None:
    relative = path.relative_to(DEMOS_DIR).as_posix()
    if relative in SKIPPED:
        pytest.skip(SKIPPED[relative])
    if runs_at_import(path):
        pytest.skip("runs its app at import (no `if __name__ == \"__main__\"`)")
    try:
        module = import_demo(path)
    except ModuleNotFoundError as e:
        if e.name and not e.name.startswith("imgui_bundle"):
            pytest.skip(f"needs {e.name}")
        raise
    gui: Callable[[], None] = module.gui
    capture_stem = relative.removesuffix(".py").replace("/", "__")

    def test(ctx: imgui.test_engine.TestContext) -> None:
        ctx.yield_(NB_FRAMES)
        if CAPTURES_DIR:
            testing.capture(ctx, os.path.join(CAPTURES_DIR, f"{capture_stem}__dark.png"))
            hello_imgui.apply_theme(hello_imgui.ImGuiTheme_.imgui_colors_light)
            ctx.yield_(2)
            testing.capture(ctx, os.path.join(CAPTURES_DIR, f"{capture_stem}__light.png"))

    if CAPTURES_DIR:
        os.makedirs(CAPTURES_DIR, exist_ok=True)
    testing.run(gui, test, window_size=WINDOW_SIZE, add_ons_params=add_ons_of(path))

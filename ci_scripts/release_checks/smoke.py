"""Smoke test of an installed imgui_bundle wheel: imports, a new API, one frame of the main add-ons, the Explorer.

Usage: python smoke.py <out_dir>   (writes PNGs there; exit code 0 when every step passed)
Run by release_smoke.py, here or on another machine (the runner scripts download it).
"""

import os
import sys
import time
import traceback
from typing import Any, Callable

OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "smoke_out")
os.makedirs(OUT, exist_ok=True)
os.chdir(OUT)  # the .ini files and the captures land here
results: list[tuple[str, bool, float, str]] = []


def step(name: str, fn: Callable[[], Any]) -> None:
    t0 = time.time()
    try:
        info = fn() or ""
        results.append((name, True, time.time() - t0, str(info)))
    except (Exception, SystemExit):  # the Explorer exits when numpy is missing
        results.append((name, False, time.time() - t0, traceback.format_exc(limit=3)))
    r = results[-1]
    print(f"[{'OK' if r[1] else 'FAIL'}] {r[0]} ({r[2]:.1f} s) {r[3]}", flush=True)


def imports() -> str:
    import platform
    import imgui_bundle
    from imgui_bundle import imgui, hello_imgui, immapp, implot, implot3d, imgui_node_editor  # noqa: F401
    from imgui_bundle import immvision, imgui_color_text_edit, rich_md, imgui_knobs, im_anim  # noqa: F401
    return (f"imgui_bundle {imgui_bundle.__version__}, Dear ImGui {imgui.get_version()}, "
            f"Python {platform.python_version()} {platform.machine()} {platform.system()}")


def text_editor_lookup() -> str:
    from imgui_bundle.imgui_color_text_edit import TextEditor
    lang = TextEditor.lookup_language("Python")
    assert lang is not None, "lookup_language('Python') returned None"
    return "lookup_language('Python') found"


MARKDOWN = """
# A title
## A subtitle
Some **bold** text, and some `code`.

```python
def hello():
    print("Hello")
```
"""


def one_frame() -> str:
    import numpy as np
    from imgui_bundle import imgui, immapp, implot, immvision, rich_md, hello_imgui
    from imgui_bundle import imgui_node_editor as ed
    from imgui_bundle.immapp import testing

    xs = np.linspace(0, 6.28, 100)
    ys = np.sin(xs)
    img = np.zeros((120, 160, 3), np.uint8)
    img[:, :, 2] = np.linspace(0, 255, 160, dtype=np.uint8)[None, :]
    img[:, :, 1] = np.linspace(0, 255, 120, dtype=np.uint8)[:, None]

    def gui() -> None:
        em = hello_imgui.em_size()  # sizes in em: the screen may be scaled (300% in the Windows VM)
        rich_md.render(MARKDOWN)
        if implot.begin_plot("sin", (-1, 12 * em)):
            implot.plot_line("sin", xs, ys)
            implot.end_plot()
        immvision.image_display("an image", img, (int(10 * em), 0))
        imgui.same_line()
        ed.begin("editor", (-1, 12 * em))
        ed.begin_node(ed.NodeId(1))
        imgui.text("A node")
        ed.begin_pin(ed.PinId(2), ed.PinKind.output)
        imgui.text("out ->")
        ed.end_pin()
        ed.end_node()
        ed.end()

    path = os.path.join(OUT, "frame.png")

    def test(ctx: Any) -> None:  # the test engine's capture: no Pillow needed (capture_final_frame uses it)
        ctx.yield_(20)
        testing.capture(ctx, path)

    addons = immapp.AddOnsParams(with_markdown=True, with_implot=True, with_node_editor=True)
    testing.run(gui, test, window_size=(800, 800), add_ons_params=addons)
    return f"{path} ({os.path.getsize(path)} bytes)"


def explorer() -> str:
    from imgui_bundle import imgui, hello_imgui
    from imgui_bundle.immapp import testing
    from imgui_bundle.demos_python import demo_imgui_bundle

    assert "test_engine" in dir(imgui), "no test engine in this wheel"
    runner_params, addons = demo_imgui_bundle.make_params()

    def test(ctx: Any) -> None:
        ctx.yield_(30)
        testing.capture(ctx, os.path.join(OUT, "explorer_dark.png"))
        hello_imgui.apply_theme(hello_imgui.ImGuiTheme_.imgui_colors_light)
        ctx.yield_(10)
        testing.capture(ctx, os.path.join(OUT, "explorer_light.png"))

    testing.run(test_function=test, runner_params=runner_params, add_ons_params=addons)
    return "explorer_dark.png, explorer_light.png"


t_start = time.time()
step("imports", imports)
step("TextEditor.lookup_language", text_editor_lookup)
step("one frame: rich_md, implot, immvision, node editor", one_frame)
step("ImGui Explorer (demo_imgui_bundle)", explorer)
nb_fail = sum(1 for r in results if not r[1])
verdict = f"SMOKE {'PASSED' if nb_fail == 0 else f'FAILED ({nb_fail})'} in {time.time() - t_start:.1f} s"
print(verdict, flush=True)
with open(os.path.join(OUT, "summary.txt"), "w") as f:  # a short summary, without the test engine's log
    for name, ok, duration, info in results:
        f.write(f"{'OK  ' if ok else 'FAIL'} {name} ({duration:.1f} s)\n")
        if not ok or name == "imports":
            f.write("     " + info.strip().splitlines()[-1] + "\n")
    f.write(verdict + "\n")
sys.exit(1 if nb_fail else 0)

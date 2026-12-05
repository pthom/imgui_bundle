"""Runs a Python demo in a window of a phone's size: its phone layout, on the desktop.

run_at_phone_size.py <demo.py> [WIDTHxHEIGHT]

The size is in the browser's pixels (CSS pixels). The default, 402x714, is an iPhone 16 Pro's page in Safari; 322x571
is a small phone's. The demo runs as its own `python demo.py` would: this script only changes the size of the window
that `immapp.run` or `hello_imgui.run` opens.
"""
import runpy
import sys
from pathlib import Path
from typing import Any

from imgui_bundle import hello_imgui, immapp

DEFAULT_SIZE = "402x714"


def with_size(run: Any, size: tuple[int, int]) -> Any:
    """A run function that opens its window at this size"""
    def sized_run(*args: Any, **kwargs: Any) -> Any:
        params = args[0] if args else kwargs.get("runner_params")
        if isinstance(params, hello_imgui.RunnerParams):
            params.app_window_params.window_geometry.size = size
            params.app_window_params.restore_previous_geometry = False
        else:  # the short form: run(gui_function, window_title, ...)
            kwargs["window_size"] = size
            kwargs["window_size_auto"] = False
        return run(*args, **kwargs)
    return sized_run


def main() -> None:
    demo = Path(sys.argv[1]).resolve()
    width, height = (int(n) for n in (sys.argv[2] if len(sys.argv) > 2 else DEFAULT_SIZE).split("x"))
    immapp.run = with_size(immapp.run, (width, height))
    hello_imgui.run = with_size(hello_imgui.run, (width, height))
    sys.path.insert(0, str(demo.parent))  # the demo imports its neighbors
    sys.argv = [str(demo)]
    runpy.run_path(str(demo), run_name="__main__")


if __name__ == "__main__":
    main()

"""How fast can Python and your computer be?

A picture of the Mandelbrot set, computed again and again: in plain Python, with NumPy, in C++ on one thread and on
all the cores, on the GPU and, in a browser, in JavaScript. Each strategy's track shows its speed, and how many
times faster than plain Python it is. Choose a track: its short note tells how the strategy works, and "How it works"
opens its page, with its code. The band under the tracks runs them all again, at another limit of iterations.

One Python program runs everything: it draws the interface, starts each strategy and times it. Only the loop over the
pixels changes hands.

The C++ (bench_kernel.cpp) knows nothing of the GUI: it fills two numpy arrays, and Python shows them. So it needs
nothing from the imgui-bundle wheel: no headers, no matching version, no build against it. Python loads it with
ctypes, from its standard library.

This demo compiles the C++ at its first run: with `c++` on Linux and macOS, with MSVC on Windows (found through
vswhere.exe, or set VISUAL_STUDIO below). A real project builds it once with CMake, and ships the library in the
app's own wheel (or as a nanobind module, for a typed API).

In a browser (Pyodide), the C++ is compiled beforehand to WebAssembly (build_wasm.sh), and it runs on all the cores
in Web Workers (bench_web_workers.py, bench_worker.js). One more strategy runs there only: a plain JavaScript function
(bench_loop.js).

The GPU strategy is a shader (bench_shader.py): WebGL runs it in a browser (bench_webgl.py), OpenGL on the desktop
(bench_opengl.py, which needs PyOpenGL: pip install PyOpenGL).

This file is its own narrative (narrative programming, see imgui_rich_md): the ::md sections below are the texts
of the short notes and of the strategies' pages, next to the code they explain.
"""

r"""::md What's this
WAYS ways to run one hot loop, from plain Python to the GPU. Each track shows one strategy and its speedup over the
baseline (plain Python), on a log scale.

Choose a track to see how it works.
"""

r"""::md What's this, on a phone
WAYS ways to run one hot loop, from plain Python to the GPU, with their speedups on a log scale.

Choose a track to see how it works.
"""

r"""::md The band in short
* *Run them all again.* Choose a number of iterations: every strategy runs again, up to that many iterations per
  pixel. “Benchmark” brings back the benchmark's own limits.
* *The big numbers stay.* During that run, the line under each name shows its figures, e.g. “at 256: 12x”. The big
  multiplier stays the benchmark's.
* *Try 64.* The GPU's speed multiplier drops: its fixed costs take over. The C++ gets faster: its note tells why.
"""

r"""::md Info in short
* *A benchmark of your machine and your browser.* One simple but heavy task: drawing the
  [Mandelbrot set](https://en.wikipedia.org/wiki/Mandelbrot_set). Seven strategies, one track each: plain Python
  first, the baseline, then six ways to speed it up. New to the set?
  [Holly Krieger explains it on Numberphile](https://www.youtube.com/watch?v=NGMRB4O922I).
* *A Python program runs this page.* It runs in your browser, thanks to [Pyodide](https://pyodide.org) and
  [Dear ImGui Bundle](https://github.com/pthom/imgui_bundle). It starts each strategy and times it.
* *Only the loop changes hands.* Python hands it to NumPy, to JavaScript, to C++ compiled to WebAssembly, to Web
  Workers for all the cores, or to the GPU through WebGL.
* *Are the numbers fair?* Each strategy runs the loop as it would for a plain web page. Python only starts it and
  waits for the answer.
* *Can a Python GUI be fast?* Yes. [Dear ImGui](https://github.com/ocornut/imgui) draws this page on your GPU.
  Python builds each frame in FRAME_MS ms, so it could reach FRAME_FPS FPS without
  [vsync](https://en.wikipedia.org/wiki/Screen_tearing#Vertical_synchronization).
  *The benchmark is running: the page may stutter until it ends.*
"""

r"""::md Info in short, in the app
* *A benchmark of your machine.* One simple but heavy task: drawing the
  [Mandelbrot set](https://en.wikipedia.org/wiki/Mandelbrot_set). Six strategies, one track each: plain Python
  first, the baseline, then five ways to speed it up. New to the set?
  [Holly Krieger explains it on Numberphile](https://www.youtube.com/watch?v=NGMRB4O922I).
* *A Python program runs this app.* It is built with [Dear ImGui Bundle](https://github.com/pthom/imgui_bundle),
  and also runs in a browser. It starts each strategy and times it.
* *Only the loop changes hands.* Python hands it to NumPy, to C++ through `ctypes`, to Python threads for all the
  cores, or to the GPU through OpenGL.
* *Do threads help Python?* Multithreading in pure Python does not speed up CPU-bound tasks (see the
  [GIL](https://docs.python.org/3/glossary.html#term-global-interpreter-lock)). However, native code called by
  Python can use multithreading at full speed (see the track "C++ N threads").
* *Can a Python GUI be fast?* Yes. [Dear ImGui](https://github.com/ocornut/imgui) draws this app on your GPU.
  Python builds each frame in FRAME_MS ms, so it could reach FRAME_FPS FPS without
  [vsync](https://en.wikipedia.org/wiki/Screen_tearing#Vertical_synchronization).
  *The benchmark is running: the page may stutter until it ends.*
"""

r"""::md Code view
One Python program runs the page. The other files are what it hands the loop to.

* [[mandelbench.py]]: The page: its interface, the seven strategies, their timing, and its texts.
* [[bench_kernel.cpp]]: The C++ loops, simple and tuned.
* [[build_wasm.sh]]: Compiles that C++ to WebAssembly.
* [[bench_loop.js]]: The JavaScript strategy.
* [[bench_web_workers.py]]: Starts one Web Worker per core but one, and hands them strips of the picture.
* [[bench_worker.js]]: What each Web Worker runs.
* [[bench_shader.py]]: The GPU strategy's shader.
* [[bench_webgl.py]]: Runs the shader with WebGL.
* [[bench_opengl.py]]: Runs the shader with OpenGL.
* [[bench_runs.py]]: The shared runs: sending yours, listing the others.
* [[bench_challenge.py]]: Your turn: runs your version, checks its picture, and times it.
* [[mandelbench_challenge.py]]: Your turn, as a script: your Python on your machine.
* [[mandelbench_challenge_gpu.py]]: Your turn, as a script: your shader on your machine.
"""

r"""::md About
### Speeding up a hot loop, from plain Python to the GPU
Made by [Pascal Thomet](https://github.com/pthom) with [Dear ImGui Bundle](https://github.com/pthom/imgui_bundle).
In a browser, it runs on [Pyodide](https://pyodide.org), which brings Python to the browser via WebAssembly.

This benchmark is also available in Dear ImGui Bundle's
[playground](https://imgui-bundle.pages.dev/playground/?demo=mandelbench), where you can edit and run it directly.

You can also run this benchmark on your desktop:
```bash
uvx mandelbench
```

What did the first runs of this benchmark reveal? [Read the article](ARTICLE_URL).

To hack the code, clone [pthom/mandelbench](https://github.com/pthom/mandelbench).
"""

r"""::md About, new to the set
**New to the Mandelbrot set?**

Read [its Wikipedia page](https://en.wikipedia.org/wiki/Mandelbrot_set), or watch
[Holly Krieger explain it on Numberphile](https://www.youtube.com/watch?v=NGMRB4O922I). Then
[take a guided tour of the set](https://codeballads.studio/mandeltour/), down to a zoom of
10^28: made by the same author, with Dear ImGui Bundle.
"""

r"""::md About, the method
### How the comparisons are kept fair
* *The same pixels.* Every strategy computes the same 480 x 320 pixels.
* *The number of iterations depends on the strategy.* Plain Python and NumPy stop at 256 iterations per pixel (to
  keep the measure fast). The faster strategies go up to 4096.
* *Speed is measured in iterations per second.* Plain Python's speed is about the same at both limits, so every
  strategy compares with it. An iteration is the step `z = z^2 + c`, six floating-point operations, plus the test
  of the escape: about ten operations in all.
* *Plain Python and NumPy, as usually written.* Their code is the idiomatic one, on purpose, not tuned: it shows
  what everyday code gets.
* *The multipliers depend on where Python runs.* In the shared runs, plain Python does mostly 10 to 30 M iterations
  per second on the desktop, 6 to 10 in Chrome, Edge and Safari, and 3 to 4 in Firefox. The same machine shows
  different multipliers in each.
* *One strategy at a time.* The strategies run in turn, never at once: they would share the cores.
* *Plain Python is sampled first.* It first computes one row in 6, which gives its speed within a few percent, in a
  sixth of its time. The speedups start with "≈" until its full run, which comes last.
* *The best of several runs.* Every strategy but plain Python runs again until half a second has passed, and keeps
  its best time. The frames drawn meanwhile are not counted.
* *The GPU, warmed up and kept busy.* It first computes for 2 seconds without timing, since an idle card is slow at
  first. Then it draws many pictures side by side before each wait: one small picture would time the wait, not the
  card. The GPU needs large workloads to be timed accurately: at 256 iterations, it would finish too fast for an
  accurate measurement.
* *Doubles on the CPU, float32 on the GPU.* The CPU strategies compute in 64-bit floats. The GPU computes in 32-bit
  floats: WebGL has none wider. A few pixels on the set's edge differ.

### Why Python, not JavaScript?
This page's question is Python itself: how fast it gets when it hands the hot loop to others. Its author is also the
author of [Dear ImGui Bundle](https://github.com/pthom/imgui_bundle), which provides Python bindings for Dear ImGui,
on the desktop and on the web.

Driving the GPU or calling C++ modules from JavaScript would be perfectly possible, and the other strategies would run
at about the same speed. Only plain Python and NumPy would be missing.

### Why Python, not C++?
The performance gains would be very limited: the hot loop already uses C++, or even the GPU. The user interface also
uses native code and the GPU, thanks to [Dear ImGui](https://github.com/ocornut/imgui).

A Python app can be fast, as long as the heavy work is handled by native libraries (e.g. with NumPy or C++
libraries). Of course, a Python loop over the pixels at each frame would be slow, as the benchmark's baseline shows.

All in all, the speeds measured here, especially in the desktop version (`uvx mandelbench`), are close to what a full
C++ program would get. One exception, on x86: the packaged kernel is built for any processor, so a build for your
own, with AVX2, can run C++ tuned faster.

### Python is the glue
* The C++ code fills two NumPy arrays. It knows nothing of the user interface.
* Python turns them into a picture, and shows it with one call (`immvision.image_display`).
* So the C++ needs nothing from the imgui-bundle wheel: no headers, no matching version. Python loads it with
  [ctypes](https://docs.python.org/3/library/ctypes.html), from its standard library.

### What would a real project do?
This benchmark compiles the C++ functions into a shared library, native or WebAssembly, and Python calls them through
`ctypes`.

A more complex project would likely ship Python bindings via [pybind11](https://github.com/pybind/pybind11) or
[nanobind](https://nanobind.readthedocs.io).

*Note: The author also wrote [litgen](https://github.com/pthom/litgen), a tool to automate the generation of Python
bindings from C++ code.*

### And numba, Cython, mypyc?
[numba](https://numba.pydata.org), [Cython](https://cython.org) and [mypyc](https://mypyc.readthedocs.io) turn
Python-like code into machine code, and on this loop numba and Cython can reach the C++'s speed. They are not on this
page: numba does not run in a browser, and Cython and mypyc would need a WebAssembly build of their package.

### How deep could it zoom?
Not very deep. A double holds about 16 digits: at a zoom of about 10^13, neighboring pixels are only a few steps of a
double apart, and the picture breaks up. The GPU's float32 reaches that point much sooner. Beyond it, renderers use
perturbation: one point is computed with many more digits, and the pixels around it as small differences from it.
The [guided tour](https://codeballads.studio/mandeltour/) does that, down to 10^28.
"""

# ruff: noqa: E402  # the story comes first
import ctypes
import functools
import inspect
import math
import os
import platform
import re
import shutil
import subprocess
import sys
import sysconfig
import tempfile
import time
import urllib.parse
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path
from typing import Any, Callable, Iterable, Iterator
from urllib.parse import parse_qsl, urlencode

import numpy as np
from imgui_bundle import (ImVec2, ImVec4, em_size, hello_imgui, icons_fontawesome_6, imgui, imgui_color_text_edit,
                          imgui_ctx, imgui_kit, imgui_touch, immapp, immvision, implot, rich_md)

import bench_challenge
import bench_challenge_cpp
import bench_runs

WIDTH, HEIGHT = 480, 320  # the picture that every strategy computes, in pixels
CENTER, VIEW_WIDTH = (-0.6, 0.0), 3.4  # the part of the plane it shows: its center, and its width
SLOW_MAX_ITER = 256  # the benchmark's iterations per pixel, at most, for the two slow strategies: Python and NumPy
FAST_MAX_ITER = 4096  # and for the faster ones: at 256, the GPU would finish in a fraction of a millisecond
PLAY_MAX_ITERS = [64, 256, 1024, 4096]  # the limits that the band offers to play with: all the strategies at one
BENCHMARK_VERSION = 5  # of what the benchmark measures (the picture, the limits, the timing, the shader): a shared
#                        run compares with the runs of its version
ACCENT = (0.247, 0.478, 0.839, 1.0)  # the selected choice, the info card's frame, and the progress bar
SLICE_SECONDS = 0.03  # a slow strategy computes this long at each frame: the window stays alive
REPEAT_SECONDS = 0.5  # a strategy runs again and again for this long, at least, and keeps its best time
SAMPLE_ROWS = 6  # at the start, plain Python computes one row in this many: its speed, in a fraction of its time
WARM_UP_ROWS = 20  # and before that, one row in this many, not timed: a browser compiles the interpreter as it runs
GPU_TIMING_SECONDS = 0.1  # the GPU computes the picture again and again for this long, and gives the time of one:
#                           long enough for a browser's clock, which may tick every millisecond only
# Above this, a GPU's speed is a timing that went wrong, not a speed: neither shown nor shared. About 3.5 times the
# fastest run seen, an RTX 4090 at 5.7 T iterations/s (a Mali phone read 1.75 T when a browser's wait did not wait)
MAX_GPU_SPEED = 20e12
GPU_WARM_UP_SECONDS = 2.0  # the GPU strategy computes this long before it times anything: an idle card is slow at first
GPU_MAX_SECONDS = 5.0  # then it goes on while its time gets better, up to this long after its start
# Limits in counts, whatever the clock says: a clock that reads wrong (Safari's Pyodide has misread fractional
# numbers) must not hang the page, nor keep the GPU busy. A working clock ends everything well before them.
FRAME_MAX_SLICES = 100  # a frame computes this many of a strategy's slices at most (rows, iterations, bands)
STRATEGY_MAX_RUNS = 200  # a strategy runs this many times at most, and the GPU warms up this many times at most
CLEAR_GAIN = 0.02  # a time is clearly better than another when it is shorter by this share, at least
NB_THREADS = os.cpu_count() or 4  # the threads of the last strategy
VISUAL_STUDIO = ""  # Windows: Visual Studio's folder, if the demo does not find it (r"C:\Program Files\...")
WIDE_EM = 56  # a window at least this wide, in em, has a rail at its left, and the comparison beside the cards. A
#               narrower one: a bar at its bottom, and the comparison in a place of its own
NAV_BAR_EM = 3.8  # the height of the bar at the bottom of a narrow window, in em
RAIL_EM = 5.5  # the width of the rail at the left of a wide window, in em
NAV_ICON_FONT = 1.3  # a place's icon, in the bar or the rail, in multiples of the text's
NAV_LABEL_FONT = 0.8  # and its name, under the icon
NAV_PILL_EM = (3.4, 1.9)  # the pill behind the current place's icon: its width and its height, in em
# The page's one theme: Dear ImGui Bundle's dark theme (Darcula, darker), with these colors
THEME_COLORS = {"window_bg": "#1f2023", "popup_bg": "#2d3035", "border": "#3a3d43", "frame_bg": "#27292d",
                "text": "#e8e9eb", "text_disabled": "#a3a8b0"}
NAV_BG = "#191a1d"  # the bar's and the rail's ground
ACCENT_LIGHT = "#6ea6f5"  # the accent, lighter: a text button on the card (Close)
ACCENT_SOFT = "#2c3d5c"  # the accent, softened: the pill behind the current place, and the ground of "What's this?"
ROWS_SHARE = 0.56  # the rows' share of a wide window's width: the comparison has the rest
TITLE_FONT = 2.0  # the title's size, in multiples of the text's
NARROW_TITLE_FONT = 1.5  # in a window too narrow for the title at this size: on two lines, at this size at most
BADGE_EM = 1.25  # the diameter of the (i) of "What's this?", in em
NOTE_EM = 24  # the width of a short note's card on a wide window, in em (a narrow one: the place's, less margins)
INFO_NOTE_EM = 30  # and of the info note's card, which holds more
TAP_HEIGHT_PX = 40.0  # the card's buttons on a phone: a thumb's height, in pixels at least
NOTE_MARGIN_EM = 0.75  # around a short note's card on a narrow window, and above and below the tallest card, in em
VEIL_ALPHA = 0.5  # the veil under a short note's card: black, this opaque
GROW_SECONDS = 0.3  # a short note's card grows from its track in this long, and into a strategy's page
FADE_SECONDS = 0.25  # then its content fades in, in this long, and the page's
FADE_OUT_SECONDS = 0.1  # a card that closes: its content fades out in this long
SHRINK_SECONDS = 0.2  # then it shrinks back into its track in this long
OPEN_SECONDS = 0.2  # Compare's "Participate?" box opens, or closes, in this long
PROSE_EM = 44  # the width of a text to read, in em: about 90 characters
STRATEGY_PAGE_EM = 64  # a strategy's page, centered: its header, its folds and its code (its text: PROSE_EM wide)
PAGE_NAME_FONT = 1.3  # the name of a page to read, in its bar: its size, in multiples of the text's
BAR_TAP_HEIGHT_PX = 32.0  # the buttons of a strategy's page's bar on a phone: a thumb's height, in pixels at least
CODE_SIZES = (0.7, 0.775, 0.85, 0.925, 1.0)  # the code's sizes, on the strategies' pages and the Code view
CODE_GLYPH_COLOR = "#8db3f0"  # the code glyph of the code size's stepper: the accent, lighter
GAINS = (1.0, 1_000_000.0)  # the rows' bars: their log scale, as gains over plain Python (a 4090 in Chrome: ~660 000x)
GAIN_TICKS = [1, 10, 100, 1_000, 10_000, 100_000, 1_000_000]  # the gains named above the bars
GAIN_STUB = 0.03  # a bar's length at least, as a share of its track: a strategy with no gain yet keeps this stub
GAIN_GROW_SECONDS = 0.5  # a bar grows to its length in this long, when its strategy's run ends
ROW_GAP_EM = 0.35  # between two rows, in em
ROW_PAD_EM = 0.35  # inside a row: around its picture, and between its columns, in em
ROW_MIN_EM = 2.8  # a row's height at least, in em: on a short window, the rows scroll
ROW_MAX_EM = 9  # and at most: on a tall window, the pictures stay small beside the figures
ROW_PICTURE_SHARE = 0.3  # a row's picture takes this share of its width at most
ROW_GAIN_FONT = 1.6  # a row's gain over plain Python, in multiples of the text's (less in a low row)
ROW_BAR_EM = 0.32  # the thickness of a row's bar, in em
# A phone whose place is shorter than this, in em, shows the compact page, so that all the tracks fit: a smaller
# title, "What's this?" in one sentence, and each track on one line. Below it, the tracks get their own scroll.
COMPACT_BELOW_EM = 40
COMPACT_TITLE_SHARE = 0.8  # the compact page's title, as a share of the title's size
COMPACT_ROW_EM = 2.4  # a compact track's height, at least, in em
COMPACT_GAP_PX = 4.0  # between two compact tracks, in pixels
FADE_PX = 46.0  # where the tracks scroll: the fade over the edge that hides some of them, in pixels
STRATEGY_CARD_EM = 18  # on a strategy's page, the width of the strategy's picture, in em at most
STRATEGY_PICTURE_SHARE = 0.45  # and as a share of the page's width at most: its figures stand beside it
FACTS_TINT = 0.2  # the boxes of a strategy's best run and of this machine's run: their ground, this far to the accent
TABLE_LEAST_RUNS = 8  # the table shows this many runs at least: where the room is shorter, the column scrolls
RUNS_TABLE_FONT = 0.85  # its font, as a share of the page's: a machine's name and six speeds are wide
SPEED_UNITS_IN_TABLE = ["M", "M", "M", "M", "G", "G", "G"]  # the unit of each speed's column: millions, or billions
UNIT_SIZES = {"M": 1e6, "G": 1e9}  # in iterations per second
UNIT_COLORS = {"M": "#6ea6f5", "G": "#f2b84b"}  # a unit's color, for its bars and its titles: blue, amber
BAR_EM = 0.3  # the thickness of such a bar, in em of the table's font
SORT_MARK_EM = 0.9  # in the two-line table, the room of a title's sort mark, in em of its font
SPEED_TITLES = ["Python", "NumPy", "JavaScript", "C++", "Threads", "C++ tuned", "GPU"]  # of a shared run's speeds
SPEED_SHORT_TITLES = ["Py", "NumPy", "JS", "C++", "Thr.", "Tuned", "GPU"]  # where the columns are too narrow for them
RUNS_PLOT_EM = 16  # the height of their plot, in em
RUNS_PLOT_TIGHT_EM = 22  # a plot narrower than this, in em, draws its texts in the table's smaller font
RUNS_PLOT_NAMES_EM = 26  # You are here, at least this wide, in em, names its strategies in full ("Python", "Threads")
HERE_SPEED_EM = 30  # and at least this wide, in em, gives your speed beside your share ("42%, 127 M"), else under it
PLOT_LEFT_AXIS_EM = 6  # All runs' left axis, its title and its speeds, in em: the strategies' names share the rest
PLOT_SPEEDS = (2e5, 1e13)  # the plot's range, in iterations per second: fixed, so a filter leaves the axes in place
PICKED = (0.96, 0.45, 0.19, 1.0)  # in the plot, the run picked in the table
HOVERED_ALPHA = 0.4  # and, this faint, the run under the mouse in the table
COMPARE_VIEWS = ["All runs", "You are here", "Table"]  # the views of the shared runs: their plot; this machine's
#                                                       place among them, strategy by strategy; their table
ALL_RUNS_VIEW, HERE_VIEW, TABLE_VIEW = range(3)
PLOT_KINDS = ["Dots", "Lines"]  # All runs: a dot per machine and per strategy, or a line per machine
AS_DOTS, AS_LINES = range(2)
SHEET_EM = 26  # the width of the filters' sheet on a wide window, in em (a narrow one: the window's)
DEVICE_FILTERS = ["All", "Mobile", "Computers"]  # the shared runs to show, by device (a tablet is mobile)
SPEEDUP_FONT = 2.4  # the size of "477x" on a card, in multiples of the text's (less on a small card)
SPEED_UNITS = ["iterations/s", "iter/s"]  # after a card's speed: the first that fits under its picture
BAND_CONTRAST = 0.1  # the band's background: the window's, this far towards the text's color
SHEET_CONTRAST = 0.05  # the sheet under the comparison: the same, a little: it sets it apart from the cards
ESCAPE_RADIUS = 16.0  # a pixel escapes when |z| > 16 (2 would do, 16 gives smoother colors)
PALETTE = [(0.0, (0, 7, 100)), (0.16, (32, 107, 203)), (0.42, (237, 255, 255)), (0.64, (255, 170, 0)),
           (0.86, (0, 2, 0)), (1.0, (0, 7, 100))]  # the colors of the pixels that escape: a cycle, from 0 to 1
NOT_YET = (60, 60, 66)  # the color of the pixels not computed yet
HERE = Path(__file__).parent
IN_BROWSER = sys.platform == "emscripten"  # in Pyodide

Progress = Iterator[float]  # a strategy yields how far it is (0 to 1): the window draws a frame meanwhile


def grid() -> tuple[float, float, float]:
    """Where the pixels are in the plane: the left and the top of the picture, and the size of a pixel"""
    pixel_size = VIEW_WIDTH / WIDTH
    return CENTER[0] - WIDTH / 2 * pixel_size, CENTER[1] + HEIGHT / 2 * pixel_size, pixel_size


# ======================================================================================================================
#    The strategies. Each pixel is a complex number c: iterate z <- z^2 + c from z = 0, until |z| > ESCAPE_RADIUS.
#    Each strategy fills two arrays of HEIGHT x WIDTH: for each pixel, its number of iterations (max_iter when it never
#    escapes), and |z| at the last one (which smooths the colors).
# ======================================================================================================================
r"""::md Python
> [!TIP]
> If you can, keep [hot loops](https://en.wikipedia.org/wiki/Hot_spot_(computer_programming)) out of Python.
> The second strategy shows the easiest way: [[numpy|NumPy]].

##### **Plain, standard Python**
No library, no compiler, no trick: the loop below runs as written, on CPython. In a browser,
Pyodide runs that same CPython (compiled to WebAssembly).

##### **It reads like the math**
`z = z * z + c` is the formula itself, written with Python's built-in complex numbers. That
is why it is the baseline: the clearest version, against which the other strategies are measured.

![[#Python#code]]

##### **Why it is slow**
Each `z * z` creates a new complex object. Each `+`, each `abs()`, each comparison goes through the
interpreter: it reads the instruction, checks the types of its operands, then dispatches the operation. A compiled
loop does the same work in a few machine instructions, on numbers held in registers.

##### **Single-threaded**
In standard Python, more threads would not help: the
[GIL](https://docs.python.org/3/glossary.html#term-global-interpreter-lock) lets only one thread run Python
instructions at a time. Since Python 3.13, the
[free-threaded](https://docs.python.org/3/howto/free-threading-python.html) build allows multiple threads to run Python
code concurrently.

##### **The interface remains responsive**
A `yield` lets the picture refresh after each row.
::code
"""
def python_strategy(iterations: np.ndarray, last_abs_z: np.ndarray, max_iter: int,
                rows: Iterable[int] = range(HEIGHT)) -> Progress:
    """Two loops over the pixels, then the iterations of each pixel. rows: all of them, or a sample (python_sample)"""
    left, top, pixel_size = grid()
    for row in rows:
        for col in range(WIDTH):
            c = complex(left + col * pixel_size, top - row * pixel_size)  # this pixel, as a point of the plane
            z = 0j
            n = 0  # the iterations so far
            while n < max_iter and abs(z) <= ESCAPE_RADIUS:
                z = z * z + c
                n += 1
            iterations[row, col] = n
            last_abs_z[row, col] = abs(z)
        yield (row + 1) / HEIGHT
# ::endcode


r"""::md Python in short
* *What it is.* Two plain Python loops: over the pixels, and over each pixel's iterations. It is the baseline:
  every other strategy measures its speedup against it.
* *Why it is slow.* The interpreter runs each instruction in several steps: it reads it, checks the types, and
  makes a new object for each number. In a browser, it has no JIT compiler, unlike JavaScript.
* *Where Python shines.* Python is readable, and good at delegating heavy work to native libraries (e.g. NumPy,
  PyTorch, Dear ImGui Bundle). The other strategies show WAYS ways to do it.
"""


r"""::md NumPy
##### **Whole arrays at once**
With NumPy, z and c hold all the pixels. Each line of Python runs one
[vectorized](https://numpy.org/doc/stable/user/whatisnumpy.html#why-is-numpy-fast) operation: a loop over all the
elements, in compiled C. The interpreter's cost is paid once per line, not once per pixel.

##### **The simple version**
Written plainly, the NumPy loop reads almost like the math:

```python
c = xs[None, :] + 1j * ys[:, None]        # one complex number per pixel
z = np.zeros_like(c)
iterations = np.full(c.shape, max_iter)   # max_iter: never escaped, in the set
for n in range(max_iter):
    z = z * z + c
    escaped_now = (abs(z) > 2) & (iterations == max_iter)
    iterations[escaped_now] = n
```

It is simplified: the textbook radius of 2, and no smoothing of the colors. It is also wasteful: every pixel is
computed at every iteration, even after it escaped, and the escaped ones grow until they overflow. It runs about 3
times slower than the benchmark's version.

##### **Fewer and fewer pixels**
The benchmark's version avoids that waste. After each iteration, a mask marks the pixels
that just escaped. Their counts go into the picture, then they leave the arrays:

![[#The escaped pixels leave]]

`remaining` holds each pixel's place in the picture: `remaining[escaped]` gives the places of the pixels that just
escaped, and their counts are written there. `~escaped` keeps the others. Many pixels escape within a few
iterations, so the arrays shrink fast, and the later iterations cost less.

##### **Not NumPy's best case for readability**
Each pixel stops at its own time, so the code must track which pixels
remain, and the formula gets lost in the bookkeeping. NumPy reads best when every element gets the same work.
Blending two images, for example, is one line: `mix = 0.7 * photo + 0.3 * overlay`.

![[#NumPy#code]]

##### **Why it is not faster**
Each operation reads whole arrays from memory and writes a new one. A pixel's numbers travel
between memory and the processor at every step, where a compiled loop keeps them in registers. And NumPy runs this
on one core.

##### **In a browser**
NumPy is compiled to WebAssembly there, and runs about half as fast as on the desktop.
::code
"""
def numpy_strategy(iterations: np.ndarray, last_abs_z: np.ndarray, max_iter: int) -> Progress:
    """All the pixels advance together, one iteration per line of Python. The pixels that escaped leave."""
    left, top, pixel_size = grid()
    xs, ys = left + np.arange(WIDTH) * pixel_size, top - np.arange(HEIGHT) * pixel_size
    c = (xs[None, :] + 1j * ys[:, None]).ravel()  # one complex number per pixel
    z = np.zeros_like(c)
    remaining = np.arange(c.size)  # the pixels still iterating: their index in the picture
    flat_iterations, flat_last_abs_z = iterations.reshape(-1), last_abs_z.reshape(-1)
    flat_iterations[:] = max_iter
    for n in range(1, max_iter + 1):
        z = z * z + c
        abs_z = np.abs(z)
        # ::code The escaped pixels leave
        escaped = abs_z > ESCAPE_RADIUS
        escaped_places = remaining[escaped]  # the places in the picture of the pixels that just escaped
        flat_iterations[escaped_places] = n
        flat_last_abs_z[escaped_places] = abs_z[escaped]
        z, c, remaining = z[~escaped], c[~escaped], remaining[~escaped]
        # ::endcode The escaped pixels leave
        yield n / max_iter
# ::endcode


r"""::md NumPy in short
* *What it is.* The same computation, written as operations on whole arrays. One line of Python computes one
  iteration for all the pixels at once.
* *Why it is faster.* The loop over the pixels runs inside NumPy, in optimized C. Nothing to compile, no other
  language to learn: it is the easiest gain.
* *Its limits.* Each line builds whole new arrays in memory, and it uses one core. A compiled loop keeps a pixel's
  numbers in the processor.
* *Try the desktop.* Run `uvx mandelbench`: NumPy is about twice as fast there. In a browser, it is compiled to
  WebAssembly.
"""


r"""::md NumPy in short, in the app
* *What it is.* The same computation, written as operations on whole arrays. One line of Python computes one
  iteration for all the pixels at once.
* *Why it is faster.* The loop over the pixels runs inside NumPy, in optimized C. Nothing to compile, no other
  language to learn: it is the easiest gain.
* *Its limits.* Each line builds whole new arrays in memory, and it uses one core. A compiled loop keeps a pixel's
  numbers in the processor.
* *Try a browser.* The same program runs there, and NumPy is about half as fast: it is compiled to WebAssembly.
"""


r"""::md Cpp
> [!TIP]
> The C++ stays small: a few dozen lines, no library, no interface. It fills two arrays, and Python does the rest.

##### **The C++ function**
The same two loops as plain Python, in `bench_kernel.cpp`. C++ has complex numbers, but this
loop writes z as x and y, and compares |z| with 16 without a square root: the fewest operations per iteration.

![[bench_kernel.cpp#One pixel at a time]]

##### **The call**
Python passes the addresses of two NumPy arrays. The C++ writes into them directly, with no copy.

![[#Cpp#code]]

##### **The compilation**
At its first run, the demo compiles the file with `c++`, or with MSVC on Windows. In a browser,
`build_wasm.sh` compiled it beforehand.

![[#Compile]]

*A real project* would use [pybind11](https://github.com/pybind/pybind11) or
[nanobind](https://nanobind.readthedocs.io) for a typed API.

##### **Why 64 iterations are faster**
Try 64 in the band under the tracks: the C++ gets faster.
* *A pixel is a chain.* Each iteration needs the result of the one before: a loop-carried dependency. The core does
  them one at a time, though it could run several operations per clock tick.
* *A core runs ahead.* It looks at the next few hundred instructions, and runs those that are ready:
  [out-of-order execution](https://en.wikipedia.org/wiki/Out-of-order_execution). To look past the end of a pixel,
  it guesses how the loop's test will turn out: [branch prediction](https://en.wikipedia.org/wiki/Branch_predictor).
  Together, they make [speculative execution](https://en.wikipedia.org/wiki/Speculative_execution).
* *Two pixels are independent.* With 64 iterations per pixel, the core reaches the next pixel while this one still
  computes: two chains advance at once. With 4096, it finds only the same pixel ahead, and it waits.

This is [instruction-level parallelism](https://en.wikipedia.org/wiki/Instruction-level_parallelism). NumPy, the
threads and the GPU feed on the same thing: independent pixels.

##### **Next**
[[threads|C++ N threads]] runs the same function on all your CPU's cores.
::code
"""
def cpp_strategy(iterations: np.ndarray, last_abs_z: np.ndarray, max_iter: int) -> Progress:
    """The same loops in C++: Python passes the addresses of the two arrays, and the C++ fills them"""
    left, top, pixel_size = grid()
    KERNEL.mandelbrot(left, top, pixel_size, WIDTH, 0, HEIGHT, max_iter,
                      iterations.ctypes.data, last_abs_z.ctypes.data)
    yield 1.0
# ::endcode


r"""::md Cpp in short
* *What it is.* The same two loops, in a small C++ function, compiled once before it runs. Python calls it like
  any function (via [`ctypes`](https://docs.python.org/3/library/ctypes.html)).
* *Why it is fast.* The compiler turns the loop into machine code, which works on plain numbers in the processor's
  registers: no interpreter, no objects. In a browser, the C++ is compiled to [WebAssembly](https://webassembly.org),
  which runs at near native speed: within 15% of the desktop.
* *Its limit: one core, and a chain.* Each iteration needs the result of the one before, so the core waits. That
  is why it is only a few times faster than NumPy.
* *Try 64 iterations, in the band under the tracks.* This strategy gets faster: thanks to
  [speculative execution](https://en.wikipedia.org/wiki/Speculative_execution), the CPU core starts the next pixel
  while this one still computes.
"""


r"""::md Threads
##### **The same C++ function, on all the cores**
Python starts a pool of threads, one per core. Each thread calls the C++
function on its own rows.

##### **Why Python threads work here**
`ctypes` releases the GIL during a call to the C++. While one thread is inside the
C++, the others can call it too, so the C++ runs on all the cores at once. A loop written in Python would not: the
GIL lets one thread run Python at a time.

##### **Sharing the work fairly**
Not all rows cost the same: a pixel inside the set runs all 4096 iterations, a pixel far
outside escapes after a few. With one band per thread, the thread that gets the middle of the set would still work
while the others wait. So the picture is cut into more strips than threads, 4 per thread, handed out one at a time:
a thread that finishes takes the next strip, and they all end at about the same time.

![[#Threads#code]]
::code
"""
def threads_strategy(iterations: np.ndarray, last_abs_z: np.ndarray, max_iter: int, lanes: bool = False) -> Progress:
    """The same C++ on all the cores: each thread fills bands of rows.
    lanes: with the C++ function that computes 4 or 8 pixels together (the strategy "C++ tuned")"""
    left, top, pixel_size = grid()
    rows = np.linspace(0, HEIGHT, 4 * NB_THREADS + 1).astype(int).tolist()  # 4 bands per thread: slow ones get shared
    fill = KERNEL.mandelbrot_lanes if lanes else KERNEL.mandelbrot

    def band(row0: int, row1: int) -> None:
        fill(left, top, pixel_size, WIDTH, row0, row1, max_iter, iterations.ctypes.data, last_abs_z.ctypes.data)

    list(POOL.map(band, rows[:-1], rows[1:]))
    yield 1.0
# ::endcode


r"""::md Threads in short
* *What it is.* The C++ strategy, running on all your CPU's cores. The picture is cut into strips of rows, and each
  core fills some of them.
* *Why it is faster.* The gain follows the number of cores, with some limits: sharing the work has a cost, and
  energy-efficient cores, where a CPU has them, are slower.
* *On the desktop: Python threads.* Each thread calls the C++ through `ctypes`, which releases the
  [GIL](https://docs.python.org/3/glossary.html#term-global-interpreter-lock) during the call. So the calls run in
  parallel, on all the cores.
* *In a browser.* Web Workers can handle multithreading (about 20% slower).
"""


r"""::md Web Workers
##### **The same C++ function, in Web Workers**
A browser gives Python a single thread. Web Workers are the browser's
threads: each has its own memory and its own copy of the WebAssembly module. The page starts one worker per core but
one, and keeps that one core for Python and the interface.

##### **Sharing the work fairly**
Not all rows cost the same: a pixel inside the set runs all 4096 iterations, a pixel far
outside escapes after a few. With one band per worker, the worker that gets the middle of the set would still work
while the others wait. So the picture is cut into 4 strips per worker, and each worker takes every Nth strip, spread
from the top of the picture to the bottom: each gets its share of the slow rows.

##### **Messages, not shared memory**
Each worker fills its strips in its own memory, and sends them back as messages. They
arrive between two frames, and their rows land in the arrays.

![[#Web Workers#code]]

##### **A browser may hide your cores**
The page asks the browser how many cores there are. Safari stops at 8, on a Mac
with 14.
::code
"""
def workers_strategy(iterations: np.ndarray, last_abs_z: np.ndarray, max_iter: int, lanes: bool = False) -> Progress:
    """In a browser: the same C++ in Web Workers (bench_web_workers.py). The bands come back between two frames.
    lanes: with the C++ function that computes 4 or 8 pixels together (the strategy "C++ tuned")"""
    left, top, pixel_size = grid()
    rows = np.linspace(0, HEIGHT, 4 * WORKERS.size + 1).astype(int).tolist()  # 4 bands per worker
    bands = list(zip(rows[:-1], rows[1:], strict=True))
    job = WORKERS.start(left, top, pixel_size, max_iter, bands, iterations, last_abs_z, lanes)
    while job.waiting:
        yield 1 - job.waiting / job.total
# ::endcode


r"""::md Web Workers in short
* *What it is.* The C++ strategy, running on all your CPU's cores. The picture is cut into strips of rows, and each
  core fills some of them.
* *Why it is faster.* The gain follows the number of cores, with some limits: sharing the work has a cost, and
  energy-efficient cores, where a CPU has them, are slower.
* *In a browser: Web Workers.* Python has one thread there. Each
  [Web Worker](https://developer.mozilla.org/en-US/docs/Web/API/Web_Workers_API) is a thread with its own memory
  and its own copy of the C++. It communicates by messages.
* *Try other browsers.* A browser may hide your number of cores, showing fewer than your machine actually has.
"""


# Its Compiler Explorer link holds today's bench_kernel.cpp (ARM64 clang -O3, one pane): remake it after a change
r"""::md Max
##### **The C++ function**
`mandelbrot_lanes()`, the second function of `bench_kernel.cpp`. Same arguments, same results as
the first one, but it computes 4 or 8 neighboring pixels together.

##### **What to look for**
* `for (int k = 0; k < N; ++k)` runs over the N pixels of a group. Their chains don't depend on each other, so the
  core works on one while it waits for another.
* `x[k] = active ? new_x : x[k];` is a choice, not a branch: both values are computed, and an escaped pixel keeps
  its value. With no jump inside the loop, the compiler can pack the N pixels into
  [SIMD](https://en.algorithmica.org/hpc/simd/) instructions: 2 doubles at once with NEON or WebAssembly, 4 with
  AVX2.
* `if (!any_active)` ends the group when all its pixels have escaped.

![[bench_kernel.cpp#Several pixels at once]]

##### **The call**
It is the call of C++ N threads, with this function in place of the first one:

![[#Max#code]]

##### **What the compiler made of it**
On an Apple M4, clang turns the loop into NEON instructions (`fmla.2d`,
`fcmge.2d`...): `.2d` means 2 doubles, so 8 pixels fill 4 registers. MSVC, the page's compiler on Windows, does not
vectorize this loop at all. [See both functions in Compiler Explorer](https://godbolt.org/z/55a9r8Wac), compiled
for ARM64: the simple one works on one double at a time, the tuned one on 2.

##### **Explicit SIMD types**
Written with clang and gcc's vector types, the loop gains a few percent more natively (4 to 8%
on the M4), and much more in WebAssembly: ×4 on one core, in place of ×3. They are an extension MSVC does not have,
so the page keeps plain C++.

##### **It can still be optimized**
The official strategies in this benchmark do not take any shortcut: every pixel iterates until it escapes or reaches
the limit, so that each strategy can be faithfully compared with the others.

Many shortcuts and optimizations are still possible. Click [[your_turn|Your turn]] to try and do better.
::code
"""
def tuned_strategy(iterations: np.ndarray, last_abs_z: np.ndarray, max_iter: int) -> Progress:
    """The C++, tuned: all the cores, and the C++ function that computes several pixels together"""
    on_all_cores = workers_strategy if IN_BROWSER else threads_strategy
    yield from on_all_cores(iterations, last_abs_z, max_iter, lanes=True)
# ::endcode


r"""::md Max in short
* *The simple loop wastes CPU cycles.* Each iteration needs the result of the one before. So the core
  [waits a few cycles](https://en.algorithmica.org/hpc/pipelining/) for each result, when it could start several
  operations per cycle.
* *Several pixels at once.* This loop computes 4 or 8 neighboring pixels together. Their chains don't depend on each
  other, so the core fills its waits with the other pixels' work. The compiler can also pack them into
  [SIMD](https://en.algorithmica.org/hpc/simd/) instructions: one instruction, several pixels.
* *No branch per pixel.* An escaped pixel just stops counting: the loop avoids
  [jumps](https://en.algorithmica.org/hpc/pipelining/branchless/) on purpose. This keeps it simple enough for the
  compiler to optimize.
* *1.5 to 3.7 times faster.* The number of cores and the math stay the same: only the loop's shape changes. The
  processor and the compiler decide how much that gains.
* *The price.* The code is a bit harder to read. And a group of pixels runs until its last pixel escapes: the pixels
  that escaped earlier keep computing for nothing. Removing that waste would be one more speedup, among many.
"""


r"""::md GPU
##### **A program per pixel**
The loop becomes a small [GLSL](https://thebookofshaders.com/01/) program, a fragment shader,
which the GPU runs once for each pixel, on thousands of pixels at once. Python sends the view's numbers (the corner,
the pixel size, the limit), draws a rectangle that covers the picture, and the GPU fills it. In a browser, Python
reaches WebGL through Pyodide's bridge to JavaScript. On the desktop, it goes through PyOpenGL.

> [!NOTE]
> The shader computes in float32: WebGL has no 64-bit floats, and the desktop runs the same text. A few pixels
> on the boundary differ from the other strategies, and a deep zoom would need more precision.

##### **How is it timed?**
* A drawing call only queues the work, and returns at once. So the strategy waits until the GPU is done, and the time
  includes that wait. On the desktop, it reads one pixel back. In a browser, it puts a fence after the pictures, and
  notes when the GPU passes it: on some phones (a Mali GPU), a pixel came back before the other pictures were done,
  and the GPU looked 90 times faster than it is. A speed above any GPU's (`MAX_GPU_SPEED`) is neither shown nor
  shared.
* The wait has a cost of its own, and one small picture leaves most of a GPU idle. So the strategy draws many
  pictures side by side into one large texture, up to 64, then waits once, and divides. In one call: each picture is
  a copy (an instance) of the same rectangle, which the vertex shader places in its tile. In a browser, each call
  from Python crosses Pyodide's bridge to JavaScript: 64 pictures in 64 calls cost the 4090 a seventh of its speed.
  Side by side, not one over the other: some GPUs skip a picture that the next one covers.
* A browser's clock may tick every millisecond only, and a fast card draws 64 pictures in about two of them. So a time
  is taken over a tenth of a second of such batches (`GPU_TIMING_SECONDS`).
* A graphics card that was idle speeds up under load, after a second or so: its first pictures can take twice as
  long as the next ones. So the strategy first computes pictures without timing them (`GPU_WARM_UP_SECONDS`). Then it
  goes on until half a second brings no better time (`GPU_MAX_SECONDS` at most), and keeps the best.

##### **Why 4096 iterations in the benchmark?**
A picture has fixed costs: the call, and the wait for the pixel. At 256
iterations they take most of the time, and two GPUs look alike. Try it with the band under the tracks: at a lower
limit, the GPU's speed drops.

##### **How close to the card's ceiling?**
An iteration has two parts: the step (`z = z^2 + c`) and the test of the escape. Tested at each iteration, the test
costs more than the step: a square root, comparisons and a branch.

So the shader tests the escape once every 32 iterations only. A pixel that escaped within a block goes back to the
block's start, and finishes one iteration at a time: its count stays exact. Until the block ends, an escaped z keeps
growing, up to infinity or NaN: the test compares the bits of `|z|^2`, which catches both.

The step is grouped so that each multiplication and its addition fuse into one instruction: four per step instead of
six. The rounding changes, so a few pixels on the boundary change, as between two GPUs. It is as accurate as before.

An RTX 4090 went from 1.75 T to 5.5 T iterations per second on the desktop, and from 1.3 T to 4.9 T in Chrome. An Apple
M4 Max went from 0.39 T to 1.16 T.

In theory, the 4090 could reach about 11 T iterations per second: 16 384 cores, each running one of the step's four
instructions per clock tick. The shader reaches half of it.

The loop itself is close to the card's limit. On a view inside the set, where every pixel runs all its iterations, the
4090 reaches 9 T: 89% of what it can do at that clock.

On the benchmark's picture, the gap comes from the picture itself:
* The GPU runs pixels in groups of 32, in lockstep. A pixel that escapes early waits, idle, for the last one of its
  group: about 13% of the cores here (our estimate).
* Most pixels escape after a few iterations, but each still computes a whole block of 32, then its color.

A profiler would probably find more. But those optimizations would make the shader harder to read, and specific to one
vendor.

![[#GPU#code]]

##### **This only scratches the surface**
WebGL, used here, draws pixels. Its successor,
[WebGPU](https://github.com/gpuweb/gpuweb/wiki/Implementation-Status), runs general GPU programs, and Chrome, Edge,
Safari and Firefox now ship it (Firefox not yet on Linux). With it, a web page can run a language model with no
server ([WebLLM](https://github.com/mlc-ai/web-llm), [Transformers.js](https://huggingface.co/blog/transformersjs-v4)),
or even train a small network ([jax-js](https://jax-js.com)). PyTorch does not run in the browser yet: Python
reaches the GPU through JavaScript, as this page does.
::code
"""
def gpu_strategy(iterations: np.ndarray, last_abs_z: np.ndarray, max_iter: int) -> Progress:
    """The same loop in a shader (bench_shader.py). The GPU computes the pixels at once, into a texture that ImGui
    shows: the picture never comes back to Python, and the arrays stay empty."""
    left, top, pixel_size = grid()
    timing = GPU.start_timing(left, top, pixel_size, max_iter, GPU_TIMING_SECONDS)
    while not timing.advance():  # in a browser, the GPU's fences signal between the page's frames
        yield 0.5
    yield 1.0
# ::endcode


r"""::md GPU in short
* *What it is.* The same loop as a [GLSL shader](https://thebookofshaders.com/01/), run by
  [WebGL](https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API) in a browser, and by OpenGL on the desktop.
  The picture stays on the GPU: the page shows the shader's texture.
* *Why it is fast.* A GPU has thousands of small cores. It runs the shader once per pixel, on many pixels at once.
* *It shines on heavy work.* Sending the work and waiting for the answer cost the same, however much the GPU
  computes. At 4096 iterations, that cost is negligible. Try 64 in the band under the tracks: that cost takes most of
  the time, and the GPU's speed multiplier drops.
"""


r"""::md JavaScript
##### **Plain JavaScript**
No WebAssembly, no library: the browser's
[JIT](https://en.wikipedia.org/wiki/Just-in-time_compilation) compiles this function while it runs. It is the C++
loop, line for line. JavaScript has no complex numbers, so z is written as x and y, and |z| is compared without a
square root.

![[bench_loop.js]]

##### **Why the JIT does well here**
Every value in the loop is a number, and the arrays are typed arrays. Since the types
never change, the JIT can compile the loop to machine code close to what a C++ compiler makes.

##### **The call from Python**
Pyodide lets Python call a JavaScript function like a Python one. The function fills two
typed arrays, and Python copies them into its NumPy arrays. The time includes that copy.

![[#JavaScript#code]]

##### **Each browser has its own JIT**
Chrome has V8, Firefox SpiderMonkey, and Safari JavaScriptCore. Try this page in another browser.
::code
"""
def javascript_strategy(iterations: np.ndarray, last_abs_z: np.ndarray, max_iter: int) -> Progress:
    """In a browser: the same loops in plain JavaScript (bench_loop.js), which fills two typed arrays"""
    left, top, pixel_size = grid()
    JS_LOOP(left, top, pixel_size, WIDTH, HEIGHT, max_iter, JS_ITERATIONS, JS_LAST_ABS_Z)
    JS_ITERATIONS.assign_to(iterations)
    JS_LAST_ABS_Z.assign_to(last_abs_z)
    yield 1.0
# ::endcode


r"""::md JavaScript in short
* *What it is.* The same two loops, written in plain JavaScript: no WebAssembly, no library. Python calls the
  function through Pyodide.
* *Why it is fast.* The browser's [JIT](https://en.wikipedia.org/wiki/Just-in-time_compilation) compiles a hot loop
  to machine code while it runs. Here, it is as fast as the C++.
* *Years of work.* Browsers have raced on JavaScript's speed since 2008. asm.js, then WebAssembly, came out of
  that race.
* *Try it on battery.* Chrome's energy saver keeps the JIT in a slower tier: on a laptop, this strategy lost about 30%.
"""


# ======================================================================================================================
#    Loading the C++: compiled at the first run, into the temporary folder. In a browser, compiled beforehand.
# ======================================================================================================================
def run_command(command: str | list[str]) -> subprocess.CompletedProcess[str]:
    """Runs a command (a string: through the shell), and captures what it prints, as text. On Windows, a compiler
    prints in the console's code page, with accents in a localized system: read as such, and never an error."""
    return subprocess.run(command, shell=isinstance(command, str), capture_output=True, text=True, errors="replace",
                          encoding="oem" if sys.platform == "win32" else None)


def msvc_setup() -> str | None:
    """Windows: the command that sets up MSVC before `cl`. Empty when `cl` is already there (a Developer
    Command Prompt). Else Visual Studio's vcvarsall.bat: in VISUAL_STUDIO, or where vswhere.exe finds it."""
    if shutil.which("cl"):
        return ""
    folder = VISUAL_STUDIO
    installer = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Microsoft Visual Studio"
    vswhere = installer / "Installer" / "vswhere.exe"  # installed with Visual Studio, always there
    if not folder and vswhere.exists():
        found = run_command([str(vswhere), "-latest", "-products", "*", "-property", "installationPath"])
        folder = found.stdout.strip()
    vcvarsall = Path(folder) / "VC" / "Auxiliary" / "Build" / "vcvarsall.bat"
    if not folder or not vcvarsall.exists():
        return None
    arch = "arm64" if sysconfig.get_platform().endswith("arm64") else "x64"  # the library matches this Python
    return f'call "{vcvarsall}" {arch} >nul && '


# ::code Compile
def load_kernel() -> tuple[Any, str]:
    """Compiles bench_kernel.cpp (once: again when it changes), and loads it. Returns the library and "", or
    None and the reason. In a browser: the WebAssembly module that build_wasm.sh compiled."""
    source = HERE / "bench_kernel.cpp"
    # One library per version of the file, and per platform (an ARM64 and an x64 Python can share a machine)
    name = f"bench_kernel_{int(source.stat().st_mtime)}_{sysconfig.get_platform()}_native"
    extension = ".dll" if sys.platform == "win32" else ".so"
    library = Path(tempfile.gettempdir()) / (name + extension)
    prebuilt = HERE / ("bench_kernel_prebuilt" + extension)  # shipped by a package of this demo: nothing to compile
    if IN_BROWSER:
        library = HERE / "bench_kernel.wasm"
    elif prebuilt.exists():
        library = prebuilt
    elif not library.exists():
        if sys.platform == "win32":
            setup = msvc_setup()
            if setup is None:
                return None, "No Visual Studio found: set VISUAL_STUDIO at the top of mandelbench.py."
            obj = library.with_suffix(".obj")
            command = f'{setup}cl /O2 /LD /nologo "{source}" /Fe"{library}" /Fo"{obj}"'
        else:
            # On x86, for this machine's own processor: its widest SIMD instructions (AVX2: 4 doubles at once).
            # An ARM processor's are always on
            native = " -march=native" if platform.machine() in ("x86_64", "AMD64") else ""
            command = f'c++ -O3{native} -shared -fPIC "{source}" -o "{library}"'
        compiled = run_command(command)
        if compiled.returncode != 0:
            return None, f"The C++ did not compile:\n{command}\n{compiled.stdout}{compiled.stderr}"
    kernel = ctypes.CDLL(str(library))
    for function in (kernel.mandelbrot, kernel.mandelbrot_lanes):
        function.argtypes = [ctypes.c_double] * 3 + [ctypes.c_int] * 4 + [ctypes.c_void_p] * 2
    return kernel, ""
# ::endcode Compile


KERNEL, KERNEL_ERROR = load_kernel()
POOL = ThreadPoolExecutor(NB_THREADS)  # its threads start at the first call (never, in a browser)
WORKERS: Any = None  # in a browser: the Web Workers
JS_LOOP: Any = None  # in a browser: the function of bench_loop.js, and the two arrays it fills
JS_ITERATIONS: Any = None
JS_LAST_ABS_Z: Any = None
if IN_BROWSER:
    from js import Float32Array, Function, Int32Array  # type: ignore
    from bench_web_workers import WorkerPool

    WORKERS = WorkerPool()
    JS_LOOP = Function.new((HERE / "bench_loop.js").read_text() + "\nreturn mandelbrot;")()
    JS_ITERATIONS, JS_LAST_ABS_Z = Int32Array.new(WIDTH * HEIGHT), Float32Array.new(WIDTH * HEIGHT)

from bench_shader import ESCAPE_FUNCTION, FRAGMENT_SHADER  # noqa: E402

GPU: Any = None  # the GPU strategy's shader and its texture. Made at the first frame: see make_gpu()
GPU_ERROR = ""  # why this machine has no GPU strategy ("": it has one)
try:
    if IN_BROWSER:
        from bench_webgl import GpuPicture
    else:
        from bench_opengl import GpuPicture  # the same class, with OpenGL
except ImportError:
    GPU_ERROR = "pip install PyOpenGL"


def make_gpu() -> None:
    """Makes the GPU strategy's picture. Called inside a frame: on the desktop, the app's OpenGL context exists only
    once the app runs. Where it fails, the machine keeps its other strategies, and the GPU's card tells why."""
    global GPU, GPU_ERROR
    try:
        GPU = GpuPicture(WIDTH, HEIGHT, PALETTE, ESCAPE_RADIUS, NOT_YET)
    except Exception as error:  # an app that does not draw with OpenGL, a driver older than the shader...
        GPU_ERROR = (str(error).strip() or type(error).__name__).splitlines()[0]


# ======================================================================================================================
#    Running the strategies in turn, and timing them
# ======================================================================================================================
@dataclass
class Strategy:
    name: str  # on its card
    compute: Callable[[np.ndarray, np.ndarray, int], Progress]
    section: str  # its text and its code: a ::md section of this file
    files: list[str] = field(default_factory=list)  # its other files: each one unfolds under its text
    needs_cpp: bool = False
    on_gpu: bool = False  # its picture is a texture of the GPU, not the arrays
    # A strategy computed out of Python's thread (Web Workers) gives its own time, in seconds: the frames drawn while
    # it waits do not count. The GPU gives the time of one picture out of many.
    own_time: Callable[[], float] | None = None
    benchmark_max_iter: int = FAST_MAX_ITER  # its iterations per pixel, at most, in the benchmark


def make_all_cores_strategy() -> Strategy:
    """The C++ on all the cores: Web Workers in a browser, threads on the desktop"""
    if IN_BROWSER:
        return Strategy(f"C++, {WORKERS.size} threads", workers_strategy, "Web Workers",
                    ["bench_web_workers.py", "bench_worker.js"], needs_cpp=True,
                    own_time=lambda: float(WORKERS.job.seconds()))
    return Strategy(f"C++, {NB_THREADS} threads", threads_strategy, "Threads", needs_cpp=True)


def make_tuned_strategy() -> Strategy:
    """The C++, tuned: all the cores, and its loop written for the processor (mandelbrot_lanes)"""
    own_time = (lambda: float(WORKERS.job.seconds())) if IN_BROWSER else None
    return Strategy("C++ tuned", tuned_strategy, "Max", needs_cpp=True, own_time=own_time)


def python_sample(result: "Result", max_iter: int) -> Progress:
    """Plain Python on one row in SAMPLE_ROWS, spread from the top of the picture to its bottom: Python's speed,
    within a few percent, in a fraction of the full run's time. The speedups compare with it until the full run is
    done. A warm-up comes first, on fewer rows, and does not count."""
    arrays = result.iterations, result.last_abs_z
    for _ in python_strategy(*arrays, max_iter, range(WARM_UP_ROWS // 2, HEIGHT, WARM_UP_ROWS)):
        yield 0.0
    seconds, start = 0.0, time.perf_counter()
    for progress in python_strategy(*arrays, max_iter, range(SAMPLE_ROWS // 2, HEIGHT, SAMPLE_ROWS)):
        seconds += time.perf_counter() - start  # the computation only, as for every strategy: not the frames between
        yield progress
        start = time.perf_counter()
    if seconds > 0:  # a clock that reads wrong may give none
        Race.python_speed_so_far = float(result.iterations[SAMPLE_ROWS // 2::SAMPLE_ROWS].sum()) / seconds


STRATEGIES = [  # from the slowest to the fastest
    Strategy("Plain Python", python_strategy, "Python", benchmark_max_iter=SLOW_MAX_ITER),
    Strategy("NumPy", numpy_strategy, "NumPy", benchmark_max_iter=SLOW_MAX_ITER),
    Strategy("C++", cpp_strategy, "Cpp", ["build_wasm.sh"], needs_cpp=True),  # its text shows bench_kernel.cpp
    make_all_cores_strategy(),
    make_tuned_strategy(),
]
if IN_BROWSER:  # one more strategy, at its place
    STRATEGIES.insert(2, Strategy("JavaScript", javascript_strategy, "JavaScript"))  # its text shows bench_loop.js
STRATEGIES.append(Strategy("GPU", gpu_strategy, "GPU",
                           ["bench_webgl.py" if IN_BROWSER else "bench_opengl.py", "bench_shader.py"],
                           on_gpu=True, own_time=lambda: float(GPU.seconds)))
PYTHON = 0  # plain Python's place in STRATEGIES: the speedups compare with its speed


@dataclass
class Lack:
    """What a strategy lacks on this machine: it does not run, and its card says so"""
    in_short: str  # in place of the card's speedup: "No C++"
    reason: str  # in place of its speed, in a line


def strategy_lack(strategy: Strategy) -> Lack | None:
    """What this strategy lacks to run on this machine: a C++ compiler, PyOpenGL, a GPU that takes the shader. Most
    often nothing."""
    if strategy.needs_cpp and KERNEL is None:
        return Lack("No C++", KERNEL_ERROR.splitlines()[0])
    if strategy.on_gpu and GPU_ERROR:
        return Lack("No GPU", GPU_ERROR)
    return None


@dataclass
class Result:
    """What a strategy computed, and its time"""
    iterations: np.ndarray = field(default_factory=lambda: np.full((HEIGHT, WIDTH), -1, np.int32))  # -1: not yet
    last_abs_z: np.ndarray = field(default_factory=lambda: np.zeros((HEIGHT, WIDTH), np.float32))
    rgb: np.ndarray = field(default_factory=lambda: np.full((HEIGHT, WIDTH, 3), NOT_YET, np.uint8))
    progress: float = 0.0
    best: float | None = None  # its best time, in seconds
    runs: int = 0  # how many times it ran
    changed: bool = True  # its picture must be shown again


WORK: dict[int, int] = {}  # the iterations that the picture takes, for each limit: counted by the first strategy done


class Race:
    """Runs the strategies in turn, never at once: they would share the cores. A time counts the computation only,
    not the frames drawn meanwhile.

    The benchmark runs each strategy at its own limit of iterations. A play runs them all at the same one.

    Plain Python runs last: it is the long one. The strategies before it need its speed, for their speedups: they take
    the last one known, python_speed_so_far."""

    # Python's speed in the last benchmark that finished it and, before any did, in the sample of the first one
    # (python_sample). Until a race's own Python is done, its speedups compare with this one, and start with "≈":
    # Python's speed barely depends on the limit.
    python_speed_so_far: float | None = None

    def __init__(self, play_max_iter: int | None = None) -> None:
        self.play_max_iter = play_max_iter  # a play: the limit of all its strategies. None: the benchmark
        self.start()

    def max_iter(self, i: int) -> int:
        """A strategy's iterations per pixel, at most"""
        return STRATEGIES[i].benchmark_max_iter if self.play_max_iter is None else self.play_max_iter

    def start(self) -> None:
        self.results = [Result() for _ in STRATEGIES]
        # The strategies still to run, in turn
        self.waiting = [i for i in range(len(STRATEGIES)) if i != PYTHON] + [PYTHON]
        # Before the strategies, when no speed of Python is known yet: its sample. None: done, or not needed
        self.sample: Progress | None = None
        if Race.python_speed_so_far is None:
            self.sample = python_sample(self.results[PYTHON], self.max_iter(PYTHON))
        self.run: Progress | None = None
        self.run_seconds = 0.0  # the time of this run, so far
        self.started: int | None = None  # the strategy whose first run has started
        self.strategy_start = 0.0  # when it started
        self.warm_ups = 0  # the GPU strategy: its runs that warmed the card up, and did not count
        self.time_to_beat = 0.0  # the GPU strategy: its time at its last clear gain
        self.last_gain = 0.0  # the GPU strategy: when its time last got clearly better

    def running(self) -> int | None:
        """The strategy that runs, or None once all are done"""
        if self.sample is not None:
            return PYTHON
        return self.waiting[0] if self.waiting else None

    def is_computing(self) -> bool:
        """It has work for the next frame: a strategy to run"""
        return self.sample is not None or bool(self.waiting)

    def has_every_figure(self) -> bool:
        """Every strategy has its speed, plain Python at least from its sample: only its full run may be left"""
        return self.sample is None and all(i == PYTHON for i in self.waiting)

    def advance_sample(self, slice_end: float) -> None:
        """Python's sample, for one frame"""
        result = self.results[PYTHON]
        for _ in range(FRAME_MAX_SLICES):
            if self.sample is None or time.perf_counter() >= slice_end:
                break
            progress = next(self.sample, None)
            if progress is None:
                self.sample = None
            result.progress = progress or 0.0  # 0 at the end: the full run will start from there
        self.picture(PYTHON)

    def advance(self) -> None:
        """Computes for SLICE_SECONDS at most: called at each frame"""
        slice_end = time.perf_counter() + SLICE_SECONDS
        if self.sample is not None:
            self.advance_sample(slice_end)
            return
        filling: int | None = None  # a strategy in its first run: its picture shows it as it fills
        for _ in range(FRAME_MAX_SLICES):
            if not self.is_computing() or time.perf_counter() >= slice_end:
                break
            i = self.waiting[0]
            strategy, result = STRATEGIES[i], self.results[i]
            if strategy_lack(strategy) is not None:
                self.waiting.pop(0)
                continue
            if self.run is None:
                if self.started != i:
                    self.started, self.strategy_start, self.warm_ups = i, time.perf_counter(), 0
                self.run = strategy.compute(result.iterations, result.last_abs_z, self.max_iter(i))
                self.run_seconds = 0.0
            start = time.perf_counter()
            progress = next(self.run, None)
            self.run_seconds += time.perf_counter() - start
            if progress is None:  # this run is done
                seconds = self.run_seconds if strategy.own_time is None else strategy.own_time()
                self.finish(seconds)
                if seconds <= 0:  # a run that the clock did not see: it may read wrong, and the frame ends here
                    break
                continue
            result.progress = progress
            if strategy.on_gpu:  # its picture is there at once: its card tells how far its warm-up is
                result.progress = min(1.0, (time.perf_counter() - self.strategy_start) / GPU_WARM_UP_SECONDS)
            if result.best is None:
                filling = i
            if strategy.own_time is not None:
                break  # its results arrive between two frames
        if filling is not None and self.results[filling].best is None:
            self.picture(filling)

    def picture(self, i: int) -> None:
        """The picture of what a strategy computed so far"""
        result = self.results[i]
        result.rgb, result.changed = colors(result.iterations, result.last_abs_z, self.max_iter(i)), True

    def finish(self, seconds: float) -> None:
        """A run is done. A strategy runs again until REPEAT_SECONDS have passed, and keeps its best time. The GPU
        strategy goes on while its time gets better."""
        i, now = self.waiting[0], time.perf_counter()
        result = self.results[i]
        warming_up = now - self.strategy_start < GPU_WARM_UP_SECONDS and self.warm_ups < STRATEGY_MAX_RUNS
        if STRATEGIES[i].on_gpu and warming_up:
            # A graphics card that was idle raises its clocks after a second or so of work: until then, its pictures
            # can take twice the time of the next ones. These first runs warm it up, and do not count.
            self.run = None
            self.warm_ups += 1
            return
        if result.best is None:
            self.picture(i)  # the picture is the first run's: the next ones only time it
            if not STRATEGIES[i].on_gpu:
                WORK.setdefault(self.max_iter(i), int(result.iterations.sum()))
        if result.best is None or seconds < (1 - CLEAR_GAIN) * self.time_to_beat:
            self.time_to_beat, self.last_gain = seconds, now
        result.best = seconds if result.best is None else min(result.best, seconds)
        result.runs += 1
        if i == PYTHON and self.play_max_iter is None:
            Race.python_speed_so_far = self.speed(PYTHON)
        self.run = None
        # The GPU is warm by now. A card may still speed up: the strategy ends once REPEAT_SECONDS bring no clear gain
        if STRATEGIES[i].on_gpu:
            is_done = now - self.last_gain > REPEAT_SECONDS or now - self.strategy_start > GPU_MAX_SECONDS
        else:
            # Twice at least: a browser optimizes compiled code while it runs, and the first run can take twice the
            # time of the next ones. Plain Python is interpreted: once is enough when it is long.
            ran_enough = i == PYTHON or result.runs >= 2
            is_done = ran_enough and now - self.strategy_start > REPEAT_SECONDS
        if is_done or result.runs >= STRATEGY_MAX_RUNS:
            self.waiting.pop(0)

    def speed(self, i: int) -> float | None:
        """A strategy's speed, in iterations per second: the iterations of its picture, over its best time. None until
        both are known. The GPU fills no array: its picture is the one that the other strategies count, at the same
        limit."""
        work, best = WORK.get(self.max_iter(i)), self.results[i].best
        if not work or not best or self.timing_looks_wrong(i):
            return None
        return work / best

    def timing_looks_wrong(self, i: int) -> bool:
        """A GPU faster than any GPU can be (MAX_GPU_SPEED): its time is wrong"""
        work, best = WORK.get(self.max_iter(i)), self.results[i].best
        if not STRATEGIES[i].on_gpu or not work or not best:
            return False
        return work / best > MAX_GPU_SPEED


def colors(iterations: np.ndarray, last_abs_z: np.ndarray, max_iter: int) -> np.ndarray:
    """The picture, in RGB. The iterations minus log2(log2|z|) vary smoothly from a pixel to the next: no bands."""
    smooth = iterations + 1 - np.log2(np.log2(np.maximum(last_abs_z, 2.0)))
    t = 0.45 * np.log2(1 + np.maximum(smooth, 0) / 6) % 1.0
    rgb = np.stack([np.interp(t, [at for at, _ in PALETTE], [color[k] for _, color in PALETTE]) for k in range(3)],
                   axis=-1)
    rgb[iterations >= max_iter] = 0  # the set itself, in black
    rgb[iterations < 0] = NOT_YET
    return rgb.astype(np.uint8)


BENCHMARK = Race()  # it runs at the start, and its figures stay on the cards
PLAY: Race | None = None  # a play: all the strategies at the limit chosen in the band. None: the band is on "Benchmark"


def current_race() -> Race:
    """The race that runs, and whose pictures the cards show: the play, or the benchmark"""
    return PLAY or BENCHMARK


RUNS = bench_runs.SharedRuns(BENCHMARK_VERSION)  # the runs that visitors shared, and the way to share this machine's
AUTOMATION = bench_runs.Automation()  # for a script that drives the page: what it asks, and what it is told
MACHINE: dict[str, Any] = {}  # what the page can tell of this machine (bench_runs.machine): found once
# A strategy's speed in a shared run, by the strategy's section
SHARED_SPEED = {"Python": "python_speed", "NumPy": "numpy_speed", "JavaScript": "javascript_speed",
                "Cpp": "cpp_speed", "Threads": "threads_speed", "Web Workers": "threads_speed",
                "Max": "cpp_max_speed", "GPU": "gpu_speed"}


@dataclass
class RunsLook:
    """How the shared runs are shown: the view, the plot's kind, the filters that the views share, and the run picked
    in the table"""
    view: int = ALL_RUNS_VIEW  # in COMPARE_VIEWS: the dots of every run first
    hovered_id: int | None = None  # the run under the mouse in the table, at the last frame: the plot draws it faintly
    kind: int = AS_DOTS  # the plot's kind, in PLOT_KINDS
    linear: bool = False  # the plot's scale. Log at the start: the speeds span six decades
    search: str = ""  # the runs to show: those whose machine or tag holds this text ("": all of them)
    device: int = 0  # in DEVICE_FILTERS
    runs_in: str = ""  # a browser's name, or "Desktop Python" ("": all of them)
    system: str = ""  # "": all of them
    like_with_like: bool = True  # You are here: a browser run against browser runs, a desktop run against desktop runs
    picked_id: int | None = None
    sort_strategy: int | None = None  # the table: the strategy whose speed sorts it (None: the newest run first)
    fastest_first: bool = True  # the table: the order of a sort

    def shows(self, run: bench_runs.Run) -> bool:
        """This run passes the filters"""
        is_mobile = run.device != "computer"
        of_device = self.device == 0 or is_mobile == (DEVICE_FILTERS[self.device] == "Mobile")
        is_searched = self.search.strip().lower() in run.shown_name().lower()
        return (of_device and is_searched and self.runs_in in ("", run.runs_in_family())
                and self.system in ("", run.system))


LOOK = RunsLook()


def own_run() -> dict[str, Any] | None:
    """This machine's run of the benchmark, as it is shared: what the machine is, and each strategy's speed (None for
    a strategy that did not run here). None until the benchmark is done."""
    if BENCHMARK.running() is not None or BENCHMARK.speed(PYTHON) is None:
        return None
    if not MACHINE:
        threads = WORKERS.size if IN_BROWSER else NB_THREADS
        MACHINE.update(bench_runs.machine(threads, GPU.renderer() if GPU is not None else ""))
    speeds = {SHARED_SPEED[strategy.section]: BENCHMARK.speed(i) for i, strategy in enumerate(STRATEGIES)}
    return MACHINE | {speed: speeds.get(speed) for speed in bench_runs.SPEEDS}


# ======================================================================================================================
#    The GUI. Four places: Benchmark (the title, the strategies' rows and their band, with the comparison beside them on
#    a wide window), Compare, Code (the demo's files) and About. A strategy's page covers the rows.
# ======================================================================================================================
TITLE_LINES = ["How fast can Python", "and your computer be?"]  # the title, as a narrow window shows it
TITLE = " ".join(TITLE_LINES)
SUBTITLE = "Climb the ladder from plain Python to the GPU, then try to make it even faster."
ROUGHLY = "\u2248"  # before a figure that compares with a speed of Python not final yet. A "~" reads as a minus when small
THIN_SPACE = "\u2009"  # between the thousands of a count
PLAYGROUND_URL = "https://imgui-bundle.pages.dev/playground/?demo=mandelbench"
ARTICLE_URL = "https://codeballads.studio/how-fast-can-python-and-your-computer-be/"  # the article about the first runs, linked from About
GITHUB_URL = ("https://github.com/pthom/imgui_bundle/tree/main/bindings/imgui_bundle/demos_python/playground/"
              "examples/explorables/mandelbench")
SOURCES = sorted((path.name for path in HERE.iterdir() if path.suffix in (".py", ".cpp", ".js", ".sh")),
                 key=lambda name: (name != "mandelbench.py", name))  # the files of the demo, this one first


# The page's places, with their icons: the bar at the bottom of a narrow window switches them, or the rail of a wide one
PLACES = [("Benchmark", icons_fontawesome_6.ICON_FA_CHART_SIMPLE), ("Compare", icons_fontawesome_6.ICON_FA_CHART_LINE),
          ("Your turn", icons_fontawesome_6.ICON_FA_FLAG_CHECKERED), ("Code", icons_fontawesome_6.ICON_FA_CODE),
          ("About", icons_fontawesome_6.ICON_FA_CIRCLE_INFO)]
BENCHMARK_PLACE, COMPARE_PLACE, YOUR_TURN_PLACE, CODE_PLACE, ABOUT_PLACE = range(len(PLACES))


@dataclass
class Navigation:
    """Where the visitor is: one of the PLACES. On Benchmark, a strategy's page may cover the cards: the text of a
    strategy, with its code."""
    place: int = BENCHMARK_PLACE
    strategy: int | None = None  # on Benchmark: the strategy whose page covers the cards (None: the cards)
    file: str = SOURCES[0]  # the file that Code shows
    just_opened: bool = False  # it changed since the last frame: the page shows from its top
    in_history: bool = False  # a place and a page go into the browser's history: its Back button returns to them
    card_in_history: bool = False  # the history's last entry is an open card's: Back closes the card
    pops_to_ignore: int = 0  # the page's own steps back in the history (a card closed in the page): nothing to show

    def go(self, place: int, strategy: int | None = None) -> None:
        """To a place, or a strategy's page, into the history with its address: in place of an open card's entry, which
        it closes"""
        self.show(place, strategy)
        if self.in_history:
            from js import window  # type: ignore[import-not-found]
            add = window.history.replaceState if self.card_in_history else window.history.pushState
            add(f"{place} {strategy}", "", address_of(place, strategy))
            self.card_in_history = False

    def card_opened(self) -> None:
        """A card opens: an entry in the history, which Back pops to close it, and not to leave the page"""
        if self.in_history:
            from js import window  # type: ignore[import-not-found]
            window.history.pushState(f"{self.place} {self.strategy} card", "")
            self.card_in_history = True

    def card_closed(self) -> None:
        """A card closed in the page (Close, its ×, the veil, Esc): its entry leaves the history"""
        if self.card_in_history:
            from js import window  # type: ignore[import-not-found]
            self.card_in_history = False
            self.pops_to_ignore += 1
            window.history.back()

    def show(self, place: int, strategy: int | None = None) -> None:
        self.place, self.strategy, self.just_opened = place, strategy, True


Box = tuple[ImVec2, ImVec2]  # a rectangle of the screen: its top left corner, and its bottom right one
NAV = Navigation()

# In an address, a strategy's page (?page=numpy), by its section, and a view (?view=compare), by its place
PAGE_NAMES = {"Python": "python", "NumPy": "numpy", "JavaScript": "javascript", "Cpp": "cpp", "Web Workers": "threads",
              "Threads": "threads", "Max": "tuned", "GPU": "gpu"}
VIEW_NAMES = {BENCHMARK_PLACE: "benchmark", COMPARE_PLACE: "compare", YOUR_TURN_PLACE: "your_turn", CODE_PLACE: "code",
              ABOUT_PLACE: "about"}


def place_named(name: str) -> tuple[int, int | None] | None:
    """The place and the strategy's page of this name (numpy, compare), or None"""
    for i, strategy in enumerate(STRATEGIES):
        if PAGE_NAMES[strategy.section] == name:
            return BENCHMARK_PLACE, i
    for place, view in VIEW_NAMES.items():
        if view == name:
            return place, None
    return None


def place_asked(query: str) -> tuple[int, int | None] | None:
    """The place and the strategy's page that an address's query asks for (?page=numpy, ?view=compare), or None"""
    asked = dict(parse_qsl(query.lstrip("?")))
    return place_named(asked.get("page", "")) or place_named(asked.get("view", ""))


def address_of(place: int, strategy: int | None) -> str:
    """The visitor's address for a place or a strategy's page: its other parameters kept (?demo=, ?auto=). Its path is
    the visitor's, also behind a <base href> (codeballads.studio/mandelbench/)."""
    from js import window  # type: ignore[import-not-found]
    kept = [(key, value) for key, value in parse_qsl(str(window.location.search).lstrip("?"))
            if key not in ("page", "view")]
    if strategy is not None:
        kept.append(("page", PAGE_NAMES[STRATEGIES[strategy].section]))
    elif place != BENCHMARK_PLACE:
        kept.append(("view", VIEW_NAMES[place]))
    return str(window.location.pathname) + (f"?{urlencode(kept)}" if kept else "")


def open_page_link(name: str) -> None:
    """A link to a page in a text, a wikilink: [[numpy|NumPy]] opens that strategy's page here, [[compare|Compare]]
    a view, [[bench_kernel.cpp]] that file in Code. (Not a markdown link: a callback of ours for those would take
    from the web links the browser's own tap handler, without which Safari blocks their new tab.)"""
    global SHORT_NOTE
    if name in SOURCES:
        NAV.file = name
        if NAV.place != CODE_PLACE:
            NAV.go(CODE_PLACE)
        return
    asked = place_named(name)
    if asked is not None:
        SHORT_NOTE = None  # a card's link: the page takes the card's place
        NAV.go(*asked)


def follow_browser_history() -> None:
    """On the page of its own, in a browser: the browser's Back and Forward buttons move between the places and the
    strategies' pages that the visitor went to. Not in the playground: the demo runs inside the playground's own
    page."""
    from js import window  # type: ignore[import-not-found]
    from pyodide.ffi import create_proxy  # type: ignore[import-not-found]
    if "/playground/" in str(window.location.pathname):
        return

    def went_back_or_forward(event: Any) -> None:
        global OPENING
        hello_imgui.request_refresh()
        if NAV.pops_to_ignore:  # the page stepped back itself, for a card closed in the page
            NAV.pops_to_ignore -= 1
            return
        if NAV.card_in_history:  # Back, while a card was open: it closes, and the page stays
            NAV.card_in_history = False
            close_short_note(from_history=True)
            close_your_turn_card(from_history=True)
            close_full_screen(from_history=True)
            OPENING = None  # a card on its way to its strategy's page stops there
            return
        place, strategy = str(event.state or f"{BENCHMARK_PLACE} None").split()[:2]  # a card's entry: its place
        NAV.show(int(place), None if strategy == "None" else int(strategy))
        OPENING = None  # a row on its way to its page stops there

    # The page's first entry: the benchmark. A page asked by the address goes over it: Back returns to the tracks
    window.history.replaceState(f"{BENCHMARK_PLACE} None", "", address_of(BENCHMARK_PLACE, None))
    window.addEventListener("popstate", create_proxy(went_back_or_forward))
    NAV.in_history = True


if IN_BROWSER:
    from js import window as _window  # type: ignore[import-not-found]
    asked_by_address = place_asked(str(_window.location.search))  # read before the history's first entry drops it
    follow_browser_history()
    if asked_by_address is not None:
        NAV.go(*asked_by_address)
draw_seconds = 0.0  # the time to draw the page, averaged over the last frames drawn while the page did not idle
idles_by_default: bool | None = None  # whether the page idles when nothing moves, as its runner was set (None: unknown)
place_box: Box | None = None  # the room of the current place, at this frame: a strategy's page fills it


@dataclass
class Opening:
    """A tapped row that grows into its strategy's page, then the page's content that fades in"""
    strategy: int
    row: Box  # where the row was
    since: float  # when it was tapped (imgui.get_time())

    def grown(self) -> float:
        """How far the row has grown, from 0 to 1"""
        return min(1.0, (imgui.get_time() - self.since) / GROW_SECONDS)

    def shown(self) -> float:
        """How far the page's content has faded in, from 0 to 1"""
        return float(np.clip((imgui.get_time() - self.since - GROW_SECONDS) / FADE_SECONDS, 0.0, 1.0))


OPENING: Opening | None = None  # None: no row is opening
band_height = 0.0  # the band's height at the last frame: the rows get the rest


def seconds_text(seconds: float) -> str:
    """Three digits: 2.41 s, 895 ms, 31.7 ms, 1.84 ms"""
    if seconds >= 1:
        return f"{seconds:.2f} s"
    ms = seconds * 1000
    return f"{ms:.0f} ms" if ms >= 100 else f"{ms:.1f} ms" if ms >= 10 else f"{ms:.2f} ms"


def count_text(count: float) -> str:
    """A count, its thousands set apart by a thin space: 153 600. Never a comma: half of the readers take it for
    a decimal mark."""
    return f"{count:,.0f}".replace(",", THIN_SPACE)


def speed_text(speed: float) -> str:
    """Two or three digits, in thousands (k), millions (M), billions (G) or trillions (T): 7.9 M, 126 M, 4.2 G,
    1.6 T. A speed that would take four digits goes to the next unit."""
    units = (("T", 1e12), ("G", 1e9), ("M", 1e6))
    unit, size = next(((u, s) for u, s in units if speed >= 0.9995 * s), ("k", 1e3))  # 999.6 M reads 1.0 G
    value = speed / size
    return f"{value:.1f} {unit}" if round(value, 1) < 10 else f"{value:.0f} {unit}"


def speedup_text(race: Race, i: int) -> str:
    """How many times faster than plain Python a strategy is, in a race, in three digits at most: "527x", "49 800x".
    Until that race's own Python is done, the strategy compares with the last speed of Python that is known
    (Race.python_speed_so_far), and the text starts with "≈". Not known yet: ""."""
    speed, python_speed = race.speed(i), race.speed(PYTHON)
    reference = python_speed or Race.python_speed_so_far
    if not speed or not reference:
        return ""
    speedup = float(f"{speed / reference:.3g}")  # three digits: the times behind it are no finer
    return f"{'' if python_speed else ROUGHLY}{count_text(speedup)}x"


def mix(color: ImVec4, other: ImVec4, share: float) -> ImVec4:
    """A color, this far towards another one, opaque"""
    return ImVec4(color.x + share * (other.x - color.x), color.y + share * (other.y - color.y),
                  color.z + share * (other.z - color.z), 1.0)


def ground(contrast: float) -> ImVec4:
    """The window's background, this far towards the text's color: lighter in a dark theme, darker in a light one"""
    return mix(imgui.get_style_color_vec4(imgui.Col_.window_bg), imgui.get_style_color_vec4(imgui.Col_.text), contrast)


def dimmed_text(text: str) -> None:
    """A wrapped text, in the color of disabled text"""
    imgui.push_style_color(imgui.Col_.text, imgui.get_style_color_vec4(imgui.Col_.text_disabled))
    imgui.text_wrapped(text)
    imgui.pop_style_color()


def info_badge() -> None:
    """An (i) on a disc, BADGE_EM wide, centered on the last item"""
    diameter = em_size(BADGE_EM)
    draw, center = imgui.get_window_draw_list(), (imgui.get_item_rect_min() + imgui.get_item_rect_max()) * 0.5
    white = imgui.get_color_u32((1.0, 1.0, 1.0, 1.0))
    draw.add_circle_filled(center, diameter / 2, imgui.get_color_u32(ACCENT))
    draw.add_circle_filled((center.x, center.y - 0.24 * diameter), 0.085 * diameter, white)  # the dot of the i
    draw.add_rect_filled((center.x - 0.075 * diameter, center.y - 0.08 * diameter),
                         (center.x + 0.075 * diameter, center.y + 0.3 * diameter), white, 0.075 * diameter)


def info_mark() -> None:
    """An (i) on a disc: on a card's front, the sign that the card holds more. The whole card takes the click."""
    imgui.dummy(ImVec2(em_size(BADGE_EM), em_size(BADGE_EM)))
    info_badge()


def band_help_width(wide: bool) -> float:
    """The width of the band's (i) in its row: a thumb's on a phone"""
    return max(imgui.get_frame_height(), em_size(BADGE_EM) if wide else BAR_TAP_HEIGHT_PX)


def band_help_mark(wide: bool) -> bool:
    """The band's (i), as "What's this?"'s: a button of its own, as tall as the band's row in the layout, but a
    thumb's size to tap on a phone (it reaches into the band's margins). Whether it was tapped."""
    side = band_help_width(wide)
    imgui.dummy(ImVec2(side, imgui.get_frame_height()))
    center = (imgui.get_item_rect_min() + imgui.get_item_rect_max()) * 0.5
    half = ImVec2(side, side) * 0.5
    clicked = area_button("the band's help", center - half, center + half)
    info_badge()
    return clicked


def accent_button(label: str, size: ImVec2 | None = None) -> bool:
    """A button in the accent color, with white text"""
    for col in (imgui.Col_.button, imgui.Col_.button_hovered, imgui.Col_.button_active):
        imgui.push_style_color(col, ACCENT)
    imgui.push_style_color(imgui.Col_.text, (1.0, 1.0, 1.0, 1.0))
    clicked = imgui.button(label, size if size is not None else ImVec2(0, 0))
    imgui.pop_style_color(4)
    return clicked


def accent_switch(str_id: str, current: int, labels: list[str]) -> tuple[bool, int]:
    """A segmented switch whose current choice is filled with the accent color. Whether it changed, and the choice."""
    try:
        return imgui_kit.segmented_switch(str_id, current, labels, imgui.get_color_u32(ACCENT))
    except TypeError:  # imgui-bundle 1.93.101 and older: no fill color, the choice is filled with the style's
        return imgui_kit.segmented_switch(str_id, current, labels)


@cache
def hex_color(color: str) -> ImVec4:
    """A color written "#rrggbb", opaque. The same object for the same text: not to be changed."""
    red, green, blue = (int(color[k:k + 2], 16) / 255 for k in (1, 3, 5))
    return ImVec4(red, green, blue, 1.0)


def tuned_theme() -> None:
    """The page's one theme: Dear ImGui Bundle's dark one, with THEME_COLORS. The pictures shine on a dark ground."""
    tweaked_theme = hello_imgui.get_runner_params().imgui_window_params.tweaked_theme
    tweaked_theme.theme = hello_imgui.ImGuiTheme_.darcula_darker
    hello_imgui.apply_tweaked_theme(tweaked_theme)
    style = imgui.get_style()
    for name, color in THEME_COLORS.items():
        style.set_color_(getattr(imgui.Col_, name), hex_color(color))


def place_button(k: int, top_left: ImVec2, size: ImVec2) -> None:
    """A place in the bar or the rail, in this box: its icon on a pill when it is the current place, its name under
    it. A tap goes there. Tapped again, Benchmark closes a strategy's page, or the card over its tracks."""
    global SHORT_NOTE
    name, icon = PLACES[k]
    if area_button(f"place {name}", top_left, top_left + size):
        if SHORT_NOTE is not None and NAV.place == k:  # the card over this place's tracks closes, and that is all
            close_short_note()
        else:
            SHORT_NOTE = None
            NAV.go(k)
    is_current = NAV.place == k
    draw = imgui.get_window_draw_list()
    ink = imgui.get_color_u32(imgui.Col_.text if is_current else imgui.Col_.text_disabled)
    icon_font, label_font = em_size(NAV_ICON_FONT), em_size(NAV_LABEL_FONT)
    pill = ImVec2(em_size(NAV_PILL_EM[0]), em_size(NAV_PILL_EM[1]))
    gap = em_size(0.25)
    pill_top = top_left.y + (size.y - pill.y - gap - label_font) / 2
    pill_left = top_left.x + (size.x - pill.x) / 2
    if is_current:
        draw.add_rect_filled(ImVec2(pill_left, pill_top), ImVec2(pill_left + pill.x, pill_top + pill.y),
                             imgui.get_color_u32(hex_color(ACCENT_SOFT)), pill.y / 2)
    icon_top, label_top = pill_top + (pill.y - icon_font) / 2, pill_top + pill.y + gap
    for text, font_size, top in ((icon, icon_font, icon_top), (name, label_font, label_top)):
        push_font_at(None, font_size)
        width = imgui.calc_text_size(text).x
        draw.add_text(imgui.get_font(), font_size, ImVec2(top_left.x + (size.x - width) / 2, top), ink, text)
        imgui.pop_font()


@contextmanager
def nav_window(str_id: str, top_left: ImVec2, size: ImVec2) -> Iterator[None]:
    """A window of its own, over the page, for the bar or the rail: on their ground, without padding"""
    imgui.set_next_window_pos(top_left)
    imgui.set_next_window_size(size)
    imgui.push_style_var(imgui.StyleVar_.window_padding, ImVec2(0, 0))
    imgui.push_style_var(imgui.StyleVar_.window_border_size, 0.0)
    imgui.push_style_var(imgui.StyleVar_.window_rounding, 0.0)
    imgui.push_style_color(imgui.Col_.window_bg, hex_color(NAV_BG))
    flags = (imgui.WindowFlags_.no_decoration | imgui.WindowFlags_.no_move | imgui.WindowFlags_.no_saved_settings
             | imgui.WindowFlags_.no_focus_on_appearing | imgui.WindowFlags_.no_nav
             | imgui.WindowFlags_.no_scroll_with_mouse)
    imgui.begin(str_id, None, flags)
    imgui.pop_style_color()
    imgui.pop_style_var(3)
    try:
        yield
    finally:
        imgui.end()


def nav_bar(page: Box) -> None:
    """The bar at the bottom of a narrow page: the places side by side, a line above them"""
    height = em_size(NAV_BAR_EM)
    top_left = ImVec2(page[0].x, page[1].y - height)
    with nav_window("##places bar", top_left, ImVec2(page[1].x - page[0].x, height)):
        width = (page[1].x - page[0].x) / len(PLACES)
        for k in range(len(PLACES)):
            place_button(k, top_left + ImVec2(k * width, 0), ImVec2(width, height))
        imgui.get_window_draw_list().add_line(top_left, ImVec2(page[1].x, top_left.y),
                                              imgui.get_color_u32(imgui.Col_.border))


def nav_rail(page: Box) -> None:
    """The rail at the left of a wide page: the places one under the other, from its top, a line at its right"""
    width = em_size(RAIL_EM)
    with nav_window("##places rail", page[0], ImVec2(width, page[1].y - page[0].y)):
        height, top = em_size(NAV_BAR_EM), em_size(1)
        for k in range(len(PLACES)):
            place_button(k, page[0] + ImVec2(0, top + k * height), ImVec2(width, height))
        imgui.get_window_draw_list().add_line(ImVec2(page[0].x + width - 1, page[0].y),
                                              ImVec2(page[0].x + width - 1, page[1].y),
                                              imgui.get_color_u32(imgui.Col_.border))


def title(compact: bool) -> None:
    """The title and the subtitle. A window too narrow for the title in a large font shows it on two lines, without
    the subtitle: the ladder keeps its room on a phone. The compact page has it smaller."""
    room = imgui.get_content_region_avail().x

    def fit(text: str) -> float:  # the font that fills the room with this text, in multiples of the text's font
        return room / imgui.calc_text_size(text).x

    on_one_line = fit(TITLE) >= NARROW_TITLE_FONT
    lines = [TITLE] if on_one_line else TITLE_LINES
    largest = (TITLE_FONT if on_one_line else NARROW_TITLE_FONT) * (COMPACT_TITLE_SHARE if compact else 1.0)
    push_font_at(None, imgui.get_font_size() * min([largest] + [fit(line) for line in lines]))
    for line in lines:
        imgui.text(line)
    imgui.pop_font()
    if on_one_line:
        dimmed_text(SUBTITLE)
    imgui.spacing()


def progress_bar(top_left: ImVec2, width: float, progress: float) -> None:
    """A thin bar along the bottom of a picture: how far its strategy is"""
    bottom, thickness = top_left.y + width * HEIGHT / WIDTH, em_size(0.25)
    draw = imgui.get_window_draw_list()
    draw.add_rect_filled((top_left.x, bottom - thickness), (top_left.x + width, bottom),
                         imgui.get_color_u32((0.0, 0.0, 0.0, 0.5)))
    draw.add_rect_filled((top_left.x, bottom - thickness), (top_left.x + width * progress, bottom),
                         imgui.get_color_u32(ACCENT))


def card_figures(race: Race, i: int, speed_unit: str) -> tuple[str, str]:
    """The two texts of a strategy in a race: its speedup, and its speed. Until its first run is done: how far it is."""
    result, speed = race.results[i], race.speed(i)
    if speed:
        return speedup_text(race, i) or "...", f"{speed_text(speed)} {speed_unit}"
    if result.best == 0:
        # A browser may tick its clock every millisecond only (a page without cross-origin isolation), or less
        # often: a strategy faster than one tick takes 0 ms
        return "Too fast", "to time"
    if race.timing_looks_wrong(i):
        return "?", "This GPU's timing looks wrong"
    if result.best is not None:
        return "...", ""  # the GPU, done before any strategy counted the iterations of its picture
    if race.running() == i and race.is_computing():
        return f"{result.progress:.0%}", "Computing"
    if i == PYTHON and race.play_max_iter is None and race.sample is None and Race.python_speed_so_far:
        return "1x", f"{ROUGHLY}{speed_text(Race.python_speed_so_far)} {speed_unit}"  # until Python's full run
    return "...", "Waiting"


def play_text(play: Race, i: int) -> str:
    """A row's line during a play: at the play's limit, the strategy's gain and its speed"""
    speedup, speed = card_figures(play, i, "iter/s")
    return f"at {play.play_max_iter}: {speedup}" + (f", {speed}" if play.speed(i) else "")


bars_since: dict[tuple[int, float], float] = {}  # per strategy and speed: when its bar started growing to it


def gain(i: int) -> float | None:
    """A strategy's gain over plain Python in the benchmark, once its run has ended: the length of its bar"""
    speed, python_speed = BENCHMARK.speed(i), BENCHMARK.speed(PYTHON) or Race.python_speed_so_far
    if i in BENCHMARK.waiting or not speed or not python_speed:
        return None
    return speed / python_speed


def bar_share(i: int) -> float:
    """The length of a strategy's bar, as a share of its track: its gain on the log scale of GAINS. It grows to that
    length when the strategy's run ends. No gain yet: a stub."""
    value, speed = gain(i), BENCHMARK.speed(i)
    if not value or not speed:
        return GAIN_STUB
    low, high = (math.log10(g) for g in GAINS)
    share = min(1.0, max(GAIN_STUB, (math.log10(value) - low) / (high - low)))
    since = bars_since.setdefault((i, speed), imgui.get_time())
    grown = 1.0 if hello_imgui.prefers_reduced_motion() else min(1.0, (imgui.get_time() - since) / GAIN_GROW_SECONDS)
    if grown < 1:
        hello_imgui.request_refresh()  # its frames follow each other at once: no idling meanwhile
    return GAIN_STUB + (share - GAIN_STUB) * eased(grown)


@dataclass
class RowLook:
    """What the rows share at this frame: their height, the width of their pictures, and their gains' font"""
    height: float
    picture_width: float
    gain_font: float  # in pixels
    gain_width: float  # the gains' column, at the right of a row
    gap: float  # between two rows, in pixels
    compact: bool  # each row on one line: its name and its speed, then its bar

    def track(self, left: float, width: float) -> tuple[float, float]:
        """In a row at this left and of this width: where its texts and its bar start, and where they end"""
        pad = em_size(ROW_PAD_EM)
        return left + 2 * pad + self.picture_width, left + width - 2 * pad - self.gain_width


def row_look(width: float, height: float, compact: bool) -> RowLook:
    """The rows' look, for all of them to fit in this room: as high as it allows, from ROW_MIN_EM to ROW_MAX_EM.
    Compact: from COMPACT_ROW_EM to ROW_MIN_EM, and where even these do not fit, the last row in view is cut at its
    middle: a half row reads as "more below"."""
    pad, n = em_size(ROW_PAD_EM), len(STRATEGIES)
    gap = COMPACT_GAP_PX if compact else em_size(ROW_GAP_EM)
    lowest, highest = (em_size(COMPACT_ROW_EM), em_size(ROW_MIN_EM)) if compact else (em_size(ROW_MIN_EM),
                                                                                       em_size(ROW_MAX_EM))
    row_height = float(np.clip((height - gap * (n - 1)) / n, lowest, highest))
    if compact and n * row_height + (n - 1) * gap > height:
        in_view = max(1, math.floor((height + gap) / (lowest + gap) - 0.5))  # whole rows, then a half one
        row_height = (height - in_view * gap) / (in_view + 0.5)
    picture_width = min((row_height - 2 * pad) * WIDTH / HEIGHT, ROW_PICTURE_SHARE * width)
    font = min(em_size(ROW_GAIN_FONT), 0.45 * row_height)
    push_font_at(None, font)
    gain_width = imgui.calc_text_size(f"{ROUGHLY}{count_text(88_800)}x").x
    imgui.pop_font()
    return RowLook(row_height, picture_width, font, gain_width, gap, compact)


def push_font_at(font: imgui.ImFont | None, size: float) -> None:
    """Pushes a font (None: the current one) that draws at `size`, a size as imgui.get_font_size() and em_size() give
    it. imgui.push_font() scales the size it takes by the style's font scales (main, and the screen's DPI: 1.5 on a
    Windows screen at 150%), which these sizes already hold."""
    style = imgui.get_style()
    imgui.push_font(font, size / (style.font_scale_main * style.font_scale_dpi))


def text_width(text: str, font_size: float) -> float:
    """A text's width in a font size"""
    push_font_at(None, font_size)
    width = imgui.calc_text_size(text).x
    imgui.pop_font()
    return width


def text_at(top_left: ImVec2, font_size: float, color: int, text: str) -> None:
    """A text drawn in a font size, out of the layout"""
    push_font_at(None, font_size)
    imgui.get_window_draw_list().add_text(imgui.get_font(), font_size, top_left, color, text)
    imgui.pop_font()


def fitting_in_font(text: str, width: float, font_size: float) -> str:
    """fitting(), in a font size"""
    push_font_at(None, font_size)
    fitted = fitting(text, width)
    imgui.pop_font()
    return fitted


def strategy_row(i: int, look: RowLook, width: float) -> None:
    """A strategy's row: its picture, its name and its speed over its bar, and its gain over plain Python, large. During
    a play, the line under the name gives the play's figures. A tap opens the strategy's page."""
    strategy, shown = STRATEGIES[i], current_race()  # during a play, the picture is the play's
    result = shown.results[i]
    computing = shown.running() == i and shown.is_computing() and result.best is None
    alpha = 0.45 if result.best is None and not computing else 1.0  # a strategy that waits is faint
    top_left, pad = imgui.get_cursor_screen_pos(), em_size(ROW_PAD_EM)
    bottom_right = top_left + ImVec2(width, look.height)
    draw = imgui.get_window_draw_list()
    draw.add_rect_filled(top_left, bottom_right, imgui.get_color_u32(imgui.Col_.frame_bg), em_size(0.3))

    picture_size = ImVec2(look.picture_width, look.picture_width * HEIGHT / WIDTH)
    picture = ImVec2(top_left.x + pad, top_left.y + (look.height - picture_size.y) / 2)
    imgui.set_cursor_screen_pos(picture)
    imgui.push_style_var(imgui.StyleVar_.alpha, imgui.get_style().alpha * alpha)
    if strategy.on_gpu and GPU is not None:
        imgui.image(imgui.ImTextureRef(GPU.texture_id), picture_size)
    else:  # also a GPU strategy that cannot run: its arrays stay as they start, a picture not computed
        immvision.image_display(f"##{strategy.name}", result.rgb, (int(picture_size.x), 0),
                                refresh_image=result.changed)
    result.changed = False
    imgui.pop_style_var()
    if computing:
        progress_bar(picture, picture_size.x, result.progress)

    lack = strategy_lack(strategy)
    speedup, speed = card_figures(BENCHMARK, i, SPEED_UNITS[0])
    line = lack.reason if lack else play_text(PLAY, i) if PLAY is not None else speed
    left, right = look.track(top_left.x, width)
    name_font, line_font, bar, gap = em_size(1.0), em_size(0.85), em_size(ROW_BAR_EM), em_size(0.3)
    ink, faint_ink = imgui.get_color_u32(imgui.Col_.text, alpha), imgui.get_color_u32(imgui.Col_.text_disabled, alpha)
    if look.compact:  # the name and the speed on one line, the speed smaller: "NumPy  117 M/s"
        line_font = em_size(0.8)
        texts_top = top_left.y + (look.height - (name_font + gap + bar)) / 2
        name = fitting_in_font(strategy.name, right - left, name_font)
        text_at(ImVec2(left, texts_top), name_font, ink, name)
        line_left = left + text_width(name, name_font) + em_size(0.5)
        line_text = fitting_in_font(line.replace(" iterations/s", "/s"), right - line_left, line_font)
        text_at(ImVec2(line_left, texts_top + 0.8 * (name_font - line_font)), line_font, faint_ink, line_text)
        bar_top = texts_top + name_font + gap
    else:
        texts_top = top_left.y + (look.height - (name_font + line_font + 2 * gap + bar)) / 2
        text_at(ImVec2(left, texts_top), name_font, ink, fitting_in_font(strategy.name, right - left, name_font))
        line_top = texts_top + name_font + gap
        text_at(ImVec2(left, line_top), line_font, faint_ink, fitting_in_font(line, right - left, line_font))
        bar_top = line_top + line_font + gap
    bar_bottom = bar_top + bar
    track = imgui.get_color_u32(imgui.Col_.text, 0.12)
    draw.add_rect_filled(ImVec2(left, bar_top), ImVec2(right, bar_bottom), track, bar / 2)
    speed_now = BENCHMARK.speed(i)
    color = unit_color("G" if speed_now and speed_now >= UNIT_SIZES["G"] else "M")
    if not gain(i):
        color = imgui.get_color_u32(imgui.Col_.text_disabled)
    draw.add_rect_filled(ImVec2(left, bar_top), ImVec2(left + bar_share(i) * (right - left), bar_bottom), color,
                         bar / 2)

    gain_text = lack.in_short if lack else speedup
    font = look.gain_font * min(1.0, look.gain_width / max(text_width(gain_text, look.gain_font), 1.0))  # "No C++"
    text_at(ImVec2(bottom_right.x - pad - text_width(gain_text, font), top_left.y + (look.height - font) / 2), font,
            ink, gain_text)

    if area_button(f"row {i}", top_left, bottom_right):
        show_short_note(i, (top_left, bottom_right))
    # Under a finger, the frame keeps its color: a touch screen has no pointer that hovers
    under_mouse = imgui.is_item_hovered() and imgui.get_io().mouse_source == imgui.MouseSource.mouse
    border = imgui.get_color_u32(imgui.Col_.text, 0.6) if under_mouse else imgui.get_color_u32(imgui.Col_.border)
    draw.add_rect(top_left, bottom_right, border, em_size(0.3))
    imgui.set_cursor_screen_pos(top_left)
    imgui.dummy(ImVec2(width, look.height))


def show_short_note(strategy: int | None, anchor: Box, about_band: bool = False) -> None:
    """A tap on a track, on "What's this?" (strategy None), or on the band's (i) (about_band): its short note shows, at
    once with reduced motion"""
    global SHORT_NOTE
    since = imgui.get_time()
    if hello_imgui.prefers_reduced_motion():
        since -= GROW_SECONDS + FADE_SECONDS  # grown and faded in already
    SHORT_NOTE = ShortNote(strategy, anchor, since, about_band=about_band)
    NAV.card_opened()


def open_strategy(i: int, row: Box) -> None:
    """How it works, in a short note: the note grows into its strategy's page"""
    global OPENING
    if hello_imgui.prefers_reduced_motion():
        NAV.go(BENCHMARK_PLACE, strategy=i)
    else:
        OPENING = Opening(i, row, imgui.get_time())


def growing_row(opening: Opening) -> None:
    """The tapped row on its way to the place of its strategy's page: a frame that grows over the rows, from the row's
    ground to the page's. Once it fills the place, the page shows."""
    if opening.grown() == 1:
        NAV.go(BENCHMARK_PLACE, strategy=opening.strategy)
        return
    assert place_box is not None
    way, (row, page) = eased(opening.grown()), (opening.row, place_box)
    top_left, bottom_right = row[0] + (page[0] - row[0]) * way, row[1] + (page[1] - row[1]) * way
    ground_color = mix(imgui.get_style_color_vec4(imgui.Col_.frame_bg),
                       imgui.get_style_color_vec4(imgui.Col_.window_bg), way)
    draw = imgui.get_foreground_draw_list()
    draw.add_rect_filled(top_left, bottom_right, imgui.get_color_u32(ground_color), em_size(0.3))
    draw.add_rect(top_left, bottom_right, imgui.get_color_u32(imgui.Col_.border), em_size(0.3))
    hello_imgui.request_refresh()  # its frames follow each other at once: no idling meanwhile


def rows_header(width: float, compact: bool) -> None:
    """Above the tracks: "What's this?" and its (i), what the tracks show (in one sentence on the compact page), and
    the call to choose one, under an arrow that points down to them. A tap on it shows the info note."""
    imgui.push_style_color(imgui.Col_.child_bg, hex_color(ACCENT_SOFT))
    imgui.push_style_color(imgui.Col_.border, ACCENT)
    imgui.push_style_var(imgui.StyleVar_.child_rounding, em_size(0.4))
    flags = imgui.ChildFlags_.always_use_window_padding | imgui.ChildFlags_.auto_resize_y | imgui.ChildFlags_.borders
    imgui.begin_child("what's this", ImVec2(width, 0), flags)
    imgui.pop_style_var()
    imgui.pop_style_color(2)
    with imgui_ctx.begin_horizontal("what's this title", ImVec2(imgui.get_content_region_avail().x, 0)):
        imgui.text("What's this?")
        imgui.spring(1)
        info_mark()
    ways = {5: "Six", 6: "Seven"}.get(len(STRATEGIES) - 1, str(len(STRATEGIES)))
    section = "What's this, on a phone" if compact else "What's this"
    what, call = section_text(section).replace("WAYS", ways).strip().split("\n\n")
    push_font_at(None, em_size(0.85))
    imgui.text_wrapped(" ".join(what.split()))  # the source's lines, wrapped again at the header's width
    imgui.pop_font()
    # The call: at the text's size, in the bold font (the arrow is in the regular one, with the icons)
    imgui.text(icons_fontawesome_6.ICON_FA_ARROW_DOWN)
    imgui.same_line()
    bold = rich_md.get_font(rich_md.MarkdownFontSpec(bold_=True))
    push_font_at(bold.font, em_size(1.0))
    imgui.text_wrapped(call)
    imgui.pop_font()
    # The whole box is the button: in its own window, which takes the pointer over the parent's items
    box = (imgui.get_window_pos(), imgui.get_window_pos() + imgui.get_window_size())
    if area_button("what's this", *box, under_other_items=True):
        show_short_note(None, box)
    imgui.end_child()


def gains_axis(look: RowLook, width: float) -> None:
    """Above the bars: their log scale, named at each power of ten, from 1x to 1 000 000x, inside the track"""
    font, top_left = em_size(0.75), imgui.get_cursor_screen_pos()
    left, right = look.track(top_left.x, width)
    low, high = (math.log10(g) for g in GAINS)
    color = imgui.get_color_u32(imgui.Col_.text_disabled)
    texts = [f"{count_text(tick)}x" for tick in GAIN_TICKS]
    lefts = [min(right - text_width(text, font),
                 max(left, left + (math.log10(tick) - low) / (high - low) * (right - left) - text_width(text, font) / 2))
             for tick, text in zip(GAIN_TICKS, texts, strict=True)]
    touch = any(lefts[k] + text_width(texts[k], font) + em_size(0.3) > lefts[k + 1] for k in range(len(texts) - 1))
    free_from = left  # the labels shown leave the track free from there
    for k in range(0, len(texts), 2 if touch else 1):  # one in two, where they would touch
        if lefts[k] >= free_from:  # the last one, kept inside the track, may still touch the one before: it goes
            text_at(ImVec2(lefts[k], top_left.y), font, color, texts[k])
            free_from = lefts[k] + text_width(texts[k], font) + em_size(0.3)
    imgui.dummy(ImVec2(width, font))


def strategy_rows(look: RowLook, width: float, height: float) -> None:
    """The strategies' rows, in a room of this height: it scrolls where they do not fit, with a fade over the edge that
    hides some of them (the bottom one, then the top one once scrolled to the end)"""
    imgui.begin_child("rows", ImVec2(width, height))
    imgui.push_style_var(imgui.StyleVar_.item_spacing, ImVec2(0, look.gap))
    # Whole pixels, and one less than the room (or the room a scroll bar leaves): the frames' right side, a line on
    # the room's edge, would be cut at some widths
    row_width = math.floor(imgui.get_content_region_avail().x) - 1
    for i in range(len(STRATEGIES)):
        strategy_row(i, look, row_width)
    imgui.pop_style_var()
    if imgui.get_scroll_max_y() > 0:
        at_end = imgui.get_scroll_y() >= imgui.get_scroll_max_y() - 1
        top, bottom = imgui.get_window_pos(), imgui.get_window_pos() + imgui.get_window_size()
        ground = imgui.get_style_color_vec4(imgui.Col_.window_bg)
        clear, full = imgui.get_color_u32(ImVec4(ground.x, ground.y, ground.z, 0.0)), imgui.get_color_u32(ground)
        draw = imgui.get_window_draw_list()
        if at_end:
            draw.add_rect_filled_multi_color(top, ImVec2(bottom.x, top.y + FADE_PX), full, full, clear, clear)
        else:
            draw.add_rect_filled_multi_color(ImVec2(top.x, bottom.y - FADE_PX), bottom, clear, clear, full, full)
    imgui.end_child()


def area_button(str_id: str, top_left: ImVec2, bottom_right: ImVec2, under_other_items: bool = False) -> bool:
    """A rectangle of the window as a button, with nothing drawn: whether it was clicked. Under the pointer, the
    cursor is a hand. under_other_items: the items drawn after it, over it, keep their own clicks.
    A real button, not a test of the mouse: on a touch screen, the touch layer first decides whether a finger taps or
    swipes, then replays a tap for the widgets. A test of the mouse would see the tap twice, and a swipe as a click."""
    box, button_id = imgui.internal.ImRect(top_left, bottom_right), imgui.get_id(str_id)
    if under_other_items:
        imgui.set_next_item_allow_overlap()
    if not imgui.internal.item_add(box, button_id):
        return False  # out of view
    was_clicked, hovered, _ = imgui.internal.button_behavior(box, button_id, False, False)
    if hovered:
        imgui.set_mouse_cursor(imgui.MouseCursor_.hand)
    return was_clicked


def eased(share: float) -> float:
    """How far a movement is, from the share of its time that has passed: slow at both ends"""
    return share * share * (3 - 2 * share)


THREADS_TRACK_IN_TEXTS = "C++ N threads"  # in the texts, the threads' track: its name replaces it


@cache
def section_text(section: str) -> str:
    """A ::md section of this file, as markdown, with the threads' track's name in it ("C++, 13 threads")"""
    threads_track = next(strategy.name for strategy in STRATEGIES if strategy.section in ("Threads", "Web Workers"))
    markdown = rich_md.resolve_transclusions(f"![[#{section}]]", read_source, __file__)
    return markdown.replace(THREADS_TRACK_IN_TEXTS, threads_track).replace("ARTICLE_URL", ARTICLE_URL)


# The strategies whose note differs in the desktop app: the section "<strategy> in short, in the app"
APP_NOTES = ("NumPy",)


def strategy_note(i: int) -> str:
    """A strategy in four points, in markdown: its card's back, and the opening of its page. A few notes hold figures of
    this run: the strategies after plain Python, and how long Python takes to build a frame of this page."""
    section = STRATEGIES[i].section
    in_app = not IN_BROWSER and section in APP_NOTES
    note = section_text(f"{section} in short, in the app" if in_app else f"{section} in short")
    ways = {5: "five", 6: "six"}.get(len(STRATEGIES) - 1, str(len(STRATEGIES) - 1))
    return with_frame_time(note.replace("WAYS", ways))


def with_frame_time(note: str) -> str:
    """A note with how long Python takes to build a frame of this page, in place of FRAME_MS, and the frames per
    second that makes, in place of FRAME_FPS"""
    frame_ms = f"{1000 * draw_seconds:.1f}" if draw_seconds else "..."
    frame_fps = count_text(float(f"{1 / draw_seconds:.2g}")) if draw_seconds else "..."
    return note.replace("FRAME_MS", frame_ms).replace("FRAME_FPS", frame_fps)


@dataclass
class ShortNote:
    """The short note that a tap on a track, or on "What's this?", shows: a card over the tracks, with a veil. It
    grows from what was tapped to its place, then its content fades in. It closes the other way: its content fades
    out, then it shrinks back into what was tapped."""
    strategy: int | None  # the track's strategy (None: "What's this?", or the band's help)
    anchor: Box  # what was tapped: the card grows from it, and shrinks back into it
    since: float  # when it was tapped (imgui.get_time())
    closing_since: float | None = None  # when its closing started (None: it is open, or on its way)
    grown_at_close: float = 1.0  # how far it had grown when its closing started, from 0 to 1
    shown_at_close: float = 1.0  # and how far its content had faded in
    height: float = 0.0  # the card's height at the last frame, with its content (0: not known yet)
    about_band: bool = False  # the band's help, from its (i)

    def grown(self) -> float:
        """How far the card has grown from what was tapped to its place, from 0 to 1"""
        now = imgui.get_time()
        if self.closing_since is None:
            return min(1.0, (now - self.since) / GROW_SECONDS)
        shrinking = now - self.closing_since - (FADE_OUT_SECONDS if self.shown_at_close > 0 else 0.0)
        return self.grown_at_close * (1.0 - float(np.clip(shrinking / SHRINK_SECONDS, 0.0, 1.0)))

    def shown(self) -> float:
        """How far its content has faded in, from 0 to 1"""
        now = imgui.get_time()
        if self.closing_since is None:
            return float(np.clip((now - self.since - GROW_SECONDS) / FADE_SECONDS, 0.0, 1.0))
        return self.shown_at_close * (1.0 - min(1.0, (now - self.closing_since) / FADE_OUT_SECONDS))

    def close(self) -> None:
        """Its closing starts, from where it is"""
        if self.closing_since is None:
            self.grown_at_close, self.shown_at_close = self.grown(), self.shown()
            self.closing_since = imgui.get_time()

    def is_closed(self) -> bool:
        return self.closing_since is not None and self.grown() == 0 and self.shown() == 0


SHORT_NOTE: ShortNote | None = None  # None: no short note shows
tracks_column: tuple[float, float] = (0.0, 0.0)  # where the tracks are, at the last frame: their left and their right


def close_short_note(from_history: bool = False) -> None:
    """Close, the ×, Esc, a tap on the veil, or the browser's Back (from_history): the card closes, at once with
    reduced motion. Closed in the page, its entry leaves the browser's history."""
    global SHORT_NOTE
    if SHORT_NOTE is not None:
        if not from_history:
            NAV.card_closed()
        if hello_imgui.prefers_reduced_motion():
            SHORT_NOTE = None
        else:
            SHORT_NOTE.close()


NOTE_POINT = re.compile(r"^\* \*(.+?)\*,?\s*(.*)$", re.S)  # a note's point: "* *Its label.* Its text"
MARKDOWN_LINK = re.compile(r"\[([^\]]+)\]\([^)]+\)")  # [a link](its url)


def note_points(markdown: str) -> tuple[list[tuple[str, str]], str]:
    """A short note's points, as their labels and their texts in markdown, and what follows them (a line of
    figures). A label loses its final period or comma, and its links: it shows as plain text."""
    points: list[list[str]] = []
    rest: list[str] = []
    for line in markdown.strip().splitlines():
        if line.startswith("* ") and not rest:
            points.append([line])
        elif line.startswith("  ") and points and not rest:  # a point's next line
            points[-1].append(line.strip())
        elif line.strip() or rest:
            rest.append(line)
    labeled = []
    for point in points:
        found = NOTE_POINT.match(" ".join(point))
        if found:
            labeled.append((MARKDOWN_LINK.sub(r"\1", found.group(1)).rstrip(".,"), found.group(2)))
        else:
            labeled.append(("", " ".join(point)[2:]))
    return labeled, "\n".join(rest)


def render_points(markdown: str) -> None:
    """A short note's points: each one's label on its own line, small and dimmed, then its text, its links kept.
    Half a line between two points. What follows the points shows as it is."""
    points, rest = note_points(markdown)
    for k, (label, text) in enumerate(points):
        if k > 0:
            imgui.dummy(ImVec2(0, em_size(0.5)))
        if label:
            push_font_at(None, em_size(0.8))
            dimmed_text(label)
            imgui.pop_font()
        rich_md.render(text)
    if rest:
        imgui.dummy(ImVec2(0, em_size(0.5)))
        rich_md.render(rest)


STUTTER_LINE = "*The benchmark is running: the page may stutter until it ends.*"  # in the info note's last point


def info_note() -> tuple[str, str]:
    """ "What's this?" in short: its title, and its points, the last one with the time of a frame. A browser and the
    desktop app each have their note. While a race computes, the note ends with STUTTER_LINE, on a line of its own."""
    if IN_BROWSER:
        note = section_text("Info in short")
    else:
        note = section_text("Info in short, in the app")
    note = note.replace(f"\n  {STUTTER_LINE}", "")
    if current_race().is_computing():
        note += f"\n\n{STUTTER_LINE}"
    return "What's this?", with_frame_time(note)


def note_buttons(i: int | None, about_band: bool, wide: bool) -> None:
    """The card's buttons: How it works, or About and Code, or none for the band's help. On a narrow window, as
    Android's dialogs: at the right, after a Close (a text button, the card has no ×), and as tall as a thumb."""
    global SHORT_NOTE
    actions: list[tuple[str, int | None]]
    if about_band:
        actions = []
    elif i is not None:
        actions = [(f"{icons_fontawesome_6.ICON_FA_BOOK_OPEN}  How it works###how it works", None)]
    else:
        actions = [("About", ABOUT_PLACE), (f"{icons_fontawesome_6.ICON_FA_CODE}  Code", CODE_PLACE)]
    if wide and not actions:  # the × closes it: no row of buttons
        return
    style = imgui.get_style()
    height = imgui.get_frame_height() if wide else max(imgui.get_frame_height(), TAP_HEIGHT_PX)
    if not wide:  # at the right of the row
        labels = ["Close", *(label.split("###")[0] for label, _ in actions)]
        widths = [imgui.calc_text_size(label).x + 2 * style.frame_padding.x for label in labels]
        row_width = sum(widths) + style.item_spacing.x * (len(widths) - 1)
        imgui.set_cursor_pos_x(imgui.get_cursor_pos_x() + imgui.get_content_region_avail().x - row_width)
        for col in (imgui.Col_.button, imgui.Col_.button_hovered, imgui.Col_.button_active):
            imgui.push_style_color(col, (0.0, 0.0, 0.0, 0.0) if col == imgui.Col_.button else
                                   imgui.get_style_color_vec4(imgui.Col_.frame_bg))
        imgui.push_style_color(imgui.Col_.text, hex_color(ACCENT_LIGHT))
        imgui.push_style_var(imgui.StyleVar_.frame_border_size, 0.0)  # a text button: no frame
        if imgui.button("Close###close the note", ImVec2(0, height)):
            close_short_note()
        imgui.pop_style_var()
        imgui.pop_style_color(4)
        if actions:
            imgui.same_line()
    for k, (label, place) in enumerate(actions):
        if k > 0:
            imgui.same_line()
        is_main = place is None  # How it works, in the accent; About and Code, framed
        clicked = accent_button(label, ImVec2(0, height)) if is_main else imgui.button(label, ImVec2(0, height))
        if clicked and i is not None:
            SHORT_NOTE = None  # the card grows on, into the strategy's page
            open_strategy(i, (imgui.get_window_pos(), imgui.get_window_pos() + imgui.get_window_size()))
        elif clicked and place is not None:
            SHORT_NOTE = None
            NAV.go(place)


def short_note_content(note: ShortNote, max_height: float, wide: bool) -> None:
    """The note's title (and its × on a wide window), the strategy's figures and its points, then its buttons. In a
    card taller than max_height, its figures and its points scroll between its title and its buttons, and a thin
    line above the buttons says that more is below."""
    i = note.strategy
    if note.about_band:
        title_text, points = "Measure with a different number of iterations", section_text("The band in short")
    else:
        title_text, points = info_note() if i is None else (STRATEGIES[i].name, strategy_note(i))
    # The title, wrapped where it is long, left of the × on a wide window
    title_top = imgui.get_cursor_pos()
    cross_x = imgui.get_window_width() - imgui.get_style().window_padding.x - imgui.get_frame_height()
    push_font_at(None, imgui.get_font_size() * PAGE_NAME_FONT)
    imgui.push_text_wrap_pos(cross_x - imgui.get_style().item_spacing.x if wide else 0.0)
    imgui.text_wrapped(title_text)
    imgui.pop_text_wrap_pos()
    imgui.pop_font()
    if wide:
        under_title = imgui.get_cursor_pos()
        imgui.set_cursor_pos(ImVec2(cross_x, title_top.y))
        cross = icons_fontawesome_6.ICON_FA_XMARK
        if imgui.button(f"{cross}##close the note", ImVec2(imgui.get_frame_height(), 0)):
            close_short_note()
        imgui.set_cursor_pos(under_title)
    style = imgui.get_style()
    row_height = imgui.get_frame_height() if wide else max(imgui.get_frame_height(), TAP_HEIGHT_PX)
    has_buttons = not (wide and note.about_band)  # the band's help, on a wide window: its × only
    buttons_height = (row_height + 2 * style.item_spacing.y if has_buttons else 0.0) + style.window_padding.y
    text_height = max(max_height - imgui.get_cursor_pos_y() - buttons_height, imgui.get_frame_height())
    imgui.set_next_window_size_constraints(ImVec2(0, 0), ImVec2(imgui.FLT_MAX, text_height))
    with scrolling_area_keeping_its_width("note text", ImVec2(0, 0), imgui.ChildFlags_.auto_resize_y):
        if i is not None:
            lack = strategy_lack(STRATEGIES[i])
            speedup, speed = card_figures(BENCHMARK, i, SPEED_UNITS[0])
            push_font_at(None, em_size(1.6))
            imgui.text(lack.in_short if lack else speedup)
            imgui.pop_font()
            under = lack.reason if lack else speed
            multiplier_width = imgui.get_item_rect_size().x + imgui.get_style().item_spacing.x
            room_beside = imgui.get_content_region_avail().x - multiplier_width
            if imgui.calc_text_size(under).x <= room_beside:  # beside the multiplier, or under it in a narrow card
                imgui.same_line()
                imgui.align_text_to_frame_padding()
            imgui.push_text_wrap_pos(0.0)
            imgui.text_disabled(under)
            imgui.pop_text_wrap_pos()
        imgui.spacing()
        render_points(points)
        more_below = imgui.get_scroll_y() < imgui.get_scroll_max_y() - 1
    if more_below:  # a thin line over the buttons, while the text goes on under them
        left, bottom = imgui.get_item_rect_min().x, imgui.get_item_rect_max().y
        imgui.get_window_draw_list().add_line(ImVec2(left, bottom), ImVec2(imgui.get_item_rect_max().x, bottom),
                                              imgui.get_color_u32(imgui.Col_.border))
    imgui.spacing()
    note_buttons(i, note.about_band, wide)


def card_box(note: ShortNote, wide: bool) -> Box:
    """The card's place: centered over the tracks on a wide window, NOTE_EM wide (the info note: INFO_NOTE_EM);
    across the place on a narrow one, with a margin. Centered in the place's height, and never taller than it, less
    a margin."""
    assert place_box is not None
    place, margin = place_box, em_size(NOTE_MARGIN_EM)
    if wide:
        is_info = note.strategy is None and not note.about_band
        width = min(em_size(INFO_NOTE_EM if is_info else NOTE_EM), tracks_column[1] - tracks_column[0])
        middle = (tracks_column[0] + tracks_column[1]) / 2
    else:
        width = place[1].x - place[0].x - 2 * margin
        middle = (place[0].x + place[1].x) / 2
    room = place[1].y - place[0].y - 2 * margin
    height = min(note.height or em_size(10), room)  # its first frame: a guess, before its content is laid out
    top = (place[0].y + place[1].y - height) / 2
    return ImVec2(middle - width / 2, top), ImVec2(middle + width / 2, top + height)


def short_note(wide: bool) -> None:
    """The short note, if a tap asked for one: a card over the tracks, and a veil over the whole place. Its ×, Esc,
    or a tap on the veil close it. The tracks wait meanwhile: the veil takes their taps until the card has closed."""
    global SHORT_NOTE
    note = SHORT_NOTE
    if note is None:
        return
    if note.is_closed():
        SHORT_NOTE = None
        return
    assert place_box is not None
    way, shown = eased(note.grown()), note.shown()
    if way < 1 or 0 < shown < 1:
        hello_imgui.request_refresh()  # its frames follow each other at once: no idling meanwhile
    imgui.set_next_window_pos(place_box[0])
    imgui.set_next_window_size(place_box[1] - place_box[0])
    if imgui.get_time() == note.since:
        imgui.set_next_window_focus()  # over the comparison, and over the bar's window
    imgui.push_style_color(imgui.Col_.window_bg, (0.0, 0.0, 0.0, 0.0))
    imgui.push_style_var(imgui.StyleVar_.window_padding, ImVec2(0, 0))
    imgui.push_style_var(imgui.StyleVar_.window_border_size, 0.0)
    flags = (imgui.WindowFlags_.no_decoration | imgui.WindowFlags_.no_move | imgui.WindowFlags_.no_saved_settings
             | imgui.WindowFlags_.no_nav | imgui.WindowFlags_.no_scroll_with_mouse)
    imgui.begin("##short note", None, flags)
    imgui.pop_style_var(2)
    imgui.pop_style_color()
    draw = imgui.get_window_draw_list()
    draw.add_rect_filled(place_box[0], place_box[1], imgui.get_color_u32((0.0, 0.0, 0.0, VEIL_ALPHA * way)))
    if area_button("the veil", *place_box, under_other_items=True):
        close_short_note()
    target = card_box(note, wide)
    if shown < 1:  # the card on its way, or its frame under its content as it fades in or out
        top_left, bottom_right = (note.anchor[k] + (target[k] - note.anchor[k]) * way for k in (0, 1))
        ground_color = mix(imgui.get_style_color_vec4(imgui.Col_.frame_bg),
                           imgui.get_style_color_vec4(imgui.Col_.popup_bg), way)
        draw.add_rect_filled(top_left, bottom_right, imgui.get_color_u32(ground_color), em_size(0.6))
        draw.add_rect(top_left, bottom_right, imgui.get_color_u32(imgui.Col_.border), em_size(0.6))
    # Its content, at its place, also while invisible: its height sets the card's place
    imgui.set_cursor_screen_pos(target[0])
    imgui.push_style_var(imgui.StyleVar_.alpha, shown)
    imgui.push_style_color(imgui.Col_.child_bg, imgui.get_style_color_vec4(imgui.Col_.popup_bg))
    imgui.push_style_var(imgui.StyleVar_.child_rounding, em_size(0.6))
    imgui.push_style_var(imgui.StyleVar_.window_padding, ImVec2(em_size(1.0), em_size(0.8)))
    max_height = place_box[1].y - place_box[0].y - 2 * em_size(NOTE_MARGIN_EM)
    imgui.set_next_window_size_constraints(ImVec2(0, 0), ImVec2(imgui.FLT_MAX, max_height))
    imgui.begin_child("card", ImVec2(target[1].x - target[0].x, 0), imgui.ChildFlags_.borders
                      | imgui.ChildFlags_.always_use_window_padding | imgui.ChildFlags_.auto_resize_y)
    short_note_content(note, max_height, wide)
    note.height = imgui.get_window_height()
    imgui.end_child()
    imgui.pop_style_var(3)
    imgui.pop_style_color()
    if imgui.is_key_pressed(imgui.Key.escape):
        close_short_note()
    imgui.end()


def band(width: float, wide: bool, compact: bool) -> None:
    """The band under the cards: the benchmark, or a play at one of the limits of iterations, and Run again. The
    compact page has it on one line, without "Iterations", its paddings tighter."""
    global PLAY
    imgui.push_style_color(imgui.Col_.child_bg, ground(BAND_CONTRAST))
    imgui.push_style_var(imgui.StyleVar_.child_rounding, em_size(0.4))
    if compact:
        style = imgui.get_style()
        imgui.push_style_var(imgui.StyleVar_.frame_padding, ImVec2(0.6 * style.frame_padding.x, style.frame_padding.y))
        imgui.push_style_var(imgui.StyleVar_.item_spacing, ImVec2(0.5 * style.item_spacing.x, style.item_spacing.y))
        imgui.push_style_var(imgui.StyleVar_.window_padding,
                             ImVec2(0.6 * style.window_padding.x, style.window_padding.y))
    flags = imgui.ChildFlags_.always_use_window_padding | imgui.ChildFlags_.auto_resize_y
    if imgui.begin_child("band", ImVec2(width, 0), flags):
        with imgui_kit.flow("band"):
            style, labels = imgui.get_style(), [str(max_iter) for max_iter in PLAY_MAX_ITERS]
            # "Iterations" before the limits, where it fits on the band's first line
            first_line = (imgui.calc_text_size("Benchmark").x + 2 * style.frame_padding.x + style.item_spacing.x
                          + imgui.calc_text_size("Iterations").x + style.item_spacing.x
                          + imgui_kit.segmented_switch_width(labels) + style.item_spacing.x
                          + imgui.get_frame_height() + style.item_spacing.x + band_help_width(wide))  # ↻ and (i)
            with_label = first_line <= imgui.get_content_region_avail().x and not compact  # compact: one row

            imgui_kit.flow_next()  # the benchmark: in the accent color while the cards show it alone
            if PLAY is None:
                accent_button("Benchmark")
            elif imgui.button("Benchmark"):
                PLAY = None
                if GPU is not None:  # the GPU keeps one picture: the benchmark's is computed again
                    GPU.draw(*grid(), FAST_MAX_ITER)

            imgui_kit.flow_next()  # or a play: all the strategies at one of these limits
            imgui.begin_group()
            if with_label:
                imgui.align_text_to_frame_padding()
                imgui.text("Iterations")
                imgui.same_line()
            # A play starts once the benchmark is done, and while no run of Your turn computes: they would share the cores
            imgui.begin_disabled(BENCHMARK.running() is not None or your_turn_computes())
            play_max_iter = current_race().play_max_iter
            choice = PLAY_MAX_ITERS.index(play_max_iter) if play_max_iter else -1  # -1: no limit is filled
            # The current limit in the accent color, as the Benchmark button when it is the choice: one blue item
            changed, choice = accent_switch("##iterations", choice, labels)
            if changed:
                PLAY = Race(PLAY_MAX_ITERS[choice])
            imgui.end_disabled()
            imgui.end_group()

            imgui_kit.flow_next()
            imgui.begin_disabled(your_turn_computes())
            if imgui.button(icons_fontawesome_6.ICON_FA_ARROW_ROTATE_RIGHT):
                current_race().start()
            imgui.set_item_tooltip("Run again")
            imgui.end_disabled()
            imgui_kit.flow_next()  # its help, on a card
            if band_help_mark(wide):
                show_short_note(None, (imgui.get_item_rect_min(), imgui.get_item_rect_max()), about_band=True)
    imgui.end_child()
    imgui.pop_style_var(4 if compact else 1)
    imgui.pop_style_color()


def race(width: float, height: float, wide: bool, compact: bool) -> None:
    """"What's this?", the strategies' rows under their scale, and the band at the bottom of this room. Compact: as the
    compact page shows them, for all the rows to fit (COMPACT_BELOW_EM)."""
    global band_height, tracks_column
    imgui.begin_group()
    top_left, spacing = imgui.get_cursor_screen_pos(), imgui.get_style().item_spacing.y
    tracks_column = (top_left.x, top_left.x + width)
    rows_header(width, compact)
    axis_height = em_size(0.75) + spacing
    room = height - (imgui.get_cursor_screen_pos().y - top_left.y) - axis_height - band_height - 2 * spacing
    look = row_look(width, room, compact)
    gains_axis(look, width)
    rows_height = len(STRATEGIES) * look.height + (len(STRATEGIES) - 1) * look.gap
    strategy_rows(look, width, max(min(room, rows_height), look.height))
    band_top = max(imgui.get_cursor_screen_pos().y, top_left.y + height - band_height)
    imgui.set_cursor_screen_pos(ImVec2(top_left.x, band_top))
    band(width, wide, compact)
    band_height = imgui.get_item_rect_size().y
    imgui.end_group()


DEFINITION_LINE = re.compile(r"^(?:def|class|(?:async )?function|EXPORT \w+) (\w+)")  # a function, or a class
# In mandelbench.py, after its strategies: the places of its code that a reader looks for, with their function or class
LANDMARKS = [("Loading the C++", "load_kernel"), ("The race: the strategies in turn", "Race"),
             ("The colors of the picture", "colors"), ("A strategy's track", "strategy_row"),
             ("The comparison", "runs_view"), ("The whole GUI", "gui")]
TOP_OF_FILE = "Top of the file"


@dataclass
class CodeView:
    """Code: the editor that shows one of the demo's files, read only"""
    editor: imgui_color_text_edit.TextEditor = field(default_factory=imgui_color_text_edit.TextEditor)
    file: str = ""  # the file in the editor ("": none yet)
    place: str = TOP_OF_FILE  # the place of the file that the visitor went to last: the editor does not follow it
    shows_texts: bool = False  # the ::md texts in full, for every file: else, one line each
    texts_shown_in_editor: bool = False  # as the editor's text was made
    cursor_line: int = 0  # the editor's cursor line at the last frame: a tap moves it


CODE = CodeView()
# The files of the demo, by role, in the Code view's dropdown or its list (their roles: the text "Code view")
FILE_GROUPS = [("The page", ["mandelbench.py"]), ("The C++", ["bench_kernel.cpp", "build_wasm.sh"]),
               ("In a browser", ["bench_loop.js", "bench_web_workers.py", "bench_worker.js"]),
               ("The GPU", ["bench_shader.py", "bench_webgl.py", "bench_opengl.py"]),
               ("The shared runs", ["bench_runs.py"]),
               ("Your turn", ["bench_challenge.py", "mandelbench_challenge.py", "mandelbench_challenge_gpu.py"])]
TEXT_BLOCK_START = re.compile(r'^r"""::md (.+)$')  # a ::md text, as this file writes it
COMMENT_MARKS = {".py": "#", ".sh": "#", ".cpp": "//", ".js": "//"}
FILES_MENU_MAX_PX = 430.0  # the file dropdown, open on a phone: it scrolls past this height


@dataclass
class ShownFile:
    """A file as the editor shows it: with its ::md texts, or each of them folded into one comment line"""
    text: str
    texts: int  # how many ::md texts the file holds
    folded_lines: dict[int, int]  # a folded text's line in the text shown, and the line where it starts in the file
    file_lines: list[int]  # each line shown, its line in the file ([]: the file as it is)


@cache
def shown_file(name: str, shows_texts: bool) -> ShownFile:
    """The file, its ::md texts each folded into one line `# [+] the text "Python", 30 lines` unless shown"""
    lines = (read_source(str(HERE / name)) or "").splitlines()
    starts = [k for k, line in enumerate(lines) if TEXT_BLOCK_START.match(line)]
    if shows_texts or not starts:
        return ShownFile("\n".join(lines), len(starts), {}, [])
    shown: list[str] = []
    file_lines: list[int] = []
    folded: dict[int, int] = {}
    k = 0
    while k < len(lines):
        found = TEXT_BLOCK_START.match(lines[k])
        if found is None:
            shown.append(lines[k])
            file_lines.append(k)
            k += 1
            continue
        end = next((j for j in range(k + 1, len(lines)) if lines[j].strip() == '"""'), len(lines) - 1)
        blank_before = bool(shown) and not shown[-1].strip()
        while shown and not shown[-1].strip():  # one blank line before it, whatever the file has
            shown.pop()
            file_lines.pop()
        if blank_before:
            shown.append("")
            file_lines.append(k - 1)
        folded[len(shown)] = k
        mark = COMMENT_MARKS.get(Path(name).suffix, "#")
        shown.append(f'{mark} [+] the text "{found.group(1)}", {end - k - 1} lines')
        file_lines.append(k)
        k = end + 1
        if k < len(lines) and not lines[k].strip():  # and one after it
            shown.append("")
            file_lines.append(k)
            while k < len(lines) and not lines[k].strip():
                k += 1
    return ShownFile("\n".join(shown), len(starts), folded, file_lines)


def show_in_editor(shown: ShownFile) -> None:
    """The editor's text, numbered as the file: where texts are folded, a decorator gives each line its file's
    number, in place of the editor's own numbers"""
    editor = CODE.editor
    editor.set_text(shown.text)
    editor.set_show_line_numbers_enabled(not shown.file_lines)
    if not shown.file_lines:
        editor.clear_line_decorator()
        return
    digits = len(str(shown.file_lines[-1] + 1))

    def file_line_number(decorator: imgui_color_text_edit.TextEditor.Decorator) -> None:
        if decorator.line < len(shown.file_lines):
            number = str(shown.file_lines[decorator.line] + 1)
            right = decorator.width - decorator.glyph_size.x  # a space before the code
            imgui.set_cursor_pos_x(imgui.get_cursor_pos_x() + right - imgui.calc_text_size(number).x)
            imgui.text_disabled(number)

    editor.set_line_decorator(digits + 2, file_line_number)


@dataclass
class CodePlace:
    """A place to go to in a file: its name, the function or the class there ("": the name is one), and its line"""
    name: str
    definition: str
    line: int  # from 0, in the text shown


@cache
def code_places(name: str, shows_texts: bool) -> list[CodePlace]:
    """The places of a file, in the text shown. In this one: the strategies' functions, named as their rows, then the
    LANDMARKS. In another one: its functions and its classes, in order."""
    lines = shown_file(name, shows_texts).text.splitlines()
    definitions = {found.group(1): k for k, line in enumerate(lines) if (found := DEFINITION_LINE.match(line))}
    if name != Path(__file__).name:
        return [CodePlace(definition, "", line) for definition, line in definitions.items()]
    named = [(strategy.name, strategy.compute.__name__) for strategy in STRATEGIES] + LANDMARKS
    return [CodePlace(title, definition, definitions[definition]) for title, definition in named]


@cache
def file_roles() -> dict[str, str]:
    """Each file's role, from the list of the text "Code view": "[[a]] and [[b]]: their role" """
    roles = {}
    for line in section_text("Code view").splitlines():
        if line.startswith("* ") and "]]: " in line:
            role = line.rsplit("]]: ", 1)[1]
            for name in re.findall(r"\[\[([^\]|]+)", line):
                roles[name] = role[:1].upper() + role[1:]
    return roles


def code_place_choice(places: list[CodePlace]) -> int | None:
    """The dropdown of a file's places, "Top of the file" first: the line to go to, when one is chosen"""
    chosen = None
    imgui.set_next_item_width(em_size(15))
    imgui.begin_disabled(not places)  # a file without functions (a shell script)
    if imgui.begin_combo("##place", CODE.place):
        for k, place in enumerate([CodePlace(TOP_OF_FILE, "", 0), *places]):
            if imgui.selectable(f"{place.name}##{k}", place.name == CODE.place)[0]:
                CODE.place, chosen = place.name, place.line
            if place.definition:
                imgui.same_line()
                imgui.text_disabled(place.definition)
        imgui.end_combo()
    imgui.end_disabled()
    return chosen


def file_item(name: str) -> bool:
    """A file in the dropdown or the list: its name, its role under it, dimmed and wrapped. Returns whether it was
    chosen."""
    line, pad = imgui.get_text_line_height(), imgui.get_style().frame_padding
    role, width = file_roles().get(name, ""), imgui.get_content_region_avail().x
    role_height = imgui.calc_text_size(role, wrap_width=width).y
    top_left = imgui.get_cursor_screen_pos()
    chosen = imgui.selectable(f"##file {name}", name == NAV.file, 0, ImVec2(0, line + role_height + pad.y))[0]
    draw = imgui.get_window_draw_list()
    draw.add_text(top_left, imgui.get_color_u32(imgui.Col_.text), name)
    draw.add_text(imgui.get_font(), imgui.get_font_size(), top_left + ImVec2(0, line),
                  imgui.get_color_u32(imgui.Col_.text_disabled), role, width)
    return chosen


def files_by_role() -> None:
    """The demo's files, under their groups: a click on one shows it"""
    for group, names in FILE_GROUPS:
        present = [name for name in names if name in SOURCES]
        if present:
            imgui.separator_text(group)
        for name in present:
            if file_item(name):
                NAV.file = name


def link_chip(top_left: ImVec2, label: str, url: str) -> float:
    """A small framed link at top_left: a web address, opened as the page's other links are (the browser's tap
    handler). Returns its width."""
    pad = imgui.get_style().frame_padding
    size = imgui.calc_text_size(label) + pad * 2
    imgui.get_window_draw_list().add_rect_filled(top_left, top_left + size, imgui.get_color_u32(imgui.Col_.button),
                                                 em_size(0.3))
    imgui.set_cursor_screen_pos(top_left + pad)
    rich_md.render_text_as_link(label, url)
    return size.x


def code_header() -> None:
    """The Code view's title, its links at the right, and one sentence about the files"""
    arrow = icons_fontawesome_6.ICON_FA_ARROW_UP_RIGHT_FROM_SQUARE
    chips = [(f"GitHub {arrow}", GITHUB_URL), (f"Playground {arrow}", PLAYGROUND_URL)]
    style = imgui.get_style()
    chips_width = sum(imgui.calc_text_size(label).x + 2 * style.frame_padding.x for label, _ in chips)
    chips_width += style.item_spacing.x * (len(chips) - 1)
    line_top = imgui.get_cursor_screen_pos()
    push_font_at(None, imgui.get_font_size() * PAGE_NAME_FONT)
    imgui.text("The demo's code")
    imgui.pop_font()
    title_right, after_title = imgui.get_item_rect_max().x, imgui.get_cursor_screen_pos()
    # At the title's right, where they fit beside it; under it otherwise
    x = imgui.get_window_pos().x + imgui.get_window_width() - style.window_padding.x - chips_width
    top = line_top.y if title_right + 2 * style.item_spacing.x <= x else after_title.y
    for label, url in chips:
        x += link_chip(ImVec2(x, top), label, url) + style.item_spacing.x
    chips_bottom = top + imgui.get_frame_height() + style.item_spacing.y
    imgui.set_cursor_screen_pos(ImVec2(after_title.x, max(after_title.y, chips_bottom)))
    if not IN_BROWSER:
        push_font_at(None, em_size(0.8))
        dimmed_text(str(HERE))
        imgui.pop_font()
    imgui.push_text_wrap_pos(0.0)
    dimmed_text(" ".join(section_text("Code view").split("\n\n", 1)[0].split()))
    imgui.pop_text_wrap_pos()


def files_view(wide: bool) -> None:
    """Code: the demo's files, one at a time, in an editor that fills the room. The page does not scroll: the editor
    does. On a phone, a dropdown chooses the file; on a wide window, a list at the editor's left. Another dropdown
    chooses a place in it. The ::md texts show folded, one line each, until the switch or a tap on one shows them."""
    code_header()
    if wide:
        imgui.begin_child("files", ImVec2(em_size(20), 0))
        files_by_role()
        imgui.end_child()
        imgui.same_line()
        imgui.begin_group()
    editor, jump_to = CODE.editor, None
    with imgui_kit.flow("code choices"):
        if not wide:
            imgui_kit.flow_next()
            width = min(imgui.get_content_region_avail().x, em_size(13))
            imgui.set_next_item_width(width)
            room = imgui.get_content_region_avail().x
            imgui.set_next_window_size_constraints(ImVec2(room, 0), ImVec2(room, FILES_MENU_MAX_PX))
            if imgui.begin_combo("##file", NAV.file):
                files_by_role()
                imgui.end_combo()
        imgui_kit.flow_next()
        jump_to = code_place_choice(code_places(NAV.file, CODE.shows_texts))
        imgui_kit.flow_next()
        texts = shown_file(NAV.file, True).texts
        imgui.begin_disabled(texts == 0)
        _, CODE.shows_texts = imgui.checkbox(f"Show the texts ({texts})###show the texts", CODE.shows_texts)
        imgui.end_disabled()
        imgui_kit.flow_next()
        code_size_stepper(thumb_height())
    shown = shown_file(NAV.file, CODE.shows_texts)
    if CODE.file != NAV.file or CODE.texts_shown_in_editor != CODE.shows_texts:
        opens_first, new_file = not CODE.file, CODE.file != NAV.file
        show_in_editor(shown)
        if new_file:
            language = imgui_color_text_edit.TextEditor.lookup_language_by_extension(Path(NAV.file).suffix)
            editor.set_language(language)
            editor.set_read_only_enabled(True)
            editor.set_show_whitespaces_enabled(False)
            editor.set_palette(imgui_color_text_edit.TextEditor.get_dark_palette())
            CODE.place = TOP_OF_FILE
        CODE.file, CODE.texts_shown_in_editor, CODE.cursor_line = NAV.file, CODE.shows_texts, 0
        places = {place.name: place.line for place in code_places(NAV.file, CODE.shows_texts)}
        if opens_first and NAV.file == Path(__file__).name:  # at its first opening, the view shows the baseline's code
            CODE.place = code_places(NAV.file, CODE.shows_texts)[0].name
        jump_to = jump_to if jump_to is not None else places.get(CODE.place, 0)
    if jump_to is not None:
        editor.scroll_to_line(jump_to, imgui_color_text_edit.TextEditor.Scroll.align_top)
    code_font = rich_md.get_code_font()  # monospace: the editor lays out its text in columns
    imgui.push_font(code_font.font, code_font.size * CODE_SIZES[CODE_SIZE.index])
    editor.render("##code", ImVec2(0, imgui.get_content_region_avail().y))
    over_text = editor.is_mouse_pos_over_text_area(imgui.get_mouse_pos())
    if over_text and editor.get_doc_pos_at_mouse_pos(imgui.get_mouse_pos()).line in shown.folded_lines:
        imgui.set_mouse_cursor(imgui.MouseCursor_.hand)
    imgui.pop_font()
    cursor_line = editor.get_main_cursor_position().line
    if cursor_line != CODE.cursor_line and cursor_line in shown.folded_lines:  # a tap on a folded text: it shows
        CODE.shows_texts = True
        CODE.place = TOP_OF_FILE
        show_in_editor(shown_file(NAV.file, True))
        CODE.texts_shown_in_editor = True
        editor.scroll_to_line(shown.folded_lines[cursor_line], imgui_color_text_edit.TextEditor.Scroll.align_top)
        cursor_line = 0
    CODE.cursor_line = cursor_line
    if wide:
        imgui.end_group()


def keep_tag_characters(typed: imgui.InputTextCallbackData) -> int:
    """The callback of the tag's text input, for each character typed and at each frame: it keeps the characters
    that a tag may hold, and no more of them than a tag's length"""
    if typed.event_flag == imgui.InputTextFlags_.callback_char_filter:
        return 0 if bench_runs.clean_tag(chr(typed.event_char)) else 1  # 1 drops the character
    if typed.buf_text_len > bench_runs.MAX_TAG:
        typed.delete_chars(bench_runs.MAX_TAG, typed.buf_text_len - bench_runs.MAX_TAG)
    return 0


@dataclass
class Participation:
    """Compare's "Participate?" box: open or closed, on its way, and what this visit sent. It starts closed."""
    is_open: bool = False
    since: float | None = None  # when it last started to open or to close (None: never)
    openness_then: float = 0.0  # how open it was then, from 0 to 1
    fields_height: float = 0.0  # the height of what it holds, open, at the last frame
    sending_as: tuple[str, str] | None = None  # the name and the tag of the run on its way to the list
    sent_as: tuple[str, str] | None = None  # and of the run that this visit sent last

    def openness(self) -> float:
        """How open it is, from 0 to 1: it opens and closes in OPEN_SECONDS"""
        if self.since is None or hello_imgui.prefers_reduced_motion():
            return 1.0 if self.is_open else 0.0
        share = min(1.0, (imgui.get_time() - self.since) / OPEN_SECONDS)
        return self.openness_then + ((1.0 if self.is_open else 0.0) - self.openness_then) * share

    def toggle(self, is_open: bool) -> None:
        """It opens, or closes, from where it is"""
        self.openness_then, self.is_open, self.since = self.openness(), is_open, imgui.get_time()


PARTICIPATION = Participation()


def disclosure_arrow(center: ImVec2, openness: float, color: int) -> None:
    """A small triangle that points right when closed, and down when open: a quarter turn"""
    angle, size = openness * math.pi / 2, em_size(0.32)
    cos, sin = math.cos(angle), math.sin(angle)
    points = [(size, 0.0), (-0.6 * size, -0.8 * size), (-0.6 * size, 0.8 * size)]
    turned = [ImVec2(center.x + x * cos - y * sin, center.y + x * sin + y * cos) for x, y in points]
    imgui.get_window_draw_list().add_triangle_filled(turned[0], turned[1], turned[2], color)


def participate_line(own: dict[str, Any] | None, openness: float) -> None:
    """The box's line, always in view: its arrow, "Participate?" and "Nothing is sent before your click" (under it
    where they do not fit side by side). Once this visit's run is in the list: "✓ Your run is in the list". Before
    the benchmark ends: a grey arrow, and the line says so. The whole line is the target."""
    part, style = PARTICIPATION, imgui.get_style()
    top_left, arrow_room = imgui.get_cursor_screen_pos(), em_size(1.2)
    arrow_center = top_left + ImVec2(arrow_room / 2, imgui.get_text_line_height() / 2)
    imgui.dummy(ImVec2(arrow_room, imgui.get_text_line_height()))
    imgui.same_line(0, 0)
    if own is None:
        disclosure_arrow(arrow_center, 0.0, imgui.get_color_u32(imgui.Col_.text_disabled))
        imgui.text_disabled("Your run: the benchmark is still running")
        return
    disclosure_arrow(arrow_center, openness, imgui.get_color_u32(imgui.Col_.text))
    is_listed = part.sent_as is not None and RUNS.own_id is not None
    if is_listed and not part.is_open:
        imgui.text(f"{icons_fontawesome_6.ICON_FA_CHECK}  Your run is in the list")
    else:
        hint = "Nothing is sent before your click"
        imgui.text("Participate?")
        beside = imgui.calc_text_size(hint).x + 2 * style.item_spacing.x <= imgui.get_content_region_avail().x
        if beside:
            imgui.same_line(0, 2 * style.item_spacing.x)
        else:
            imgui.set_cursor_pos_x(imgui.get_cursor_pos_x() + arrow_room)
        imgui.text_disabled(hint)
    bottom_right = ImVec2(top_left.x + imgui.get_content_region_avail().x, imgui.get_item_rect_max().y)
    if area_button("participate?", top_left, bottom_right):
        part.toggle(not part.is_open)
    if imgui.is_item_hovered() and imgui.get_io().mouse_source == imgui.MouseSource.mouse:  # a finger has no hover
        imgui.get_window_draw_list().add_rect_filled(top_left - ImVec2(em_size(0.3), em_size(0.2)),
                                                     bottom_right + ImVec2(em_size(0.3), em_size(0.2)),
                                                     imgui.get_color_u32(imgui.Col_.text, 0.07), em_size(0.3))


def participate_fields(own: dict[str, Any]) -> None:
    """What the box holds, open: what the page tells of the machine, its name (the page's guess, which the visitor
    may change) and a tag, what is sent, and the button that sends it. The fields wait while a run is on its way."""
    part = PARTICIPATION
    dimmed_text(bench_runs.machine_text(own))
    if IN_BROWSER:  # a browser tells little of its machine
        dimmed_text("The name below is your browser's guess: it may name a similar chip (an M1 for an M4), and fewer "
                    "cores than you have. Edit it if you know better.")
    imgui.begin_disabled(RUNS.sending is not None)
    guess = bench_runs.run_from_json(own | {"id": 0, "name": "", "created": ""}).hardware_name()
    name_width, tag_width = em_size(16), em_size(9)
    side_by_side = name_width + tag_width + imgui.get_style().item_spacing.x <= imgui.get_content_region_avail().x
    imgui.set_next_item_width(min(imgui.get_content_region_avail().x, name_width))
    was_typed, typed = imgui.input_text_with_hint("##machine", "a name for this machine", RUNS.name or guess)
    if was_typed:  # emptied, or typed back as it was: the guess, which the list builds by itself
        RUNS.name = "" if typed.strip() in ("", guess) else typed.strip()[:bench_runs.MAX_TYPED_NAME]
    if side_by_side:
        imgui.same_line()
    imgui.set_next_item_width(tag_width)
    tag_flags = imgui.InputTextFlags_.callback_char_filter | imgui.InputTextFlags_.callback_always
    _, RUNS.tag = imgui.input_text_with_hint("##tag", "a tag (optional)", RUNS.tag, tag_flags, keep_tag_characters)
    imgui.end_disabled()
    dimmed_text("What is sent: the speeds, the line above, the name and the tag. Nothing leaves this machine before "
                "your click.")
    is_sent = part.sent_as == (RUNS.name, RUNS.tag) and RUNS.own_id is not None
    label = "Sending..." if RUNS.sending is not None else "Sent" if is_sent else "Send my run"
    imgui.begin_disabled(RUNS.sending is not None or is_sent)
    if accent_button(f"{label}###send my run"):
        part.sending_as = (RUNS.name, RUNS.tag)
        RUNS.send(own)
    imgui.end_disabled()
    if RUNS.send_error:
        imgui.text_colored(ImVec4(1.0, 0.45, 0.45, 1.0), f"Not sent: {RUNS.send_error}")


def participate(own: dict[str, Any] | None) -> None:
    """This machine's run, on the accent's tint: "Participate?", a line that opens a box, and the box. Its height
    grows from 0 to what it holds, and what is below moves down with it. A run sent closes it by itself."""
    part = PARTICIPATION
    if part.sending_as is not None and RUNS.sending is None:  # the run arrived, or failed: it stays open then
        if not RUNS.send_error:
            part.sent_as = part.sending_as
            part.toggle(False)
        part.sending_as = None
    openness = part.openness() if own is not None else 0.0
    if 0 < openness < 1:
        hello_imgui.request_refresh()  # its frames follow each other at once: no idling meanwhile
    imgui.push_style_color(imgui.Col_.child_bg, hex_color(ACCENT_SOFT))
    imgui.push_style_var(imgui.StyleVar_.child_rounding, em_size(0.4))
    imgui.begin_child("participate", ImVec2(0, 0),
                      imgui.ChildFlags_.always_use_window_padding | imgui.ChildFlags_.auto_resize_y)
    imgui.pop_style_var()
    imgui.pop_style_color()
    participate_line(own, openness)
    if own is not None and openness > 0:
        flags = imgui.WindowFlags_.no_scrollbar | imgui.WindowFlags_.no_scroll_with_mouse
        imgui.begin_child("participate fields", ImVec2(0, max(1.0, openness * part.fields_height)), 0, flags)
        top = imgui.get_cursor_pos_y()
        imgui.spacing()
        participate_fields(own)
        part.fields_height = imgui.get_cursor_pos_y() - top
        imgui.end_child()
    imgui.end_child()


def chip(label: str, is_on: bool) -> bool:
    """A choice as a chip: rounded, on the accent's tint when it is on. Whether it was tapped."""
    on_color, off_color = hex_color(ACCENT_SOFT), imgui.get_style_color_vec4(imgui.Col_.frame_bg)
    for col in (imgui.Col_.button, imgui.Col_.button_hovered, imgui.Col_.button_active):
        imgui.push_style_color(col, on_color if is_on else off_color)
    imgui.push_style_color(imgui.Col_.border, ACCENT if is_on else imgui.get_style_color_vec4(imgui.Col_.border))
    imgui.push_style_var(imgui.StyleVar_.frame_rounding, em_size(1.0))
    imgui.push_style_var(imgui.StyleVar_.frame_border_size, 1.0)
    clicked = imgui.button(label)
    imgui.pop_style_var(2)
    imgui.pop_style_color(4)
    return clicked


def chips(str_id: str, labels: list[str], current: int) -> int:
    """Chips in a row that wraps, one of them on: the choice"""
    with imgui_kit.flow(str_id):
        for k, label in enumerate(labels):
            imgui_kit.flow_next()
            if chip(f"{label}##{str_id}", k == current):
                current = k
    return current


def sheet_label(text: str) -> None:
    """A group's name in the filters' sheet: small, dimmed"""
    push_font_at(None, em_size(0.75))
    imgui.text_disabled(text.upper())
    imgui.pop_font()


def filters_count() -> int:
    """How many filters are on"""
    return sum([LOOK.device != 0, bool(LOOK.runs_in), bool(LOOK.system), bool(LOOK.search.strip())])


def filters_text(shown: int, total: int) -> str:
    """The line that says which runs show"""
    device = ["every device", "mobiles", "computers"][LOOK.device]
    searched = f', "{LOOK.search.strip()}"' if LOOK.search.strip() else ""
    return (f"Showing {shown} of {total} runs: {device}, {LOOK.runs_in or 'every browser'}, "
            f"{LOOK.system or 'every system'}{searched}.")


def filters_sheet(runs: list[bench_runs.Run], wide: bool, chip_corner: ImVec2) -> None:
    """The filters, in a sheet over the comparison: by device, browser and system, and a search. On a narrow window,
    it rises from the bottom of the place, over a shade. On a wide one, it drops from its chip. "Done", or a tap
    out of it, closes it."""
    if not imgui.is_popup_open("filters"):
        return
    assert place_box is not None
    if wide:
        imgui.set_next_window_pos(chip_corner, imgui.Cond_.always, ImVec2(1.0, 0.0))
        imgui.set_next_window_size(ImVec2(em_size(SHEET_EM), 0))
    else:
        imgui.get_window_draw_list().add_rect_filled(place_box[0], place_box[1],
                                                     imgui.get_color_u32((0.0, 0.0, 0.0, 0.45)))
        imgui.set_next_window_pos(ImVec2(place_box[0].x, place_box[1].y), imgui.Cond_.always, ImVec2(0.0, 1.0))
        imgui.set_next_window_size(ImVec2(place_box[1].x - place_box[0].x, 0))
    imgui.push_style_var(imgui.StyleVar_.popup_rounding, em_size(0.9))
    imgui.push_style_var(imgui.StyleVar_.window_padding, ImVec2(em_size(0.9), em_size(0.7)))
    is_open = imgui.begin_popup("filters", imgui.WindowFlags_.no_move | imgui.WindowFlags_.no_saved_settings)
    imgui.pop_style_var(2)
    if not is_open:
        return
    sheet_label("Devices")
    LOOK.device = chips("devices", DEVICE_FILTERS, LOOK.device)
    for label, values, current in (("Browser", sorted({run.runs_in_family() for run in runs}), LOOK.runs_in),
                                   ("System", sorted({run.system for run in runs}), LOOK.system)):
        sheet_label(label)
        choice = chips(label, ["All", *values], values.index(current) + 1 if current in values else 0)
        chosen = values[choice - 1] if choice else ""
        if label == "Browser":
            LOOK.runs_in = chosen
        else:
            LOOK.system = chosen
    sheet_label("Search")
    imgui.set_next_item_width(min(imgui.get_content_region_avail().x, em_size(16)))
    _, LOOK.search = imgui.input_text_with_hint("##search", "a machine or a tag", LOOK.search)
    sheet_label("You are here")
    _, LOOK.like_with_like = imgui.checkbox("Only runs like mine (browser, or desktop)", LOOK.like_with_like)
    sheet_label("All runs: the plot")
    with imgui_kit.flow("plot look"):
        imgui_kit.flow_next()
        LOOK.kind = chips("kind", PLOT_KINDS, LOOK.kind)
        imgui_kit.flow_next()
        LOOK.linear = chips("scale", ["Log", "Linear"], int(LOOK.linear)) == 1
    imgui.spacing()
    with imgui_ctx.begin_horizontal("sheet end", ImVec2(imgui.get_content_region_avail().x, 0)):
        imgui.begin_disabled(RUNS.loading is not None)
        if imgui.button(f"{icons_fontawesome_6.ICON_FA_ARROW_ROTATE_RIGHT}  Load the runs again"):
            RUNS.load()
        imgui.end_disabled()
        imgui.spring(1)
        if accent_button("Done"):
            imgui.close_current_popup()
    imgui.end_popup()


def plot_height_over_table(own: dict[str, Any] | None, runs: list[bench_runs.Run]) -> float:
    """The plot's height over the table: RUNS_PLOT_EM, and with few runs, the room the table leaves, up to twice that"""
    push_font_at(None, imgui.get_font_size() * RUNS_TABLE_FONT)
    table = (len(runs) + (own is not None) + 2) * table_row_height()  # its runs, and about two rows for its titles
    imgui.pop_font()
    texts = 4 * imgui.get_text_line_height_with_spacing()  # the lines under the plot
    room = imgui.get_content_region_avail().y - texts - table
    return float(np.clip(room, em_size(RUNS_PLOT_EM), em_size(2 * RUNS_PLOT_EM)))


def plot_height() -> float:
    """A plot's height: the room left, with a few lines under it, from RUNS_PLOT_EM to twice that"""
    room = imgui.get_content_region_avail().y - 4 * imgui.get_text_line_height_with_spacing()
    return float(np.clip(room, em_size(RUNS_PLOT_EM), em_size(2 * RUNS_PLOT_EM)))


def run_aside(run: bench_runs.Run) -> float:
    """Where a shared run's dots stand, aside of their strategy, the same way at each strategy: the dots of a strategy
    do not pile up (the plot's "Dots" look)"""
    return float(run.id * 0.618 % 1.0 - 0.5) * 0.5


def run_line(label: str, speeds: list[float | None], color: tuple[float, float, float, float],
             aside: float = 0.0) -> None:
    """A run in the plot: a line across the strategies, with a dot at each, `aside` of them (on its own dots, in the
    "Dots" look). It stops at a strategy that did not run."""
    xs = np.arange(len(speeds), dtype=np.float64) + aside
    ys = np.array([speed or np.nan for speed in speeds], np.float64)
    implot.plot_line(label, xs, ys, implot.Spec(line_color=ImVec4(*color), line_weight=em_size(0.16),
                                                marker=implot.Marker_.circle, marker_size=em_size(0.25)))


def linear_ticks(top: float) -> list[float]:
    """From 0 to `top`, three to six round values: 0, 500 G, 1 T, 1.5 T"""
    decade = 10.0 ** np.floor(np.log10(top))
    strategy = next(decade * share for share in (2, 1, 0.5, 0.2, 0.1) if top / (decade * share) >= 3)
    return [float(tick) for tick in np.arange(0.0, top, strategy)]


def runs_plot(own: dict[str, Any] | None, runs: list[bench_runs.Run], height: float) -> None:
    """The speeds across the strategies, on a log scale, or a linear one. The shared runs are dots, or lines. This
    machine's run is a line in the accent color, and the run picked in the table a line in orange."""
    flags = implot.Flags_.no_inputs | implot.Flags_.no_menus | implot.Flags_.no_box_select
    is_tight = imgui.get_content_region_avail().x < em_size(RUNS_PLOT_TIGHT_EM)  # even their short names touch
    push_font_at(None, imgui.get_font_size() * (RUNS_TABLE_FONT if is_tight else 1.0))
    # The strategies' names in full where the widest one fits its slot, with a space on each side
    slot = (imgui.get_content_region_avail().x - em_size(PLOT_LEFT_AXIS_EM)) / len(bench_runs.SPEEDS)
    has_room = max(imgui.calc_text_size(name).x for name in ("Python", "Threads", "NumPy")) + em_size(1.2) <= slot
    if not implot.begin_plot("##shared runs plot", ImVec2(-1, height), flags):
        imgui.pop_font()
        return
    strategies = np.arange(len(bench_runs.SPEEDS), dtype=np.float64)
    own_speeds = [own[speed] for speed in bench_runs.SPEEDS] if own is not None else []
    implot.setup_axes("", "iterations/s" if LOOK.linear else "iterations/s, log scale",
                      implot.AxisFlags_.no_grid_lines, implot.AxisFlags_.none)
    implot.setup_axis_limits(implot.ImAxis_.x1, -0.5, len(strategies) - 0.5, implot.Cond_.always)
    if LOOK.linear:  # up to the fastest speed shown: on this scale, the slow strategies all lie on the axis
        fastest = max([speed or 0.0 for run in runs for speed in run.speeds] + [speed or 0.0 for speed in own_speeds])
        top = 1.05 * fastest if fastest else PLOT_SPEEDS[1]
        ticks = linear_ticks(top)
        implot.setup_axis_limits(implot.ImAxis_.y1, 0.0, top, implot.Cond_.always)
    else:  # a fixed range: a filter leaves the axis in place
        ticks = [10.0 ** power for power in range(6, 14)]
        implot.setup_axis_scale(implot.ImAxis_.y1, implot.Scale_.log10)
        implot.setup_axis_limits(implot.ImAxis_.y1, PLOT_SPEEDS[0], PLOT_SPEEDS[1], implot.Cond_.always)
    names = ["Python" if has_room else "Py", "NumPy", "JS", "C++", "Threads" if has_room else "Thr.", "Tuned", "GPU"]
    assert len(names) == len(strategies)  # ImPlot reads a name per tick, and does not check that it has one
    implot.setup_axis_ticks(implot.ImAxis_.x1, strategies.tolist(), names, False)
    implot.setup_axis_ticks(implot.ImAxis_.y1, ticks,
                            [speed_text(tick).replace(".0", "") if tick else "0" for tick in ticks], False)
    implot.setup_legend(implot.Location_.north_west, implot.LegendFlags_.no_buttons | implot.LegendFlags_.no_menus)

    if runs:
        ink = imgui.get_style_color_vec4(imgui.Col_.text)
        crowded = 2 if len(runs) > 300 else 1 if len(runs) > 30 else 0  # the more runs, the fainter each one
        speeds = np.array([[speed or np.nan for speed in run.speeds] for run in runs], np.float64)
        if LOOK.kind == AS_LINES:  # one call for all the lines: a NaN after each run stops its line
            xs = np.tile(np.append(strategies, np.nan), len(runs))
            ys = np.hstack([speeds, np.full((len(runs), 1), np.nan)]).ravel()
            color = ImVec4(ink.x, ink.y, ink.z, (0.55, 0.3, 0.1)[crowded])
            implot.plot_line("Others", xs, ys, implot.Spec(line_color=color))
        else:  # a run's dots stand a little aside of their strategy
            aside = np.array([run_aside(run) for run in runs])
            xs, ys = (strategies[None, :] + aside[:, None]).ravel(), speeds.ravel()
            color = ImVec4(ink.x, ink.y, ink.z, (0.8, 0.55, 0.3)[crowded])
            dots = implot.Spec(marker=implot.Marker_.circle, marker_size=em_size((0.25, 0.18, 0.13)[crowded]),
                               marker_fill_color=color, marker_line_color=color, line_weight=0.0)
            implot.plot_scatter("Others", xs[~np.isnan(ys)], ys[~np.isnan(ys)], dots)
    picked = next((run for run in runs if run.id == LOOK.picked_id), None)
    hovered = next((run for run in runs if run.id == LOOK.hovered_id and run is not picked), None)
    on_dots = LOOK.kind != AS_LINES  # the picked and the hovered runs' lines go through their own dots
    if hovered is not None:
        hovered_color = (*PICKED[:3], HOVERED_ALPHA)
        run_line(hovered.shown_name(), hovered.speeds, hovered_color, run_aside(hovered) if on_dots else 0.0)
    if picked is not None:
        run_line(picked.shown_name(), picked.speeds, PICKED, run_aside(picked) if on_dots else 0.0)
    if own is not None:
        run_line("You", own_speeds, ACCENT, 0.0)
    implot.end_plot()
    imgui.pop_font()


def share_beaten(speed: float, others: list[float]) -> int | None:
    """Of the other runs' speeds, the share that this speed beats, in percent (None: no other run)"""
    return round(100 * sum(other < speed for other in others) / len(others)) if others else None


def here_marks(crowded: int) -> tuple[implot.Spec, implot.Spec]:
    """How "You are here" draws the other runs' dots, the fainter the more they are, and this machine's mark"""
    ink = imgui.get_style_color_vec4(imgui.Col_.text)
    color, white = ImVec4(ink.x, ink.y, ink.z, (0.8, 0.55, 0.3)[crowded]), ImVec4(1.0, 1.0, 1.0, 1.0)
    others = implot.Spec(marker=implot.Marker_.circle, marker_size=em_size((0.25, 0.18, 0.13)[crowded]),
                         marker_fill_color=color, marker_line_color=color, line_weight=0.0)
    you = implot.Spec(marker=implot.Marker_.circle, marker_size=em_size(0.42), marker_fill_color=ImVec4(*ACCENT),
                      marker_line_color=white, line_weight=em_size(0.12))
    return others, you


def here_all_strategies(own_speeds: list[float | None] | None, runs: list[bench_runs.Run], crowded: int,
                   height: float) -> None:
    """You are here, on every strategy at once: a line per strategy, on a log scale from its slowest run at the left to
    its fastest at the right (their speeds under its ends), a dot per run, and this machine's mark, with the share of the
    other runs that it beats (and its speed, where the room allows). The run picked in the table: an orange ring on
    each line (a faint one for the run under the mouse). Under the plot, the average of these shares."""
    width = imgui.get_content_region_avail().x
    titles = SPEED_TITLES if width >= em_size(RUNS_PLOT_NAMES_EM) else SPEED_SHORT_TITLES
    with_speed = width >= em_size(HERE_SPEED_EM)
    rows = np.arange(len(titles), dtype=np.float64)[::-1]  # the first strategy at the top
    shares: list[int] = []
    flags = implot.Flags_.no_inputs | implot.Flags_.no_menus | implot.Flags_.no_box_select | implot.Flags_.no_legend
    picked = next((run for run in runs if run.id == LOOK.picked_id), None)
    hovered = next((run for run in runs if run.id == LOOK.hovered_id and run is not picked), None)
    marked = ((hovered, HOVERED_ALPHA), (picked, 1.0))  # the rings' runs, and how opaque they are
    rings: list[tuple[bench_runs.Run, float]] = [(run, alpha) for run, alpha in marked if run is not None]
    ring_xs: list[list[float]] = [[] for _ in rings]
    ring_ys: list[list[float]] = [[] for _ in rings]
    if implot.begin_plot("##you are here", ImVec2(-1, height), flags):
        implot.setup_axes("", "", implot.AxisFlags_.no_decorations, implot.AxisFlags_.no_grid_lines)
        right = 1.36 if with_speed else 1.24  # room for the shares, and the speeds
        implot.setup_axis_limits(implot.ImAxis_.x1, -0.06, right, implot.Cond_.always)
        implot.setup_axis_limits(implot.ImAxis_.y1, -0.6, len(titles) - 0.4, implot.Cond_.always)
        implot.setup_axis_ticks(implot.ImAxis_.y1, rows[::-1].tolist(), titles[::-1], False)
        others_spec, you_spec = here_marks(crowded)
        xs, ys, own_xs, own_ys = [], [], [], []
        for strategy, row in enumerate(rows):
            others = [speed for run in runs if (speed := run.speeds_to_rank()[strategy])]
            own = own_speeds[strategy] if own_speeds else None
            every = others + ([own] if own else [])
            if not every:
                continue
            slowest, fastest = np.log10(min(every)), np.log10(max(every))

            def place(speed: float, slowest: float = slowest, fastest: float = fastest) -> float:
                return float((np.log10(speed) - slowest) / (fastest - slowest)) if fastest > slowest else 0.5

            implot.plot_line(f"##line {strategy}", np.array([0.0, 1.0]), np.array([row, row]),
                             implot.Spec(line_color=imgui.get_style_color_vec4(imgui.Col_.border)))
            line_ends(min(every), max(every), float(row))
            xs += [place(speed) for speed in others]
            ys += [float(row)] * len(others)
            share = share_beaten(own, others) if own else None
            if own:
                own_xs.append(place(own))
                own_ys.append(float(row))
            for k, (run, _) in enumerate(rings):
                if speed := run.speeds_to_rank()[strategy]:
                    ring_xs[k].append(place(speed))
                    ring_ys[k].append(float(row))
            if share is not None and own:
                shares.append(share)
                implot.plot_text(f"{share}%, {speed_text(own)}" if with_speed else f"{share}%", (1 + right) / 2,
                                 float(row))
                if not with_speed:
                    under_line(speed_text(own), (1 + right) / 2, float(row), 0)
        if xs:
            implot.plot_scatter("Others", np.array(xs), np.array(ys), others_spec)
        for k, (_, alpha) in enumerate(rings):
            ring = implot.Spec(marker=implot.Marker_.circle, marker_size=em_size(0.42),
                               marker_fill_color=ImVec4(0, 0, 0, 0), marker_line_color=ImVec4(*PICKED[:3], alpha),
                               line_weight=em_size(0.12))
            implot.plot_scatter(f"##ring {k}", np.array(ring_xs[k]), np.array(ring_ys[k]), ring)
        if own_xs:
            implot.plot_scatter("You", np.array(own_xs), np.array(own_ys), you_spec)
        implot.end_plot()
    if own_speeds is None:
        dimmed_text("Each line runs from a strategy's slowest run to its fastest, on a log scale. Your mark comes "
                    "with your run.")
    elif shares:
        dimmed_text("Each line runs from a strategy's slowest run to its fastest, on a log scale. At its right: the "
                    "share of the other runs that you beat, and your speed.")
    else:
        dimmed_text("No other run to compare with yet.")


def under_line(text: str, x: float, row: float, side: int) -> None:
    """A small dimmed text under a line of You are here, at x: starting there (side 1), ending there (-1), or
    centered (0)"""
    push_font_at(None, em_size(0.8))
    implot.push_style_color(implot.Col_.inlay_text, imgui.get_style_color_vec4(imgui.Col_.text_disabled))
    offset = ImVec2(side * imgui.calc_text_size(text).x / 2, 0.75 * imgui.get_text_line_height())
    implot.plot_text(text, x, row, offset)
    implot.pop_style_color()
    imgui.pop_font()


def line_ends(slowest: float, fastest: float, row: float) -> None:
    """Under a line of You are here, its ends' speeds: the slowest at its left, the fastest at its right"""
    under_line(speed_text(slowest), 0.0, row, 1)
    under_line(speed_text(fastest), 1.0, row, -1)


def here_plot(own: dict[str, Any] | None, runs: list[bench_runs.Run], height: float) -> None:
    """You are here: this machine's place among the shared runs that pass the filters, on every strategy. Like with like
    at first (LOOK.like_with_like): a browser run against the browser runs, a desktop run against the desktop runs."""
    own_run = own_as_run(own) if own is not None else None
    if own_run is not None and LOOK.like_with_like:
        runs = [run for run in runs if run.runs_in == own_run.runs_in]
    own_speeds = own_run.speeds_to_rank() if own_run is not None else None
    crowded = 2 if len(runs) > 300 else 1 if len(runs) > 30 else 0  # the more runs, the fainter each one
    here_all_strategies(own_speeds, runs, crowded, height)
    if own_run is not None and LOOK.like_with_like:
        dimmed_text(f"Against the other {own_run.runs_in} runs only. The filters can show them all.")


def own_as_run(own: dict[str, Any]) -> bench_runs.Run:
    """This machine's run as a row of the table, where it comes first, shared or not"""
    return bench_runs.run_from_json(own | {"id": 0, "name": RUNS.name, "tag": RUNS.tag, "created": ""})


def fitting(text: str, width: float) -> str:
    """The text, or its start and "..." where it is wider than `width` in the current font"""
    if imgui.calc_text_size(text).x <= width:
        return text
    kept, dropped = 0, len(text)  # the longest start that fits has `kept` characters or more, and less than `dropped`
    while dropped - kept > 1:
        middle = (kept + dropped) // 2
        if imgui.calc_text_size(text[:middle] + "...").x <= width:
            kept = middle
        else:
            dropped = middle
    return text[:kept].rstrip() + "..."


def where_it_ran(run: bench_runs.Run) -> str:
    """Under or after a machine's name: its system, and its browser or its Python"""
    return f"{run.system}, {run.browser or f'Python {run.python}'}"


def unit_color(unit: str) -> int:
    """A unit's color: blue for the millions, amber for the billions"""
    return imgui.get_color_u32(hex_color(UNIT_COLORS[unit]))


def speed_in_unit(speed: float, unit: str) -> str:
    """A speed as a number of its column's unit, in two or three digits: "0.78", "7.8", "367", "1 530" """
    value = speed / UNIT_SIZES[unit]
    if round(value, 1) >= 10:
        return count_text(float(f"{value:.3g}"))
    return f"{value:.1f}" if value >= 1 else f"{value:.2g}"


def speed_cell_height() -> float:
    """The height of what speed_cell() draws: a line of text, then its bar"""
    return imgui.get_text_line_height() + (0.15 + BAR_EM) * imgui.get_font_size()


def speed_share(speed: float, fastest: float) -> float:
    """The length of a speed's bar, as a share of its track: linear, the column's fastest run filling it, so that
    close speeds look close and a double looks double. A slow speed still shows a little."""
    return min(1.0, max(0.015, speed / fastest)) if fastest > 0 else 0.015


fastest_kept: dict[tuple[Any, ...], tuple[float, ...]] = {}  # by list of runs shown and this machine's run


def fastest_per_column(runs: list[bench_runs.Run], own: dict[str, Any] | None) -> tuple[float, ...]:
    """The fastest speed of each column among the runs shown, this machine's included: the bars' scale. The
    filters change the runs shown, and so the scale."""
    own_speeds = tuple(own_as_run(own).speeds) if own is not None else ()
    key = (id(runs), len(runs), own_speeds)
    if key not in fastest_kept:
        fastest_kept.clear()  # one list at a time
        columns = len(bench_runs.SPEEDS)
        every = [run.speeds for run in runs] + ([list(own_speeds)] if own_speeds else [])
        fastest_kept[key] = tuple(max((speeds[k] or 0.0 for speeds in every), default=0.0) for k in range(columns))
    return fastest_kept[key]


def speed_cell(top_left: ImVec2, width: float, number: str, share: float, unit: str) -> None:
    """A speed in a table: its number, in its column's unit, and under it a thin bar on its track, this share of it
    long (speed_share). Its color tells the unit."""
    draw, font_size = imgui.get_window_draw_list(), imgui.get_font_size()
    draw.add_text(top_left, imgui.get_color_u32(imgui.Col_.text), number)
    bar_top = top_left.y + imgui.get_text_line_height() + 0.15 * font_size
    bar_bottom, rounding = bar_top + BAR_EM * font_size, 0.07 * font_size
    draw.add_rect_filled(ImVec2(top_left.x, bar_top), ImVec2(top_left.x + width, bar_bottom),
                         imgui.get_color_u32(imgui.Col_.text, 0.15), rounding)  # the track
    draw.add_rect_filled(ImVec2(top_left.x, bar_top), ImVec2(top_left.x + share * width, bar_bottom),
                         unit_color(unit), rounding)


def two_line_columns(width: float, shape: tuple[list[str], bool] | None = None
                     ) -> tuple[list[str], bool, list[float]]:
    """The two-line table's columns, in this width: their titles, whether a title's unit stands under it (else after
    it, on its line), and the columns' edges from the table's left (where each one starts, then where the last one
    ends). The full titles with their units on one line where they fit, else the units under them, else under the
    short titles. A column gets the room of its title with a sort mark, or of a speed, then its share of what is
    left. shape: the titles and the units' place, when they are already chosen (for another width)."""
    font_size = imgui.get_font_size()
    speed_room = imgui.calc_text_size(count_text(8880)).x + 0.6 * font_size
    mark, space = SORT_MARK_EM * font_size, imgui.calc_text_size(" ").x
    unit_width = max(imgui.calc_text_size(f"{unit}/s").x for unit in UNIT_SIZES)
    shapes = [shape] if shape else [(SPEED_TITLES, False), (SPEED_TITLES, True), (SPEED_SHORT_TITLES, True)]
    for titles, unit_under in shapes:
        title_rooms = [imgui.calc_text_size(title).x + (0.0 if unit_under else space + unit_width) for title in titles]
        rooms = [max(room + mark, unit_width, speed_room) for room in title_rooms]
        if sum(rooms) <= width:
            break
    edges = [0.0]
    for room in rooms:
        edges.append(edges[-1] + room * width / sum(rooms))
    return titles, unit_under, edges


def sort_titles(titles: list[str], unit_under: bool, edges: list[float]) -> None:
    """The titles of the two-line table, one per strategy, each with its column's unit ("Python M/s"), in the unit's
    color. unit_under: the unit stands under its title. A click on a title sorts by its strategy: the fastest first,
    then the slowest first, then no more. A triangle after the title tells the order."""
    left, line = imgui.get_cursor_pos_x(), imgui.get_text_line_height()
    draw = imgui.get_window_draw_list()
    for strategy, title in enumerate(titles):
        if strategy > 0:
            imgui.same_line()
        imgui.set_cursor_pos_x(left + edges[strategy])
        corner, unit = imgui.get_cursor_screen_pos(), SPEED_UNITS_IN_TABLE[strategy]
        size = ImVec2(edges[strategy + 1] - edges[strategy], (2 if unit_under else 1) * line)
        if imgui.selectable(f"##sort {strategy}", False, 0, size)[0]:
            if LOOK.sort_strategy != strategy:
                LOOK.sort_strategy, LOOK.fastest_first = strategy, True
            elif LOOK.fastest_first:
                LOOK.fastest_first = False
            else:
                LOOK.sort_strategy = None
        # The title and its unit are drawn over the item that takes the click
        title_end = corner.x + imgui.calc_text_size(title).x
        unit_at = ImVec2(corner.x, corner.y + line) if unit_under else ImVec2(title_end + imgui.calc_text_size(" ").x,
                                                                             corner.y)
        draw.add_text(corner, unit_color(unit), title)
        draw.add_text(unit_at, unit_color(unit), f"{unit}/s")
        if LOOK.sort_strategy == strategy:  # the triangle points down when the fastest come first
            half = 0.22 * imgui.get_font_size()
            first_line_end = title_end if unit_under else unit_at.x + imgui.calc_text_size(f"{unit}/s").x
            x = first_line_end + 0.5 * SORT_MARK_EM * imgui.get_font_size()
            y = corner.y + 0.5 * line
            points = ([ImVec2(x - half, y - half), ImVec2(x + half, y - half), ImVec2(x, y + half)]
                      if LOOK.fastest_first else
                      [ImVec2(x - half, y + half), ImVec2(x, y - half), ImVec2(x + half, y + half)])
            draw.add_triangle_filled(points[0], points[1], points[2], imgui.get_color_u32(imgui.Col_.text))


@dataclass
class RowTexts:
    """A machine's texts in the table, laid out for a width and a font: what changes only with its run"""
    name: str  # what the machine is, given way to where it ran, at the room's width
    name_width: float
    where: str  # where it ran: its system, and its browser or its Python
    speeds: list[tuple[int, str, float]]  # for each strategy with a speed: the strategy, its number, its bar's share


row_texts_kept: dict[tuple[Any, ...], RowTexts] = {}  # by run, width and font: the table lays them out once


def row_texts(run: bench_runs.Run, is_own: bool, width: float, fastest: tuple[float, ...]) -> RowTexts:
    """A machine's texts in the table, as kept until its run, the table's width, its font or the bars' scale (the
    fastest run of each column) changes"""
    name = ("You: " if is_own else "") + run.shown_name()
    key = (name, run.id, tuple(run.speeds), where_it_ran(run), width, imgui.get_font_size(), fastest)
    texts = row_texts_kept.get(key)
    if texts is None:
        if len(row_texts_kept) > 4000:  # a page left open for long: widths and fonts tried, runs come and go
            row_texts_kept.clear()
        where = f", {where_it_ran(run)}"
        fitted = fitting(name, width - imgui.calc_text_size(where).x)  # the name gives way: the rest is short
        speeds = [(strategy, speed_in_unit(speed, SPEED_UNITS_IN_TABLE[strategy]),
                   speed_share(speed, fastest[strategy])) for strategy, speed in enumerate(run.speeds) if speed]
        texts = row_texts_kept[key] = RowTexts(fitted, imgui.calc_text_size(fitted).x, where, speeds)
    return texts


def table_row_height() -> float:
    """The height of a machine in the table, in the current font: its name's line, then its speeds over their bars"""
    return imgui.get_text_line_height() + speed_cell_height() + 0.5 * imgui.get_font_size()


def runs_two_lines(own: dict[str, Any] | None, runs: list[bench_runs.Run]) -> None:
    """The runs, two lines per machine: what it is, then its speeds under the strategies' titles, each over its bar. A
    title's color tells its column's unit. Nothing scrolls sideways, whatever the window's width. This machine's run
    comes first, shared or not. A click on another machine picks its run: the plot draws its line; under the mouse,
    a machine shows its frame, and the plot draws its run faintly. The table fills the room left, TABLE_LEAST_RUNS
    high at least, and ends after its last run. Under it, a line says how its bars are scaled."""
    fastest = fastest_per_column(runs, own)
    runs = list(runs)
    if LOOK.sort_strategy is not None:  # else as the server lists them: the newest first
        strategy = LOOK.sort_strategy
        runs.sort(key=lambda run: run.speeds[strategy] or 0.0, reverse=LOOK.fastest_first)
    if own is not None:
        runs.insert(0, own_as_run(own))

    line_height, margin = imgui.get_text_line_height(), 0.25 * imgui.get_font_size()
    row_height = table_row_height()
    # The titles' shape is chosen for the width that a scroll bar would leave: it decides their height
    narrowest = imgui.get_content_region_avail().x - imgui.get_style().scrollbar_size
    titles, unit_under, _ = two_line_columns(narrowest)
    titles_height = (2 if unit_under else 1) * line_height + imgui.get_style().item_spacing.y
    note_height = imgui.get_text_line_height_with_spacing()  # the bars' line, under the table
    every_run = len(runs) * row_height
    room = imgui.get_content_region_avail().y - titles_height - note_height
    height = min(every_run, max(room, TABLE_LEAST_RUNS * row_height))
    scroll_bar = imgui.get_style().scrollbar_size if len(runs) * row_height > height else 0.0
    width = imgui.get_content_region_avail().x - scroll_bar
    _, _, edges = two_line_columns(width, (titles, unit_under))
    sort_titles(titles, unit_under, edges)

    text = imgui.get_style_color_vec4(imgui.Col_.text)
    ink = imgui.get_color_u32(text)
    faint_ink = imgui.get_color_u32(ImVec4(text.x, text.y, text.z, 0.65 * text.w))  # after the name: still easy to read
    own_ground = imgui.get_color_u32(mix(ground(SHEET_CONTRAST), ImVec4(*ACCENT), 2 * FACTS_TINT))
    other_ground = imgui.get_color_u32(imgui.Col_.table_row_bg_alt)  # under one machine out of two
    imgui.push_style_var(imgui.StyleVar_.item_spacing, ImVec2(0, 0))  # the machines touch each other
    imgui.begin_child("##shared runs, two lines", ImVec2(0, max(height, 1.0)))
    draw_list = imgui.get_window_draw_list()
    LOOK.hovered_id = None
    clipper = imgui.ListClipper()  # only the machines in view are drawn: the list can hold a thousand
    clipper.begin(len(runs), row_height)
    while clipper.step():
        for row in range(clipper.display_start, clipper.display_end):
            run, is_own = runs[row], own is not None and row == 0
            corner, size = imgui.get_cursor_screen_pos(), ImVec2(width, row_height)
            if is_own or row % 2 == 1:
                draw_list.add_rect_filled(corner, corner + size, own_ground if is_own else other_ground)
            if is_own:
                imgui.dummy(size)
            else:
                if imgui.selectable(f"##{run.id}", run.id == LOOK.picked_id, 0, size)[0]:
                    LOOK.picked_id = None if run.id == LOOK.picked_id else run.id
                if imgui.is_item_hovered() and imgui.get_io().mouse_source == imgui.MouseSource.mouse:
                    LOOK.hovered_id = run.id
                    draw_list.add_rect(corner, corner + size, imgui.get_color_u32(imgui.Col_.text, 0.6))
            # The texts are drawn over the machine's two lines, which are one item to click
            texts = row_texts(run, is_own, width, fastest)
            draw_list.add_text(corner + ImVec2(0, margin), ink, texts.name)
            draw_list.add_text(corner + ImVec2(texts.name_width, margin), faint_ink, texts.where)
            for strategy, number, share in texts.speeds:
                at = corner + ImVec2(edges[strategy], margin + line_height)
                cell_width = edges[strategy + 1] - edges[strategy] - 2 * margin
                speed_cell(at, cell_width, number, share, SPEED_UNITS_IN_TABLE[strategy])
    imgui.end_child()
    imgui.pop_style_var()
    dimmed_text("Each bar is to scale within its column: the longest is the column's fastest run.")


runs_shown_kept: dict[tuple[Any, ...], tuple[list[bench_runs.Run], list[bench_runs.Run]]] = {}  # by list and filters


def runs_shown() -> tuple[list[bench_runs.Run], list[bench_runs.Run]]:
    """The shared runs but this machine's former one (its present run shows), and those of them that pass the filters:
    kept until the list or a filter changes"""
    key = (id(RUNS.runs), len(RUNS.runs), RUNS.own_id, LOOK.device, LOOK.runs_in, LOOK.system, LOOK.search)
    if key not in runs_shown_kept:
        runs_shown_kept.clear()  # one list at a time
        others = [run for run in RUNS.runs if run.id != RUNS.own_id]
        runs_shown_kept[key] = others, [run for run in others if LOOK.shows(run)]
    return runs_shown_kept[key]


def runs_view(wide: bool) -> None:
    """The comparison with other machines: this machine's run in a line, with its button to share it, then the
    view of the runs that others shared, chosen with a switch: You are here, All runs, or Table. Their filters are
    in a sheet."""
    rich_md.render("### Compare with other machines")
    own = own_run()
    participate(own)
    others, shown = runs_shown()
    count = filters_count()
    filters_label = f"Filters ({count})" if count else "Filters"
    with imgui_kit.flow("views"):  # the chip goes under the switch where they do not fit side by side
        imgui_kit.flow_next()
        _, LOOK.view = accent_switch("##view", LOOK.view, COMPARE_VIEWS)
        imgui_kit.flow_next()
        with imgui_kit.aligned_group("filters chip", 1.0):  # at the right of its line
            wants_filters = chip(f"{filters_label}###filters", count > 0)  # ###: one id, whatever the count
            chip_corner = ImVec2(imgui.get_item_rect_max().x, imgui.get_item_rect_max().y)
    if wants_filters:
        imgui.open_popup("filters")  # out of the layout, which has an id of its own: in the sheet's id stack
    if RUNS.load_error:
        dimmed_text(f"The shared runs are not available for now ({RUNS.load_error}).")
    else:
        dimmed_text(filters_text(len(shown), len(others)))
    with_table = wide and LOOK.view != TABLE_VIEW  # a wide window: the table under the plot
    if LOOK.view != TABLE_VIEW:
        height = plot_height_over_table(own, shown) if with_table else plot_height()
        if LOOK.view == HERE_VIEW:
            here_plot(own, shown, height)
        else:
            runs_plot(own, shown, height)
            dimmed_text("Each dot is a shared run. Yours is the blue line" +
                        (", and the run picked in the table the orange one." if LOOK.picked_id else "."))
    if LOOK.view == TABLE_VIEW or with_table:
        push_font_at(None, imgui.get_font_size() * RUNS_TABLE_FONT)
        runs_two_lines(own, shown)
        imgui.pop_font()
    filters_sheet(others, wide, chip_corner)


def read_source(path: str) -> str | None:
    """A file of the demo, for a text that embeds it"""
    file = Path(path)
    return file.read_text(encoding="utf-8") if file.is_file() else None


@cache
def strategy_text(section: str) -> list[tuple[bool, str]]:
    """A strategy's text, cut at its code blocks: its parts in order, each with whether it is code. A strategy's page
    draws the prose in a column, and the code across the window."""
    markdown = section_text(section)
    parts: list[tuple[bool, str]] = []
    lines: list[str] = []
    fence = ""  # inside a code block: the backticks that opened it

    def end_part(is_code: bool) -> None:
        if any(line.strip() for line in lines):
            parts.append((is_code, "\n".join(lines)))
        lines.clear()

    for line in markdown.splitlines():
        backticks = line[:len(line) - len(line.lstrip("`"))]
        if not fence and len(backticks) >= 3:
            end_part(is_code=False)
            fence = backticks
            lines.append(line)
        elif fence and line.strip() == fence:
            lines.append(line)
            end_part(is_code=True)
            fence = ""
        else:
            lines.append(line)
    end_part(is_code=bool(fence))
    return parts


overflowed_at_last_frame: dict[int, bool] = {}  # per scrolling area (its ImGui id): was its content taller than it?
SCROLLBAR_COLORS = (imgui.Col_.scrollbar_bg, imgui.Col_.scrollbar_grab, imgui.Col_.scrollbar_grab_hovered,
                    imgui.Col_.scrollbar_grab_active)


@contextmanager
def scrolling_area_keeping_its_width(str_id: str, size: ImVec2, child_flags: int = 0) -> Iterator[None]:
    """A child window that scrolls, with its scrollbar's room always kept (empty while nothing overflows). Its width
    never changes, so a text that wraps cannot make the scrollbar come and go at each frame."""
    area_id = imgui.get_id(str_id)
    overflowed = overflowed_at_last_frame.get(area_id, False)
    if not overflowed:
        for color in SCROLLBAR_COLORS:
            imgui.push_style_color(color, ImVec4(0, 0, 0, 0))
    imgui.begin_child(str_id, size, child_flags, imgui.WindowFlags_.always_vertical_scrollbar)
    if not overflowed:
        imgui.pop_style_color(len(SCROLLBAR_COLORS))
    try:
        yield
    finally:
        overflowed_at_last_frame[area_id] = imgui.get_scroll_max_y() > 0
        imgui.end_child()


def center_next(width: float) -> None:
    """The next item, `width` wide, centered in the room left on its line"""
    imgui.set_cursor_pos_x(imgui.get_cursor_pos_x() + max(0.0, (imgui.get_content_region_avail().x - width) / 2))


@contextmanager
def text_column(str_id: str) -> Iterator[None]:
    """A column for a text to read: PROSE_EM wide where the window has the room, and as tall as what is drawn in it"""
    width = min(em_size(PROSE_EM), imgui.get_content_region_avail().x)
    imgui.begin_child(str_id, ImVec2(width, 0), imgui.ChildFlags_.auto_resize_y)
    try:
        yield
    finally:
        imgui.end_child()


def language_if_known(name: str) -> immapp.snippets.SnippetLanguage:
    """A language's highlighting, or plain text for a language this imgui-bundle does not highlight (1.93.101 and
    older: neither JavaScript nor shell scripts)"""
    languages = immapp.snippets.SnippetLanguage
    return languages[name] if name in languages.__members__ else languages.plain_text


# The highlighting of code, by a code block's language ("```javascript") or a file's suffix ("js")
SNIPPET_LANGUAGES = {"python": immapp.snippets.SnippetLanguage.python, "py": immapp.snippets.SnippetLanguage.python,
                     "cpp": immapp.snippets.SnippetLanguage.cpp, "glsl": immapp.snippets.SnippetLanguage.glsl,
                     "javascript": language_if_known("javascript"), "js": language_if_known("javascript"),
                     "sh": language_if_known("shell")}
strategy_files_shown: dict[int, str] = {}  # per strategy: the file of its own that its page shows ("": its first one)


@dataclass
class CodeSize:
    """The code's size, which the steppers above the code set: one for the strategies' pages and the Code view, kept
    in memory"""
    index: int = len(CODE_SIZES) - 1  # in CODE_SIZES


CODE_SIZE = CodeSize()


def code_block(code: str, language: str) -> None:
    """Code at its full height, across the room, at the size that the stepper above it sets: the page scrolls, never
    the code (sideways only)"""
    height = thumb_height()
    _, _, stepper_width = stepper_parts(height)
    imgui.set_cursor_pos_x(imgui.get_cursor_pos_x() + imgui.get_content_region_avail().x - stepper_width)
    imgui.push_id(code)  # a page holds several codes, each with its stepper
    code_size_stepper(height)
    imgui.pop_id()
    highlight = SNIPPET_LANGUAGES.get(language, immapp.snippets.SnippetLanguage.plain_text)
    data = immapp.snippets.SnippetData(code, highlight, show_cursor_position=False, max_height_in_lines=0)
    # The snippet pushes the code's font itself: a smaller font scale shrinks it, its buttons with it. Our own
    # push and pop keep the page's font: its size is computed again at the pop, with the scale restored.
    style = imgui.get_style()
    unscaled = style.font_scale_main
    imgui.push_font(None, 0.0)
    style.font_scale_main = unscaled * CODE_SIZES[CODE_SIZE.index]
    immapp.snippets.show_code_snippet(data, imgui.get_content_region_avail().x)
    style.font_scale_main = unscaled
    imgui.pop_font()


def fenced_code_block(markdown: str) -> None:
    """A fenced code block of a strategy's text (```cpp ... ```), at its full height"""
    lines = markdown.splitlines()
    fence = lines[0][:len(lines[0]) - len(lines[0].lstrip("`"))]
    end = -1 if lines[-1].strip() == fence else len(lines)
    code_block("\n".join(lines[1:end]), lines[0].lstrip("`").strip())


def strategy_header(i: int) -> None:
    """At the top of a strategy's page: its picture and, beside it, its gain over plain Python, its speed, and the time
    of its picture in the benchmark"""
    strategy, result = STRATEGIES[i], BENCHMARK.results[i]
    width = min(em_size(STRATEGY_CARD_EM), STRATEGY_PICTURE_SHARE * imgui.get_content_region_avail().x)
    if strategy.on_gpu and GPU is not None:
        imgui.image(imgui.ImTextureRef(GPU.texture_id), (width, width * HEIGHT / WIDTH))
    else:  # its picture may still fill in: the race goes on behind the page
        shown = current_race().results[i]
        immvision.image_display(f"##page {strategy.name}", shown.rgb, (int(width), 0),
                                refresh_image=current_race().running() is not None)
    imgui.same_line(0, em_size(1))
    imgui.begin_group()
    lack = strategy_lack(strategy)
    speedup, speed = card_figures(BENCHMARK, i, SPEED_UNITS[0])
    push_font_at(None, em_size(SPEEDUP_FONT))
    imgui.text(lack.in_short if lack else speedup)
    imgui.pop_font()
    imgui.push_text_wrap_pos(0.0)
    dimmed_text(lack.reason if lack else speed)
    if result.best and not lack:
        dimmed_text(f"the picture in {seconds_text(result.best)}")
    imgui.pop_text_wrap_pos()
    if (strategy.section in START_NAMES or strategy.needs_cpp) and not lack:  # the strategies of Your turn
        imgui.spacing()
        try_to_beat_button(i)
    imgui.end_group()


def strategy_page(i: int) -> None:
    """A strategy's page, in one scroll: its picture and its figures, its four points (folded), its text with its code
    (open), then the files of its own, one at a time. The code shows at its full height. Its text, narrower than
    its code, starts at the same left edge."""
    strategy, parts = STRATEGIES[i], strategy_text(STRATEGIES[i].section)
    strategy_header(i)
    imgui.spacing()
    if imgui.collapsing_header("In short"):
        with text_column("in short"):
            render_points(strategy_note(i))
    if imgui.collapsing_header("Details", imgui.TreeNodeFlags_.default_open):
        for k, (is_code, markdown) in enumerate(parts):
            if is_code:
                fenced_code_block(markdown)
            else:
                with text_column(f"text {k}"):
                    rich_md.render_raw(markdown)
        if strategy.on_gpu:
            with text_column("shader"):
                rich_md.render("The shader, for one pixel:")
            code_block(FRAGMENT_SHADER, "glsl")
    if strategy.files:
        imgui.spacing()
        shown = strategy_files_shown.get(i) or strategy.files[0]
        imgui.align_text_to_frame_padding()
        imgui.text_disabled("Its files:")
        imgui.same_line()
        imgui.set_next_item_width(min(imgui.get_content_region_avail().x, em_size(16)))
        if imgui.begin_combo("##strategy files", shown):
            for name in strategy.files:
                if imgui.selectable(name, name == shown)[0]:
                    strategy_files_shown[i] = name
            imgui.end_combo()
        code_block(read_source(str(HERE / shown)) or "", Path(shown).suffix.lstrip("."))


def thumb_height() -> float:
    """A button's height: a frame's, and a thumb's on a touch screen"""
    is_touch = imgui.get_io().config_flags & imgui.ConfigFlags_.is_touch_screen
    return max(imgui.get_frame_height(), BAR_TAP_HEIGHT_PX) if is_touch else imgui.get_frame_height()


def stepper_parts(height: float) -> tuple[float, float, float]:
    """The widths of the code size's stepper: its glyph, its value, and in all (its buttons are square)"""
    glyph = imgui.calc_text_size(icons_fontawesome_6.ICON_FA_CODE).x + 2 * em_size(0.45)
    value = imgui.calc_text_size("100%").x + em_size(0.45)
    return glyph, value, glyph + value + 2 * height


def code_size_stepper(height: float) -> None:
    """The code's size, "</> - 85% +", from 70% to 100%: the code glyph says what it sizes, and its value shows at
    rest. - and + grey out at either end. One size for every code of the page and the Code view."""
    glyph_width, value_width, width = stepper_parts(height)
    top_left, rounding = imgui.get_cursor_screen_pos(), em_size(0.3)
    draw = imgui.get_window_draw_list()
    draw.add_rect_filled(top_left, top_left + ImVec2(width, height), imgui.get_color_u32(imgui.Col_.frame_bg), rounding)
    draw.add_rect(top_left, top_left + ImVec2(width, height), imgui.get_color_u32(imgui.Col_.border), rounding)
    text_top = top_left.y + (height - imgui.get_font_size()) / 2
    draw.add_text(ImVec2(top_left.x + em_size(0.45), text_top), imgui.get_color_u32(hex_color(CODE_GLYPH_COLOR)),
                  icons_fontawesome_6.ICON_FA_CODE)
    imgui.push_style_var(imgui.StyleVar_.item_spacing, ImVec2(0, 0))
    imgui.push_style_color(imgui.Col_.button, ImVec4(0, 0, 0, 0))
    imgui.dummy(ImVec2(glyph_width, height))
    for change, label, tip in ((-1, "\u2212", "Code size: smaller"), (1, "+", "Code size: larger")):
        imgui.same_line()
        if change > 0:  # the value, between the buttons
            value = f"{100 * CODE_SIZES[CODE_SIZE.index]:g}%"  # 77.5%, 100%
            value_left = imgui.get_cursor_screen_pos().x + (value_width - imgui.calc_text_size(value).x) / 2
            draw.add_text(ImVec2(value_left, text_top), imgui.get_color_u32(imgui.Col_.text_disabled), value)
            imgui.dummy(ImVec2(value_width, height))
            imgui.same_line()
        imgui.begin_disabled(not 0 <= CODE_SIZE.index + change < len(CODE_SIZES))
        if imgui.button(f"{label}###code size {change}", ImVec2(height, height)):
            CODE_SIZE.index += change
        imgui.set_item_tooltip(tip)
        imgui.end_disabled()
    imgui.pop_style_color()
    imgui.pop_style_var()


def reading_bar(name: str, wide: bool) -> None:
    """At the top of a strategy's page: the way back to the cards, and the strategy's name. On a phone, its button is a
    thumb's height."""
    imgui.push_style_color(imgui.Col_.child_bg, ground(BAND_CONTRAST))
    imgui.push_style_var(imgui.StyleVar_.child_rounding, em_size(0.4))
    flags = imgui.ChildFlags_.always_use_window_padding | imgui.ChildFlags_.auto_resize_y
    height = imgui.get_frame_height() if wide else max(imgui.get_frame_height(), BAR_TAP_HEIGHT_PX)
    if imgui.begin_child("reading bar", ImVec2(0, 0), flags):
        with imgui_kit.flow("reading bar"):
            imgui_kit.flow_next()
            if imgui.button(f"{icons_fontawesome_6.ICON_FA_ARROW_LEFT}  Back", ImVec2(0, height)):
                NAV.go(BENCHMARK_PLACE)
            imgui_kit.flow_next()
            beside_button = (height - imgui.get_font_size() * PAGE_NAME_FONT) / 2
            push_font_at(None, imgui.get_font_size() * PAGE_NAME_FONT)
            imgui.set_cursor_pos_y(imgui.get_cursor_pos_y() + beside_button)
            imgui.text(name)
            imgui.pop_font()
    imgui.end_child()
    imgui.pop_style_var()
    imgui.pop_style_color()


# In About, in a browser only: the desktop app is there already
DESKTOP_COMMAND = "You can also run this benchmark on your desktop:\n```bash\nuvx mandelbench\n```\n\n"
TOUR_URL = "https://codeballads.studio/mandeltour/"
TOUR_PICTURE_URL = "https://imgui-bundle.pages.dev/resources/playground/mandelbrot_engines_about.jpg"
TOUR_PICTURE_EM = 16  # the tour's picture, beside the callout's paragraph (under it, in a narrow callout: its width)
TOUR_BESIDE_EM = 32  # a callout at least this wide, in em, has the picture beside its paragraph
ABOUT_TEXT_PX = 16.0  # About's text on a wide window: a web page's size (the page's text is about 15), times the DPI's scale
ABOUT_ROOM, ABOUT_PAPER = "#18191c", "#26282c"  # a wide window's room, and the paper panel on it: a phone's ground
PAPER_PADDING_EM = (2.5, 1.9)  # inside About's paper panel, in em: on its sides, above and below
PAPER_MARGIN_EM = 1.5  # above and below the paper panel, in em
ABOUT_TOC_EM = 17  # About's table of contents, beside its text on a wide window, in em (with its edge)
# About's title, above its document: an eyebrow, the title, a subtitle and a short rule
ABOUT_EYEBROW = "About this benchmark"  # in small spaced capitals, in ABOUT_EYEBROW_COLOR
ABOUT_EYEBROW_COLOR = "#8fb4ec"  # the accent, lighter and softer
ABOUT_TITLE_FONT, ABOUT_NARROW_TITLE_FONT = 2.1, 1.55  # the title's size, in em: wide, phone (on two lines at 322 px)
ABOUT_RULE_EM = (4.5, 0.19)  # the accent rule under the subtitle: its width and its thickness, in em
PLAY_DISC_EM = 1.75  # the radius of the play disc over the tour's picture, in em
CALLOUT_MARGIN_EM = 1.0  # above and below "New to the Mandelbrot set?", in em
callout_heights: dict[str, float] = {}  # the paragraph's and the picture's heights at the last frame: to center them


def about_page(wide: bool) -> None:
    """About, as a web page: a rich_md document, with its table of contents and its find bar (Ctrl+F, "/"). On a wide
    window, its text at ABOUT_TEXT_PX on a centered paper panel, in a darker room; on a phone, the whole room is the
    paper. Who made the page and with what, where to go next, "New to the Mandelbrot set?" in a callout with the
    tour's picture, then how the page measures, and questions."""
    if not wide:
        about_document(wide)
        return
    imgui.push_style_color(imgui.Col_.child_bg, hex_color(ABOUT_ROOM))
    imgui.begin_child("about room", ImVec2(0, 0))
    imgui.pop_style_color()
    # A larger font scale sizes About's text, its fonts and its em: the pop computes the page's size again
    style = imgui.get_style()
    unscaled = style.font_scale_main
    style.font_scale_main = unscaled * ABOUT_TEXT_PX * style.font_scale_dpi / imgui.get_font_size()
    imgui.push_font(None, 0.0)
    try:
        about_document(wide)
    finally:
        style.font_scale_main = unscaled
        imgui.pop_font()
        imgui.end_child()


def about_document(wide: bool) -> None:
    """About on its paper: its title (the first line of its text), large, then the document. On a wide window, the
    paper is a panel, centered, with the room's margin above and below it, its text PROSE_EM wide beside the table of
    contents; on a phone, it is the whole room."""
    size = ImVec2(0, 0)
    padding = imgui.get_style().window_padding
    if wide:
        padding = ImVec2(em_size(PAPER_PADDING_EM[0]), em_size(PAPER_PADDING_EM[1]))
        width = em_size(ABOUT_TOC_EM + PROSE_EM) + 2 * padding.x
        margin = em_size(PAPER_MARGIN_EM)
        size = ImVec2(min(width, imgui.get_content_region_avail().x), imgui.get_content_region_avail().y - 2 * margin)
        imgui.set_cursor_pos_y(imgui.get_cursor_pos_y() + margin)
        center_next(size.x)
    imgui.push_style_color(imgui.Col_.child_bg, hex_color(ABOUT_PAPER))
    imgui.push_style_var(imgui.StyleVar_.child_rounding, em_size(0.6) if wide else 0.0)
    imgui.push_style_var(imgui.StyleVar_.window_padding, padding)
    imgui.begin_child("about paper", size, imgui.ChildFlags_.always_use_window_padding)
    imgui.pop_style_var(2)
    imgui.pop_style_color()
    title, _, about = section_text("About").partition("\n")
    about_title(title.lstrip("# "), wide)
    options = rich_md.DocumentOptions()
    options.toc_max_level = 3
    rich_md.begin_document("about", ImVec2(0, 0), options)
    if not IN_BROWSER:
        about = about.replace(DESKTOP_COMMAND, "")
    rich_md.render(about)
    imgui.dummy(ImVec2(0, em_size(CALLOUT_MARGIN_EM)))
    new_to_the_set_callout()
    imgui.dummy(ImVec2(0, em_size(CALLOUT_MARGIN_EM)))
    rich_md.render(section_text("About, the method"))
    rich_md.end_document()
    imgui.end_child()


def about_title(title: str, wide: bool) -> None:
    """About's title, above its document: ABOUT_EYEBROW in small spaced capitals, the title in bold, the page's
    subtitle dimmed, then a short accent rule"""
    bold = rich_md.get_font(rich_md.MarkdownFontSpec(bold_=True)).font
    spaced_capitals(ABOUT_EYEBROW, em_size(0.75 if wide else 0.8), hex_color(ABOUT_EYEBROW_COLOR), bold)
    imgui.dummy(ImVec2(0, em_size(0.05)))
    push_font_at(bold, em_size(ABOUT_TITLE_FONT if wide else ABOUT_NARROW_TITLE_FONT))
    imgui.text_wrapped(title)
    imgui.pop_font()
    push_font_at(None, em_size(1.0 if wide else 0.93))
    dimmed_text(SUBTITLE)
    imgui.pop_font()
    rule_top_left = imgui.get_cursor_screen_pos() + ImVec2(0, em_size(0.4))
    rule_size = ImVec2(em_size(ABOUT_RULE_EM[0]), em_size(ABOUT_RULE_EM[1]))
    imgui.get_window_draw_list().add_rect_filled(rule_top_left, rule_top_left + rule_size,
                                                 imgui.get_color_u32(ACCENT), rule_size.y / 2)
    imgui.dummy(ImVec2(rule_size.x, em_size(0.4) + rule_size.y + em_size(0.5)))


def spaced_capitals(text: str, font_size: float, color: ImVec4, font: imgui.ImFont) -> None:
    """A short text in capitals, its letters set apart (Dear ImGui has no letter spacing: one letter at a time)"""
    push_font_at(font, font_size)
    start = imgui.get_cursor_screen_pos()
    x, ink = start.x, imgui.get_color_u32(color)
    for letter in text.upper():
        imgui.get_window_draw_list().add_text(imgui.get_font(), font_size, ImVec2(x, start.y), ink, letter)
        x += imgui.calc_text_size(letter).x + 0.14 * font_size
    imgui.dummy(ImVec2(x - start.x, font_size))
    imgui.pop_font()


def new_to_the_set_callout() -> None:
    """"New to the Mandelbrot set?": a paragraph in an accent box, with the tour's picture beside it (under it in a
    narrow box)"""
    imgui.push_style_color(imgui.Col_.child_bg, hex_color(ACCENT_SOFT))
    imgui.push_style_color(imgui.Col_.border, ImVec4(*ACCENT[:3], 0.55))
    imgui.push_style_var(imgui.StyleVar_.child_rounding, em_size(0.5))
    imgui.push_style_var(imgui.StyleVar_.window_padding, ImVec2(em_size(1.0), em_size(0.9)))
    flags = imgui.ChildFlags_.auto_resize_y | imgui.ChildFlags_.always_use_window_padding | imgui.ChildFlags_.borders
    imgui.begin_child("new to the set", ImVec2(imgui.get_content_region_avail().x, 0), flags)
    imgui.pop_style_var(2)
    imgui.pop_style_color(2)
    width = imgui.get_content_region_avail().x
    if width < em_size(TOUR_BESIDE_EM):
        callout_part("paragraph", width)
        tour_picture(width)
    else:  # side by side, centered on each other's height
        picture_width = em_size(TOUR_PICTURE_EM)
        gap = em_size(1.0)
        top = imgui.get_cursor_pos_y()
        tallest = max(callout_heights.get("paragraph", 0.0), callout_heights.get("picture", 0.0))
        imgui.set_cursor_pos_y(top + (tallest - callout_heights.get("paragraph", tallest)) / 2)
        callout_part("paragraph", width - picture_width - gap)
        imgui.same_line(0, gap)
        imgui.set_cursor_pos_y(top + (tallest - callout_heights.get("picture", tallest)) / 2)
        tour_picture(picture_width)
        imgui.set_cursor_pos_y(top + tallest)
        imgui.dummy(ImVec2(0, 0))
    imgui.end_child()


def callout_part(str_id: str, width: float) -> None:
    """The callout's paragraph, this wide"""
    imgui.begin_child(str_id, ImVec2(width, 0), imgui.ChildFlags_.auto_resize_y)
    rich_md.render(section_text("About, new to the set"))
    imgui.end_child()
    callout_heights[str_id] = imgui.get_item_rect_size().y


def tour_picture(width: float) -> None:
    """The guided tour's picture, this wide, with a play disc on it: a tap anywhere on it opens the tour. With a
    mouse over it, the disc turns to the accent."""
    imgui.begin_child("tour", ImVec2(width, 0), imgui.ChildFlags_.auto_resize_y)
    rich_md.render(f"[![A guided tour of the Mandelbrot set]({TOUR_PICTURE_URL})]({TOUR_URL})")
    top_left, size = imgui.get_window_pos(), imgui.get_window_size()
    center = top_left + size * 0.5
    radius = em_size(PLAY_DISC_EM)
    hovered = imgui.is_mouse_hovering_rect(top_left, top_left + size) and imgui.is_window_hovered()
    draw = imgui.get_window_draw_list()
    disc = ImVec4(*ACCENT[:3], 0.85) if hovered else ImVec4(0, 0, 0, 0.55)
    draw.add_circle_filled(center, radius, imgui.get_color_u32(disc))
    draw.add_circle(center, radius, imgui.get_color_u32(ImVec4(1, 1, 1, 0.9)), 0, em_size(0.125))
    left, right, half = center.x - 0.23 * radius, center.x + 0.41 * radius, 0.39 * radius  # the triangle, centered
    draw.add_triangle_filled(ImVec2(left, center.y - half), ImVec2(right, center.y), ImVec2(left, center.y + half),
                             imgui.get_color_u32(ImVec4(1, 1, 1, 1)))
    imgui.end_child()
    callout_heights["picture"] = imgui.get_item_rect_size().y


def strategy_reading(i: int, wide: bool) -> None:
    """A strategy's page: its bar, then its content, which scrolls under the bar: STRATEGY_PAGE_EM wide at most,
    centered"""
    reading_bar(STRATEGIES[i].name, wide)
    if NAV.strategy is None:
        return  # the bar's button was clicked: the cards show at the next frame
    if NAV.just_opened:
        imgui.set_next_window_scroll((0, 0))
    with scrolling_area_keeping_its_width(f"strategy page {i}", ImVec2(0, 0)):
        page_width = min(em_size(STRATEGY_PAGE_EM), imgui.get_content_region_avail().x)
        center_next(page_width)
        imgui.begin_child("page column", ImVec2(page_width, 0), imgui.ChildFlags_.auto_resize_y)
        strategy_page(i)
        imgui.end_child()


# ======================================================================================================================
#    Your turn: "Can you make it faster?". The visitor edits the page's Python (plain or NumPy) or its shader's
#    escape(), and races it against the official version, on this device. bench_challenge.py runs and checks it
# ======================================================================================================================
r"""::md Your turn, the intro
**About this benchmark**\
The code here is reasonably fast, but its aim is educational, not to be the fastest possible.

*The Mandelbrot set is a research field in itself*\
Many developers and researchers have written very fast code for it. This page doesn't intend to compete with them.

*A peek at the technological ladder*\
Each strategy solves the same problem with a different technology, and shows what it gains.

**There is room for improvement**\
Simple optimizations are possible in the current implementations. You may also look for cleverer ones.

**Try your own code**

*Give it a go here*\
Edit the code, and see how it compares with the official benchmark's code, on this device.
Your version must compute the same picture: this will be checked.

*Or work in your own setup*\
"Download as a script" gives a single Python file, ready for you to begin coding. Edit it in your editor, run it,
profile it (using cProfile for example). It checks your picture, and compares your time with the official versions on
your machine.

In the C++ track, "Download as a C++ file" gives a single C++ file: its first lines say how to compile it (clang, gcc,
MSVC) and how to profile it.

**Reading**\
Each track has a few links to get you started, and to learn how code gets faster.

**Improve your own coding-fu**\
Consider this a [kata](http://codekata.com/kata/codekata-intro/), a way for you to improve your technical mastery.
As such, we encourage you to try and find the speed-ups yourself, without using AI, especially if you are a beginner.

**About the use of AI**\
The use of AI is possible, however, we encourage you to make sure you fully understand each strategy it used, and ask
it for links and info on those techniques.

**Interact and discuss**\
You may post your code and results in a dedicated GitHub discussion.

*The path is more interesting than the destination*\
When posting, tell us which paths you explored, including the dead ends when they are interesting.

If you used AI, tell us how you worked with it.

And please write your explanation yourself: we want to read your words, not an AI's.
"""

r"""::md Your turn, Python reading
* [Python Speed: Performance Tips](https://wiki.python.org/python/performance/PythonSpeed/PerformanceTips.html)
  (Python Wiki): what costs time in the interpreter.
* [From Python to Numpy, "Temporal vectorization"](https://www.labri.fr/perso/nrougier/from-python-to-numpy/#temporal-vectorization)
  (Nicolas Rougier): the Mandelbrot set in NumPy, step by step.
* [The Python Profilers](https://docs.python.org/3/library/profile.html) (Python docs): where the time goes.
* [Plotting algorithms for the Mandelbrot set](https://en.wikipedia.org/wiki/Plotting_algorithms_for_the_Mandelbrot_set)
  (Wikipedia): the known ways to do less work.
"""

r"""::md Your turn, Python more links
* [timeit](https://docs.python.org/3/library/timeit.html) (Python docs): time a small change on its own.
* [Computation on NumPy Arrays: Universal Functions](https://jakevdp.github.io/PythonDataScienceHandbook/02.03-computation-on-arrays-ufuncs.html)
  (Jake VanderPlas): why a NumPy operation is fast, and `out=`.
* [Scalene](https://github.com/plasma-umass/scalene): a profiler for Python and NumPy, line by line.
* [The main cardioid and the period-2 bulb](https://iquilezles.org/articles/mset1bulb/) (Inigo Quilez): the math of
  the cardioid test.
"""

r"""::md Your turn, GLSL reading
* [The Book of Shaders](https://thebookofshaders.com/) (Patricio Gonzalez Vivo, Jen Lowe): one program per pixel,
  for a beginner.
* [A Note on Branching Within a Shader](https://www.peterstefek.me/shader-branch.html) (Peter Stefek): why an `if`
  costs on a GPU.
* [Plotting algorithms for the Mandelbrot set](https://en.wikipedia.org/wiki/Plotting_algorithms_for_the_Mandelbrot_set)
  (Wikipedia): the known ways to do less work.
"""

r"""::md Your turn, GLSL more links
* [WebGL2 Shaders and GLSL](https://webgl2fundamentals.org/webgl/lessons/webgl-shaders-and-glsl.html) (WebGL2
  Fundamentals): the language itself.
* [Smooth iteration count](https://iquilezles.org/articles/msetsmooth/) (Inigo Quilez): why `escape()` also returns z.
* [The main cardioid and the period-2 bulb](https://iquilezles.org/articles/mset1bulb/) (Inigo Quilez): the math of
  the cardioid test.
"""

r"""::md Your turn, C++ reading
* [Compiler Explorer](https://godbolt.org/) (Matt Godbolt): paste your function, see what your loop becomes.
* [Branchless Programming](https://en.algorithmica.org/hpc/pipelining/branchless/) (Sergey Slotin, Algorithmica):
  compute both sides instead of an `if`.
* [Throughput Computing](https://en.algorithmica.org/hpc/pipelining/throughput/) (Algorithmica): one chain of
  dependent operations keeps a core waiting, several independent ones keep it busy.
* [Plotting algorithms for the Mandelbrot set](https://en.wikipedia.org/wiki/Plotting_algorithms_for_the_Mandelbrot_set)
  (Wikipedia): the known ways to do less work.
"""

r"""::md Your turn, C++ more links
* [Auto-Vectorization in LLVM](https://llvm.org/docs/Vectorizers.html) (LLVM docs): when clang makes SIMD of a loop,
  and what stops it.
* [SIMD Parallelism](https://en.algorithmica.org/hpc/simd/) (Algorithmica): several numbers in one instruction.
* [Optimizing software in C++](https://www.agner.org/optimize/optimizing_cpp.pdf) (Agner Fog, a PDF): the reference
  manual.
* [WebAssembly SIMD](https://v8.dev/features/simd) (V8 blog): the page's SIMD, 2 doubles at once.
* [perf Examples](https://www.brendangregg.com/perf.html) (Brendan Gregg): Linux's profiler, for the downloaded file.
* [The main cardioid and the period-2 bulb](https://iquilezles.org/articles/mset1bulb/) (Inigo Quilez): the math of
  the cardioid test.
"""

YOUR_TURN_TITLE = "Can you make it faster?"
YOUR_TURN_LINE = "Make this page's Python, shader or C++ faster, and post your result."
TRACK_SWITCH = (["Python, plain or NumPy", "GLSL, the GPU's shader", "C++, on all the cores"],
                ["Python", "GLSL (GPU)", "C++"])  # wide, phone
TRACK_LANGUAGES = {bench_challenge.PYTHON_TRACK: "Python", bench_challenge.GLSL_TRACK: "GLSL",
                   bench_challenge.CPP_TRACK: "C++"}  # in the reading links' sections, the full screen's title
# "Start from", by strategy section. The C++ track starts from the C++ on all the cores (Web Workers, or threads)
START_NAMES = {"Python": "Plain Python", "NumPy": "NumPy", "GPU": "the GPU's", "Web Workers": "C++", "Threads": "C++"}
# "faster than the official NumPy". The C++ on one thread: CPP_ONE_THREAD
AGAINST_NAMES = {"Python": "plain Python", "NumPy": "NumPy", "GPU": "GPU", "Web Workers": "C++", "Threads": "C++"}
CPP_ONE_THREAD = "C++, on 1 thread"
CPP_DOWNLOAD_MB = 17.5  # the C++ compiler's download, as the browser fetches it (compressed)
CPP_COMPILER_PREF = "your_turn_cpp_compiler"  # its address, once a compile went through: in the browser's cache
# Under Run, on the C++ track: what clang vectorized, off at first. Its line, its prefs ("1": shown; "0": folded)
CLANG_HINTS_LABEL = "Show what clang vectorized (advanced)"
CLANG_HINTS_SHORT_LABEL = "What clang vectorized"  # checked, on a phone: clang's summary follows it
CLANG_HINTS_PREF, CLANG_HINTS_OPEN_PREF = "your_turn_clang_hints", "your_turn_clang_hints_open"
CLANG_HINTS_LINES = 10  # the list of clang's remarks shows this many lines at most, then scrolls
CPP_COMPILING_CARD_SECONDS = 1.0  # a compile longer than this shows its card (a phone's first one): else Run says it
CPP_DOT_SHARE = 1 / 3  # the dot on the C++ tab while its run goes on elsewhere: its diameter, in text heights
GOLD = "#f2b84b"  # the challenge's color: its icon, "Try to beat it", the GPU's bars
GOLD_TEXT = "#f6d48f"
# The verdict's frame, and its mark. "info": a run on its way (the C++ compiler's download, its compile)
VERDICT_COLORS = {"ok": "#6fcf8f", "bad": "#e5606c", "warn": "#f2a63b", "info": "#6ea6f5"}
YOURS_GROUND = "#232a36"  # the visitor's row: its ground, framed in the accent
DIFFERS_COLOR = (255, 40, 60)  # a failed check: the pixels that differ, on its picture
PHONE_CODE_SIZE = 0.85  # on a phone, the code's size at the first visit: about 40 characters a line at 322 px
EDITOR_LINES_ON_PHONE = 8  # the editor's height on a phone, in lines at least: the page scrolls below it
YOURS_ONLY_BELOW_EM = 40  # a phone place shorter than this, in em, shows the visitor's row only (no official one)
INTRO_EM = 40  # the intro's card on a wide window, in em (about 640 px)
SHEET_MARGIN_PX = (8.0, 10.0)  # the intro's sheet on a phone: from the place's sides, and from its top and bottom
CARD_FADE_PX = 36.0  # the fade at the bottom of a card's text, while more is below
SAVE_AFTER_SECONDS = 1.0  # the code is saved this long after the typing stops
NOTE_SECONDS = 4.0  # a short note ("Saved to Downloads/...") shows this long
INTRO_SEEN_PREF = "your_turn_intro_seen"
# The visitor's row, after a run that stopped, by the failure's kind
ROW_STOPS = {bench_challenge.ERROR: "Did not run", bench_challenge.TOO_SLOW: "Stopped", bench_challenge.GPU_LOST:
             "The GPU stopped"}
# The pictures, as the texts name them
PICTURE_NAMES = {bench_challenge.WHOLE_SET: "the whole set", bench_challenge.MINI_BROT: "the mini-brot"}
OUTPUT_LINES = 6  # the Output panel: the lines in view, in the code's font at OUTPUT_FONT of its size
OUTPUT_FONT = 0.85
RUN_EM, FULL_SCREEN_RUN_EM = 10, 5  # Run's width at least, in em: under the editor, and in the full screen's bar
KEYBOARD_SETTLE_SECONDS = 0.3  # the full screen editor takes the keyboard's room once it stayed this long
OWN_WORDS = "Please write the explanation in your own words: we want to read you, not an AI."  # above Post's button
# The verdict's marks
PASSED_MARK, FAILED_MARK, STOP_MARK = (icons_fontawesome_6.ICON_FA_CHECK, icons_fontawesome_6.ICON_FA_XMARK,
                                       icons_fontawesome_6.ICON_FA_SQUARE)


@dataclass
class Track:
    """A track of Your turn: its editor, the official versions it can start from, and its last run"""
    name: str  # bench_challenge.PYTHON_TRACK or GLSL
    starts: list[int]  # the strategies it can start from, in STRATEGIES
    max_iter: int  # its iterations per pixel, as its official rows
    editor: imgui_color_text_edit.TextEditor = field(default_factory=imgui_color_text_edit.TextEditor)
    start: int = 0  # in starts
    run: bench_challenge.PythonRun | bench_challenge.ShaderRun | bench_challenge_cpp.CppRun | None = None
    ran_from: int = 0  # the strategy that the last run started from
    ran_code: str = ""  # its code
    # A Run races both pictures in turn: a run per picture, the pictures still to race, and the run last finished
    runs: dict[str, Any] = field(default_factory=dict)
    pictures_left: list[str] = field(default_factory=list)
    finished: Any = None
    picture: np.ndarray | None = None  # a failed check's picture, its differing pixels in red, in RGB
    picture_changed: bool = False
    # Per picture, then per official version started from (its name, as Best.against): the visitor's best
    bests: dict[str, dict[str, bench_challenge.Best]] = field(default_factory=dict)
    ran_picture: str = bench_challenge.WHOLE_SET  # the picture of the current run, or of the last one
    # Before the visitor's run, on a picture other than the whole set: the official versions not timed there yet
    official_runs: list[tuple[int, bench_challenge.PythonRun]] = field(default_factory=list)
    undo_index: int = 0  # the editor's, at the last save
    edited_at: float | None = None  # the last edit not saved yet
    # The official shader's counts and |z| on a view (made at the first GLSL run: the GPU is there by then)
    official_counts: Callable[[bench_challenge.View], bench_challenge.Reading] | None = None
    works: dict[str, int] = field(default_factory=dict)  # per picture: its iterations at max_iter, its speeds' numerator
    one_thread: bool = False  # the C++ track: on 1 thread, else on all the cores
    checkpoints: list[bench_challenge.Checkpoint] = field(default_factory=list)  # the newest first
    remarks: list[bench_challenge_cpp.Remark] = field(default_factory=list)  # C++: clang's, on the last run's loops
    remarks_run: Any = None  # the run they come from
    # The C++ track's official rows, as its last timed run found them, per picture and mode (one_thread): the official
    # C++'s and the tuned one's best, in seconds
    cpp_timings: dict[tuple[str, bool], tuple[float, float]] = field(default_factory=dict)
    ran_one_thread: bool = False  # its last run's
    left_while_running: bool = False  # the visitor switched to another track while its run went on

    def code(self) -> str:
        return self.editor.get_text()

    def strategy(self) -> int:
        return self.starts[self.start]


@dataclass
class YourTurn:
    """The place's state: its two tracks, the one shown, and the card over it (None: none)"""
    tracks: list[Track] = field(default_factory=list)
    shown: int = 0  # in tracks
    card: str | None = None  # "intro", "post", "differences", "confirm", "checkpoints"
    checkpoint_picked: int | None = None  # the checkpoints card: the one shown with its diff (in track.checkpoints)
    multipliers_copied: str = ""  # the last line "Copy the multipliers" copied
    multipliers_copied_at: float = -1e9  # when
    multipliers_copied_on: str = ""  # on which track
    post_copied: str = ""  # the post's text, as "Copy the post" copied it last
    post_copied_at: float = -1e9  # when
    card_since: float = 0.0
    confirm: Callable[[], None] | None = None  # the confirm card: what its button does
    confirm_text: str = ""
    note: str = ""  # under the editor's bar, for NOTE_SECONDS: where a script went
    note_since: float = 0.0
    glsl_picture: tuple[Any, Any] | None = None  # the visitor's shader's picture: its ImGui id, and its framebuffer
    # The official shader's picture on a picture other than the whole set (the GPU strategy keeps the whole set's)
    official_glsl_pictures: dict[str, tuple[Any, Any]] = field(default_factory=dict)
    started: bool = False
    phone_code_size_set: bool = False  # on a phone, the code starts at PHONE_CODE_SIZE, once
    tutor_message: str = ""  # the last one copied for an AI tutor
    tutor_copied_at: float = -1e9  # when
    tutor_shown: bool = False  # "See what it says": it shows under its button
    output_open: bool = True  # the Output panel: unfolded
    clang_hints: bool = False  # the C++ track shows what clang vectorized: the margin's marks and the list under Run
    clang_hints_open: bool = True  # that list unfolded
    output_copied_at: float = -1e9  # when its copy button was last pressed
    output_shown: Any = None  # the output it showed last, and whether its run had ended: a change scrolls to its end
    full_screen: bool = False  # on a phone: the editor covers the page, with Run in its bar
    # The full screen's room: the height that the phone's keyboard hides, once it stopped moving (the editor resizes
    # once, after the keyboard opened), and the latest one with when it changed
    keyboard_settled: float = 0.0
    keyboard_latest: float = 0.0
    keyboard_changed_at: float = 0.0
    # Per card: the height of what follows its scrolling text, at the last frame (the text takes the rest)
    footer_heights: dict[str, float] = field(default_factory=dict)

    def track(self) -> Track:
        return self.tracks[self.shown]


YOUR_TURN = YourTurn()


def official_source(i: int) -> str:
    """A strategy's code, as the visitor starts from it: its function as my_strategy(), or the shader's escape()"""
    if STRATEGIES[i].on_gpu:
        return str(bench_challenge.glsl_starting_code(ESCAPE_FUNCTION))
    if STRATEGIES[i].needs_cpp:
        return str(bench_challenge_cpp.starting_code((HERE / "bench_kernel.cpp").read_text(encoding="utf-8")))
    return str(bench_challenge.starting_code(inspect.getsource(STRATEGIES[i].compute)))


def start_your_turn() -> None:
    """At the first visit: the two tracks, their editors, their saved code and best"""
    if YOUR_TURN.started:
        return
    YOUR_TURN.started = True
    section_of = {strategy.section: i for i, strategy in enumerate(STRATEGIES)}
    all_cores = section_of["Web Workers" if IN_BROWSER else "Threads"]
    YOUR_TURN.tracks = [Track(bench_challenge.PYTHON_TRACK, [section_of["Python"], section_of["NumPy"]], SLOW_MAX_ITER, start=1),
                        Track(bench_challenge.GLSL_TRACK, [section_of["GPU"]], FAST_MAX_ITER),
                        Track(bench_challenge.CPP_TRACK, [all_cores], FAST_MAX_ITER)]
    for track in YOUR_TURN.tracks:
        language = TRACK_LANGUAGES[track.name]
        track.editor.set_language(imgui_color_text_edit.TextEditor.lookup_language(language))
        track.editor.set_palette(imgui_color_text_edit.TextEditor.get_dark_palette())
        track.editor.set_show_whitespaces_enabled(False)
        track.editor.set_insert_spaces_on_tabs(True)  # the starting codes indent with spaces: a tab would mix them
        saved_start = bench_runs.load_pref(f"your_turn_start_{track.name}")
        if saved_start.isdigit() and int(saved_start) < len(track.starts):
            track.start = int(saved_start)
        track.editor.set_text(bench_challenge.saved_code(track.name) or official_source(track.strategy()))
        track.undo_index = track.editor.get_undo_index()
        track.one_thread = bench_runs.load_pref(f"your_turn_one_thread_{track.name}") == "1"
        for picture in bench_challenge.PICTURES:
            track.bests[picture] = bench_challenge.load_bests(track.name, picture)
        track.checkpoints = bench_challenge.load_checkpoints(track.name)
    YOUR_TURN.clang_hints = bench_runs.load_pref(CLANG_HINTS_PREF) == "1"
    YOUR_TURN.clang_hints_open = bench_runs.load_pref(CLANG_HINTS_OPEN_PREF) != "0"
    if bench_runs.load_pref(INTRO_SEEN_PREF) != "1":
        open_your_turn_card("intro")


official_python_readings: dict[bench_challenge.View, bench_challenge.Reading] = {}  # computed once per view
# Views whose official reading computes a step at each frame, for a tile: its first display does not freeze the page
official_python_steps: dict[bench_challenge.View, Iterator[None]] = {}


def official_python_counts(view: bench_challenge.View) -> bench_challenge.Reading:
    """The official counts of Python and |z|, on a view: the official NumPy's (plain Python's are the same, in
    doubles). At once, where the check needs them"""
    for _ in official_python_steps.pop(view, None) or official_python_computing(view):
        pass
    return official_python_readings[view]


def official_python_computing(view: bench_challenge.View) -> Iterator[None]:
    """The official NumPy on a view, a step at a time, then its reading and its picture kept"""
    if view in official_python_readings:
        return
    numpy_code = official_source(next(k for k, s in enumerate(STRATEGIES) if s.section == "NumPy"))
    run = bench_challenge.PythonRun(numpy_code, official_python_counts, SLOW_MAX_ITER, view, checked=False)
    run.start_pass(view)
    assert run.run is not None
    for _ in run.run:
        yield
    official_python_readings[view] = bench_challenge.Reading(run.iterations, run.last_abs_z)
    official_python_pictures[view] = colors(run.iterations, run.last_abs_z, SLOW_MAX_ITER)


official_times: dict[tuple[int, str], float] = {}  # an official Python version's time on a picture, but the whole set's
official_python_pictures: dict[bench_challenge.View, np.ndarray] = {}  # its picture there, in RGB


def official_seconds(i: int, picture: str, track: Track) -> float | None:
    """An official version's time for a picture: the GPU's, as the visitor's last run on it timed it (else the
    benchmark's, for the whole set); Python's, as the benchmark timed it, or the first run on another picture"""
    run = last_runs(track).get(picture)
    if track.name == bench_challenge.CPP_TRACK:  # timed in the visitor's run only, in its mode
        return run.outcome.official_best if isinstance(run, bench_challenge_cpp.CppRun) else None
    if STRATEGIES[i].on_gpu and run is not None and run.outcome.official_best:
        return float(run.outcome.official_best)
    if picture == bench_challenge.WHOLE_SET:
        return BENCHMARK.results[i].best
    return official_times.get((i, picture))


def track_work(track: Track, picture: str) -> int:
    """The iterations of a picture at the track's limit, counted once"""
    if picture not in track.works:
        view = bench_challenge.PICTURES[picture]
        if track.name == bench_challenge.CPP_TRACK:  # the official C++'s counts, once its first run computed them
            if view not in CPP_OFFICIAL_READINGS:
                return 0
            track.works[picture] = int(CPP_OFFICIAL_READINGS[view].counts.sum())
            return track.works[picture]
        counts = official_python_counts if track.name == bench_challenge.PYTHON_TRACK else official_glsl_counts(track)
        track.works[picture] = int(counts(view).counts.sum())
    return track.works[picture]


def official_glsl_counts(track: Track) -> Callable[[bench_challenge.View], bench_challenge.Reading]:
    if track.official_counts is None:
        track.official_counts = bench_challenge.official_glsl_counts(GPU, track.max_iter)
    return track.official_counts


def against_name(track: Track, ran: bool) -> str:
    """The official version a score compares with: "NumPy", "C++, on 1 thread". ran: the last run's, else the one
    the next run will race"""
    i = track.ran_from if ran else track.strategy()
    one_thread = track.ran_one_thread if ran else track.one_thread
    return CPP_ONE_THREAD if track.name == bench_challenge.CPP_TRACK and one_thread else AGAINST_NAMES[
        STRATEGIES[i].section]


CPP_OFFICIAL_READINGS: dict[bench_challenge.View, bench_challenge.Reading] = {}  # the official C++'s, per view
CPP_BACKENDS: tuple[Any, Any] | None = None  # the C++ track's compiler and workers, made at its first run


def cpp_backends() -> tuple[Any, Any]:
    """The C++ track's compiler and workers: in a browser, clang fetched on demand and Web Workers; on the desktop, the
    machine's compiler and Python threads"""
    global CPP_BACKENDS
    if CPP_BACKENDS is None:
        if IN_BROWSER:
            import bench_cpp_web
            CPP_BACKENDS = (bench_cpp_web.CompileWorker(on_phone()), bench_cpp_web.CppWorkers())
        else:
            CPP_BACKENDS = (bench_challenge_cpp.DesktopCompiler(cpp_compile_command),
                            bench_challenge_cpp.DesktopWorkers(KERNEL, NB_THREADS))
    return CPP_BACKENDS


def cpp_compile_command(source: Path, library: Path) -> str:
    """The desktop's command for the visitor's C++: as load_kernel() compiles bench_kernel.cpp"""
    if sys.platform == "win32":
        obj = library.with_suffix(".obj")
        return f'{msvc_setup() or ""}cl /O2 /LD /EHsc /nologo "{source}" /Fe"{library}" /Fo"{obj}"'
    native = " -march=native" if platform.machine() in ("x86_64", "AMD64") else ""
    remarks = " " + " ".join(bench_challenge_cpp.REMARK_ARGS) if desktop_cpp_compiler() == "clang" else ""
    return f'c++ -O3{native} -std=c++17{remarks} -shared -fPIC "{source}" -o "{library}"'


@cache
def desktop_cpp_compiler() -> str:
    """The desktop's compiler for the visitor's C++: "clang", "gcc", "msvc", or "" when there is none. Asked once: an
    install shows after a restart"""
    if sys.platform == "win32":
        return "msvc" if msvc_setup() is not None else ""
    try:
        found = run_command(["c++", "--version"])  # macOS without Xcode's tools: its stub fails, and offers them
    except OSError:
        return ""
    if found.returncode != 0:
        return ""
    return "clang" if "clang" in found.stdout else "gcc"


def no_cpp_compiler_note() -> str:
    """Beside Run, when the desktop has no C++ compiler: how to get one"""
    if sys.platform == "win32":
        how = "install Visual Studio's C++ tools"
    elif sys.platform == "darwin":
        how = "run xcode-select --install"
    else:
        how = "install g++ or clang"
    return f"No C++ compiler found: {how}, then restart the app."


def clang_reports() -> bool:
    """Whether the C++ track can show what clang vectorized: in a browser, or with clang on the desktop"""
    return IN_BROWSER or desktop_cpp_compiler() == "clang"


def cpp_threads(track: Track, ran: bool = True) -> int:
    """The threads of the C++ track's runs: 1, or all the workers"""
    one_thread = track.ran_one_thread if ran else track.one_thread
    return 1 if one_thread else all_cores_count()


def python_speed(picture: str) -> float | None:
    """Plain Python's speed on a picture, the gains' reference: the benchmark's until it was timed there"""
    python_track = YOUR_TURN.tracks[0]
    seconds = official_seconds(PYTHON, picture, python_track)
    if seconds and picture in python_track.works:
        return python_track.works[picture] / seconds
    return BENCHMARK.speed(PYTHON) or Race.python_speed_so_far


def on_phone() -> bool:
    """A touch screen in a browser: a phone or a tablet, whose GPU dies on a long loop"""
    if not IN_BROWSER:
        return False
    from js import window  # type: ignore[import-not-found]
    return bool(window.matchMedia("(pointer: coarse)").matches)


def can_run() -> str:
    """Why Run waits ("": it can run)"""
    if current_race().is_computing():
        return "The benchmark is running: Run waits for its end."
    track = YOUR_TURN.track()
    if track.name == bench_challenge.GLSL_TRACK and GPU is None:
        return f"No GPU here: {GPU_ERROR}"
    if track.name == bench_challenge.CPP_TRACK and not IN_BROWSER and KERNEL is None:
        return KERNEL_ERROR  # no C++ compiler on this machine
    if track.name == bench_challenge.CPP_TRACK and not IN_BROWSER and not desktop_cpp_compiler():
        return no_cpp_compiler_note()  # the package's prebuilt kernel ran, but the visitor's C++ needs a compiler
    return ""


def run_track(track: Track) -> None:
    """Run and check: the code saved first (a frozen tab costs a reload, not the code), then a run on each picture, in
    turn"""
    save_track_code(track)
    track.editor.clear_markers()
    track.ran_from, track.ran_code, track.picture = track.strategy(), track.code(), None
    track.ran_one_thread, track.left_while_running = track.one_thread, False
    track.remarks, track.runs, track.pictures_left = [], {}, list(bench_challenge.PICTURES)
    start_picture(track)


def start_picture(track: Track) -> None:
    """The run on the next picture"""
    track.ran_picture = picture = track.pictures_left.pop(0)
    view = bench_challenge.PICTURES[picture]
    if track.name == bench_challenge.CPP_TRACK:
        compiler, workers = cpp_backends()
        track.run = bench_challenge_cpp.CppRun(track.ran_code, compiler, workers, CPP_OFFICIAL_READINGS, view,
                                               track.max_iter, threads=1 if track.one_thread else None)
    elif track.name == bench_challenge.PYTHON_TRACK:
        track.run = bench_challenge.PythonRun(track.ran_code, official_python_counts, track.max_iter, view)
        if picture != bench_challenge.WHOLE_SET:  # the official versions are timed there first, once
            track.official_runs = [(i, bench_challenge.PythonRun(official_source(i), official_python_counts,
                                                                 track.max_iter, view, checked=False))
                                   for i in track.starts if (i, picture) not in official_times]
    else:
        if YOUR_TURN.glsl_picture is None:
            YOUR_TURN.glsl_picture = GPU.new_picture()
        track.run = bench_challenge.ShaderRun(GPU, track.ran_code, YOUR_TURN.glsl_picture[1], track.max_iter,
                                              on_phone(), official_glsl_counts(track), view,
                                              official_glsl_framebuffer(picture))
    track.runs[picture] = track.run
    if track.name != bench_challenge.CPP_TRACK:  # C++: once its first run computed the official counts
        track_work(track, picture)
    show_run_failure(track)


def official_glsl_framebuffer(picture: str) -> Any:
    """Where the official shader draws a picture: the GPU strategy's own texture for the whole set, else its own"""
    if picture == bench_challenge.WHOLE_SET:
        return None
    if picture not in YOUR_TURN.official_glsl_pictures:
        YOUR_TURN.official_glsl_pictures[picture] = GPU.new_picture()
        GPU.draw(*bench_challenge.PICTURES[picture].grid(), FAST_MAX_ITER,
                 framebuffer=YOUR_TURN.official_glsl_pictures[picture][1])
    return YOUR_TURN.official_glsl_pictures[picture][1]


def your_turn_computes() -> bool:
    """A run of Your turn computes: the benchmark waits, as Your turn waits for it"""
    return any(track.run is not None and not track.run.outcome.done for track in YOUR_TURN.tracks)


def advance_your_turn() -> None:
    """At each frame, whatever the place: the run that computes, if any, and the official pictures on their way"""
    for view, steps in list(official_python_steps.items()):
        slice_end = time.perf_counter() + SLICE_SECONDS
        while time.perf_counter() < slice_end and next(steps, "done") != "done":
            pass
        if view in official_python_readings:
            official_python_steps.pop(view, None)
        hello_imgui.request_refresh()
    for track in YOUR_TURN.tracks:
        run = track.run
        if run is None or track.finished is run:
            continue
        if track.official_runs:  # the official versions on a new picture, first
            i, official_run = track.official_runs[0]
            official_run.advance(SLICE_SECONDS)
            hello_imgui.request_refresh()
            if official_run.outcome.done:
                if official_run.outcome.best:
                    official_times[(i, track.ran_picture)] = official_run.outcome.best
                track.official_runs.pop(0)
            continue
        if isinstance(run, bench_challenge.PythonRun):
            run.advance(SLICE_SECONDS)
        else:
            run.advance()
        hello_imgui.request_refresh()
        if YOUR_TURN.track() is not track:
            track.left_while_running = True
        if isinstance(run, bench_challenge_cpp.CppRun) and run.phase != bench_challenge_cpp.COMPILING \
                and track.remarks_run is not run:
            show_remarks(track, run)
        if run.outcome.done:
            finish_run(track)
            if track.pictures_left and run.outcome.failure is None:  # an error or a stop would come again
                start_picture(track)
            else:
                track.pictures_left = []
                keep_checkpoint(track, track.ran_code, *run_result(track))


def finish_run(track: Track) -> None:
    """A run on a picture ended: a failed check's picture with its differing pixels in red (the first one's), its
    error at its line, and the visitor's best there"""
    run = track.run
    assert run is not None
    track.finished = run
    outcome = run.outcome
    failed = outcome.failed_check
    if isinstance(run, bench_challenge_cpp.CppRun):
        if run.phase != bench_challenge_cpp.COMPILING and IN_BROWSER:  # the compiler is in the browser's cache
            import bench_cpp_web
            bench_runs.save_pref(CPP_COMPILER_PREF, bench_cpp_web.COMPILER_URL)
        if outcome.official_best and run.tuned_best:
            track.cpp_timings[(track.ran_picture, track.ran_one_thread)] = (outcome.official_best, run.tuned_best)
    if failed is not None and track.picture is None:
        if isinstance(run, bench_challenge.PythonRun):
            reading = bench_challenge.Reading(run.iterations, run.last_abs_z)
        elif isinstance(run, bench_challenge_cpp.CppRun):
            reading = run.readings[failed.view]
        else:
            reading = run.counts[failed.view]
        track.picture = colors(reading.counts, reading.abs_z, track.max_iter)
        track.picture[failed.differs] = DIFFERS_COLOR
        track.picture_changed = True
    show_run_failure(track)
    score = track_score(track)
    against = against_name(track, ran=True)
    bests = track.bests.setdefault(track.ran_picture, {})  # a score compares with its starting version's only
    best = bests.get(against)
    if outcome.verified and score and (best is None or score > best.score):
        bests[against] = bench_challenge.Best(score, against, bench_challenge.now_text(), track.ran_code)
        bench_challenge.save_bests(track.name, track.ran_picture, bests)


def show_run_failure(track: Track) -> None:
    """An error at a line: the line in red in the editor, its message as the tooltip. C++: each of the compiler's
    errors"""
    run = track.run
    failure = run.outcome.failure if run is not None else None
    if failure is None or failure.line <= 0:
        return
    red = hex_color(VERDICT_COLORS["bad"])
    line_ground = imgui.get_color_u32(ImVec4(red.x, red.y, red.z, 0.3))  # under the line's text, still legible
    errors = run.errors if isinstance(run, bench_challenge_cpp.CppRun) else [(failure.line, failure.text)]
    for line, text in errors:
        track.editor.add_marker(line - 1, imgui.get_color_u32(red), line_ground, text, text)


def show_remarks(track: Track, run: bench_challenge_cpp.CppRun) -> None:
    """Clang's remarks on the loops, once the code compiled: in the margin when the visitor asked for them"""
    track.remarks, track.remarks_run = bench_challenge_cpp.remarks(run.compile_log, track.ran_code), run
    if YOUR_TURN.clang_hints:
        mark_remarks(track)


def mark_remarks(track: Track) -> None:
    """Each loop's line number in green (vectorized) or orange (refused), the plain words as its tooltip; the list
    under Run has them all (a touch screen shows no tooltip)"""
    for remark in track.remarks:
        tint = hex_color(VERDICT_COLORS["ok" if remark.vectorized else "warn"])
        tooltip = f"{bench_challenge_cpp.remark_mark(remark)} {remark.gloss[:1].upper()}{remark.gloss[1:]}."
        track.editor.add_marker(remark.line - 1, imgui.get_color_u32(tint),
                                imgui.get_color_u32(ImVec4(tint.x, tint.y, tint.z, 0.12)), tooltip, tooltip)


def track_score(track: Track, picture: str | None = None) -> float | None:
    """How many times faster than the official version it started from, in the last Run, on a picture (None: the
    picture of the current run)"""
    picture = picture or track.ran_picture
    official = official_seconds(track.ran_from, picture, track)
    run = last_runs(track).get(picture)
    yours = run.outcome.best if run is not None else None
    return official / yours if official and yours else None


def score_phrase(score: float, against: str) -> str:
    """ "2.3x faster than the official NumPy", or slower, or as fast"""
    if f"{score:.2f}" == "1.00":
        return f"As fast as the official {against}"
    if score >= 1:
        return f"{bench_challenge.score_text(score)} faster than the official {against}"
    return f"{bench_challenge.score_text(1 / score)} slower than the official {against}"


def save_track_code(track: Track) -> None:
    bench_challenge.save_code(track.name, track.code())
    bench_runs.save_pref(f"your_turn_start_{track.name}", str(track.start))
    track.undo_index, track.edited_at = track.editor.get_undo_index(), None


def follow_edits(track: Track) -> None:
    """An edit: the error markers go, and the code is saved once the typing stops"""
    if track.editor.get_undo_index() != track.undo_index and track.edited_at is None:
        track.edited_at = imgui.get_time()
        track.editor.clear_markers()
    if track.edited_at is not None and imgui.get_time() - track.edited_at > SAVE_AFTER_SECONDS:
        save_track_code(track)


def load_official(track: Track, start: int) -> None:
    track.start = start
    replace_code(track, official_source(track.strategy()))


def replace_code(track: Track, code: str) -> None:
    """Code in the editor, in place of the visitor's: the markers go, and it is saved"""
    track.editor.set_text(code)
    track.editor.clear_markers()
    save_track_code(track)


def ask_first(text: str, action: Callable[[], None], track: Track) -> None:
    """An action that replaces the code: at once when the code is an official one, else after a confirm"""
    official = {official_source(i) for i in track.starts}
    if track.code().rstrip() in {code.rstrip() for code in official}:
        action()
        return
    YOUR_TURN.confirm, YOUR_TURN.confirm_text = action, text
    open_your_turn_card("confirm")


def try_to_beat(i: int) -> None:
    """"Try to beat it", on a strategy's page: its track, with its official code. Every C++ page opens the C++ track,
    from the simple C++: on 1 thread from the page of the C++ on one core, else on all the cores"""
    start_your_turn()
    for k, track in enumerate(YOUR_TURN.tracks):
        cpp_page = STRATEGIES[i].needs_cpp and track.name == bench_challenge.CPP_TRACK
        if i in track.starts or cpp_page:
            YOUR_TURN.shown = k
            start = track.starts.index(i) if i in track.starts else 0
            if cpp_page:
                track.one_thread = STRATEGIES[i].section == "Cpp"
                bench_runs.save_pref(f"your_turn_one_thread_{track.name}", "1" if track.one_thread else "0")
            ask_first(f"Start from the official {AGAINST_NAMES[STRATEGIES[track.starts[start]].section]}? Your code "
                      "here will be replaced.", functools.partial(load_official, track, start), track)
    NAV.go(YOUR_TURN_PLACE)


# ---- The rows: the official versions and the visitor's, each with its figure on both pictures
ROW_CELL_EM = (4.2, 3.4)  # a picture's column in the rows: its width, in em (on a phone)
ROW_EM = (2.9, 2.6)  # a row's height, in em (on a phone)
CELL_FONT_EM = 1.15  # a row's figure, in em


@dataclass
class Cell:
    """A row's figure on a picture: "1.8x", "✗ 61%", "45%" """
    text: str
    kind: str = ""  # "": a figure; "bad": a failed check or a stop; "pending": not known yet


@dataclass
class Row:
    """A row of Your turn: its name, its line under it, its figure on each picture"""
    name: str
    line: str
    cells: list[Cell]
    suffix: str = ""  # after the name, dimmed: " (official)", ", from NumPy"
    tag: str = ""  # after the name, small and framed: its role ("reference", "target")
    tag_gold: bool = False  # the tag in the challenge's gold (the target), else dimmed
    yours: bool = False
    timing: bool = False  # being timed now: framed in gold


def cell_lefts(left: float, width: float, wide: bool) -> list[float]:
    """Where the pictures' columns start, at the rows' right"""
    cell, gap, count = em_size(ROW_CELL_EM[0 if wide else 1]), em_size(ROW_PAD_EM), len(bench_challenge.PICTURES)
    return [left + width - (count - k) * cell - (count - 1 - k) * gap for k in range(count)]


def draw_row(row: Row, width: float, wide: bool) -> None:
    """A row: its name and its line in a box, then a box per picture with its figure. The visitor's on a ground of its
    own, framed in the accent"""
    top_left, pad = imgui.get_cursor_screen_pos(), em_size(ROW_PAD_EM)
    height, cell = em_size(ROW_EM[0 if wide else 1]), em_size(ROW_CELL_EM[0 if wide else 1])
    lefts = cell_lefts(top_left.x, width, wide)
    draw = imgui.get_window_draw_list()
    ground = imgui.get_color_u32(hex_color(YOURS_GROUND) if row.yours else imgui.get_style_color_vec4(
        imgui.Col_.frame_bg))
    border_color = hex_color(GOLD) if row.timing else ACCENT if row.yours else imgui.get_style_color_vec4(
        imgui.Col_.border)
    border, thickness = imgui.get_color_u32(border_color), 2.0 if row.timing else 1.0
    name_right = lefts[0] - pad
    draw.add_rect_filled(top_left, ImVec2(name_right, top_left.y + height), ground, em_size(0.3))
    draw.add_rect(top_left, ImVec2(name_right, top_left.y + height), border, em_size(0.3), thickness)
    name_font, line_font, gap = em_size(1.0), em_size(0.8), em_size(0.15)
    left, right = top_left.x + pad, name_right - pad
    texts_top = top_left.y + (height - (name_font + gap + line_font)) / 2
    faint = imgui.get_color_u32(imgui.Col_.text_disabled)
    name_ink = imgui.get_color_u32(hex_color(ACCENT_LIGHT) if row.yours else imgui.get_style_color_vec4(
        imgui.Col_.text))
    name = fitting_in_font(row.name, right - left, name_font)
    text_at(ImVec2(left, texts_top), name_font, name_ink, name)
    suffix_left = left + text_width(name, name_font)
    suffix = fitting_in_font(row.suffix, right - suffix_left, name_font)
    text_at(ImVec2(suffix_left, texts_top), name_font, faint, suffix)
    if row.tag:
        row_tag(row.tag, row.tag_gold, ImVec2(suffix_left + text_width(suffix, name_font) + 2 * gap, texts_top), right,
                name_font)
    text_at(ImVec2(left, texts_top + name_font + gap), line_font, faint, fitting_in_font(row.line, right - left,
                                                                                          line_font))
    cell_font = min(em_size(CELL_FONT_EM), 0.5 * height)
    for cell_left, figure in zip(lefts, row.cells, strict=True):
        box_min, box_max = ImVec2(cell_left, top_left.y), ImVec2(cell_left + cell, top_left.y + height)
        draw.add_rect_filled(box_min, box_max, ground, em_size(0.3))
        draw.add_rect(box_min, box_max, border, em_size(0.3), thickness)
        color = imgui.get_color_u32(hex_color(VERDICT_COLORS["bad"])) if figure.kind == "bad" else \
            faint if figure.kind == "pending" else imgui.get_color_u32(imgui.Col_.text)
        font = cell_font * min(1.0, (cell - 2 * pad) / max(text_width(figure.text, cell_font), 1.0))
        text_at(ImVec2(cell_left + (cell - text_width(figure.text, font)) / 2, top_left.y + (height - font) / 2), font,
                color, figure.text)
    imgui.set_cursor_screen_pos(top_left)
    imgui.dummy(ImVec2(width, height))


def row_tag(tag: str, gold: bool, top_left: ImVec2, right: float, name_font: float) -> None:
    """A row's role after its name, small and framed: when it fits"""
    font, pad = em_size(0.72), em_size(0.2)
    width = text_width(tag, font) + 2 * pad
    if top_left.x + width > right:
        return
    color = hex_color(GOLD_TEXT) if gold else imgui.get_style_color_vec4(imgui.Col_.text_disabled)
    tag_top = top_left.y + (name_font - font) / 2
    margin = em_size(0.05)
    imgui.get_window_draw_list().add_rect(ImVec2(top_left.x, tag_top - margin),
                                          ImVec2(top_left.x + width, tag_top + font + margin),
                                          imgui.get_color_u32(ImVec4(color.x, color.y, color.z, 0.5)), em_size(0.2))
    text_at(ImVec2(top_left.x + pad, tag_top), font, imgui.get_color_u32(color), tag)


# The official pictures that Your turn shows, by their label: a new array makes a new texture
pictures_shown: dict[str, np.ndarray] = {}


def show_rgb(label: str, rgb: np.ndarray, width: float) -> None:
    is_new = pictures_shown.get(label) is not rgb
    pictures_shown[label] = rgb
    immvision.image_display(label, rgb, (int(width), 0), refresh_image=is_new)


def benchmark_picture(i: int, where: str = "row") -> Callable[[ImVec2], None]:
    """An official strategy's picture, from the benchmark. where: a row or a column's head (each has its texture)"""
    def show(size: ImVec2) -> None:
        if STRATEGIES[i].on_gpu and GPU is not None:
            imgui.image(imgui.ImTextureRef(GPU.texture_id), size)
        else:
            show_rgb(f"##your turn {i} {where}", BENCHMARK.results[i].rgb, size.x)
    return show


def official_picture(i: int, picture: str, where: str = "row") -> Callable[[ImVec2], None]:
    """An official version's picture, on a picture other than the whole set"""
    view = bench_challenge.PICTURES[picture]

    def show(size: ImVec2) -> None:
        if STRATEGIES[i].on_gpu and GPU is not None:
            imgui.image(imgui.ImTextureRef(official_glsl_picture_id(picture)), size)
        elif view in official_python_pictures:
            show_rgb(f"##your turn {i} {picture} {where}", official_python_pictures[view], size.x)
        else:  # computed a step at each frame: a picture not computed yet meanwhile
            official_python_steps.setdefault(view, official_python_computing(view))
            imgui.dummy(size)
            imgui.get_window_draw_list().add_rect_filled(imgui.get_item_rect_min(), imgui.get_item_rect_max(),
                                                         imgui.get_color_u32(ImVec4(*NOT_YET, 255) / 255))
    return show


def official_glsl_picture_id(picture: str) -> Any:
    official_glsl_framebuffer(picture)
    return YOUR_TURN.official_glsl_pictures[picture][0]


def picture_heads(track: Track, wide: bool, width: float) -> None:
    """Above the rows: "On this device, both pictures" (and the C++ track's threads), then each picture's column head:
    its thumbnail, its name, "hard" under the mini-brot's"""
    if wide:
        push_font_at(None, em_size(0.85))
        imgui.align_text_to_frame_padding()
        dimmed_text("On this device, both pictures")
        imgui.pop_font()
    if track.name == bench_challenge.CPP_TRACK:
        threads_switch(track, wide)
    top_left = imgui.get_cursor_screen_pos()
    cell = em_size(ROW_CELL_EM[0 if wide else 1])
    thumb = ImVec2(0.8 * cell, 0.8 * cell * HEIGHT / WIDTH)
    label_font = em_size(0.75)
    faint = imgui.get_color_u32(imgui.Col_.text_disabled)
    for left, picture in zip(cell_lefts(top_left.x, width, wide), bench_challenge.PICTURES, strict=True):
        imgui.set_cursor_screen_pos(ImVec2(left + (cell - thumb.x) / 2, top_left.y))
        i = track.strategy()
        if picture == bench_challenge.WHOLE_SET:
            benchmark_picture(i, "head")(thumb)
        else:
            official_picture(i, picture, "head")(thumb)
        label = HEAD_LABELS[picture]
        y = top_left.y + thumb.y + em_size(0.1)
        text_at(ImVec2(left + (cell - text_width(label, label_font)) / 2, y), label_font, faint, label)
        if picture == bench_challenge.MINI_BROT:
            warn = imgui.get_color_u32(hex_color(VERDICT_COLORS["warn"]))
            hard_left = left + (cell - text_width("hard", label_font)) / 2
            text_at(ImVec2(hard_left, y + label_font), label_font, warn, "hard")
    imgui.set_cursor_screen_pos(top_left)
    imgui.dummy(ImVec2(width, thumb.y + em_size(0.1) + 2 * label_font + em_size(0.15)))


HEAD_LABELS = {bench_challenge.WHOLE_SET: "The whole set", bench_challenge.MINI_BROT: "Mini-brot"}


def threads_switch(track: Track, wide: bool) -> None:
    """The C++ track's mode: all the cores, or 1 thread. It changes the rows and the score's reference: each mode has
    its own best. Fixed while a run goes on"""
    running = track.run is not None and not track.run.outcome.done
    with imgui_kit.flow("threads"):
        if not wide:
            imgui_kit.flow_next()
            imgui.align_text_to_frame_padding()
            dimmed_text("Threads")
        imgui_kit.flow_next()
        all_cores = f"All the cores ({all_cores_count()})" if wide else "All the cores"
        imgui.begin_disabled(running)
        changed, choice = accent_switch("##threads", 1 if track.one_thread else 0, [all_cores, "1 thread"])
        imgui.end_disabled()
    if changed:
        track.one_thread = choice == 1
        bench_runs.save_pref(f"your_turn_one_thread_{track.name}", "1" if track.one_thread else "0")


def all_cores_count() -> int:
    """The threads of "All the cores": as the C++ track's workers (CppWorkers, DesktopWorkers)"""
    return int(WORKERS.size) if IN_BROWSER else NB_THREADS


def track_rows(track: Track, width: float, wide: bool, yours_only: bool) -> None:
    """The official rows of the track, then the visitor's. On a phone, the official version it started from only
    (C++: both), or none where the room is short"""
    imgui.push_style_var(imgui.StyleVar_.item_spacing, ImVec2(0, em_size(ROW_GAP_EM)))
    rows = cpp_official_rows(track) if track.name == bench_challenge.CPP_TRACK else \
        [official_row(track, i) for i in (track.starts if wide else [track.strategy()])]
    for row in [] if yours_only else rows:
        draw_row(row, width, wide)
    yours = yours_row(track)
    if yours is not None:
        draw_row(yours, width, wide)
    imgui.pop_style_var()


def last_runs(track: Track) -> dict[str, Any]:
    """The last Run's run per picture, in the mode shown (C++: a Run on 1 thread does not show on all the cores)"""
    if track.name == bench_challenge.CPP_TRACK and track.ran_one_thread != track.one_thread:
        return {}
    return track.runs


def running_picture(track: Track) -> str | None:
    """The picture whose run goes on now (None: none)"""
    run = track.run
    return track.ran_picture if run is not None and not run.outcome.done else None


def speeds_line(speeds: list[float | None], missing: str) -> str:
    """ "3.7 G · 2.9 G iterations/s", or what a missing speed waits for"""
    known = [speed_text(speed) for speed in speeds if speed]
    if not known:
        return missing
    line = f"{' · '.join(known)} iterations/s"
    return line if len(known) == len(speeds) else f"{line} · {missing}"


def official_row(track: Track, i: int) -> Row:
    """An official Python or GLSL version: its speed on each picture, its gain over plain Python there"""
    cells, speeds = [], []
    for picture in bench_challenge.PICTURES:
        seconds = official_seconds(i, picture, track)
        work = track_work(track, picture) if seconds or picture == bench_challenge.WHOLE_SET else 0
        speed = work / seconds if seconds and work else None
        reference = python_speed(picture)
        gain = speed / reference if speed and reference else None
        cells.append(Cell(bench_challenge.score_text(gain)) if gain else Cell("·", "pending"))
        speeds.append(speed)
    if speeds[0] is None:
        missing = "Waiting for the benchmark"
    else:
        missing = "the mini-brot: timing (2 to 4 s, once)" if track.official_runs else "the mini-brot at your first Run"
    return Row(STRATEGIES[i].name, speeds_line(speeds, missing), cells, suffix=" (official)")


def yours_row(track: Track) -> Row | None:
    """The visitor's row: its speed on each picture, and its figure there (its gain; C++: over the official C++), its
    progress while it runs. None: no Run yet"""
    runs = last_runs(track)
    if not runs:
        return None
    first = runs.get(bench_challenge.WHOLE_SET)
    if first is not None and first.outcome.done and first.outcome.failure is not None and first.outcome.best is None \
            and first.outcome.failure.kind == bench_challenge.ERROR and not first.progress:
        return None  # it did not compile, or failed at once: the verdict says why
    cells, speeds = [], []
    for picture in bench_challenge.PICTURES:
        cell, speed = your_cell(track, picture, runs.get(picture))
        cells.append(cell)
        speeds.append(speed)
    against = START_NAMES[STRATEGIES[track.ran_from].section]
    suffix = "" if track.name == bench_challenge.CPP_TRACK else f", from {against}"
    name = "Yours, 1 thread" if track.name == bench_challenge.CPP_TRACK and track.ran_one_thread else "Yours"
    current = running_picture(track)
    if current is not None:
        line = running_line(track, current)
    elif any(run.outcome.failure is not None and run.outcome.best is None for run in runs.values()):
        failure = next(run.outcome.failure for run in runs.values() if run.outcome.failure is not None)
        line = ROW_STOPS[failure.kind]
    else:
        line = speeds_line(speeds, "")
        if any(run.outcome.failed_check is not None for run in runs.values()):
            line += " · not the same"
    timing = isinstance(track.run, bench_challenge_cpp.CppRun) and current is not None \
        and track.run.row == bench_challenge_cpp.YOUR_ROW
    return Row(name, line, cells, suffix=suffix, yours=True, timing=timing)


def your_cell(track: Track, picture: str, run: Any) -> tuple[Cell, float | None]:
    """The visitor's figure on a picture, and its speed"""
    if run is None:
        return Cell("…" if picture in track.pictures_left else "", "pending"), None
    outcome = run.outcome
    if not outcome.done:
        return Cell(f"{run.progress:.0%}", "pending"), None
    if outcome.failure is not None and outcome.best is None:
        return Cell(STOP_MARK if outcome.failure.kind != bench_challenge.ERROR else FAILED_MARK, "bad"), None
    work = track_work(track, picture)
    speed = work / outcome.best if outcome.best and work else None
    if outcome.failed_check is not None:
        return Cell(f"{FAILED_MARK} {bench_challenge.share_text(outcome.failed_check.share)}", "bad"), speed
    if track.name == bench_challenge.CPP_TRACK:
        score = track_score(track, picture)
        return (Cell(bench_challenge.score_text(score)) if score else Cell("·", "pending")), speed
    reference = python_speed(picture)
    gain = speed / reference if speed and reference else None
    return (Cell(f"{'' if outcome.verified else ROUGHLY}{bench_challenge.score_text(gain)}") if gain else
            Cell("·", "pending")), speed


def running_line(track: Track, picture: str) -> str:
    """The visitor's row while its run goes on, on a picture"""
    run = track.run
    on = f" · {PICTURE_NAMES[picture]}"
    if isinstance(run, bench_challenge_cpp.CppRun):
        if run.phase == bench_challenge_cpp.TIMING:
            return f"Timing: run {max(run.round, 1)} of {bench_challenge_cpp.ROUNDS}{on}"
        return cpp_checking_line(run) + (on if run.phase != bench_challenge_cpp.COMPILING else "")
    if track.official_runs:
        return f"Timing the official versions first{on}"
    assert run is not None
    outcome = run.outcome
    if not outcome.checks:
        return f"Checking...{on}"
    return (f"Checking the hidden views...{on}" if outcome.runs == 0 else f"Timing: run {outcome.runs + 1}{on}")


def cpp_checking_line(run: bench_challenge_cpp.CppRun) -> str:
    """The visitor's row while its code is compiled and checked"""
    if run.phase == bench_challenge_cpp.COMPILING:
        return "Downloading..." if run.downloading else "Compiling..."
    hidden = len(bench_challenge.HIDDEN_VIEWS)
    if run.view_checked == 0:
        return "Checking the picture"
    return f"Checking: view {run.view_checked} of {hidden}"


def cpp_official_rows(track: Track) -> list[Row]:
    """The C++ track's official rows: the official C++ (the reference, 1x) and the tuned one (the target), timed in
    the visitor's Run in its mode, else as the last Run in this mode timed them"""
    runs = last_runs(track)
    threads = cpp_threads(track, ran=False)
    mode = f"{threads} thread{'s' if threads > 1 else ''}"
    current = running_picture(track)
    rows = []
    for name, tag, gold, which in ((f"C++, {mode}", "reference", False, bench_challenge_cpp.OFFICIAL_ROW),
                                   (f"C++ tuned, {mode}", "target", True, bench_challenge_cpp.TUNED_ROW)):
        cells, speeds = [], []
        for picture in bench_challenge.PICTURES:
            official, tuned = cpp_official_times(track, runs.get(picture), picture)
            seconds = official if which == bench_challenge_cpp.OFFICIAL_ROW else tuned
            work = track_work(track, picture) if seconds else 0
            speeds.append(work / seconds if seconds and work else None)
            cells.append(Cell(bench_challenge.score_text(official / seconds)) if seconds and official else
                         Cell("·", "pending"))
        run = track.run if isinstance(track.run, bench_challenge_cpp.CppRun) and current is not None else None
        timing = run is not None and run.row == which
        if run is not None and run.phase != bench_challenge_cpp.TIMING:
            line = "Waits for the checks"
        elif run is not None and timing:
            line = f"Timing: run {max(run.round, 1)} of {bench_challenge_cpp.ROUNDS} · {PICTURE_NAMES[current]}"
        else:
            line = speeds_line(speeds, "timed at your first Run")
        rows.append(Row(name, line, cells, tag=tag, tag_gold=gold, timing=timing))
    return rows


def cpp_official_times(track: Track, run: Any, picture: str) -> tuple[float | None, float | None]:
    """The official C++'s and the tuned one's best on a picture: from the run there if it timed them, else as the last
    timed run in this mode found them"""
    if isinstance(run, bench_challenge_cpp.CppRun) and run.tuned_best:
        return run.outcome.official_best, run.tuned_best
    return track.cpp_timings.get((picture, track.one_thread), (None, None))


# ---- The verdict, under the rows
@contextmanager
def verdict_box(kind: str, width: float) -> Iterator[None]:
    """A framed box in the verdict's color: green, red or orange"""
    window_bg = imgui.get_style_color_vec4(imgui.Col_.window_bg)
    tint = hex_color(VERDICT_COLORS[kind])
    imgui.push_style_color(imgui.Col_.child_bg, mix(window_bg, tint, 0.09))
    imgui.push_style_color(imgui.Col_.border, ImVec4(tint.x, tint.y, tint.z, 0.4))
    imgui.push_style_var(imgui.StyleVar_.child_rounding, em_size(0.3))
    flags = imgui.ChildFlags_.always_use_window_padding | imgui.ChildFlags_.auto_resize_y | imgui.ChildFlags_.borders
    imgui.begin_child(f"verdict {kind}", ImVec2(width, 0), flags)
    imgui.pop_style_var()
    imgui.pop_style_color(2)
    try:
        yield
    finally:
        imgui.end_child()


def verdict_title(mark: str, kind: str, text: str, wide: bool) -> None:
    imgui.push_style_color(imgui.Col_.text, hex_color(VERDICT_COLORS[kind]))
    push_font_at(None, em_size(1.3 if wide else 1.0))
    imgui.text(mark)
    imgui.pop_style_color()
    imgui.same_line()
    imgui.push_text_wrap_pos(0.0)
    imgui.text_wrapped(text)
    imgui.pop_text_wrap_pos()
    imgui.pop_font()


def verdict_small(text: str) -> None:
    push_font_at(None, em_size(0.88))
    imgui.push_text_wrap_pos(0.0)
    dimmed_text(text)
    imgui.pop_text_wrap_pos()
    imgui.pop_font()


def check_sentence(track: Track) -> str:
    """ "Same counts on both pictures and their 4 hidden views (every pixel)." """
    tolerance = bench_challenge.TOLERANCES[track.name]
    worst_share = max((run.outcome.worst_share() for run in track.runs.values()), default=0.0)
    worst = bench_challenge.share_text(worst_share)
    hidden = len(bench_challenge.HIDDEN_VIEWS)
    if track.name != bench_challenge.GLSL_TRACK:  # doubles: exact, but for a fused multiply and add
        detail = f"{worst} of pixels off by 1" if worst_share else "every pixel"
    else:
        detail = f"float32: {worst} of pixels differ, where rounding decides; up to {tolerance.text()} may"
    return f"Same counts on both pictures and their {hidden} hidden views ({detail})."


def both_verified(track: Track) -> bool:
    """The last Run verified on both pictures, in the mode shown: a result to post"""
    runs = last_runs(track)
    return not track.pictures_left and len(runs) == len(bench_challenge.PICTURES) and all(
        run.outcome.verified for run in runs.values())


def times_phrase(score: float) -> str:
    """ "1.8x faster", "1.2x slower", "as fast" """
    if f"{score:.2f}" == "1.00":
        return "as fast"
    return f"{bench_challenge.score_text(score)} faster" if score >= 1 else \
        f"{bench_challenge.score_text(1 / score)} slower"


def multipliers_line(track: Track) -> str:
    """The last Run's figures in one line, as Copy and the post give them: "C++, 13 threads: 1.8x on the whole set,
    2.3x on the mini-brot (against the official C++). MacBook Pro M4 Max, Chrome 158." """
    scores = [track_score(track, picture) for picture in bench_challenge.PICTURES]
    figures = ", ".join(f"{bench_challenge.score_text(score)} on {PICTURE_NAMES[picture]}"
                        for score, picture in zip(scores, bench_challenge.PICTURES, strict=True) if score)
    against = against_name(track, ran=True)
    if track.name == bench_challenge.CPP_TRACK:
        threads = cpp_threads(track)
        who = f"C++, {threads} thread{'s' if threads > 1 else ''}"
    elif track.name == bench_challenge.PYTHON_TRACK:
        who = f"Python, from {against}"
    else:
        who = "GLSL"
    relation = "faster than" if all(score and score >= 1 for score in scores) else "against"
    return f"{who}: {figures} ({relation} the official {against}). {device_text()}"


def device_text() -> str:
    """This device, as the shared runs tell it: "macOS, Chrome 143, a computer with 14 cores. GPU: Apple M4 Max." """
    own_run()
    return bench_runs.machine_text(MACHINE) if MACHINE else platform.platform()


def copy_multipliers(wide: bool) -> None:
    """ "Copy the multipliers": the line that the post gives, into the clipboard. A note says what"""
    track = YOUR_TURN.track()
    if imgui.button(f"{icons_fontawesome_6.ICON_FA_COPY}  Copy the multipliers", ImVec2(0, thumb_height())):
        YOUR_TURN.multipliers_copied = multipliers_line(track)
        YOUR_TURN.multipliers_copied_on = track.name
        imgui.set_clipboard_text(YOUR_TURN.multipliers_copied)
        YOUR_TURN.multipliers_copied_at = imgui.get_time()


def copied_note() -> None:
    """What "Copy the multipliers" copied, for a few seconds, on its track"""
    just_copied = imgui.get_time() - YOUR_TURN.multipliers_copied_at < 2 * NOTE_SECONDS
    if just_copied and YOUR_TURN.multipliers_copied_on == YOUR_TURN.track().name:
        push_font_at(None, em_size(0.85))
        imgui.push_text_wrap_pos(0.0)
        imgui.text_colored(hex_color(VERDICT_COLORS["ok"]), f"{PASSED_MARK}  Copied:")
        imgui.same_line()
        imgui.text_wrapped(f"\"{YOUR_TURN.multipliers_copied}\"")
        imgui.pop_text_wrap_pos()
        imgui.pop_font()


def verdict(track: Track, wide: bool, width: float) -> None:
    """What the last Run found on both pictures: a win on both, a failed check on one, a stop, or an error"""
    if track.name == bench_challenge.CPP_TRACK and cpp_progress_verdict(track, wide, width):
        return
    runs = last_runs(track)
    if not runs or track.pictures_left or not all(run.outcome.done for run in runs.values()):
        return
    stopped = next(((picture, run) for picture, run in runs.items() if run.outcome.failure is not None), None)
    if stopped is not None:
        failure_verdict(track, stopped[0], stopped[1], wide, width)
        return
    failed = next(((picture, run.outcome.failed_check) for picture, run in runs.items()
                   if run.outcome.failed_check is not None), None)
    if failed is not None:
        failed_check_verdict(track, failed[0], failed[1], wide, width)
        return
    if both_verified(track):
        win_verdict(track, wide, width)


def failure_verdict(track: Track, picture: str, run: Any, wide: bool, width: float) -> None:
    """An error (red), or a stop (orange), on a picture"""
    failure = run.outcome.failure
    is_error = failure.kind == bench_challenge.ERROR
    box = "bad" if is_error else "warn"
    with verdict_box(box, width):
        on = "" if picture == bench_challenge.WHOLE_SET else f" (on {PICTURE_NAMES[picture]})"
        verdict_title(FAILED_MARK if is_error else STOP_MARK, box, failure.title + on, wide)
        where = f"Line {failure.line}: " if failure.line and not failure.text.startswith("Line") else ""
        text = f"{where}{failure.text}".rstrip(".") + "."
        if is_error and run.outcome.best is None and not run.progress:
            text += " Nothing ran: the official rows still show."
        verdict_small(text)


def failed_check_verdict(track: Track, picture: str, failed: bench_challenge.Check, wide: bool, width: float) -> None:
    """A picture whose counts differ: the other one's figure, why this one fails, and its differences in red"""
    tolerance = bench_challenge.TOLERANCES[track.name]
    view_text = "On a hidden view of its check, " if failed.view > 0 else f"On {PICTURE_NAMES[picture]}, "
    share = bench_challenge.share_text(failed.share)
    what = f"{share} of the pixels differ"
    allowed = f"up to {tolerance.text()} may differ"
    if failed.off_by_more and failed.share <= tolerance.share:
        what = f"{share} of the pixels differ, {failed.off_by_more} of them by more than {tolerance.by}"
    elif failed.too_many_flips and failed.share <= tolerance.share:
        what = (f"{bench_challenge.share_text(failed.flips)} of the pixels are in the set in one version and escape "
                "in the other")
        allowed = f"up to {bench_challenge.share_text(tolerance.flips or 0.0)} may"
    passes = [f"{bench_challenge.score_text(score)} on {PICTURE_NAMES[other]}" for other in bench_challenge.PICTURES
              if other != picture and (run := track.runs.get(other)) is not None and run.outcome.verified
              and (score := track_score(track, other))]
    title = " · ".join([*passes, f"{PICTURE_NAMES[picture]}: not the same picture"])
    with verdict_box("bad", width):
        verdict_title(FAILED_MARK, "bad", title[:1].upper() + title[1:], wide)
        if wide:
            verdict_small(f"{view_text}{what} ({allowed}), in red on its picture. Not a result to post until both "
                          "pass.")
        else:  # a phone: short, the rest of the room for the code
            verdict_small(f"{view_text}{what} ({allowed}).")
        if imgui.button("Show the differences"):
            open_your_turn_card("differences")


def win_verdict(track: Track, wide: bool, width: float) -> None:
    """Both pictures verified: the figures on both, the checks, Copy the multipliers and Post my result"""
    whole, mini = (track_score(track, picture) or 1.0 for picture in bench_challenge.PICTURES)
    title = f"{times_phrase(whole)} on the whole set, {times_phrase(mini)} on the mini-brot"
    against = against_name(track, ran=True)
    run = track.runs[bench_challenge.WHOLE_SET]
    runs = run.outcome.runs
    with verdict_box("ok", width):
        verdict_title(PASSED_MARK, "ok", title[:1].upper() + title[1:], wide)
        mode = tuned = ""
        if isinstance(run, bench_challenge_cpp.CppRun):
            threads = cpp_threads(track)
            mode = f", {threads} thread{'s' if threads > 1 else ''}"
            if run.tuned_best and run.outcome.best:
                ahead = run.outcome.best / run.tuned_best
                tuned = f" The tuned version is still {bench_challenge.score_text(ahead)} ahead." if ahead > 1.005 \
                    else f" Faster than the tuned version too: {bench_challenge.score_text(1 / ahead)}."
        if wide:
            compile_note = ", compile time excluded" if track.name != bench_challenge.PYTHON_TRACK else ""
            verdict_small(f"Against the official {against}{mode}, on this device. {check_sentence(track)} Best of "
                          f"{runs} run{'s' if runs > 1 else ''}{compile_note}.{tuned}{prints_note(track)}")
        else:  # a phone: short, Post in the run bar
            verdict_small(f"Same counts on both pictures and their hidden views.{tuned}{prints_note(track)}")
        copy_multipliers(wide)
        if wide:
            imgui.same_line()
            if accent_button("Post my result"):
                open_your_turn_card("post")
        copied_note()


def cpp_progress_verdict(track: Track, wide: bool, width: float) -> bool:
    """The C++ track's verdicts of its own: nothing for a Run in the other mode (its rows wait), its run on its way
    (the compiler's download, a long compile, the checks, the timing), a compile error. False: the shared verdict
    says it"""
    run = track.run
    if not isinstance(run, bench_challenge_cpp.CppRun):
        return False
    if track.ran_one_thread != track.one_thread:
        return True
    if not run.outcome.done:
        cpp_progress(track, run, wide, width)
        return True
    if run.outcome.failure is not None and run.phase == bench_challenge_cpp.COMPILING:
        cpp_compile_verdict(track, run, wide, width)
        return True
    return False


def cpp_progress(track: Track, run: bench_challenge_cpp.CppRun, wide: bool, width: float) -> None:
    """A C++ run on its way, in the verdict's place: the compiler's download (its bar), a long compile, the checks,
    the timing"""
    if run.downloading is not None:
        done, total = run.downloading
        share = done / total if total else 0.0
        what = "Downloading the C++ compiler" if wide else "The C++ compiler"  # a phone: in one line
        with verdict_box("info", width):
            verdict_title(icons_fontawesome_6.ICON_FA_DOWNLOAD, "info", f"{what}: {share * CPP_DOWNLOAD_MB:.1f} of "
                          f"{CPP_DOWNLOAD_MB:g} MB", wide)
            imgui.progress_bar(share, ImVec2(-1, em_size(0.35)), "")
            if track.left_while_running:
                verdict_small("It went on while you were away. Your run starts when it is done.")
            elif wide:
                verdict_small("Once: then it stays in your browser's cache. About 1 s on a fast line, 30 s on a slow "
                              "4G.")
            else:
                verdict_small("Once: then it stays in your browser's cache.")
        return
    if run.phase == bench_challenge_cpp.COMPILING:
        if run.compile_seconds > CPP_COMPILING_CARD_SECONDS:  # a phone's first compile: else Run says it
            with verdict_box("info", width):
                verdict_title(icons_fontawesome_6.ICON_FA_GEARS, "info", "Compiling your code...", wide)
                verdict_small("The first compile on a phone takes a few seconds." if on_phone() else
                              "The first compile takes a few seconds.")
        return
    push_font_at(None, em_size(0.88))
    if run.phase == bench_challenge_cpp.CHECKING:
        dimmed_text("Checking: the hidden views, then the picture")
    else:
        dimmed_text(f"Timing: the three rows in turn, best of {bench_challenge_cpp.ROUNDS}")
    imgui.pop_font()


def cpp_compile_verdict(track: Track, run: bench_challenge_cpp.CppRun, wide: bool, width: float) -> None:
    """The code did not compile: its first error at its line (the others in the Output panel), a changed signature,
    or a compiler that could not start (its download refused)"""
    failure = run.outcome.failure
    assert failure is not None
    with verdict_box("bad", width):
        if failure.title == bench_challenge_cpp.COMPILER_FAILED:
            verdict_title(FAILED_MARK, "bad", "The C++ compiler could not be downloaded", wide)
            verdict_small(f"From cdn.jsdelivr.net: {failure.text}")
            if imgui.button("Retry"):
                run_track(track)
        elif failure.text == bench_challenge_cpp.SIGNATURE:
            verdict_title(FAILED_MARK, "bad", "mandelbrot() must keep its name and its parameters", wide)
            code_font = rich_md.get_code_font()
            imgui.push_font(code_font.font, code_font.size * 0.85)
            imgui.push_text_wrap_pos(0.0)
            imgui.text_wrapped(bench_challenge_cpp.PARAMETERS)
            imgui.pop_text_wrap_pos()
            imgui.pop_font()
            verdict_small("The page calls it with these, on each band of rows. Your helpers can be anything.")
        else:
            verdict_title(FAILED_MARK, "bad", failure.text, wide)
            more = len(run.errors) - 1
            compiler = "clang" if IN_BROWSER else "the compiler"
            if more > 0:
                verdict_small(f"And {more} more error{'s' if more > 1 else ''}. All of {compiler}'s messages are in "
                              "the Output panel.")
            else:
                verdict_small(f"The whole message of {compiler} is in the Output panel.")


def prints_note(track: Track) -> str:
    """After a verdict's time, when the code printed: the prints count in it"""
    count = printed_lines(track)
    if not count:
        return ""
    return (f" Your code printed {count_text(count)} lines at each pass: prints count in the time. Remove them for your "
            "best time.")


def best_line(track: Track) -> None:
    """The visitor's best verified result on this track, on this picture, from the official version it starts from,
    on this device, and a button that loads its code"""
    best = track.bests.get(bench_challenge.WHOLE_SET, {}).get(against_name(track, ran=False))
    if best is None:
        return
    with imgui_kit.flow("your best"):
        imgui_kit.flow_next()
        imgui.text_disabled(f"Your best on {PICTURE_NAMES[bench_challenge.WHOLE_SET]}:")
        imgui_kit.flow_next()
        imgui.text(score_phrase(best.score, best.against))
        imgui_kit.flow_next()
        imgui.text_disabled(best.when)
        imgui_kit.flow_next()
        load_clicked = imgui.small_button("Load its code")
    if load_clicked:
        ask_first("Load the code of your best? Your code here will be replaced.",
                  functools.partial(replace_code, track, best.code), track)


def reading_links(track: Track) -> None:
    """A few links to read, and more under a fold"""
    name = TRACK_LANGUAGES[track.name]
    push_font_at(None, em_size(0.9))
    dimmed_text("To read")
    rich_md.render(section_text(f"Your turn, {name} reading"))
    if imgui.collapsing_header("More links"):
        rich_md.render(section_text(f"Your turn, {name} more links"))
    imgui.pop_font()
    if imgui.collapsing_header("Stuck, or want a guide?"):
        tutor(track)


def tutor(track: Track) -> None:
    """ "Copy for your AI tutor": a message to paste into the AI assistant of the visitor's choice, which asks it to
    coach, with the code. A note says what was copied, and "See what it says" shows it."""
    if imgui.button(f"{icons_fontawesome_6.ICON_FA_COPY}  Copy for your AI tutor", ImVec2(0, thumb_height())):
        YOUR_TURN.tutor_message = bench_challenge.tutor_message(track.name, track.code())
        imgui.set_clipboard_text(YOUR_TURN.tutor_message)
        YOUR_TURN.tutor_copied_at = imgui.get_time()
    push_font_at(None, em_size(0.85))
    imgui.push_text_wrap_pos(0.0)
    dimmed_text("Copies a request to coach you, with your code, for the AI assistant of your choice.")
    if imgui.get_time() - YOUR_TURN.tutor_copied_at < NOTE_SECONDS or YOUR_TURN.tutor_shown:
        imgui.text_colored(hex_color(VERDICT_COLORS["ok"]), f"{icons_fontawesome_6.ICON_FA_CHECK}  Copied")
        imgui.same_line()
        imgui.text_wrapped(f"a request to coach you, and your code ({count_text(len(YOUR_TURN.tutor_message))} "
                           "characters). Paste it into your AI assistant.")
        if imgui.small_button("Hide it" if YOUR_TURN.tutor_shown else "See what it says"):
            YOUR_TURN.tutor_shown = not YOUR_TURN.tutor_shown
    if YOUR_TURN.tutor_shown:
        code_font = rich_md.get_code_font()
        imgui.push_font(code_font.font, code_font.size * 0.85)
        imgui.text_wrapped(YOUR_TURN.tutor_message)
        imgui.pop_font()
    imgui.pop_text_wrap_pos()
    imgui.pop_font()


# ---- The editor, its bar, and Run
def download_script(track: Track) -> None:
    """The track's script, with the visitor's code: a file download in a browser, into Downloads on the desktop"""
    name = bench_challenge.SCRIPTS[track.name]
    text = bench_challenge.script_with_code(track.name, track.code())
    if IN_BROWSER:
        from js import Blob, URL, document  # type: ignore[import-not-found]
        from pyodide.ffi import to_js  # type: ignore[import-not-found]
        link = document.createElement("a")
        kind = "text/x-c++src" if track.name == bench_challenge.CPP_TRACK else "text/x-python"
        link.href = URL.createObjectURL(Blob.new(to_js([text]), to_js({"type": kind})))
        link.download = name
        link.click()
        YOUR_TURN.note = f"{name}: in your browser's downloads."
    else:
        folder = Path.home() / "Downloads"
        target = (folder if folder.is_dir() else Path.home()) / name
        target.write_text(text, encoding="utf-8")
        YOUR_TURN.note = f"Saved to {target}"
    YOUR_TURN.note_since = imgui.get_time()


def experimental_tag() -> None:
    """ "experimental", small, in orange, framed: after the GLSL script's button"""
    button_top, button_height = imgui.get_item_rect_min().y, imgui.get_item_rect_size().y
    imgui.same_line(0, em_size(0.3))
    push_font_at(None, em_size(0.8))
    imgui.set_cursor_screen_pos(ImVec2(imgui.get_cursor_screen_pos().x,
                                       button_top + (button_height - imgui.get_text_line_height()) / 2))
    imgui.text_colored(hex_color(VERDICT_COLORS["warn"]), "experimental")
    min_, max_ = imgui.get_item_rect_min() - ImVec2(em_size(0.2), 0), imgui.get_item_rect_max() + ImVec2(em_size(0.2), 0)
    imgui.get_window_draw_list().add_rect(min_, max_, imgui.get_color_u32(ImVec4(0.95, 0.65, 0.23, 0.5)),
                                          em_size(0.2))
    imgui.pop_font()


def is_touch_screen() -> bool:
    return bool(imgui.get_io().config_flags & imgui.ConfigFlags_.is_touch_screen)


def copy_button(track: Track, height: float) -> None:
    """On a touch screen, where the editor has no menu to copy"""
    if imgui.button(f"{icons_fontawesome_6.ICON_FA_COPY}##copy the code", ImVec2(height, height)):
        copy_code(track)


def copy_code(track: Track) -> None:
    """The selection, or else the whole code, to the clipboard. Its note says which"""
    if track.editor.any_cursor_has_selection():
        track.editor.copy()
        YOUR_TURN.note = "Copied the selection."
    else:
        imgui.set_clipboard_text(track.code())
        YOUR_TURN.note = "Copied all the code."
    YOUR_TURN.note_since = imgui.get_time()


def start_from(track: Track, wide: bool) -> None:
    """ "Start from", and the official versions the track can start from"""
    imgui.begin_group()
    imgui.align_text_to_frame_padding()
    imgui.text_disabled("Start from" if wide else "From")
    imgui.same_line()
    imgui.set_next_item_width(em_size(8 if wide else 6.5))
    if imgui.begin_combo("##start from", START_NAMES[STRATEGIES[track.strategy()].section]):
        for k, i in enumerate(track.starts):
            if imgui.selectable(START_NAMES[STRATEGIES[i].section], k == track.start)[0] and k != track.start:
                ask_first(f"Start from the official {AGAINST_NAMES[STRATEGIES[i].section]}? Your code here will "
                          "be replaced.", functools.partial(load_official, track, k), track)
        imgui.end_combo()
    imgui.end_group()


def editor_bar(track: Track, wide: bool) -> None:
    """Start from, Reset, Download as a script, and the code's size. On a phone, shorter: icons. Each part of the
    flow is a group: the flow measures an item's last widget"""
    height = thumb_height()
    with imgui_kit.flow("editor bar"):
        if track.name != bench_challenge.CPP_TRACK:  # C++ starts from one version: its rows name it
            imgui_kit.flow_next()
            start_from(track, wide)
        imgui_kit.flow_next()
        reset = f"{icons_fontawesome_6.ICON_FA_ROTATE_LEFT}" + ("  Reset" if wide else "")
        if imgui.button(f"{reset}###reset", ImVec2(0, height)):
            ask_first("Reset to the official code? Your changes will be lost.",
                      lambda: load_official(track, track.start), track)
        imgui.set_item_tooltip("Back to the official code")
        imgui_kit.flow_next()
        imgui.begin_group()
        file_kind = "a C++ file" if track.name == bench_challenge.CPP_TRACK else "a script"
        download = f"{icons_fontawesome_6.ICON_FA_DOWNLOAD}" + (f"  Download as {file_kind}" if wide else "")
        if imgui.button(f"{download}###download", ImVec2(0, height)):
            download_script(track)
        imgui.set_item_tooltip(f"{bench_challenge.SCRIPTS[track.name]}: your code, its check and its timing, to run "
                               "on your machine")
        if track.name == bench_challenge.GLSL_TRACK:
            experimental_tag()
        imgui.end_group()
        if track.name == bench_challenge.CPP_TRACK:
            imgui_kit.flow_next()
            explorer_button(track, wide, height)
        imgui_kit.flow_next()
        count = len(track.checkpoints)
        checkpoints_button(track, f"Checkpoints ({count})" if wide else str(count), height)
        if is_touch_screen():
            imgui_kit.flow_next()
            copy_button(track, height)
        imgui_kit.flow_next()
        imgui.begin_group()
        code_size_stepper(height)
        imgui.end_group()
        if not wide:
            imgui_kit.flow_next()
            if imgui.button(f"{icons_fontawesome_6.ICON_FA_UP_RIGHT_AND_DOWN_LEFT_FROM_CENTER}  Full screen",
                            ImVec2(0, height)):
                open_full_screen()
    if YOUR_TURN.note and imgui.get_time() - YOUR_TURN.note_since < NOTE_SECONDS:
        push_font_at(None, em_size(0.85))
        imgui.text_disabled(YOUR_TURN.note)
        imgui.pop_font()


def code_editor(track: Track, height: float) -> None:
    """The visitor's code, editable, in the Code view's editor. Read only while it runs"""
    running = track.run is not None and not track.run.outcome.done
    track.editor.set_read_only_enabled(running)
    code_font = rich_md.get_code_font()
    imgui.push_font(code_font.font, code_font.size * CODE_SIZES[CODE_SIZE.index])
    track.editor.render(f"##your code {track.name}", ImVec2(0, height))
    imgui.pop_font()
    follow_edits(track)


def run_label(track: Track, short: bool = False) -> str:
    """Run's label: "Run and check" ("Run" when short), or its progress while it runs"""
    run = track.run
    if run is None or run.outcome.done:
        return f"{icons_fontawesome_6.ICON_FA_PLAY}  {'Run' if short else 'Run and check'}"
    if track.official_runs:
        total = len(track.starts) + 1  # the official versions, then the visitor's
        return f"Timing the official rows: {total - len(track.official_runs)} / {total}"
    if isinstance(run, bench_challenge_cpp.CppRun) and run.phase == bench_challenge_cpp.COMPILING:
        if run.downloading is not None:
            done, total = run.downloading
            return f"Downloading... {done / total if total else 0.0:.0%}"
        return "Compiling..."
    return f"Running: {run.progress:.0%}"


def run_width(label: str, min_em: float) -> float:
    return max(em_size(min_em), imgui.calc_text_size(label).x + 2 * imgui.get_style().frame_padding.x)


def run_button(track: Track, label: str, width: float) -> None:
    """Run (disabled while it runs, or while the page waits), with a bar of its progress at its bottom"""
    run = track.run
    running = run is not None and not run.outcome.done
    imgui.begin_disabled(bool(can_run()) or running)
    if accent_button(f"{label}###run", ImVec2(width, thumb_height())):
        run_track(track)
    if running:
        assert run is not None
        top_left, bottom_right = imgui.get_item_rect_min(), imgui.get_item_rect_max()
        imgui.get_window_draw_list().add_rect_filled(
            ImVec2(top_left.x, bottom_right.y - em_size(0.2)),
            ImVec2(top_left.x + run.progress * (bottom_right.x - top_left.x), bottom_right.y),
            imgui.get_color_u32(ImVec4(1, 1, 1, 0.7)))
    imgui.end_disabled()


def run_bar(track: Track, wide: bool) -> None:
    """Run and check (its progress while it runs), and where the code is kept. On a phone, Post beside it"""
    height = thumb_height()
    waits_for = can_run()
    label = run_label(track)
    run_button(track, label, run_width(label, RUN_EM))
    can_post = not wide and both_verified(track)
    note = waits_for or (("Saved in this browser" if IN_BROWSER else "Saved in the app's settings") if wide else "")
    compiler_line = f"The first run downloads a C++ compiler ({CPP_DOWNLOAD_MB:g} MB), once."
    under_run = compiler_download_ahead(track) and (not wide or bool(waits_for))  # beside it, it would wrap
    if compiler_download_ahead(track) and not under_run:
        note = compiler_line
    if note:
        imgui.same_line()
        imgui.align_text_to_frame_padding()
        push_font_at(None, em_size(0.85))
        dimmed_text(note)
        imgui.pop_font()
    elif can_post:
        imgui.same_line()
        if imgui.button("Post", ImVec2(0, height)):
            open_your_turn_card("post")
    if under_run:
        push_font_at(None, em_size(0.85))
        dimmed_text(compiler_line)
        imgui.pop_font()


def compiler_download_ahead(track: Track) -> bool:
    """The C++ track, in a browser, before the compiler is in the browser's cache, and while no run goes on"""
    if track.name != bench_challenge.CPP_TRACK or not IN_BROWSER:
        return False
    if track.run is not None and not track.run.outcome.done:
        return False
    import bench_cpp_web
    return bool(bench_runs.load_pref(CPP_COMPILER_PREF) != bench_cpp_web.COMPILER_URL)


def set_clang_hints(track: Track, shown: bool) -> None:
    """The box "Show what clang vectorized" checked or not: the margin's marks follow it (only while the code is the
    one that ran), and its list opens when just checked"""
    YOUR_TURN.clang_hints = shown
    bench_runs.save_pref(CLANG_HINTS_PREF, "1" if shown else "0")
    if shown:
        YOUR_TURN.clang_hints_open = True
        bench_runs.save_pref(CLANG_HINTS_OPEN_PREF, "1")
        if track.remarks and track.code() == track.ran_code:
            mark_remarks(track)
    elif track.remarks:
        track.editor.clear_markers()  # a run with remarks compiled: no error markers


def clang_entries(track: Track) -> list[tuple[str, str]]:
    """The list's lines, each with its kind: "ok", "warn", or "often" (under a sequential loop's refusal)"""
    entries = []
    for remark in track.remarks:
        entries.append((bench_challenge_cpp.remark_line(remark), "ok" if remark.vectorized else "warn"))
        if bench_challenge_cpp.often_expected(remark):
            entries.append((bench_challenge_cpp.OFTEN_EXPECTED, "often"))
    return entries


def clang_list_shown(track: Track) -> bool:
    return track.name == bench_challenge.CPP_TRACK and YOUR_TURN.clang_hints and YOUR_TURN.clang_hints_open \
        and bool(track.remarks)


def clang_list_height(track: Track) -> float:
    """The list's room at the current width: its wrapped lines and clang's own words' fold, CLANG_HINTS_LINES at most"""
    style = imgui.get_style()
    wrap = imgui.get_content_region_avail().x - 2 * style.window_padding.x - style.scrollbar_size
    lines = sum(imgui.calc_text_size(text, False, wrap - (em_size(1) if kind == "often" else 0)).y
                + style.item_spacing.y for text, kind in clang_entries(track))
    lines += imgui.get_frame_height()  # clang's own words, folded
    return min(lines, CLANG_HINTS_LINES * imgui.get_text_line_height_with_spacing()) + 2 * style.window_padding.y


def clang_hints_height(track: Track) -> float:
    """The room that clang_hints() takes"""
    if track.name != bench_challenge.CPP_TRACK or not clang_reports():
        return 0.0
    head = imgui.get_frame_height() + imgui.get_style().item_spacing.y
    return head + (clang_list_height(track) + imgui.get_style().item_spacing.y if clang_list_shown(track) else 0.0)


def clang_hints(track: Track, wide: bool) -> None:
    """Under Run, on the C++ track: the box "Show what clang vectorized (advanced)", unchecked at first. Checked, the
    same line gives clang's summary, which folds the list of its remarks: each loop's line, in plain words. None
    with another compiler (gcc, MSVC)"""
    if track.name != bench_challenge.CPP_TRACK or not clang_reports():
        return
    checked = YOUR_TURN.clang_hints
    label = CLANG_HINTS_SHORT_LABEL if checked and not wide else CLANG_HINTS_LABEL
    with imgui_kit.flow("clang hints"):
        imgui_kit.flow_next()
        changed, checked = imgui.checkbox(f"{label}###clang hints", checked)
        if changed:
            set_clang_hints(track, checked)
        note = ""
        if not checked:
            note = "· off: no marks in the margin" if track.remarks_run is not None and wide else ""
        elif track.remarks_run is None:
            note = "· at your next Run"
        elif not track.remarks:
            note = "· clang reported no loop"
        imgui_kit.flow_next()
        if note:
            imgui.align_text_to_frame_padding()
            dimmed_text(note)
        elif checked:
            is_open = YOUR_TURN.clang_hints_open
            arrow = icons_fontawesome_6.ICON_FA_CHEVRON_DOWN if is_open else icons_fontawesome_6.ICON_FA_CHEVRON_RIGHT
            imgui.push_style_color(imgui.Col_.button, ImVec4(0, 0, 0, 0))
            summary = bench_challenge_cpp.remarks_summary(track.remarks)
            if imgui.button(f"{arrow}  {summary}###clang's list", ImVec2(0, imgui.get_frame_height())):
                YOUR_TURN.clang_hints_open = not is_open
                bench_runs.save_pref(CLANG_HINTS_OPEN_PREF, "1" if YOUR_TURN.clang_hints_open else "0")
            imgui.pop_style_color()
    if clang_list_shown(track):
        clang_list(track)


def clang_list(track: Track) -> None:
    """Clang's remarks, a line each, in green or orange; "often expected" under a sequential loop's refusal; then
    clang's own words under a fold. Its own scroll past CLANG_HINTS_LINES"""
    height = clang_list_height(track)
    imgui.push_style_color(imgui.Col_.child_bg, imgui.get_style_color_vec4(imgui.Col_.frame_bg))
    imgui.begin_child("clang's list", ImVec2(0, height), imgui.ChildFlags_.always_use_window_padding)
    imgui.pop_style_color()
    imgui.push_text_wrap_pos(0.0)
    for text, kind in clang_entries(track):
        if kind == "often":
            imgui.indent(em_size(1))
            dimmed_text(text)
            imgui.unindent(em_size(1))
        else:
            imgui.push_style_color(imgui.Col_.text, hex_color(VERDICT_COLORS[kind]))
            imgui.text_wrapped(text)
            imgui.pop_style_color()
    imgui.pop_text_wrap_pos()
    words = [f"Line {remark.line}: {word}" for remark in track.remarks for word in remark.words]
    if imgui.tree_node(f"clang's own words ({len(words)} lines)###clang's words"):
        imgui.text_unformatted("\n".join(words))
        imgui.tree_pop()
    imgui.end_child()


def printed_lines(track: Track) -> int:
    """How many lines the visitor's Python or C++ printed in the first check of its last run (0: none, or the GLSL
    track)"""
    run = track.run
    return run.output.printed() if isinstance(run, (bench_challenge.PythonRun, bench_challenge_cpp.CppRun)) else 0


@dataclass
class OutputParts:
    """The Output panel: its header, then the prints or the compiler's messages (lines that scroll sideways)"""
    header: str
    text: str


def shown_output(track: Track) -> OutputParts | None:
    """The Output panel: what the code printed in its first check, or the C++ compiler's messages when it did not
    compile. None: no panel"""
    run = track.run
    if isinstance(run, bench_challenge_cpp.CppRun) and run.outcome.done and run.phase == bench_challenge_cpp.COMPILING:
        compiler = "clang" if IN_BROWSER else "the compiler"
        return OutputParts(f"{compiler}'s messages", run.compile_log.rstrip()) if run.compile_log.strip() else None
    count = printed_lines(track)
    prints = ""
    if count and run is not None:
        assert isinstance(run, (bench_challenge.PythonRun, bench_challenge_cpp.CppRun))
        shown = min(count, bench_challenge.OUTPUT_MAX_LINES)
        lines = f"{count_text(count)} lines" if shown == count else f"{shown} of {count_text(count)} lines"
        prints = f"{lines}, the first check"
    if not prints or run is None:
        return None
    return OutputParts(prints, run.output.text())  # type: ignore[union-attr]


def output_panel_height(track: Track, folded: bool) -> float:
    """The room that output_panel() takes"""
    if shown_output(track) is None:
        return 0.0
    header = imgui.get_frame_height() + imgui.get_style().item_spacing.y
    if folded or not YOUR_TURN.output_open:
        return header
    return header + output_body_height(track) + imgui.get_style().item_spacing.y


def output_body_height(track: Track) -> float:
    """OUTPUT_LINES whole lines of the output, and its horizontal scroll bar when a line is wider than the panel"""
    output = shown_output(track)
    assert output is not None
    code_font = rich_md.get_code_font()
    imgui.push_font(code_font.font, code_font.size * OUTPUT_FONT)
    line_height, text_width = imgui.get_font_size(), imgui.calc_text_size(output.text).x  # lines with no gap
    imgui.pop_font()
    style = imgui.get_style()
    too_wide = text_width > imgui.get_content_region_avail().x - 2 * style.window_padding.x - style.scrollbar_size
    return OUTPUT_LINES * line_height + (style.scrollbar_size if too_wide else 0.0)


def output_panel(track: Track, folded: bool = False) -> None:
    """What the visitor's code printed in the first check of the last run (or the C++ compiler's messages), under Run:
    its fold, its header, a copy button, then the lines (their own scroll). After a run, the last lines in view, and
    the panel's bottom in the page's view. Nothing when nothing printed.
    folded: closed whatever the visitor chose (the full screen, while the keyboard shows)."""
    output = shown_output(track)
    run = track.run
    if output is None or run is None:
        return
    header, text = output.header, output.text
    is_open = YOUR_TURN.output_open and not folded
    arrow = icons_fontawesome_6.ICON_FA_CHEVRON_DOWN if is_open else icons_fontawesome_6.ICON_FA_CHEVRON_RIGHT
    imgui.push_style_color(imgui.Col_.button, ImVec4(0, 0, 0, 0))
    if imgui.button(f"{arrow}  Output · {header}###output", ImVec2(0, imgui.get_frame_height())):
        YOUR_TURN.output_open = not YOUR_TURN.output_open
    imgui.pop_style_color()
    imgui.same_line()
    if imgui.small_button(f"{icons_fontawesome_6.ICON_FA_COPY}##copy the output"):
        imgui.set_clipboard_text(text)
        YOUR_TURN.output_copied_at = imgui.get_time()
    imgui.set_item_tooltip("Copy the output")
    if imgui.get_time() - YOUR_TURN.output_copied_at < NOTE_SECONDS:
        imgui.same_line()
        imgui.text_disabled("Copied")
    if not is_open:
        return
    code_font = rich_md.get_code_font()
    imgui.push_style_color(imgui.Col_.child_bg, imgui.get_style_color_vec4(imgui.Col_.frame_bg))
    # No padding above and below: the lines scroll into it, and a half line would show there
    imgui.push_style_var(imgui.StyleVar_.window_padding, ImVec2(imgui.get_style().window_padding.x, 0))
    imgui.begin_child("output", ImVec2(0, output_body_height(track)), imgui.ChildFlags_.always_use_window_padding,
                      imgui.WindowFlags_.horizontal_scrollbar)
    imgui.pop_style_var()
    imgui.pop_style_color()
    imgui.push_font(code_font.font, code_font.size * OUTPUT_FONT)
    imgui.text_unformatted(output.text)
    imgui.pop_font()
    shown = (run, run.outcome.done)
    scrolls_to_the_end = shown != YOUR_TURN.output_shown  # a new output, or its run just ended
    if scrolls_to_the_end:
        YOUR_TURN.output_shown = shown
        # Prints: their end, clamped at the next frame, once the panel knows its height and scroll bar. A compiler's
        # messages: their top, where the first one is
        imgui.set_scroll_y(1e9 if printed_lines(track) else 0.0)
    imgui.end_child()
    if scrolls_to_the_end:  # the page too, on a phone: the panel's bottom in view, not cut
        imgui.set_scroll_here_y(1.0)


# ---- The view
def your_turn_head(wide: bool) -> None:
    """The title, the one line and More info, and the switch between the tracks"""
    push_font_at(None, em_size(TITLE_FONT if wide else NARROW_TITLE_FONT))
    imgui.text_wrapped(YOUR_TURN_TITLE)
    imgui.pop_font()
    with imgui_kit.flow("your turn line"):
        imgui_kit.flow_next()
        imgui.align_text_to_frame_padding()
        imgui.push_text_wrap_pos(0.0 if wide else imgui.get_cursor_pos_x() + imgui.get_content_region_avail().x)
        dimmed_text(YOUR_TURN_LINE)
        imgui.pop_text_wrap_pos()
        imgui_kit.flow_next()
        if imgui.button(f"{icons_fontawesome_6.ICON_FA_CIRCLE_INFO}  More info", ImVec2(0, thumb_height())):
            open_your_turn_card("intro")
    labels = TRACK_SWITCH[0 if wide else 1]
    changed, shown = accent_switch("##track", YOUR_TURN.shown, labels)
    running_elsewhere = [k for k, track in enumerate(YOUR_TURN.tracks)
                         if k != YOUR_TURN.shown and track.run is not None and not track.run.outcome.done]
    for k in running_elsewhere:
        running_dot(k, labels)
    if changed:
        YOUR_TURN.shown = shown


def running_dot(k: int, labels: list[str]) -> None:
    """A small gold dot after a tab's label, inside its padding: its track's run goes on while another track shows.
    The switch's segments are equal, their labels centered: the dot never covers a label, nor widens its tab"""
    top_left, bottom_right = imgui.get_item_rect_min(), imgui.get_item_rect_max()
    segment = (bottom_right.x - top_left.x) / len(labels)
    radius = CPP_DOT_SHARE * imgui.get_font_size() / 2
    label_right = top_left.x + (k + 0.5) * segment + imgui.calc_text_size(labels[k]).x / 2
    x = min(label_right + 1.5 * radius + radius, top_left.x + (k + 1) * segment - radius - em_size(0.15))
    center = ImVec2(x, (top_left.y + bottom_right.y) / 2)
    imgui.get_window_draw_list().add_circle_filled(center, radius, imgui.get_color_u32(hex_color(GOLD)), 16)


def your_turn(wide: bool) -> None:
    """Your turn: the visitor's version of a strategy against the official ones. On a wide window, the editor at the
    left, the rows and the verdict at the right. On a phone: the rows and the verdict, then the editor and Run; the
    place scrolls below them, to the best and the links."""
    start_your_turn()
    track = YOUR_TURN.track()
    if not wide and not YOUR_TURN.phone_code_size_set:
        YOUR_TURN.phone_code_size_set = True
        if CODE_SIZE.index == len(CODE_SIZES) - 1:  # the default: not chosen by the visitor
            CODE_SIZE.index = CODE_SIZES.index(PHONE_CODE_SIZE)
    if wide:
        your_turn_head(wide)
        room = imgui.get_content_region_avail()
        editor_width = room.x * 1.25 / 2.25
        imgui.begin_child("your editor", ImVec2(editor_width, room.y))
        editor_bar(track, wide)
        style = imgui.get_style()
        code_editor(track, imgui.get_content_region_avail().y - thumb_height() - style.item_spacing.y
                    - clang_hints_height(track) - output_panel_height(track, folded=False))
        run_bar(track, wide)
        clang_hints(track, wide)
        output_panel(track)
        imgui.end_child()
        imgui.same_line(0, em_size(1))
        with scrolling_area_keeping_its_width("your results", ImVec2(0, room.y)):
            width = math.floor(imgui.get_content_region_avail().x) - 1
            picture_heads(track, wide, width)
            track_rows(track, width, wide, yours_only=False)
            imgui.spacing()
            verdict(track, wide, width)
            imgui.spacing()
            best_line(track)
            imgui.spacing()
            reading_links(track)
    else:
        place_height = imgui.get_content_region_avail().y
        with scrolling_area_keeping_its_width("your turn", ImVec2(0, 0)):
            your_turn_head(wide)
            width = math.floor(imgui.get_content_region_avail().x) - 1
            yours_only = track.run is not None and place_height < em_size(YOURS_ONLY_BELOW_EM)
            picture_heads(track, wide, width)
            track_rows(track, width, wide, yours_only)
            verdict(track, wide, width)
            editor_bar(track, wide)
            lines_height = imgui.get_text_line_height_with_spacing() * CODE_SIZES[CODE_SIZE.index]
            rest = place_height - imgui.get_cursor_pos_y() - thumb_height() - 2 * imgui.get_style().item_spacing.y
            code_editor(track, max(rest, EDITOR_LINES_ON_PHONE * lines_height))
            run_bar(track, wide)
            clang_hints(track, wide)
            output_panel(track)
            imgui.spacing()
            best_line(track)
            reading_links(track)
    your_turn_card(wide)


# ---- On a phone, the editor in full screen
def open_full_screen() -> None:
    """The editor covers the page: an entry in the history, which Back pops to close it. No focus moves: the keyboard
    opens at a tap into the code, once the layout is still."""
    YOUR_TURN.full_screen = True
    NAV.card_opened()


def close_full_screen(from_history: bool = False) -> None:
    """Back to the page, scrolled where it was: the rows and the verdict show the last run"""
    if YOUR_TURN.full_screen and not from_history:
        NAV.card_closed()
    YOUR_TURN.full_screen = False


def keyboard_height() -> float:
    """The height that the phone's keyboard hides at the screen's bottom, once it stopped moving: the editor resizes
    after the keyboard opened, not while it opens"""
    if not hasattr(imgui_touch, "get_keyboard_insets"):  # an older imgui_bundle
        return 0.0
    latest, now = imgui_touch.get_keyboard_insets().bottom, imgui.get_time()
    if latest != YOUR_TURN.keyboard_latest:
        YOUR_TURN.keyboard_latest, YOUR_TURN.keyboard_changed_at = latest, now
    if latest != YOUR_TURN.keyboard_settled:
        if now - YOUR_TURN.keyboard_changed_at >= KEYBOARD_SETTLE_SECONDS:
            YOUR_TURN.keyboard_settled = latest
        hello_imgui.request_refresh()  # a frame comes when it settles, even on an idle page
    return YOUR_TURN.keyboard_settled


def full_screen_verdict(track: Track) -> tuple[str, str, str]:
    """The last run's verdict, in one line: its mark, its color's kind, its text. For a few seconds after a copy, its
    note instead"""
    if YOUR_TURN.note and imgui.get_time() - YOUR_TURN.note_since < NOTE_SECONDS:
        return PASSED_MARK, "ok", YOUR_TURN.note
    run = track.run
    runs = last_runs(track)
    if run is None or not runs:
        return "", "", "Not run yet."
    if not run.outcome.done or track.pictures_left:
        compiling = isinstance(run, bench_challenge_cpp.CppRun) and run.phase == bench_challenge_cpp.COMPILING
        return "", "", run_label(track) if compiling else "Running..."  # "Downloading... 35%", "Compiling..."
    for picture, one in runs.items():
        failure = one.outcome.failure
        if failure is not None:
            is_error = failure.kind == bench_challenge.ERROR
            at_line = f", line {failure.line}" if failure.line else ""
            return (FAILED_MARK, "bad", f"{failure.title}{at_line}") if is_error else \
                (STOP_MARK, "warn", failure.title)
        if one.outcome.failed_check is not None:
            return FAILED_MARK, "bad", f"{PICTURE_NAMES[picture][:1].upper()}{PICTURE_NAMES[picture][1:]}: not the " \
                "same picture"
    if not both_verified(track):
        return "", "", ""
    # In one line on a phone
    figures = " \u00b7 ".join(f"{HEAD_LABELS[picture].lower()} {bench_challenge.score_text(score)}"
                              for picture in bench_challenge.PICTURES if (score := track_score(track, picture)))
    return PASSED_MARK, "ok", figures


def full_screen_editor(height: float) -> None:
    """The editor over the whole page: a bar with ✕, the track and its picture, and Run; the last verdict in one line,
    whose tap returns to the page; the code; the output, folded while the keyboard shows. Only the code scrolls."""
    track = YOUR_TURN.track()
    style = imgui.get_style()
    keyboard_bottom = keyboard_height()
    keyboard_shows = keyboard_bottom > 0
    imgui.begin_child("full screen editor", ImVec2(0, height), imgui.ChildFlags_.none,
                      imgui.WindowFlags_.no_scrollbar | imgui.WindowFlags_.no_scroll_with_mouse)
    bar_top, bar_height = imgui.get_cursor_screen_pos().y, thumb_height()
    run_x_max = imgui.get_cursor_screen_pos().x + imgui.get_content_region_avail().x  # Run's right edge
    if imgui.button(f"{icons_fontawesome_6.ICON_FA_XMARK}##close the full screen", ImVec2(bar_height, bar_height)):
        close_full_screen()
    label = run_label(track, short=True)  # the room goes to the track and its picture
    width = run_width(label, FULL_SCREEN_RUN_EM)
    title_x = imgui.get_item_rect_max().x + style.item_spacing.x
    run_x = run_x_max - width
    copy_x = run_x - style.item_spacing.x - bar_height if is_touch_screen() else run_x  # Copy, left of Run
    checkpoints_label = str(len(track.checkpoints))
    checkpoints_width = (imgui.calc_text_size(f"{icons_fontawesome_6.ICON_FA_CLOCK_ROTATE_LEFT}  {checkpoints_label}").x
                         + 2 * style.frame_padding.x)
    checkpoints_x = copy_x - style.item_spacing.x - checkpoints_width  # the checkpoints, left of Copy
    title = f"{TRACK_LANGUAGES[track.name]} · both pictures"
    imgui.set_cursor_screen_pos(ImVec2(title_x, bar_top + (bar_height - imgui.get_text_line_height()) / 2))
    imgui.push_clip_rect(ImVec2(title_x, bar_top), ImVec2(checkpoints_x - style.item_spacing.x, bar_top + bar_height),
                         True)
    imgui.text(title)
    imgui.pop_clip_rect()
    imgui.set_cursor_screen_pos(ImVec2(checkpoints_x, bar_top))
    checkpoints_button(track, checkpoints_label, bar_height)
    if copy_x < run_x:
        imgui.set_cursor_screen_pos(ImVec2(copy_x, bar_top))
        copy_button(track, bar_height)
    imgui.set_cursor_screen_pos(ImVec2(run_x, bar_top))
    run_button(track, label, width)
    verdict_line(track)
    output_height = output_panel_height(track, folded=keyboard_shows)
    visible_bottom = imgui.get_io().display_size.y - keyboard_bottom
    code_editor(track, max(visible_bottom - imgui.get_cursor_screen_pos().y - output_height - style.window_padding.y,
                           EDITOR_LINES_ON_PHONE * imgui.get_text_line_height_with_spacing()))
    output_panel(track, folded=keyboard_shows)
    imgui.end_child()


def verdict_line(track: Track) -> None:
    """The verdict in one line, cut at the window's edge: a tap on it returns to the page, where the rows show"""
    mark, kind, text = full_screen_verdict(track)
    top_left = imgui.get_cursor_screen_pos()
    line_height = imgui.get_frame_height()
    if imgui.invisible_button("##the verdict", ImVec2(imgui.get_content_region_avail().x, line_height)):
        close_full_screen()
    bottom_right, draw_list = imgui.get_item_rect_max(), imgui.get_window_draw_list()
    if imgui.is_item_hovered():
        draw_list.add_rect_filled(top_left, bottom_right, imgui.get_color_u32(imgui.Col_.frame_bg))
    text_y = top_left.y + (line_height - imgui.get_text_line_height()) / 2
    x = top_left.x + imgui.get_style().frame_padding.x
    draw_list.push_clip_rect(top_left, bottom_right, True)
    if mark:
        draw_list.add_text(ImVec2(x, text_y), imgui.get_color_u32(hex_color(VERDICT_COLORS[kind])), mark)
        x += imgui.calc_text_size(mark).x + imgui.get_style().item_spacing.x
    color = imgui.get_style_color_vec4(imgui.Col_.text if mark else imgui.Col_.text_disabled)
    draw_list.add_text(ImVec2(x, text_y), imgui.get_color_u32(color), text)
    draw_list.pop_clip_rect()


# ---- The cards over the place: the intro, Post my result, the differences, a confirm
def open_your_turn_card(card: str) -> None:
    YOUR_TURN.card, YOUR_TURN.card_since = card, imgui.get_time()
    if card == "intro":
        bench_runs.save_pref(INTRO_SEEN_PREF, "1")
    NAV.card_opened()


def close_your_turn_card(from_history: bool = False) -> None:
    if YOUR_TURN.card is not None and not from_history:
        NAV.card_closed()
    YOUR_TURN.card = None


def card_header(title_text: str) -> None:
    """A card's title, and its × at the right"""
    cross_x = imgui.get_window_width() - imgui.get_style().window_padding.x - imgui.get_frame_height()
    top = imgui.get_cursor_pos_y()
    push_font_at(None, em_size(PAGE_NAME_FONT))
    imgui.push_text_wrap_pos(cross_x - imgui.get_style().item_spacing.x)
    imgui.text_wrapped(title_text)
    imgui.pop_text_wrap_pos()
    imgui.pop_font()
    under = imgui.get_cursor_pos_y()
    imgui.set_cursor_pos(ImVec2(cross_x, top))
    if imgui.button(f"{icons_fontawesome_6.ICON_FA_XMARK}##close the card", ImVec2(imgui.get_frame_height(), 0)):
        close_your_turn_card()
    imgui.set_cursor_pos_y(max(under, top + imgui.get_frame_height()) + imgui.get_style().item_spacing.y)
    imgui.separator()


def card_body(height: float, content: Callable[[], None]) -> None:
    """A card's text, scrolling in this height, with a fade at its bottom while more is below"""
    with scrolling_area_keeping_its_width("card text", ImVec2(0, height)):
        content()
        more_below = imgui.get_scroll_y() < imgui.get_scroll_max_y() - 1
        if more_below:
            top_left, size = imgui.get_window_pos(), imgui.get_window_size()
            ground_color = imgui.get_style_color_vec4(imgui.Col_.popup_bg)
            clear = imgui.get_color_u32(ImVec4(ground_color.x, ground_color.y, ground_color.z, 0.0))
            full = imgui.get_color_u32(ground_color)
            bottom = top_left.y + size.y
            imgui.get_window_draw_list().add_rect_filled_multi_color(
                ImVec2(top_left.x, bottom - CARD_FADE_PX), ImVec2(top_left.x + size.x - imgui.get_style().scrollbar_size,
                                                                  bottom), clear, clear, full, full)


def intro_text() -> None:
    rich_md.render(section_text("Your turn, the intro"))


def post_card_content(track: Track) -> tuple[str, str]:
    """The post's text and its title: "Whole set: 31.8x, Mini-brot: 5.02x - [Your idea in a few words]" """
    whole, mini = (track_score(track, picture) or 1.0 for picture in bench_challenge.PICTURES)
    title_text = bench_challenge.post_title(whole, mini)
    check = check_sentence(track)
    text = bench_challenge.post_text(track.name, post_rows(track), check[:1].lower() + check[1:],
                                     post_environment(track), track.ran_code)
    return text, title_text


def post_rows(track: Track) -> list[bench_challenge.PostRow]:
    """The post's Result rows: against the starting version, then the target (C++ tuned: only C++ has one)"""
    scores = [track_score(track, picture) or 1.0 for picture in bench_challenge.PICTURES]
    if track.name != bench_challenge.CPP_TRACK:
        return [bench_challenge.PostRow(f"Against {against_name(track, ran=True)} (start)", scores)]
    threads = cpp_threads(track)
    tuned_scores = []
    for picture in bench_challenge.PICTURES:
        run = last_runs(track).get(picture)
        tuned = cpp_official_times(track, run, picture)[1]
        yours = run.outcome.best if run is not None else None
        tuned_scores.append(tuned / yours if tuned and yours else 1.0)
    return [bench_challenge.PostRow(f"Against C++, {threads} thread{'s' if threads > 1 else ''} (start)", scores),
            bench_challenge.PostRow("Against C++ tuned (the target)", tuned_scores)]


def post_environment(track: Track) -> dict[str, str]:
    """The post's Environment table, its headers and their values. The computer is the visitor's to write: a browser
    does not tell it. Threads on the C++ track only, the GPU on the shader track only"""
    own_run()  # the machine, as the shared runs tell it
    in_browser = MACHINE.get("runs_in") == "browser"
    environment = {"Runs in": "browser" if in_browser else "desktop app"}
    if in_browser:
        environment["Browser"] = MACHINE.get("browser", "")
    else:
        environment["Python"] = MACHINE.get("python", "")
    environment["Computer"] = "<!-- yours -->"
    if track.name == bench_challenge.CPP_TRACK:
        environment["Threads"] = str(cpp_threads(track))
    if track.name == bench_challenge.GLSL_TRACK:
        environment["GPU (as the browser reports it)" if in_browser else "GPU"] = MACHINE.get("gpu", "")
    return environment


def post_card(track: Track, wide: bool) -> None:
    """Post my result: the post's preview, then Copy and open"""
    text, title_text = post_card_content(track)
    footer = YOUR_TURN.footer_heights.get("post", 2 * thumb_height() + 3 * imgui.get_text_line_height_with_spacing())
    code_font = rich_md.get_code_font()

    def preview() -> None:
        imgui.push_font(code_font.font, code_font.size * 0.85)
        imgui.text_wrapped(text)
        imgui.pop_font()
    card_body(max(em_size(6), imgui.get_content_region_avail().y - footer), preview)
    footer_top = imgui.get_cursor_pos_y()
    url, fits = bench_challenge.post_url(track.name, title_text, text)
    if IN_BROWSER and on_phone() and "/mandelbench" in str(js_location().pathname):
        # Through the page's go.html, which redirects there: a tap on GitHub's own address would open GitHub's app
        # (iOS), which drops a new discussion's text
        url = f"{js_location().origin}/mandelbench/go.html?to={urllib.parse.quote(url, safe='')}"
    imgui.push_text_wrap_pos(0.0)
    imgui.text_wrapped(OWN_WORDS)
    imgui.pop_text_wrap_pos()
    # Two buttons: a browser refuses a copy made once the discussion's tab has opened (Firefox: the click's activation
    # is spent; Chrome: the page lost the focus). The copy, then the tab, each from its own click
    copied = imgui.get_time() - YOUR_TURN.post_copied_at < NOTE_SECONDS and YOUR_TURN.post_copied == text
    with imgui_kit.flow("post buttons"):
        imgui_kit.flow_next()
        copy_label = f"{icons_fontawesome_6.ICON_FA_CHECK}  Copied" if copied else \
            f"{icons_fontawesome_6.ICON_FA_COPY}  Copy the post"
        copy_first = not fits and YOUR_TURN.post_copied != text  # the next step, in the accent
        if (accent_button if copy_first else imgui.button)(f"{copy_label}###copy the post", ImVec2(0, thumb_height())):
            imgui.set_clipboard_text(text)
            YOUR_TURN.post_copied, YOUR_TURN.post_copied_at = text, imgui.get_time()
        imgui_kit.flow_next()
        open_label = f"Open the discussion  {icons_fontawesome_6.ICON_FA_ARROW_UP_RIGHT_FROM_SQUARE}"
        clicked = (imgui.button if copy_first else accent_button)(f"{open_label}###open the discussion",
                                                                  ImVec2(0, thumb_height()))
        opened_by_page = imgui_touch.set_item_opens_url(url)
        imgui_kit.flow_next()
        cancelled = imgui.button("Cancel", ImVec2(0, thumb_height()))
    if clicked:
        if not opened_by_page:
            webbrowser.open(url)
        close_your_turn_card()
    if cancelled:
        close_your_turn_card()
    push_font_at(None, em_size(0.85))
    note = "GitHub opens with your post." if fits else \
        "Copy first, then open: GitHub opens with the title, and you paste the text."
    imgui.push_text_wrap_pos(0.0)
    dimmed_text(f"{note} Replace \"{bench_challenge.TITLE_PLACEHOLDER}\", and write where the comments ask. "
                "Nothing is sent by this page.")
    imgui.pop_text_wrap_pos()
    imgui.pop_font()
    YOUR_TURN.footer_heights["post"] = imgui.get_cursor_pos_y() - footer_top


def differences_card(track: Track) -> None:
    """The failed check's picture, large: the differing pixels in red. The wheel zooms"""
    if track.picture is None:
        return
    params = immvision.ImageParams()
    size = imgui.get_content_region_avail()
    params.image_display_size = (int(min(size.x, size.y * WIDTH / HEIGHT)), 0)
    params.show_options_button = False
    params.show_pixel_info = False
    params.show_image_info = False
    params.refresh_image = track.picture_changed
    immvision.image("##differences", track.picture, params)


# ---- Checkpoints: each Run keeps its code and its result; the card lists them, shows a diff, and restores one
def run_result(track: Track) -> tuple[str, str]:
    """A finished Run's result, for its checkpoint: its text and its kind ("1.8x · 2.3x", "line 29: expected ';'",
    "mini-brot: not the same (61%)")"""
    mode = ", 1 thread" if track.name == bench_challenge.CPP_TRACK and track.ran_one_thread else ""
    for picture, run in track.runs.items():
        failure, failed = run.outcome.failure, run.outcome.failed_check
        on = "" if picture == bench_challenge.WHOLE_SET else f" on {PICTURE_NAMES[picture]}"
        if failure is not None and failure.kind != bench_challenge.ERROR:
            return lowercase_first(failure.title) + on, bench_challenge.STOPPED_RESULT
        if failure is not None:
            text = failure.text if failure.text.startswith("Line") else \
                f"line {failure.line}: {failure.text}" if failure.line else failure.title
            return lowercase_first(text), bench_challenge.FAILED_RESULT
        if failed is not None:
            return (f"{PICTURE_NAMES[picture]}: not the same ({bench_challenge.share_text(failed.share)})",
                    bench_challenge.FAILED_RESULT)
    scores = [track_score(track, picture) for picture in track.runs]
    if not scores or not all(scores):
        return "not timed", bench_challenge.NOT_RUN
    return " \u00b7 ".join(bench_challenge.score_text(score) for score in scores if score) + mode, \
        bench_challenge.OK_RESULT


def lowercase_first(text: str) -> str:
    return text[:1].lower() + text[1:]


def keep_checkpoint(track: Track, code: str, result: str, kind: str) -> None:
    """A checkpoint, first in the list: the same code is kept once. The bests are never dropped"""
    best_codes = {best.code for bests in track.bests.values() for best in bests.values()}
    new = bench_challenge.Checkpoint(code, time.time(), result, kind)
    track.checkpoints = bench_challenge.add_checkpoint(track.checkpoints, new, best_codes)
    bench_challenge.save_checkpoints(track.name, track.checkpoints)


def is_best(track: Track, checkpoint: bench_challenge.Checkpoint) -> bool:
    return any(best.code.rstrip() == checkpoint.code.rstrip() for bests in track.bests.values()
               for best in bests.values())


def explorer_button(track: Track, wide: bool, height: float) -> None:
    """ "Compiler Explorer ↗": godbolt.org in a new tab, the code compiled for WebAssembly (as here) and x86-64. The
    code leaves the page only at this tap"""
    arrow = icons_fontawesome_6.ICON_FA_ARROW_UP_RIGHT_FROM_SQUARE
    clicked = imgui.button(f"{'Compiler Explorer' if wide else 'CE'}  {arrow}###compiler explorer", ImVec2(0, height))
    url = bench_challenge_cpp.compiler_explorer_url(track.code())
    opened_by_page = imgui_touch.set_item_opens_url(url)  # a touch screen: the browser opens it, from the tap
    imgui.set_item_tooltip("Compiler Explorer (godbolt.org): your code as WebAssembly, as here, and as x86-64")
    if clicked and not opened_by_page:
        webbrowser.open(url)


def checkpoints_button(track: Track, label: str, height: float) -> None:
    """ "⟲ Checkpoints (6)", in the editor's bar and in the full screen's: opens the list"""
    icon = icons_fontawesome_6.ICON_FA_CLOCK_ROTATE_LEFT
    if imgui.button(f"{icon}  {label}###checkpoints", ImVec2(0, height)):
        YOUR_TURN.checkpoint_picked = None
        open_your_turn_card("checkpoints")
    imgui.set_item_tooltip("Each Run keeps its code and its result: go back to one")


CHECKPOINT_MARKS = {bench_challenge.OK_RESULT: PASSED_MARK, bench_challenge.FAILED_RESULT: FAILED_MARK,
                    bench_challenge.STOPPED_RESULT: STOP_MARK, bench_challenge.NOT_RUN: "·"}


def checkpoints_card(track: Track) -> None:
    """The track's checkpoints, the newest first: their time, their result, the lines changed from the one before. A
    tap shows the diff against the code now, with Restore (the code now becomes a checkpoint first) and ★ Keep it (a
    starred one can get a name)"""
    checkpoints = track.checkpoints
    push_font_at(None, em_size(0.85))
    dimmed_text(f"A run, a checkpoint · {len(checkpoints)} of {bench_challenge.CHECKPOINTS_MAX}")
    imgui.pop_font()
    picked = YOUR_TURN.checkpoint_picked
    if picked is not None and picked >= len(checkpoints):
        picked = YOUR_TURN.checkpoint_picked = None
    footer = YOUR_TURN.footer_heights.get("checkpoints", 0.0) if picked is not None else 0.0

    def content() -> None:
        if not checkpoints:
            imgui.text_wrapped("No checkpoint yet: each Run keeps the code it ran, with its result.")
        for k, checkpoint in enumerate(checkpoints):
            checkpoint_row(track, k, checkpoint)
        if picked is not None:
            imgui.spacing()
            checkpoint_diff(track, checkpoints[picked])
    card_body(imgui.get_content_region_avail().y - footer, content)
    if picked is None:
        return
    footer_top = imgui.get_cursor_pos_y()
    imgui.separator()
    checkpoint_actions(track, checkpoints[picked])
    YOUR_TURN.footer_heights["checkpoints"] = imgui.get_cursor_pos_y() - footer_top


def checkpoint_row(track: Track, k: int, checkpoint: bench_challenge.Checkpoint) -> None:
    """A checkpoint in the list: a tap picks it"""
    height = imgui.get_frame_height() * 1.2
    top_left, width = imgui.get_cursor_screen_pos(), imgui.get_content_region_avail().x
    if imgui.selectable(f"##checkpoint {k}", YOUR_TURN.checkpoint_picked == k, 0, ImVec2(width, height))[0]:
        YOUR_TURN.checkpoint_picked = None if YOUR_TURN.checkpoint_picked == k else k
    draw, pad = imgui.get_window_draw_list(), imgui.get_style().frame_padding.x
    y = top_left.y + (height - imgui.get_font_size()) / 2
    faint, ink = imgui.get_color_u32(imgui.Col_.text_disabled), imgui.get_color_u32(imgui.Col_.text)
    x = top_left.x + pad
    when = checkpoint.when_text()
    draw.add_text(ImVec2(x, y), faint, when)
    x += max(imgui.calc_text_size(when).x, imgui.calc_text_size("00:00").x) + 2 * pad
    color_name = checkpoint.kind if checkpoint.kind in VERDICT_COLORS else None
    mark = CHECKPOINT_MARKS.get(checkpoint.kind, "·")
    draw.add_text(ImVec2(x, y), imgui.get_color_u32(hex_color(VERDICT_COLORS[color_name])) if color_name else faint,
                  mark)
    x += imgui.calc_text_size(mark).x + pad
    later = checkpoints_before(track, k)
    added, removed = bench_challenge.changed_lines(later.code, checkpoint.code) if later else (0, 0)
    changes = " ".join(text for text in (f"+{added}" if added else "", f"\u2212{removed}" if removed else "") if text)
    right = top_left.x + width - pad - imgui.calc_text_size(changes).x
    star = f"{icons_fontawesome_6.ICON_FA_STAR} {checkpoint.name}".rstrip() if checkpoint.starred else ""
    tag = " ".join(text for text in (star, "best" if is_best(track, checkpoint) else "") if text)
    # The result first: the tag takes what is left
    result = fitting(checkpoint.result if checkpoint.kind != bench_challenge.NOT_RUN else "not run", right - x - pad)
    draw.add_text(ImVec2(x, y), ink if checkpoint.kind != bench_challenge.NOT_RUN else faint, result)
    x += imgui.calc_text_size(result).x + pad
    if tag:
        draw.add_text(ImVec2(x, y), imgui.get_color_u32(hex_color(GOLD_TEXT)), fitting(tag, right - x - pad))
    draw.add_text(ImVec2(right, y), faint, changes)


def checkpoints_before(track: Track, k: int) -> bench_challenge.Checkpoint | None:
    """The checkpoint saved before this one (older): its changes are counted from it"""
    return track.checkpoints[k + 1] if k + 1 < len(track.checkpoints) else None


def checkpoint_diff(track: Track, checkpoint: bench_challenge.Checkpoint) -> None:
    """The differences from a checkpoint to the code now, in the code's font: removed lines in red, added in green"""
    lines = bench_challenge.diff_lines(checkpoint.code, track.code())
    code_font = rich_md.get_code_font()
    imgui.push_font(code_font.font, code_font.size * OUTPUT_FONT)
    if not lines:
        imgui.text_disabled(f"{checkpoint.when_text()}: the same code as now.")
    draw = imgui.get_window_draw_list()
    for line in lines:
        if line.startswith("@@"):
            imgui.text_disabled(f"{line}, {checkpoint.when_text()} \u2192 now")
            continue
        color = {"-": VERDICT_COLORS["bad"], "+": VERDICT_COLORS["ok"]}.get(line[:1])
        top_left = imgui.get_cursor_screen_pos()
        if color is not None:
            tint = hex_color(color)
            draw.add_rect_filled(top_left, top_left + ImVec2(imgui.get_content_region_avail().x,
                                                             imgui.get_text_line_height()),
                                 imgui.get_color_u32(ImVec4(tint.x, tint.y, tint.z, 0.18)))
        imgui.text_unformatted(line)
    imgui.pop_font()


def checkpoint_actions(track: Track, checkpoint: bench_challenge.Checkpoint) -> None:
    """Restore, ★ Keep it, and a starred one's name"""
    when = checkpoint.when_text()
    running = track.run is not None and not track.run.outcome.done
    imgui.begin_disabled(running)
    if accent_button(f"Restore {when}", ImVec2(0, thumb_height())):
        restore_checkpoint(track, checkpoint)
    imgui.end_disabled()
    imgui.same_line()
    star = icons_fontawesome_6.ICON_FA_STAR
    if imgui.button(f"{star}  {'Kept' if checkpoint.starred else 'Keep it'}", ImVec2(0, thumb_height())):
        checkpoint.starred = not checkpoint.starred
        bench_challenge.save_checkpoints(track.name, track.checkpoints)
    imgui.set_item_tooltip("A kept checkpoint stays: the oldest others go after 50")
    if checkpoint.starred:
        imgui.set_next_item_width(imgui.get_content_region_avail().x)
        changed, name = imgui.input_text_with_hint("##checkpoint name", "Name it (optional)", checkpoint.name)
        if changed:
            checkpoint.name = name[:60]
            bench_challenge.save_checkpoints(track.name, track.checkpoints)
    push_font_at(None, em_size(0.85))
    dimmed_text("Your code now is kept as a checkpoint first.")
    imgui.pop_font()


def restore_checkpoint(track: Track, checkpoint: bench_challenge.Checkpoint) -> None:
    """The code now becomes a checkpoint (the restore can be undone), then the checkpoint's code is the editor's"""
    if track.code().rstrip() != checkpoint.code.rstrip():
        keep_checkpoint(track, track.code(), "", bench_challenge.NOT_RUN)
    replace_code(track, checkpoint.code)
    YOUR_TURN.note, YOUR_TURN.note_since = f"Restored {checkpoint.when_text()}.", imgui.get_time()
    close_your_turn_card()


def confirm_card() -> None:
    imgui.text_wrapped(YOUR_TURN.confirm_text)
    imgui.spacing()
    if accent_button("Replace", ImVec2(0, thumb_height())):
        if YOUR_TURN.confirm is not None:
            YOUR_TURN.confirm()
        close_your_turn_card()
    imgui.same_line()
    if imgui.button("Cancel", ImVec2(0, thumb_height())):
        close_your_turn_card()


def your_turn_card(wide: bool) -> None:
    """The card over the place, if any: a veil under it closes it, as Esc does. The intro: a centered card on a wide
    window, a sheet over nearly the whole place on a phone, its text scrolling, "Let's go" always in view"""
    card = YOUR_TURN.card
    if card is None or place_box is None:
        return
    track = YOUR_TURN.track()
    shown = 1.0 if hello_imgui.prefers_reduced_motion() else min(1.0, (imgui.get_time() - YOUR_TURN.card_since)
                                                                   / FADE_SECONDS)
    if shown < 1:
        hello_imgui.request_refresh()
    imgui.set_next_window_pos(place_box[0])
    imgui.set_next_window_size(place_box[1] - place_box[0])
    if imgui.get_time() == YOUR_TURN.card_since:
        imgui.set_next_window_focus()
    imgui.push_style_color(imgui.Col_.window_bg, (0.0, 0.0, 0.0, 0.0))
    imgui.push_style_var(imgui.StyleVar_.window_padding, ImVec2(0, 0))
    imgui.push_style_var(imgui.StyleVar_.window_border_size, 0.0)
    flags = (imgui.WindowFlags_.no_decoration | imgui.WindowFlags_.no_move | imgui.WindowFlags_.no_saved_settings
             | imgui.WindowFlags_.no_nav | imgui.WindowFlags_.no_scroll_with_mouse)
    imgui.begin("##your turn card", None, flags)
    imgui.pop_style_var(2)
    imgui.pop_style_color()
    imgui.get_window_draw_list().add_rect_filled(place_box[0], place_box[1],
                                                 imgui.get_color_u32((0.0, 0.0, 0.0, VEIL_ALPHA * shown)))
    if area_button("the card's veil", *place_box, under_other_items=True):
        close_your_turn_card()
    place = place_box[1] - place_box[0]
    is_sheet = not wide and card in ("intro", "checkpoints")
    if is_sheet:
        top_left = place_box[0] + ImVec2(*SHEET_MARGIN_PX)
        size = place - ImVec2(2 * SHEET_MARGIN_PX[0], 2 * SHEET_MARGIN_PX[1])
    else:
        large = card in ("intro", "differences", "post", "checkpoints")
        width = min(em_size(INTRO_EM if large else NOTE_EM), place.x - 2 * em_size(NOTE_MARGIN_EM))
        height = place.y * 0.82 if large else em_size(9)
        size = ImVec2(width, min(height, place.y - 2 * em_size(NOTE_MARGIN_EM)))
        top_left = place_box[0] + (place - size) * 0.5
    imgui.set_cursor_screen_pos(top_left)
    imgui.push_style_var(imgui.StyleVar_.alpha, shown)
    imgui.push_style_color(imgui.Col_.child_bg, imgui.get_style_color_vec4(imgui.Col_.popup_bg))
    imgui.push_style_var(imgui.StyleVar_.child_rounding, em_size(0.6))
    imgui.push_style_var(imgui.StyleVar_.window_padding, ImVec2(em_size(1.0), em_size(0.8)))
    # The card itself never scrolls: its text does, between its title and its buttons
    imgui.begin_child("card", size, imgui.ChildFlags_.borders | imgui.ChildFlags_.always_use_window_padding,
                      imgui.WindowFlags_.no_scrollbar | imgui.WindowFlags_.no_scroll_with_mouse)
    titles = {"intro": YOUR_TURN_TITLE, "post": "Post my result", "differences": "The differences, in red",
              "confirm": "Replace your code?", "checkpoints": f"Checkpoints · {TRACK_LANGUAGES[track.name]}"}
    card_header(titles[card])
    if card == "intro":
        footer = YOUR_TURN.footer_heights.get("intro", thumb_height() + 2 * imgui.get_style().item_spacing.y)
        card_body(imgui.get_content_region_avail().y - footer, intro_text)
        footer_top = imgui.get_cursor_pos_y()
        imgui.separator()
        button_top = imgui.get_cursor_pos_y()
        if accent_button("Let's go", ImVec2(0, thumb_height())):
            close_your_turn_card()
        imgui.same_line()
        push_font_at(None, em_size(0.85))
        imgui.set_cursor_pos_y(button_top + (thumb_height() - imgui.get_text_line_height()) / 2)
        imgui.text_disabled("Reopen it with More info.")
        imgui.pop_font()
        YOUR_TURN.footer_heights["intro"] = max(imgui.get_cursor_pos_y(), button_top + thumb_height()) - footer_top
    elif card == "post":
        post_card(track, wide)
    elif card == "differences":
        differences_card(track)
    elif card == "checkpoints":
        checkpoints_card(track)
    else:
        confirm_card()
    imgui.end_child()
    imgui.pop_style_var(3)
    imgui.pop_style_color()
    if imgui.is_key_pressed(imgui.Key.escape):
        close_your_turn_card()
    imgui.end()


def js_location() -> Any:
    from js import window  # type: ignore[import-not-found]
    return window.location


def try_to_beat_button(i: int) -> None:
    """ "Try to beat it", under a strategy's figures, in the challenge's gold, outlined: opens Your turn"""
    gold = hex_color(GOLD)
    imgui.push_style_color(imgui.Col_.button, ImVec4(gold.x, gold.y, gold.z, 0.14))
    imgui.push_style_color(imgui.Col_.button_hovered, ImVec4(gold.x, gold.y, gold.z, 0.24))
    imgui.push_style_color(imgui.Col_.button_active, ImVec4(gold.x, gold.y, gold.z, 0.32))
    imgui.push_style_color(imgui.Col_.border, ImVec4(gold.x, gold.y, gold.z, 0.55))
    imgui.push_style_color(imgui.Col_.text, hex_color(GOLD_TEXT))
    imgui.push_style_var(imgui.StyleVar_.frame_border_size, 1.0)
    if imgui.button(f"{icons_fontawesome_6.ICON_FA_FLAG_CHECKERED}  Try to beat it", ImVec2(0, thumb_height())):
        try_to_beat(i)
    imgui.pop_style_var()
    imgui.pop_style_color(5)


def home(wide: bool) -> None:
    """The title, the strategies' rows with their band and, on a wide window, the comparison with other machines beside
    them. The rows and the band fit in the window. Over them, the short note of a tapped row."""
    compact = not wide and imgui.get_content_region_avail().y < em_size(COMPACT_BELOW_EM)
    title(compact)
    available = imgui.get_content_region_avail()
    race(available.x * ROWS_SHARE if wide else available.x, available.y, wide, compact)
    short_note(wide)
    if wide:
        imgui.same_line()
        # The comparison is a sheet: a ground of its own, with a frame
        imgui.push_style_color(imgui.Col_.child_bg, ground(SHEET_CONTRAST))
        imgui.push_style_var(imgui.StyleVar_.child_rounding, em_size(0.4))
        flags = imgui.ChildFlags_.always_use_window_padding | imgui.ChildFlags_.borders
        with scrolling_area_keeping_its_width("comparison", ImVec2(0, 0), flags):
            imgui.pop_style_var()
            imgui.pop_style_color()
            runs_view(wide)


def place_content(wide: bool) -> None:
    """What the current place shows, in the room left by the bar or the rail"""
    if NAV.place == BENCHMARK_PLACE:
        if NAV.strategy is not None:
            strategy_reading(NAV.strategy, wide)
        else:
            home(wide)
    elif NAV.place == COMPARE_PLACE:
        runs_view(wide)
    elif NAV.place == YOUR_TURN_PLACE:
        your_turn(wide)
    elif NAV.place == CODE_PLACE:
        files_view(wide)
    else:
        about_page(wide)


def shows_frame_time() -> bool:
    """A text in view gives the time Python takes to build a frame: the info note"""
    return SHORT_NOTE is not None and SHORT_NOTE.strategy is None and not SHORT_NOTE.about_band


def keep_frames_coming(idling: hello_imgui.FpsIdling) -> None:
    """While a text gives the time of a frame, the page does not idle: it would slow the frames, and the figure with
    them. Once the text leaves, the page idles as its runner was set."""
    global idles_by_default
    if idles_by_default is None:
        idles_by_default = idling.enable_idling
    idling.enable_idling = idles_by_default and not shows_frame_time()


def gui() -> None:
    """The current place, with the bar at the bottom of a narrow window, or the rail at the left of a wide one. The
    race goes on whatever the place."""
    global draw_seconds, place_box, OPENING
    if GPU is None and not GPU_ERROR:
        make_gpu()
    if not RUNS.owner:
        RUNS.start()
    RUNS.poll()  # at each frame, whatever shows: the list arrives while the visitor reads a page
    AUTOMATION.follow(RUNS, own_run())
    current_race().advance()
    advance_your_turn()
    if current_race().is_computing():
        hello_imgui.request_refresh()  # the race goes on by itself: no idling meanwhile
    start = time.perf_counter()
    page = (imgui.get_window_pos(), imgui.get_window_pos() + imgui.get_window_size())
    wide = imgui.get_content_region_avail().x >= em_size(WIDE_EM)
    if wide:
        nav_rail(page)
        imgui.set_cursor_pos_x(em_size(RAIL_EM) + imgui.get_style().window_padding.x)
    height = imgui.get_content_region_avail().y - (0 if wide else em_size(NAV_BAR_EM))
    if NAV.just_opened:
        imgui.set_next_window_scroll((0, 0))
    if NAV.place != BENCHMARK_PLACE or (OPENING is not None and OPENING.shown() == 1):
        OPENING = None  # another place, or the page has faded in
    # A place keeps its own scroll. A strategy's page, About and Code fill it with areas that scroll by themselves:
    # it keeps no room for a scrollbar of its own
    scrolls_inside = NAV.strategy is not None or NAV.place in (ABOUT_PLACE, CODE_PLACE, YOUR_TURN_PLACE)
    area = imgui_ctx.begin_child if scrolls_inside else scrolling_area_keeping_its_width
    if YOUR_TURN.full_screen and (wide or NAV.place != YOUR_TURN_PLACE):
        close_full_screen()  # a wide window: the editor has its column
    if YOUR_TURN.full_screen:  # on a phone: the editor covers the place and the bar of places, which keep their scroll
        full_screen_editor(imgui.get_content_region_avail().y)
        your_turn_card(wide=False)  # the checkpoints, opened from its bar
    else:
        with area(f"place {NAV.place}", ImVec2(0, height)):
            place_box = (imgui.get_window_pos(), imgui.get_window_pos() + imgui.get_window_size())
            fading = OPENING is not None and NAV.strategy == OPENING.strategy
            if fading:
                assert OPENING is not None
                imgui.push_style_var(imgui.StyleVar_.alpha, OPENING.shown())
                hello_imgui.request_refresh()
            place_content(wide)
            if fading:
                imgui.pop_style_var()
            elif OPENING is not None:
                growing_row(OPENING)
        if not wide:
            nav_bar(page)
    NAV.just_opened = False
    idling = hello_imgui.get_runner_params().fps_idling
    if not idling.is_idling:  # an idling page draws few frames, and a processor at rest draws them slower
        draw_seconds = 0.95 * draw_seconds + 0.05 * (time.perf_counter() - start)
    keep_frames_coming(idling)


def main() -> None:
    params = hello_imgui.RunnerParams()
    params.callbacks.show_gui = gui
    params.callbacks.default_icon_font = hello_imgui.DefaultIconFont.font_awesome6  # the open book is not in version 4
    params.callbacks.setup_imgui_style = tuned_theme
    params.app_window_params.window_title = TITLE
    params.app_window_params.window_geometry.size = (1600, 860)
    markdown = rich_md.MarkdownOptions()
    markdown.callbacks.on_wiki_link = open_page_link  # [[numpy|NumPy]] opens a strategy's page, in place
    # with_markdown=True also tells the hosts that run gui() by themselves (the demo tour) to turn markdown on
    immapp.run(params, immapp.AddOnsParams(with_markdown=True, with_markdown_options=markdown, with_implot=True))


if __name__ == "__main__":
    main()

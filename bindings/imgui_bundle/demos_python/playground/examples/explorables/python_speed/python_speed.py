"""How fast can Python and your computer be? An impromptu benchmark

A picture of the Mandelbrot set, computed again and again: in plain Python, with NumPy, in C++ on one thread and on
all the cores, on the GPU and, in a browser, in JavaScript. Each card shows how many times faster than Python its
step is, and its speed. Click a card: it turns over and tells how its step works, in short, and a button opens the
full text with its code. The band under the cards runs the steps again, at another limit of iterations.

One Python program runs everything: it draws the interface, starts each step and times it. Only the loop over the
pixels changes hands.

The C++ (mandel_kernel.cpp) knows nothing of the GUI: it fills two numpy arrays, and Python shows them. So it needs
nothing from the imgui-bundle wheel: no headers, no matching version, no build against it. Python loads it with
ctypes, from its standard library.

This demo compiles the C++ at its first run: with `c++` on Linux and macOS, with MSVC on Windows (found through
vswhere.exe, or set VISUAL_STUDIO below). A real project builds it once with CMake, and ships the library in the
app's own wheel (or as a nanobind module, for a typed API).

In a browser (Pyodide), the C++ is compiled beforehand to WebAssembly (build_wasm.sh), and it runs on all the cores
in Web Workers (speed_web_workers.py, mandel_worker.js). One more step runs there only: a plain JavaScript function
(mandel_loop.js).

The GPU step is a shader (speed_shader.py): WebGL runs it in a browser (speed_webgl.py), OpenGL on the desktop
(speed_opengl.py, which needs PyOpenGL: pip install PyOpenGL).

This file is its own narrative (narrative programming, see imgui_rich_md): the ::md sections below are the texts
of the cards and of the pages they open, next to the code they explain.
"""

r"""::md Intro
### What is this page?
Each card computes a picture of the [Mandelbrot set](https://en.wikipedia.org/wiki/Mandelbrot_set), with a
different strategy. The large number on a card tells how many times faster than plain Python its step is.

The picture has 480 x 320 pixels. Each pixel repeats `z = z*z + c` until z escapes: at most 256 times for Python
and NumPy, 4096 times for the faster steps. So a card shows a speed, in iterations per second, and the large
number compares the speeds.

One iteration takes about ten operations: additions, multiplications and tests. A processor's clock ticks a few
billion times a second. The C++ step does about one operation per tick, and plain Python one every few dozen ticks.

In a browser, the program runs on [Pyodide](https://pyodide.org), which is Python compiled to WebAssembly. Its
interface is [Dear ImGui Bundle](https://github.com/pthom/imgui_bundle). You can edit it and run it in the
[playground](https://imgui-bundle.pages.dev/playground/?demo=python_speed).

**Click a card**: it turns over, and tells how its step works, in short. Its button opens the full text, with the
code. **Play with the band** under the cards: it runs all the steps again, at another limit of iterations.
"""

r"""::md Info in short
* *A benchmark of your machine and your browser.* One simple but heavy task, drawing the
  [Mandelbrot set](https://en.wikipedia.org/wiki/Mandelbrot_set)
  ([a video](https://www.youtube.com/watch?v=NGMRB4O922I)): in plain Python first, then sped up six ways.
* *A Python program runs this page.* It runs in your browser, thanks to [Pyodide](https://pyodide.org) and
  [Dear ImGui Bundle](https://github.com/pthom/imgui_bundle). It starts each step and times it.
* *Only the loop changes hands.* Python hands it to NumPy, to JavaScript, to C++ compiled to WebAssembly, to Web
  Workers for all the cores, or to the GPU through WebGL.
* *Are the numbers fair?* Each engine runs the loop as it would for a plain web page. Python only starts it and
  waits for the answer.
"""

r"""::md Info in short, in the app
* *A benchmark of your machine.* One simple but heavy task, drawing the
  [Mandelbrot set](https://en.wikipedia.org/wiki/Mandelbrot_set)
  ([a video](https://www.youtube.com/watch?v=NGMRB4O922I)): in plain Python first, then sped up five ways.
* *A Python program runs this app.* It is built with [Dear ImGui Bundle](https://github.com/pthom/imgui_bundle),
  and also runs in a browser. It starts each step and times it.
* *Only the loop changes hands.* Python hands it to NumPy, to C++ through `ctypes`, to Python threads for all the
  cores, or to the GPU through OpenGL.
* *Do threads help Python?* Multithreading in pure Python does not speed up CPU-bound tasks (see the
  [GIL](https://docs.python.org/3/glossary.html#term-global-interpreter-lock)). However, native code called by
  Python can use multithreading at full speed (see the card "C++ N threads").
"""

r"""::md Welcome
Python is the glue. It draws this page, starts each step and times it. Only the loop over the pixels changes
hands, from the interpreter to your GPU.

New to the Mandelbrot set? [Take its guided tour](https://imgui-bundle.pages.dev/playground/?demo=mandelbrot_engines).

##### What the first runs told us
* **Firefox runs this Python about three times slower than Safari**, on the same machine. Each browser has its own
  WebAssembly engine.
* **C++ in a browser is close to native**: about 15% slower on this loop. Python loses more: it runs 2 to 3 times
  faster on the desktop.
* **A browser may hide your cores.** On a Mac with 14 cores, Firefox told this page 4, and Safari 8.
* **On battery, Chrome's JavaScript ran about 30% slower.** Its energy saver keeps the JIT in a slower tier.
"""

r"""::md The guide
![A view of the Mandelbrot guide, deep in the set](https://imgui-bundle.pages.dev/resources/playground/mandelbrot_engines.jpg)

**The same idea at work:** a guided tour of the Mandelbrot set. Python steers, and the GPU draws, down to a zoom of
10^28. [Take the full tour](https://imgui-bundle.pages.dev/playground/?demo=mandelbrot_engines)
"""

r"""::md Medical imaging
![The medical imaging demo: a chest scan and its lung, measured](https://imgui-bundle.pages.dev/resources/playground/medical_imaging.jpg)

[Medical imaging](https://imgui-bundle.pages.dev/playground/?demo=medical_imaging): a chest scan, measured in 3D
"""

r"""::md Rotor monitor
![The rotor monitor: its signals, their spectra and a spectrogram](https://imgui-bundle.pages.dev/resources/playground/rotor_dashboard.jpg)

[A rotor's run-up monitor](https://imgui-bundle.pages.dev/playground/?demo=rotor_dashboard): live signals and
spectra
"""

r"""::md About
![[#Intro]]

### How are the speeds measured?
* *The same pixels.* Every step computes the same 480 x 320 pixels.
* *Two limits.* Python and NumPy repeat a pixel's iteration 256 times at most: about 9 million iterations in all.
  The faster steps go up to 4096: about 124 million. At 256, the GPU would finish in a fraction of a millisecond,
  too little to time well.
* *A speed.* It is the iterations of a step's picture, divided by its time. Plain Python has about the same speed
  at both limits, so the faster steps can be compared with it.
* *One step at a time.* The steps run in turn, never at once: they would share the cores.
* *A sample of Python first.* At the start, plain Python computes one row in 6, spread over the picture: its speed
  is known within a few percent, in a sixth of its time. The other steps then run, from NumPy to the GPU, and
  compare with it: their speedups start with "≈". The full Python run comes last, and makes them exact.
* *The computation only.* A time does not count the frames drawn meanwhile.
* *The best of several runs.* Every step but plain Python runs twice at least, and again until half a second has
  passed. It keeps its best time. The first run of compiled code can take twice as long: the browser optimizes it
  while it runs.
* *A GPU that warms up.* A graphics card that was idle raises its speed after a second or so under load. So the
  GPU step first computes pictures for 2 seconds, without timing them. Then it times them, until half a second
  brings no better time.
* *A GPU kept busy.* The GPU computes the same pixels as the others, many times side by side before each wait:
  one small picture would time the wait, not the card.

### What does the band under the cards do?
It runs all the steps again, at one limit of your choice: a *play*. Each card then shows a second line, for that
run. The benchmark's figures stay above it.

* *The same picture for all.* In a play, Python computes as many iterations as the GPU. At 4096, it takes a while.
* *No wait for the speedups.* Until Python finishes a play, the speedups compare with Python's speed in the
  benchmark, and start with "≈".
* *Try 64.* The GPU's speed drops: its fixed costs take most of its time. The C++ gets faster: its card's text
  tells why.

### C++ computes, Python shows
* The C++ fills two NumPy arrays. It knows nothing of the interface.
* Python turns them into a picture, and shows it with one call (`immvision.image_display`).
* So the C++ needs nothing from the imgui-bundle wheel: no headers, no matching version. Python loads it with
  [ctypes](https://docs.python.org/3/library/ctypes.html), from its standard library.

### What would a real project do?
This demo compiles the C++ at its first run, with `c++`, or with MSVC on Windows. A real project builds it once
with CMake. It ships the library in its own wheel, or as a [pybind11](https://github.com/pybind/pybind11) or
[nanobind](https://nanobind.readthedocs.io) module for a typed API.

In a browser, [Emscripten](https://emscripten.org) compiles the same file to WebAssembly (`build_wasm.sh`), and
`ctypes` loads it the same way.

### And numba, Cython, mypyc?
[numba](https://numba.pydata.org), [Cython](https://cython.org) and [mypyc](https://mypyc.readthedocs.io) turn
Python-like code into machine code. On a loop like this one, numba and Cython can reach the speed of the C++ step.

They are not on this page:
* numba compiles when the code runs, and it does not run in a browser.
* Cython and mypyc compile when their package is built. In a browser, they would need a build for WebAssembly
  beforehand, as the C++ of this page had.

### Would the whole app be faster in C++?
Very little. The heavy loop is already C++. What Python adds is the glue: the calls to the interface, and the
calls to the C++.

This holds while the heavy work stays in arrays, in NumPy or in C++. A Python loop over the pixels at each frame
would be slow: the Plain Python step shows how slow.
"""

# ruff: noqa: E402  # the story comes first
import ctypes
import math
import os
import platform
import shutil
import subprocess
import sys
import sysconfig
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass, field
from functools import cache, partial
from pathlib import Path
from typing import Any, Callable, Iterable, Iterator

import numpy as np
from imgui_bundle import (ImVec2, ImVec4, em_size, hello_imgui, icons_fontawesome_6, imgui, imgui_ctx, imgui_kit,
                          immapp, immvision, implot, rich_md)

import speed_runs

WIDTH, HEIGHT = 480, 320  # the picture that every step computes, in pixels
CENTER, VIEW_WIDTH = (-0.6, 0.0), 3.4  # the part of the plane it shows: its center, and its width
SLOW_MAX_ITER = 256  # the benchmark's iterations per pixel, at most, for the two slow steps: Python and NumPy
FAST_MAX_ITER = 4096  # and for the faster ones: at 256, the GPU would finish in a fraction of a millisecond
PLAY_MAX_ITERS = [64, 256, 1024, 4096]  # the limits that the band offers to play with: all the steps at the same one
BENCHMARK_VERSION = 4  # of what the benchmark measures (the picture, the limits, the timing): a shared run compares
#                        with the runs of its version
ACCENT = (0.247, 0.478, 0.839, 1.0)  # the selected choice, the info card's frame, and the progress bar
SLICE_SECONDS = 0.03  # a slow step computes this long at each frame: the window stays alive
REPEAT_SECONDS = 0.5  # a step runs again and again for this long, at least, and keeps its best time
SAMPLE_ROWS = 6  # at the start, plain Python computes one row in this many: its speed, in a fraction of its time
WARM_UP_ROWS = 20  # and before that, one row in this many, not timed: a browser compiles the interpreter as it runs
GPU_TIMING_SECONDS = 0.1  # the GPU computes the picture again and again for this long, and gives the time of one:
#                           long enough for a browser's clock, which may tick every millisecond only
GPU_WARM_UP_SECONDS = 2.0  # the GPU step computes this long before it times anything: an idle card is slow at first
GPU_MAX_SECONDS = 5.0  # then it goes on while its time gets better, up to this long after its start
CLEAR_GAIN = 0.02  # a time is clearly better than another when it is shorter by this share, at least
NB_THREADS = os.cpu_count() or 4  # the threads of the last step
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
NAV_BG, NAV_PILL = "#191a1d", "#2c3d5c"  # the bar's and the rail's ground, and the pill behind the current place
CARDS_SHARE = 0.56  # the cards' share of a wide window's width
TITLE_FONT = 2.0  # the title's size, in multiples of the text's
NARROW_TITLE_FONT = 1.5  # in a window too narrow for the title at this size: on two lines, at this size at most
BADGE_EM = 1.25  # the diameter of the (i) on a card's front, in em
TURN_SECONDS = 0.5  # a card turns over in this long
TURNED_EM = (26.0, 30.0)  # the width and the height of a turned card, in em: room for its note. A small window: less
EYE = 3.0  # how far the eye is from a card that turns, in widths of the card: closer, its far side shrinks more
VEIL = 0.6  # behind a turned card, the other cards fade this far into the window's background
PROSE_EM = 36  # the width of a text to read, in em: about 80 characters
PAGE_NAME_FONT = 1.3  # the name of a page to read, in its bar: its size, in multiples of the text's
THESIS_FONT = 1.7  # About's first sentence: its size, in multiples of the text's (less on a narrow window)
INFO_TITLE_FONT = 1.25  # the info card's title, in multiples of the text's (less on a small card)
INFO_SUBTITLE_EM = 9  # the info card's subtitle shows on a card at least this wide, in em: narrower, it squeezes the bars
LADDER_SPEEDS = (1e6, 1e12)  # the info card's bars, one per step: their log scale, in iterations/s, 1 M to 1 T
LADDER_STUB = 0.04  # a bar's height at least, as a share of the ladder's: a step with no speed yet keeps this stub
LADDER_ENDS = ["1x", "125 000x"]  # under the first and the last bar: the gains of a run on an Apple M1
LADDER_GROW_SECONDS = 0.5  # a bar grows to its height in this long, when its step's run ends
STEP_CARD_EM = 18  # on a step's page, the width of the step's picture, in em
FACTS_TINT = 0.2  # the boxes of a step's best run, and of this machine's run: their ground, this far towards the accent
RUNS_TABLE_EM = 18  # the height of the shared runs' table, in em, where the window is too short to give it the rest
RUNS_TABLE_FONT = 0.85  # its font, as a share of the page's: a machine's name and six speeds are wide
RUNS_TABLE_MIN_EM = 33  # a comparison narrower than this, in em, shows the speeds under each machine, not beside it
SPEED_UNITS_IN_TABLE = ["M", "M", "M", "M", "G", "G", "G"]  # the unit of each speed's column: millions, or billions
UNIT_SIZES = {"M": 1e6, "G": 1e9}  # in iterations per second
UNIT_COLORS = {"M": "#6ea6f5", "G": "#f2b84b"}  # a unit's color, for its bars and its titles: blue, amber
BAR_SPEEDS = (1e6, 1e13)  # the log scale of the bars under the speeds, the same for every column: 1 M to 10 T
BAR_EM = 0.3  # the thickness of such a bar, in em of the table's font
SORT_MARK_EM = 0.9  # in the two-line table, the room of a title's sort mark, in em of its font
SPEED_TITLES = ["Python", "NumPy", "JavaScript", "C++", "Threads", "C++ tuned", "GPU"]  # of a shared run's speeds
SPEED_SHORT_TITLES = ["Py", "NumPy", "JS", "C++", "Thr.", "Tuned", "GPU"]  # where the columns are too narrow for them
RUNS_PLOT_EM = 16  # the height of their plot, in em
RUNS_PLOT_TIGHT_EM = 22  # a plot narrower than this, in em, draws its texts in the table's smaller font
RUNS_PLOT_NAMES_EM = 26  # a plot at least this wide, in em, names its steps in full ("Python", "Threads")
PLOT_SPEEDS = (2e5, 1e13)  # the plot's range, in iterations per second: fixed, so a filter leaves the axes in place
PICKED = (0.96, 0.45, 0.19, 1.0)  # in the plot, the run picked in the table
PLOT_KINDS = ["Dots", "Lines", "You are here"]  # a dot per machine and per step, a line per machine, or this
#                                                  machine's place among the others, step by step
AS_DOTS, AS_LINES, YOU_ARE_HERE = range(3)
DEVICE_FILTERS = ["All", "Mobile", "Computers"]  # the shared runs to show, by device (a tablet is mobile)
SPEEDUP_FONT = 2.4  # the size of "477x" on a card, in multiples of the text's (less on a small card)
SPEED_UNITS = ["iterations/s", "iter/s"]  # after a card's speed: the first that fits under its picture
CARD_GAP_EM = 1.2  # between two cards, in em
CARD_PAD_EM = 0.4  # between a card and its frame, in em
BAND_CONTRAST = 0.1  # the band's background: the window's, this far towards the text's color
SHEET_CONTRAST = 0.05  # the sheet under the comparison: the same, a little: it sets it apart from the cards
ESCAPE_RADIUS = 16.0  # a pixel escapes when |z| > 16 (2 would do, 16 gives smoother colors)
PALETTE = [(0.0, (0, 7, 100)), (0.16, (32, 107, 203)), (0.42, (237, 255, 255)), (0.64, (255, 170, 0)),
           (0.86, (0, 2, 0)), (1.0, (0, 7, 100))]  # the colors of the pixels that escape: a cycle, from 0 to 1
NOT_YET = (60, 60, 66)  # the color of the pixels not computed yet
HERE = Path(__file__).parent
IN_BROWSER = sys.platform == "emscripten"  # in Pyodide

Progress = Iterator[float]  # a step yields how far it is (0 to 1): the window draws a frame meanwhile


def grid() -> tuple[float, float, float]:
    """Where the pixels are in the plane: the left and the top of the picture, and the size of a pixel"""
    pixel_size = VIEW_WIDTH / WIDTH
    return CENTER[0] - WIDTH / 2 * pixel_size, CENTER[1] + HEIGHT / 2 * pixel_size, pixel_size


# ======================================================================================================================
#    The steps. Each pixel is a complex number c: iterate z <- z^2 + c from z = 0, until |z| > ESCAPE_RADIUS.
#    Each step fills two arrays of HEIGHT x WIDTH: for each pixel, its number of iterations (max_iter when it never
#    escapes), and |z| at the last one (which smooths the colors).
# ======================================================================================================================
r"""::md Python
> [!TIP]
> If you can, keep [hot loops](https://en.wikipedia.org/wiki/Hot_spot_(computer_programming)) out of Python.
> The next step shows the easiest way: NumPy.

*The picture fills in.* A `yield` after each row lets the window draw a frame.

![[#Python#code]]
::code
"""
def python_step(iterations: np.ndarray, last_abs_z: np.ndarray, max_iter: int,
                rows: Iterable[int] = range(HEIGHT)) -> Progress:
    """Two loops over the pixels, then the iterations of each pixel. rows: all of them, or a sample (python_sample)"""
    left, top, pixel_size = grid()
    for row in rows:
        for col in range(WIDTH):
            c = complex(left + col * pixel_size, top - row * pixel_size)
            z, n = 0j, 0
            while n < max_iter and abs(z) <= ESCAPE_RADIUS:
                z = z * z + c
                n += 1
            iterations[row, col], last_abs_z[row, col] = n, abs(z)
        yield (row + 1) / HEIGHT
# ::endcode


r"""::md Python in short
* *What it is.* Two plain Python loops: over the pixels, and over each pixel's iterations. Every other card
  measures its speedup against this one.
* *Why it is slow.* The interpreter runs each instruction in several steps: it reads it, checks the types, and
  makes a new object for each number. Unlike JavaScript, it has no JIT compiler.
* *Where Python shines.* Python is readable, and good at delegating heavy work to native libraries (e.g. NumPy,
  PyTorch, Dear ImGui Bundle). The next cards show WAYS ways to do it.
* *Can a Python GUI be fast?* Yes. Here, [Dear ImGui](https://github.com/ocornut/imgui) draws the page on your GPU.
  Python builds each frame in FRAME_MS ms: without
  [vsync](https://en.wikipedia.org/wiki/Screen_tearing#Vertical_synchronization), that's about FRAME_FPS FPS.
"""


r"""::md NumPy
*Fewer and fewer pixels.* The pixels that escaped leave the arrays, so the later iterations work on fewer of them.
Each operation is [vectorized](https://numpy.org/doc/stable/user/whatisnumpy.html#why-is-numpy-fast): it runs over
all the elements of an array, in optimized C code.

![[#NumPy#code]]
::code
"""
def numpy_step(iterations: np.ndarray, last_abs_z: np.ndarray, max_iter: int) -> Progress:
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
        escaped = abs_z > ESCAPE_RADIUS
        flat_iterations[remaining[escaped]], flat_last_abs_z[remaining[escaped]] = n, abs_z[escaped]
        z, c, remaining = z[~escaped], c[~escaped], remaining[~escaped]
        yield n / max_iter
# ::endcode


r"""::md NumPy in short
* *What it is.* The same computation, written as operations on whole arrays. One line of Python computes one
  iteration for all the pixels at once.
* *Why it is faster.* The loop over the pixels runs inside NumPy, in optimized C. Nothing to compile, no other
  language to learn: it is the easiest gain.
* *Its limits.* Each line builds whole new arrays in memory, and it uses one core. A compiled loop keeps a pixel's
  numbers in the processor.
* *Try the desktop.* The same program runs there, and NumPy is about twice as fast: in a browser, it is compiled
  to WebAssembly.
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

*The C++ file.* The same two loops as in plain Python:

![[mandel_kernel.cpp]]

*The call.* Python passes the addresses of two NumPy arrays. The C++ writes into them directly, with no copy.

![[#Cpp#code]]

The C++ takes the lead on all the cores: the next step.

*Try 64 in the band: the C++ gets faster.*
* *A pixel is a chain.* Each iteration needs the result of the one before: a loop-carried dependency. The core does
  them one at a time, though it could run several operations per clock tick.
* *A core runs ahead.* It looks at the next few hundred instructions, and runs those that are ready:
  [out-of-order execution](https://en.wikipedia.org/wiki/Out-of-order_execution). To look past the end of a pixel,
  it guesses how the loop's test will turn out:
  [branch prediction](https://en.wikipedia.org/wiki/Branch_predictor).
* *Two pixels are independent.* With 64 iterations per pixel, the core reaches the next pixel while this one still
  computes: two chains advance at once. With 4096, it finds only the same pixel ahead, and it waits.

This is [instruction-level parallelism](https://en.wikipedia.org/wiki/Instruction-level_parallelism). NumPy, the
threads and the GPU feed on the same thing: independent pixels.

*The compilation.* At its first run, the demo compiles the file with `c++`, or with MSVC on Windows. In a
browser, `build_wasm.sh` compiled it beforehand.

![[#Compile]]

*A real project* would use [pybind11](https://github.com/pybind/pybind11) or
[nanobind](https://nanobind.readthedocs.io) for a typed API.
::code
"""
def cpp_step(iterations: np.ndarray, last_abs_z: np.ndarray, max_iter: int) -> Progress:
    """The same loops in C++: Python passes the addresses of the two arrays, and the C++ fills them"""
    left, top, pixel_size = grid()
    KERNEL.mandelbrot(left, top, pixel_size, WIDTH, 0, HEIGHT, max_iter,
                      iterations.ctypes.data, last_abs_z.ctypes.data)
    yield 1.0
# ::endcode


r"""::md Cpp in short
* *What it is.* The same two loops, in a small C++ function, compiled once before it runs. Python calls it like
  any function (via [`ctypes`](https://docs.python.org/3/library/ctypes.html)).
* *Why it is fast.* The compiler turns the loop into machine code, and keeps a pixel's numbers in the processor:
  no interpreter, no objects. In a browser, it is WebAssembly, within 15% of its desktop speed.
* *Its limit: one core, and a chain.* Each iteration needs the result of the one before, so the core waits. That
  is why it is only a few times faster than NumPy.
* *Try 64 iterations, in the band under the cards.* This card gets faster: the core starts the next pixel while
  this one still computes.
"""


r"""::md Threads
*The strips.* There are 4 strips per thread. The rows through the set are slow, and this way the threads share
them.

![[#Threads#code]]
::code
"""
def threads_step(iterations: np.ndarray, last_abs_z: np.ndarray, max_iter: int, lanes: bool = False) -> Progress:
    """The same C++ on all the cores: each thread fills bands of rows.
    lanes: with the C++ function that computes 8 pixels together (the step "C++, at its max")"""
    left, top, pixel_size = grid()
    rows = np.linspace(0, HEIGHT, 4 * NB_THREADS + 1).astype(int).tolist()  # 4 bands per thread: slow ones get shared
    fill = KERNEL.mandelbrot_lanes if lanes else KERNEL.mandelbrot

    def band(row0: int, row1: int) -> None:
        fill(left, top, pixel_size, WIDTH, row0, row1, max_iter, iterations.ctypes.data, last_abs_z.ctypes.data)

    list(POOL.map(band, rows[:-1], rows[1:]))
    yield 1.0
# ::endcode


r"""::md Threads in short
* *What it is.* The C++ of the previous card, on all the cores. The picture is cut into strips of rows, and each
  core fills some of them.
* *Why it is faster.* The gain follows the cores, a little under their number: cores are not all equal, and
  sharing the work has a cost.
* *On the desktop: Python threads.* Each thread calls the C++ through `ctypes`, which releases the
  [GIL](https://docs.python.org/3/glossary.html#term-global-interpreter-lock) during the call. So the calls run in
  parallel, on all the cores.
* *In a browser.* Web Workers can handle multithreading (about 20% slower).
"""


r"""::md Web Workers
*The strips.* There are 4 strips per worker. The rows through the set are slow, and this way the workers share
them. The page keeps one core for itself: one worker per core but one.

*Each worker fills its strips in its own memory*, and sends them back as messages (`speed_web_workers.py`,
`mandel_worker.js`).

*The messages arrive between two frames*, and their rows land in the arrays.

![[#Web Workers#code]]
::code
"""
def workers_step(iterations: np.ndarray, last_abs_z: np.ndarray, max_iter: int, lanes: bool = False) -> Progress:
    """In a browser: the same C++ in Web Workers (speed_web_workers.py). The bands come back between two frames.
    lanes: with the C++ function that computes 8 pixels together (the step "C++, at its max")"""
    left, top, pixel_size = grid()
    rows = np.linspace(0, HEIGHT, 4 * WORKERS.size + 1).astype(int).tolist()  # 4 bands per worker
    bands = list(zip(rows[:-1], rows[1:], strict=True))
    job = WORKERS.start(left, top, pixel_size, max_iter, bands, iterations, last_abs_z, lanes)
    while job.waiting:
        yield 1 - job.waiting / job.total
# ::endcode


r"""::md Web Workers in short
* *What it is.* The C++ of the previous card, on all the cores. The picture is cut into strips of rows, and each
  core fills some of them.
* *Why it is faster.* The gain follows the cores, a little under their number: cores are not all equal, and
  sharing the work has a cost.
* *In a browser: [Web Workers](https://developer.mozilla.org/en-US/docs/Web/API/Web_Workers_API).* Python has one
  thread there. Each worker is a thread with its own memory and its own copy of the C++. It answers by messages.
* *Try other browsers.* A browser may hide your number of cores, showing fewer than your machine actually has.
"""


r"""::md Max
*The C++ function.* `mandelbrot_lanes()`, the second function of the file. A SIMD instruction computes 2 or 4
numbers at once.

![[mandel_kernel.cpp]]

*The call.* The step of the previous card, with this function in place of the first one:

![[#Max#code]]
::code
"""
def max_step(iterations: np.ndarray, last_abs_z: np.ndarray, max_iter: int) -> Progress:
    """The C++, tuned: all the cores, and the C++ function that computes several pixels together"""
    on_all_cores = workers_step if IN_BROWSER else threads_step
    yield from on_all_cores(iterations, last_abs_z, max_iter, lanes=True)
# ::endcode


r"""::md Max in short
* *The core was waiting.* In the threads card, each core computes one pixel, a
  [chain of steps](https://en.algorithmica.org/hpc/pipelining/) where each waits for the one before. Much of the
  core sits idle.
* *Fill the gaps.* This loop runs 4 or 8 neighbor pixels together, with
  [no branch](https://en.algorithmica.org/hpc/pipelining/branchless/) per pixel: an escaped pixel just stops
  counting. The core interleaves their chains, and the compiler can pack them into
  [SIMD](https://en.algorithmica.org/hpc/simd/) instructions.
* *1.5 to 3.7 times faster*, with the same cores and the same math. The processor and the compiler decide where in
  that range.
* *The price.* A group runs until its last pixel escapes, and the loop is harder to read.
"""


r"""::md GPU
> [!NOTE]
> The shader computes in float32: WebGL has no 64-bit floats, and the desktop runs the same text. A few pixels
> on the boundary differ from the other steps, and a deep zoom would need more precision.

*How is it timed?*
* A drawing call only queues the work, and returns at once. So the step reads one pixel back, which waits until the GPU
  is done. The time includes that wait.
* Waiting costs about as much as one picture on a fast card, and one small picture leaves most of a GPU idle.
  So the step draws many pictures side by side into one large texture, up to 64, then waits once, and divides.
  Side by side, not one over the other: some GPUs skip a picture that the next one covers.
* A browser's clock may tick every millisecond only, and a fast card draws 64 pictures in five of them. So a time
  is taken over a tenth of a second of such batches (`GPU_TIMING_SECONDS`).
* A graphics card that was idle speeds up under load, after a second or so: its first pictures can take twice as
  long as the next ones. So the step first computes pictures without timing them (`GPU_WARM_UP_SECONDS`). Then it
  goes on until half a second brings no better time (`GPU_MAX_SECONDS` at most), and keeps the best.

*Why 4096 iterations in the benchmark?* A picture has fixed costs: the call, and the wait for the pixel. At 256
iterations they take most of the time, and two GPUs look alike. Try it with the band under the cards: at a lower
limit, the GPU's speed drops.

![[#GPU#code]]

**This only scratches the surface.** WebGL, used here, draws pixels. Its successor,
[WebGPU](https://github.com/gpuweb/gpuweb/wiki/Implementation-Status), runs general GPU programs, and Chrome, Edge,
Safari and Firefox now ship it (Firefox not yet on Linux). With it, a web page can run a language model with no
server ([WebLLM](https://github.com/mlc-ai/web-llm), [Transformers.js](https://huggingface.co/blog/transformersjs-v4)),
or even train a small network ([jax-js](https://jax-js.com)). PyTorch does not run in the browser yet: Python
reaches the GPU through JavaScript, as this page does.
::code
"""
def gpu_step(iterations: np.ndarray, last_abs_z: np.ndarray, max_iter: int) -> Progress:
    """The same loop in a shader (speed_shader.py). The GPU computes the pixels at once, into a texture that ImGui
    shows: the picture never comes back to Python, and the arrays stay empty."""
    left, top, pixel_size = grid()
    GPU.draw_timed(left, top, pixel_size, max_iter, GPU_TIMING_SECONDS)
    yield 1.0
# ::endcode


r"""::md GPU in short
* *What it is.* The same loop as a [GLSL shader](https://thebookofshaders.com/01/), run by
  [WebGL](https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API) in a browser, and by OpenGL on the desktop.
  The picture stays on the GPU: the page shows the shader's texture.
* *Why it is fast.* A GPU has thousands of small cores. It runs the shader once per pixel, on many pixels at once.
* *It shines on heavy work.* Sending the work and waiting for the answer cost the same, however much the GPU
  computes. At 4096 iterations, that cost is negligible. At 64, it takes most of the time.
* *Try 64 iterations, in the band under the cards.* The GPU's speed multiplier drops: its fixed cost takes over.
"""


r"""::md JavaScript
*The JavaScript file.* The same two loops as in plain Python:

![[mandel_loop.js]]

*The call.* The function fills two typed arrays, and Python copies them into its NumPy arrays. The time includes
that copy.

![[#JavaScript#code]]

*Each browser has its own JIT:* V8 in Chrome, SpiderMonkey in Firefox, JavaScriptCore in Safari.
::code
"""
def javascript_step(iterations: np.ndarray, last_abs_z: np.ndarray, max_iter: int) -> Progress:
    """In a browser: the same loops in plain JavaScript (mandel_loop.js), which fills two typed arrays"""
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
* *Try it on battery.* Chrome's energy saver keeps the JIT in a slower tier: on a laptop, this card lost about 30%.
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
    """Compiles mandel_kernel.cpp (once: again when it changes), and loads it. Returns the library and "", or
    None and the reason. In a browser: the WebAssembly module that build_wasm.sh compiled."""
    source = HERE / "mandel_kernel.cpp"
    # One library per version of the file, and per platform (an ARM64 and an x64 Python can share a machine)
    name = f"mandel_kernel_{int(source.stat().st_mtime)}_{sysconfig.get_platform()}_native"
    extension = ".dll" if sys.platform == "win32" else ".so"
    library = Path(tempfile.gettempdir()) / (name + extension)
    prebuilt = HERE / ("mandel_kernel_prebuilt" + extension)  # shipped by a package of this demo: nothing to compile
    if IN_BROWSER:
        library = HERE / "mandel_kernel.wasm"
    elif prebuilt.exists():
        library = prebuilt
    elif not library.exists():
        if sys.platform == "win32":
            setup = msvc_setup()
            if setup is None:
                return None, "No Visual Studio found: set VISUAL_STUDIO at the top of python_speed.py."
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
JS_LOOP: Any = None  # in a browser: the function of mandel_loop.js, and the two arrays it fills
JS_ITERATIONS: Any = None
JS_LAST_ABS_Z: Any = None
if IN_BROWSER:
    from js import Float32Array, Function, Int32Array  # type: ignore
    from speed_web_workers import WorkerPool

    WORKERS = WorkerPool()
    JS_LOOP = Function.new((HERE / "mandel_loop.js").read_text() + "\nreturn mandelbrot;")()
    JS_ITERATIONS, JS_LAST_ABS_Z = Int32Array.new(WIDTH * HEIGHT), Float32Array.new(WIDTH * HEIGHT)

from speed_shader import FRAGMENT_SHADER  # noqa: E402

GPU: Any = None  # the GPU step's shader and its texture. Made at the first frame: see make_gpu()
GPU_ERROR = ""  # why this machine has no GPU step ("": it has one)
try:
    if IN_BROWSER:
        from speed_webgl import GpuPicture
    else:
        from speed_opengl import GpuPicture  # the same class, with OpenGL
except ImportError:
    GPU_ERROR = "pip install PyOpenGL"


def make_gpu() -> None:
    """Makes the GPU step's picture. Called inside a frame: on the desktop, the app's OpenGL context exists only
    once the app runs. Where it fails, the machine keeps its other steps, and the GPU's card tells why."""
    global GPU, GPU_ERROR
    try:
        GPU = GpuPicture(WIDTH, HEIGHT, PALETTE, ESCAPE_RADIUS, NOT_YET)
    except Exception as error:  # an app that does not draw with OpenGL, a driver older than the shader...
        GPU_ERROR = (str(error).strip() or type(error).__name__).splitlines()[0]


# ======================================================================================================================
#    Running the steps in turn, and timing them
# ======================================================================================================================
@dataclass
class Step:
    name: str  # on its card
    compute: Callable[[np.ndarray, np.ndarray, int], Progress]
    section: str  # its text and its code: a ::md section of this file
    files: list[str] = field(default_factory=list)  # its other files: each one unfolds under its text
    needs_cpp: bool = False
    on_gpu: bool = False  # its picture is a texture of the GPU, not the arrays
    # A step computed out of Python's thread (Web Workers) gives its own time, in seconds: the frames drawn while
    # it waits do not count. The GPU gives the time of one picture out of many.
    own_time: Callable[[], float] | None = None
    benchmark_max_iter: int = FAST_MAX_ITER  # its iterations per pixel, at most, in the benchmark


def parallel_step() -> Step:
    """The C++ on all the cores: Web Workers in a browser, threads on the desktop"""
    if IN_BROWSER:
        return Step(f"C++ {WORKERS.size} threads", workers_step, "Web Workers",
                    ["speed_web_workers.py", "mandel_worker.js"], needs_cpp=True,
                    own_time=lambda: float(WORKERS.job.seconds()))
    return Step(f"C++ {NB_THREADS} threads", threads_step, "Threads", needs_cpp=True)


def max_cpp_step() -> Step:
    """The C++, tuned: all the cores, and its loop written for the processor (mandelbrot_lanes)"""
    own_time = (lambda: float(WORKERS.job.seconds())) if IN_BROWSER else None
    return Step("C++ tuned", max_step, "Max", needs_cpp=True, own_time=own_time)


def python_sample(result: "Result", max_iter: int) -> Progress:
    """Plain Python on one row in SAMPLE_ROWS, spread from the top of the picture to its bottom: Python's speed,
    within a few percent, in a fraction of the full run's time. The speedups compare with it until the full run is
    done. A warm-up comes first, on fewer rows, and does not count."""
    arrays = result.iterations, result.last_abs_z
    for _ in python_step(*arrays, max_iter, range(WARM_UP_ROWS // 2, HEIGHT, WARM_UP_ROWS)):
        yield 0.0
    seconds, start = 0.0, time.perf_counter()
    for progress in python_step(*arrays, max_iter, range(SAMPLE_ROWS // 2, HEIGHT, SAMPLE_ROWS)):
        seconds += time.perf_counter() - start  # the computation only, as for every step: not the frames between
        yield progress
        start = time.perf_counter()
    Race.python_speed_so_far = float(result.iterations[SAMPLE_ROWS // 2::SAMPLE_ROWS].sum()) / seconds


STEPS = [  # from the slowest to the fastest
    Step("Plain Python", python_step, "Python", benchmark_max_iter=SLOW_MAX_ITER),
    Step("NumPy", numpy_step, "NumPy", benchmark_max_iter=SLOW_MAX_ITER),
    Step("C++", cpp_step, "Cpp", ["build_wasm.sh"], needs_cpp=True),  # its text shows mandel_kernel.cpp
    parallel_step(),
    max_cpp_step(),
]
if IN_BROWSER:  # one more step, at its place
    STEPS.insert(2, Step("JavaScript", javascript_step, "JavaScript"))  # its text shows mandel_loop.js
STEPS.append(Step("GPU", gpu_step, "GPU", ["speed_webgl.py" if IN_BROWSER else "speed_opengl.py", "speed_shader.py"],
                  on_gpu=True, own_time=lambda: float(GPU.seconds)))
PYTHON = 0  # plain Python's place in STEPS: the speedups compare with its speed


@dataclass
class Lack:
    """What a step lacks on this machine: it does not run, and its card says so"""
    in_short: str  # in place of the card's speedup: "No C++"
    reason: str  # in place of its speed, in a line


def step_lack(step: Step) -> Lack | None:
    """What this step lacks to run on this machine: a C++ compiler, PyOpenGL, a GPU that takes the shader. Most
    often nothing."""
    if step.needs_cpp and KERNEL is None:
        return Lack("No C++", KERNEL_ERROR.splitlines()[0])
    if step.on_gpu and GPU_ERROR:
        return Lack("No GPU step", GPU_ERROR)
    return None


@dataclass
class Result:
    """What a step computed, and its time"""
    iterations: np.ndarray = field(default_factory=lambda: np.full((HEIGHT, WIDTH), -1, np.int32))  # -1: not yet
    last_abs_z: np.ndarray = field(default_factory=lambda: np.zeros((HEIGHT, WIDTH), np.float32))
    rgb: np.ndarray = field(default_factory=lambda: np.full((HEIGHT, WIDTH, 3), NOT_YET, np.uint8))
    progress: float = 0.0
    best: float | None = None  # its best time, in seconds
    runs: int = 0  # how many times it ran
    changed: bool = True  # its picture must be shown again


WORK: dict[int, int] = {}  # the iterations that the picture takes, for each limit: counted by the first step done


class Race:
    """Runs the steps in turn, never at once: they would share the cores. A time counts the computation only,
    not the frames drawn meanwhile.

    The benchmark runs each step at its own limit of iterations. A play runs them all at the same one.

    Plain Python runs last: it is the long one. The steps before it need its speed, for their speedups: they take
    the last one known, python_speed_so_far."""

    # Python's speed in the last benchmark that finished it and, before any did, in the sample of the first one
    # (python_sample). Until a race's own Python is done, its speedups compare with this one, and start with "≈":
    # Python's speed barely depends on the limit.
    python_speed_so_far: float | None = None

    def __init__(self, play_max_iter: int | None = None) -> None:
        self.play_max_iter = play_max_iter  # a play: the limit of all its steps. None: the benchmark
        self.start()

    def max_iter(self, i: int) -> int:
        """A step's iterations per pixel, at most"""
        return STEPS[i].benchmark_max_iter if self.play_max_iter is None else self.play_max_iter

    def start(self) -> None:
        self.results = [Result() for _ in STEPS]
        self.waiting = [i for i in range(len(STEPS)) if i != PYTHON] + [PYTHON]  # the steps still to run, in turn
        # Before the steps, when no speed of Python is known yet: its sample. None: done, or not needed
        self.sample: Progress | None = None
        if Race.python_speed_so_far is None:
            self.sample = python_sample(self.results[PYTHON], self.max_iter(PYTHON))
        self.run: Progress | None = None
        self.run_seconds = 0.0  # the time of this run, so far
        self.started: int | None = None  # the step whose first run has started
        self.step_start = 0.0  # when it started
        self.time_to_beat = 0.0  # the GPU step: its time at its last clear gain
        self.last_gain = 0.0  # the GPU step: when its time last got clearly better

    def running(self) -> int | None:
        """The step that runs, or None once all are done"""
        if self.sample is not None:
            return PYTHON
        return self.waiting[0] if self.waiting else None

    def is_computing(self) -> bool:
        """It has work for the next frame: a step to run"""
        return self.sample is not None or bool(self.waiting)

    def has_every_figure(self) -> bool:
        """Every step has its speed, plain Python at least from its sample: only its full run may be left"""
        return self.sample is None and all(i == PYTHON for i in self.waiting)

    def advance_sample(self, slice_end: float) -> None:
        """Python's sample, for one frame"""
        result = self.results[PYTHON]
        while self.sample is not None and time.perf_counter() < slice_end:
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
        filling: int | None = None  # a step in its first run: its picture shows it as it fills
        while self.is_computing() and time.perf_counter() < slice_end:
            i = self.waiting[0]
            step, result = STEPS[i], self.results[i]
            if step_lack(step) is not None:
                self.waiting.pop(0)
                continue
            if self.run is None:
                if self.started != i:
                    self.started, self.step_start = i, time.perf_counter()
                self.run = step.compute(result.iterations, result.last_abs_z, self.max_iter(i))
                self.run_seconds = 0.0
            start = time.perf_counter()
            progress = next(self.run, None)
            self.run_seconds += time.perf_counter() - start
            if progress is None:  # this run is done
                self.finish(self.run_seconds if step.own_time is None else step.own_time())
                continue
            result.progress = progress
            if step.on_gpu:  # its picture is there at once: its card tells how far its warm-up is
                result.progress = min(1.0, (time.perf_counter() - self.step_start) / GPU_WARM_UP_SECONDS)
            if result.best is None:
                filling = i
            if step.own_time is not None:
                break  # its results arrive between two frames
        if filling is not None and self.results[filling].best is None:
            self.picture(filling)

    def picture(self, i: int) -> None:
        """The picture of what a step computed so far"""
        result = self.results[i]
        result.rgb, result.changed = colors(result.iterations, result.last_abs_z, self.max_iter(i)), True

    def finish(self, seconds: float) -> None:
        """A run is done. A step runs again until REPEAT_SECONDS have passed, and keeps its best time. The GPU step
        goes on while its time gets better."""
        i, now = self.waiting[0], time.perf_counter()
        result = self.results[i]
        if STEPS[i].on_gpu and now - self.step_start < GPU_WARM_UP_SECONDS:
            # A graphics card that was idle raises its clocks after a second or so of work: until then, its pictures
            # can take twice the time of the next ones. These first runs warm it up, and do not count.
            self.run = None
            return
        if result.best is None:
            self.picture(i)  # the picture is the first run's: the next ones only time it
            if not STEPS[i].on_gpu:
                WORK.setdefault(self.max_iter(i), int(result.iterations.sum()))
        if result.best is None or seconds < (1 - CLEAR_GAIN) * self.time_to_beat:
            self.time_to_beat, self.last_gain = seconds, now
        result.best = seconds if result.best is None else min(result.best, seconds)
        result.runs += 1
        if i == PYTHON and self.play_max_iter is None:
            Race.python_speed_so_far = self.speed(PYTHON)
        self.run = None
        if STEPS[i].on_gpu:  # warm by now. A card may still speed up: the step ends once REPEAT_SECONDS bring no clear gain
            is_done = now - self.last_gain > REPEAT_SECONDS or now - self.step_start > GPU_MAX_SECONDS
        else:
            # Twice at least: a browser optimizes compiled code while it runs, and the first run can take twice the
            # time of the next ones. Plain Python is interpreted: once is enough when it is long.
            ran_enough = i == PYTHON or result.runs >= 2
            is_done = ran_enough and now - self.step_start > REPEAT_SECONDS
        if is_done:
            self.waiting.pop(0)

    def speed(self, i: int) -> float | None:
        """A step's speed, in iterations per second: the iterations of its picture, over its best time. None until
        both are known. The GPU fills no array: its picture is the one that the other steps count, at the same limit."""
        work, best = WORK.get(self.max_iter(i)), self.results[i].best
        return work / best if work and best else None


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
PLAY: Race | None = None  # a play: all the steps at the limit chosen in the band. None: the band is on "Benchmark"


def current_race() -> Race:
    """The race that runs, and whose pictures the cards show: the play, or the benchmark"""
    return PLAY or BENCHMARK


RUNS = speed_runs.SharedRuns(BENCHMARK_VERSION)  # the runs that visitors shared, and the way to share this machine's
AUTOMATION = speed_runs.Automation()  # for a script that drives the page: what it asks, and what it is told
MACHINE: dict[str, Any] = {}  # what the page can tell of this machine (speed_runs.machine): found once
# A step's speed in a shared run, by the step's section
SHARED_SPEED = {"Python": "python_speed", "NumPy": "numpy_speed", "JavaScript": "javascript_speed",
                "Cpp": "cpp_speed", "Threads": "threads_speed", "Web Workers": "threads_speed",
                "Max": "cpp_max_speed", "GPU": "gpu_speed"}


@dataclass
class RunsLook:
    """How the shared runs are shown: the plot's kind, the filters that the plot and the table share, and the run
    picked in the table"""
    kind: int = 0  # the plot's kind, in PLOT_KINDS
    here_step: str = ""  # "You are here" shows this step alone, by its title ("": all the steps, a line each)
    linear: bool = False  # the plot's scale. Log at the start: the speeds span six decades
    search: str = ""  # the runs to show: those whose machine or tag holds this text ("": all of them)
    device: int = 0  # in DEVICE_FILTERS
    runs_in: str = ""  # a browser's name, or "Desktop Python" ("": all of them)
    system: str = ""  # "": all of them
    picked_id: int | None = None
    sort_step: int | None = None  # the two-line table: the step whose speed sorts it (None: the newest run first)
    fastest_first: bool = True  # the two-line table: the order of a sort

    def shows(self, run: speed_runs.Run) -> bool:
        """This run passes the filters"""
        is_mobile = run.device != "computer"
        of_device = self.device == 0 or is_mobile == (DEVICE_FILTERS[self.device] == "Mobile")
        is_searched = self.search.strip().lower() in run.shown_name().lower()
        return (of_device and is_searched and self.runs_in in ("", run.runs_in_family())
                and self.system in ("", run.system))


LOOK = RunsLook()


def own_run() -> dict[str, Any] | None:
    """This machine's run of the benchmark, as it is shared: what the machine is, and each step's speed (None for
    a step that did not run here). None until the benchmark is done."""
    if BENCHMARK.running() is not None or BENCHMARK.speed(PYTHON) is None:
        return None
    if not MACHINE:
        threads = WORKERS.size if IN_BROWSER else NB_THREADS
        MACHINE.update(speed_runs.machine(threads, GPU.renderer() if GPU is not None else ""))
    speeds = {SHARED_SPEED[step.section]: BENCHMARK.speed(i) for i, step in enumerate(STEPS)}
    return MACHINE | {speed: speeds.get(speed) for speed in speed_runs.SPEEDS}


# ======================================================================================================================
#    The GUI. Home: a title, the steps as cards, a band of controls, and the comparison with other machines.
#    A page to read covers home: the text of a step with its code, About, or the demo's files.
# ======================================================================================================================
TITLE_LINES = ["How fast can Python", "and your computer be?"]  # the title, as a narrow window shows it
TITLE = " ".join(TITLE_LINES)
SUBTITLE = "An impromptu benchmark"
ROUGHLY = "\u2248"  # before a figure that compares with a speed of Python not final yet. A "~" reads as a minus when small
THIN_SPACE = "\u2009"  # between the thousands of a count
CODE_LABEL = f"{icons_fontawesome_6.ICON_FA_CODE}  Code"  # the button that opens the demo's files
PLAYGROUND_URL = "https://imgui-bundle.pages.dev/playground/?demo=python_speed"
GITHUB_URL = ("https://github.com/pthom/imgui_bundle/tree/main/bindings/imgui_bundle/demos_python/playground/"
              "examples/explorables/python_speed")
SOURCES = sorted((path.name for path in HERE.iterdir() if path.suffix in (".py", ".cpp", ".js", ".sh")),
                 key=lambda name: (name != "python_speed.py", name))  # the files of the demo, this one first


# The page's places, with their icons: the bar at the bottom of a narrow window switches them, or the rail of a wide one
PLACES = [("Benchmark", icons_fontawesome_6.ICON_FA_CHART_SIMPLE), ("Compare", icons_fontawesome_6.ICON_FA_CHART_LINE),
          ("Code", icons_fontawesome_6.ICON_FA_CODE), ("About", icons_fontawesome_6.ICON_FA_CIRCLE_INFO)]
BENCHMARK_PLACE, COMPARE_PLACE, CODE_PLACE, ABOUT_PLACE = range(len(PLACES))


@dataclass
class Navigation:
    """Where the visitor is: one of the PLACES. On Benchmark, a step's page may cover the cards: the text of a step,
    with its code."""
    place: int = BENCHMARK_PLACE
    step: int | None = None  # on Benchmark: the step whose page covers the cards (None: the cards)
    file: str = SOURCES[0]  # the file that Code shows
    just_opened: bool = False  # it changed since the last frame: the page shows from its top

    def go(self, place: int, step: int | None = None) -> None:
        self.place, self.step, self.just_opened = place, step, True

    def shows_cards(self) -> bool:
        return self.place == BENCHMARK_PLACE and self.step is None


@dataclass
class CardTurn:
    """The card that is turned over, or on its way. It left its place among the cards: a window of its own shows it,
    over them."""
    step: int
    turned: float = 0.0  # how far: from 0, its front in its place, to 1, its back in the place of a turned card
    turns_back: bool = False  # on its way back to its place


Box = tuple[ImVec2, ImVec2]  # a rectangle of the screen: its top left corner, and its bottom right one
NAV = Navigation()
INFO_CARD = -1  # the info card, where a step's card has its place in STEPS: in card_boxes, and in CardTurn.step
TURN: CardTurn | None = None  # None: every card shows its front
draw_seconds = 0.0  # the time to draw the page, averaged over the last frames
band_height = 0.0  # the band's height at the last frame: the cards get the rest
card_boxes: dict[int, Box] = {}  # the cards' frames at this frame
card_look: "CardLook | None" = None  # and what the cards share, at this frame (None: no card drawn yet)
step_card_height = 0.0  # the height of a step's card, at the last frame: the info card takes the same
info_box: Box | None = None  # the info card's frame, at the last frame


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
    """How many times faster than plain Python a step is, in a race, in three digits at most: "527x", "49 800x".
    Until that race's own Python is done, the step compares with the last speed of Python that is known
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


def info_mark() -> None:
    """An (i) on a disc: on a card's front, the sign that the card holds more. The whole card takes the click."""
    diameter = em_size(BADGE_EM)
    imgui.dummy(ImVec2(diameter, diameter))
    draw, center = imgui.get_window_draw_list(), (imgui.get_item_rect_min() + imgui.get_item_rect_max()) * 0.5
    white = imgui.get_color_u32((1.0, 1.0, 1.0, 1.0))
    draw.add_circle_filled(center, diameter / 2, imgui.get_color_u32(ACCENT))
    draw.add_circle_filled((center.x, center.y - 0.24 * diameter), 0.085 * diameter, white)  # the dot of the i
    draw.add_rect_filled((center.x - 0.075 * diameter, center.y - 0.08 * diameter),
                         (center.x + 0.075 * diameter, center.y + 0.3 * diameter), white, 0.075 * diameter)


def accent_button(label: str) -> bool:
    """A button in the accent color, with white text"""
    for col in (imgui.Col_.button, imgui.Col_.button_hovered, imgui.Col_.button_active):
        imgui.push_style_color(col, ACCENT)
    imgui.push_style_color(imgui.Col_.text, (1.0, 1.0, 1.0, 1.0))
    clicked = imgui.button(label)
    imgui.pop_style_color(4)
    return clicked


def accent_switch(str_id: str, current: int, labels: list[str]) -> tuple[bool, int]:
    """A segmented switch whose current choice is filled with the accent color. Whether it changed, and the choice."""
    try:
        return imgui_kit.segmented_switch(str_id, current, labels, imgui.get_color_u32(ACCENT))
    except TypeError:  # imgui-bundle 1.93.101 and older: no fill color, the choice is filled with the style's
        return imgui_kit.segmented_switch(str_id, current, labels)


def nav_buttons() -> None:
    """On the info card's back: About, and the demo's files"""
    if imgui.button("About"):
        NAV.go(ABOUT_PLACE)
    imgui.same_line()
    if imgui.button(CODE_LABEL):
        NAV.go(CODE_PLACE)


def hex_color(color: str) -> ImVec4:
    """A color written "#rrggbb", opaque"""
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
    it. A tap goes there. Tapped again, Benchmark closes a step's page."""
    name, icon = PLACES[k]
    if area_button(f"place {name}", top_left, top_left + size):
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
                             imgui.get_color_u32(hex_color(NAV_PILL)), pill.y / 2)
    icon_top, label_top = pill_top + (pill.y - icon_font) / 2, pill_top + pill.y + gap
    for text, font_size, top in ((icon, icon_font, icon_top), (name, label_font, label_top)):
        imgui.push_font(None, font_size)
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


def title() -> None:
    """The title and the subtitle. A window too narrow for the title in a large font shows it on two lines."""
    room = imgui.get_content_region_avail().x

    def fit(text: str) -> float:  # the font that fills the room with this text, in multiples of the text's font
        return room / imgui.calc_text_size(text).x

    on_one_line = fit(TITLE) >= NARROW_TITLE_FONT
    lines = [TITLE] if on_one_line else TITLE_LINES
    largest = TITLE_FONT if on_one_line else NARROW_TITLE_FONT
    imgui.push_font(None, imgui.get_font_size() * min([largest] + [fit(line) for line in lines]))
    for line in lines:
        imgui.text(line)
    imgui.pop_font()
    dimmed_text(SUBTITLE)
    imgui.spacing()


def progress_bar(top_left: ImVec2, width: float, progress: float) -> None:
    """A thin bar along the bottom of a picture: how far its step is"""
    bottom, thickness = top_left.y + width * HEIGHT / WIDTH, em_size(0.25)
    draw = imgui.get_window_draw_list()
    draw.add_rect_filled((top_left.x, bottom - thickness), (top_left.x + width, bottom),
                         imgui.get_color_u32((0.0, 0.0, 0.0, 0.5)))
    draw.add_rect_filled((top_left.x, bottom - thickness), (top_left.x + width * progress, bottom),
                         imgui.get_color_u32(ACCENT))


def speedup_font(width: Any) -> Any:
    """The size of the speedup on a card whose picture has this width (a number, or an array of them), in multiples
    of the text's: large, as far as the card allows"""
    return np.clip(width / em_size(4.5), 1.3, SPEEDUP_FONT)


@dataclass
class CardLook:
    """What the cards share: the size of their pictures, and the wordings that fit under one"""
    width: float  # of a picture
    name_font: float  # the names' font, in em: smaller when the longest name is wider than a picture
    speed_unit: str  # after a speed: the first of SPEED_UNITS that fits
    play_unit: str | None  # during a play, the unit of the speed on its line. None: no room for the speed


def card_figures(race: Race, i: int, speed_unit: str) -> tuple[str, str]:
    """The two texts of a step in a race: its speedup, and its speed. Until its first run is done: how far it is."""
    result, speed = race.results[i], race.speed(i)
    if speed:
        return speedup_text(race, i) or "...", f"{speed_text(speed)} {speed_unit}"
    if result.best == 0:
        # A browser may tick its clock every millisecond only (a page without cross-origin isolation), or less
        # often: a step faster than one tick takes 0 ms
        return "Too fast", "to time"
    if result.best is not None:
        return "...", ""  # the GPU, done before any step counted the iterations of its picture
    if race.running() == i and race.is_computing():
        return f"{result.progress:.0%}", "Computing"
    if i == PYTHON and race.play_max_iter is None and race.sample is None and Race.python_speed_so_far:
        return "1x", f"{ROUGHLY}{speed_text(Race.python_speed_so_far)} {speed_unit}"  # until Python's full run
    return "...", "Waiting"


def play_text(play: Race, i: int, look: CardLook) -> str:
    """A card's line during a play: at the play's limit, the step's speedup, and its speed where the card has room"""
    speedup, speed = card_figures(play, i, look.play_unit or "")
    with_speed = look.play_unit and play.speed(i)
    return f"at {play.play_max_iter}: {speedup}" + (f", {speed}" if with_speed else "")


def speedup_line(text: str, i: int, look: CardLook, alpha: float) -> None:
    """A card's speedup, in a large font, the story of the demo. At its right end, an (i): the card holds more,
    on its back. The speedup is drawn smaller where the two are wider than the picture."""
    font = em_size(float(speedup_font(look.width)))
    imgui.push_font(None, font)
    text_width = imgui.calc_text_size(text).x
    imgui.pop_font()
    room = look.width - imgui.get_style().item_spacing.x - em_size(BADGE_EM)
    with imgui_ctx.begin_horizontal(f"speedup {i}", ImVec2(look.width, font), 0.5):  # as wide as the picture
        imgui.push_font(None, font * min(1.0, 0.98 * room / text_width))
        imgui.push_style_var(imgui.StyleVar_.alpha, alpha)
        imgui.push_text_wrap_pos(-1.0)  # on one line: its font makes it fit
        imgui.text(text)
        imgui.pop_text_wrap_pos()
        imgui.pop_style_var()  # the (i) stays bright on a card that waits
        imgui.pop_font()
        imgui.spring(1)
        info_mark()


def play_line(text: str, i: int, look: CardLook) -> None:
    """A card's line during a play, drawn smaller where it is wider than the picture. Its place keeps the same size
    on every card, whatever its text: the cards stay level, and as wide as their pictures."""
    with imgui_ctx.begin_horizontal(f"play {i}", ImVec2(look.width, imgui.get_text_line_height()), 0.5):
        imgui.push_font(None, em_size(min(1.0, 0.98 * look.width / max(imgui.calc_text_size(text).x, 1.0))))
        imgui.push_text_wrap_pos(-1.0)  # on one line: its font makes it fit
        imgui.text(text)
        imgui.pop_text_wrap_pos()
        imgui.pop_font()


def card_face(i: int, look: CardLook, in_turned_card: bool = False) -> None:
    """A card's front: its step's name, its picture, then the benchmark's figures: its speedup, with the card's (i),
    and its speed. During a play, one more line gives the play's.
    in_turned_card: the front as the turned card's window shows it. Its picture is another copy on the GPU."""
    step, shown = STEPS[i], current_race()  # during a play, the picture is the play's
    result, width = shown.results[i], look.width
    computing = shown.running() == i and shown.is_computing() and result.best is None
    waiting = result.best is None and not computing
    alpha = imgui.get_style().alpha * (0.45 if waiting else 1.0)
    with imgui_ctx.begin_vertical(f"card {i}"):
        imgui.push_style_var(imgui.StyleVar_.alpha, alpha)
        imgui.push_font(None, em_size(look.name_font))
        imgui.text(step.name)
        imgui.pop_font()
        imgui.push_text_wrap_pos(imgui.get_cursor_pos_x() + width)  # a long text under the picture wraps
        picture = imgui.get_cursor_screen_pos()
        if alpha == 0:  # the card that left its place: immvision would draw its picture, whatever the alpha
            imgui.dummy(ImVec2(int(width), int(width) * HEIGHT // WIDTH))
        elif step.on_gpu and GPU is not None:
            imgui.image(imgui.ImTextureRef(GPU.texture_id), (width, width * HEIGHT / WIDTH))
        else:  # also a GPU step that cannot run: its arrays stay as they start, a picture not computed
            immvision.image_display(f"##{step.name}", result.rgb, (int(width), 0),
                                    refresh_image=result.changed or in_turned_card)
        if not in_turned_card:
            result.changed = False
        if computing:
            progress_bar(picture, width, result.progress)
        imgui.pop_style_var()
        lack = step_lack(step)
        speedup, speed = card_figures(BENCHMARK, i, look.speed_unit)
        speedup_line(lack.in_short if lack else speedup, i, look, alpha)
        imgui.push_style_var(imgui.StyleVar_.alpha, alpha)
        imgui.text(lack.reason if lack else speed)
        # The play's line keeps its place in the benchmark, empty: the cards do not move when a play starts
        play_line("" if lack or PLAY is None else play_text(PLAY, i, look), i, look)
        imgui.pop_style_var()
        imgui.pop_text_wrap_pos()


ladder_speeds_since: dict[tuple[int, float], float] = {}  # per step and speed: when the ladder first showed it


def ladder_speed(i: int) -> float | None:
    """A step's speed on the info card's ladder: the benchmark's on this machine, once the step's run has ended"""
    return None if i in BENCHMARK.waiting else BENCHMARK.speed(i)


def ladder_share(i: int) -> float:
    """The height of a step's bar on the info card, as a share of the ladder's: its speed on the log scale. It grows
    to that height when the step's run ends. No speed yet: a stub."""
    speed = ladder_speed(i)
    if not speed:
        return LADDER_STUB
    low, high = (math.log10(s) for s in LADDER_SPEEDS)
    share = float(np.clip((math.log10(speed) - low) / (high - low), LADDER_STUB, 1.0))
    since = ladder_speeds_since.setdefault((i, speed), imgui.get_time())
    grown = 1.0 if hello_imgui.prefers_reduced_motion() else min(1.0, (imgui.get_time() - since) / LADDER_GROW_SECONDS)
    if grown < 1:
        hello_imgui.request_refresh()  # its frames follow each other at once: no idling meanwhile
    return LADDER_STUB + (share - LADDER_STUB) * eased(grown)


def ladder(top: float, bottom: float, width: float) -> None:
    """The info card's bars, one per step, between two heights of the window, from its cursor's left: the speeds of
    this machine, on a log scale. Blue for millions of iterations/s, amber for billions, as in the runs' table."""
    draw, left = imgui.get_window_draw_list(), imgui.get_cursor_screen_pos().x
    gap = 0.03 * width
    bar_width = (width - gap * (len(STEPS) - 1)) / len(STEPS)
    for i in range(len(STEPS)):
        speed, x = ladder_speed(i), left + i * (bar_width + gap)
        if speed:
            color = unit_color("G" if speed >= UNIT_SIZES["G"] else "M")
        else:
            color = imgui.get_color_u32(imgui.Col_.text_disabled)
        draw.add_rect_filled((x, bottom - ladder_share(i) * (bottom - top)), (x + bar_width, bottom), color,
                             min(em_size(0.15), bar_width / 2), imgui.ImDrawFlags_.round_top)
    draw.add_line((left, bottom), (left + width, bottom), imgui.get_color_u32(imgui.Col_.text_disabled))


def info_face(look: CardLook) -> None:
    """The info card's front, as large as a step's card: a title, a line under it where the card has room, the
    steps' speeds as a ladder of bars, and the (i) that says it turns"""
    ways = {5: "Five", 6: "Six"}.get(len(STEPS) - 1, str(len(STEPS) - 1))  # the steps after plain Python
    title_font = float(np.clip(look.width / em_size(7), 0.8 / INFO_TITLE_FONT, 1.0)) * INFO_TITLE_FONT
    ends_font = em_size(0.8)
    imgui.push_font(None, ends_font)
    ends_width = sum(imgui.calc_text_size(text).x for text in LADDER_ENDS) + em_size(0.5)
    imgui.pop_font()
    with imgui_ctx.begin_vertical("info card", ImVec2(look.width, step_card_height), 0.0):  # its texts at the left
        imgui.push_text_wrap_pos(imgui.get_cursor_pos_x() + look.width)
        imgui.push_font(None, em_size(title_font))
        imgui.text("What's this?")
        imgui.pop_font()
        if look.width >= em_size(INFO_SUBTITLE_EM):
            imgui.push_font(None, em_size(0.9))
            imgui.text(f"{ways} ways to speed up a hot loop")
            imgui.pop_font()
        imgui.pop_text_wrap_pos()
        top = imgui.get_cursor_screen_pos().y + imgui.get_style().item_spacing.y
        imgui.spring(1)
        bottom = imgui.get_cursor_screen_pos().y  # the springs' room, as the layout placed it
        ladder(top, bottom, look.width)
        if ends_width <= look.width:
            imgui.push_font(None, ends_font)
            imgui.push_style_color(imgui.Col_.text, imgui.get_style_color_vec4(imgui.Col_.text_disabled))
            with imgui_ctx.begin_horizontal("ladder ends", ImVec2(look.width, 0)):
                imgui.text(LADDER_ENDS[0])
                imgui.spring(1)
                imgui.text(LADDER_ENDS[1])
            imgui.pop_style_color()
            imgui.pop_font()
        with imgui_ctx.begin_horizontal("info mark", ImVec2(look.width, 0)):
            imgui.spring(1)
            info_mark()


def info_ground(box: Box) -> None:
    """The info card's ground, in a box of the current window: a tint of the accent color. It sets the card apart
    from the steps' cards."""
    tint = mix(imgui.get_style_color_vec4(imgui.Col_.window_bg), ImVec4(*ACCENT), FACTS_TINT)
    imgui.get_window_draw_list().add_rect_filled(box[0], box[1], imgui.get_color_u32(tint), em_size(0.4))


def card(i: int, look: CardLook) -> None:
    """A card, in its place among the others: a step's, or the info card. It is a button: a click turns it over. The
    card that is turned left its place: its frame stays there, empty."""
    global step_card_height, info_box
    left_its_place = TURN is not None and TURN.step == i
    # With no alpha, the card takes its room and draws nothing
    imgui.push_style_var(imgui.StyleVar_.alpha, 0.0 if left_its_place else imgui.get_style().alpha)
    if i == INFO_CARD:
        if info_box is not None:
            info_ground(info_box)  # under its texts: at its place of the frame before, known only once it is drawn
        info_face(look)
    else:
        card_face(i, look)
        step_card_height = imgui.get_item_rect_size().y
    imgui.pop_style_var()
    pad = ImVec2(em_size(CARD_PAD_EM), em_size(CARD_PAD_EM))
    card_boxes[i] = (imgui.get_item_rect_min() - pad, imgui.get_item_rect_max() + pad)
    if i == INFO_CARD:
        info_box = card_boxes[i]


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


def card_frames() -> None:
    """The cards' frames, each one a button, lighter under the mouse. A click on a card turns it over. While a card
    is turned, a click on any card sends it back to its place.
    Called out of the cards' layout: there, a button takes a place, and pushes the next card away."""
    global TURN
    for i, (top_left, bottom_right) in card_boxes.items():
        if area_button(f"card {i}", top_left, bottom_right):
            if TURN is None:
                TURN = CardTurn(i)
            else:
                TURN.turns_back = True
        # Under a finger, the frame keeps its color: a touch screen has no pointer that hovers
        under_mouse = imgui.is_item_hovered() and imgui.get_io().mouse_source == imgui.MouseSource.mouse
        lighter = under_mouse and TURN is None
        usual = imgui.get_color_u32((*ACCENT[:3], 0.8)) if i == INFO_CARD else imgui.get_color_u32(imgui.Col_.border)
        color = imgui.get_color_u32(imgui.Col_.text, 0.6) if lighter else usual  # the info card stands apart
        imgui.get_window_draw_list().add_rect(top_left, bottom_right, color, em_size(0.4))


def eased(share: float) -> float:
    """How far a movement is, from the share of its time that has passed: slow at both ends"""
    return share * share * (3 - 2 * share)


def turn_drawing(drawn_in: Box, shown_in: Box, angle: float) -> None:
    """The 3D turn of a card. What the current window drew so far, in a box, moves into another box, turned by this
    angle around that box's vertical axis, and seen in perspective.
    Dear ImGui draws flat triangles, and keeps their corners in one array until the frame ends: NumPy moves them
    all at once. Past a quarter turn, the card shows its back: the back's left side is the front's right side."""
    draw_list, viewport = imgui.get_window_draw_list(), imgui.get_main_viewport()
    # What was drawn leaves its place: nothing may cut it there any more (the window's sides, or a line of a layout)
    everywhere = ImVec4(viewport.pos.x, viewport.pos.y, viewport.pos.x + viewport.size.x,
                        viewport.pos.y + viewport.size.y)
    for n in range(draw_list.cmd_buffer.size()):
        draw_list.cmd_buffer[n].clip_rect = everywhere
    vertices = draw_list.vtx_buffer
    floats = 5  # the size of a vertex, in floats: its position and its place in the texture, then its color
    memory = (ctypes.c_float * (floats * vertices.size())).from_address(vertices.data_address())
    positions = np.ctypeslib.as_array(memory).reshape(-1, floats)[:, :2]
    drawn_center, drawn_size = (drawn_in[0] + drawn_in[1]) * 0.5, drawn_in[1] - drawn_in[0]
    shown_center, shown_size = (shown_in[0] + shown_in[1]) * 0.5, shown_in[1] - shown_in[0]
    across = (positions[:, 0] - drawn_center.x) / drawn_size.x  # from -0.5, the card's left side, to 0.5, its right
    down = (positions[:, 1] - drawn_center.y) / drawn_size.y
    shows_back = angle > math.pi / 2
    behind = across * math.sin(angle) * (-1 if shows_back else 1)  # behind the screen, in widths of the card
    size = EYE / (EYE + behind)  # the perspective: what is farther looks smaller
    positions[:, 0] = shown_center.x + across * abs(math.cos(angle)) * size * shown_size.x
    positions[:, 1] = shown_center.y + down * size * shown_size.y


@cache
def section_text(section: str) -> str:
    """A ::md section of this file, as markdown"""
    return rich_md.resolve_transclusions(f"![[#{section}]]", read_source, __file__)


def card_back(name: str, note: str, height: float) -> None:
    """A card's back, in a window of this height: a name, and a note, in markdown. It leaves the cursor at the
    bottom, where the back's buttons go."""
    imgui.push_font(None, imgui.get_font_size() * PAGE_NAME_FONT)
    imgui.text(name)
    imgui.pop_font()
    cross = icons_fontawesome_6.ICON_FA_XMARK  # at the right of the name: a click sends the card back to its place
    imgui.same_line(imgui.get_window_width() - imgui.get_style().window_padding.x - imgui.calc_text_size(cross).x)
    imgui.text_disabled(cross)
    imgui.spacing()
    rich_md.push_selectable_text(False)  # the back is a button: its text takes no click
    rich_md.render(note)
    rich_md.pop_selectable_text()
    bottom = height - imgui.get_frame_height() - imgui.get_style().window_padding.y
    imgui.set_cursor_pos_y(max(imgui.get_cursor_pos_y(), bottom))


APP_NOTES = ("NumPy",)  # the steps whose note differs in the desktop app: the section "<step> in short, in the app"


def step_note(i: int) -> str:
    """A step in four points, in markdown: its card's back, and the opening of its page. A few notes hold figures of
    this run: the steps after plain Python, and how long Python takes to build a frame of this page."""
    section = STEPS[i].section
    in_app = not IN_BROWSER and section in APP_NOTES
    note = section_text(f"{section} in short, in the app" if in_app else f"{section} in short")
    ways = {5: "five", 6: "six"}.get(len(STEPS) - 1, str(len(STEPS) - 1))
    frame_ms = f"{1000 * draw_seconds:.1f}" if draw_seconds else "..."
    frame_fps = count_text(float(f"{1 / draw_seconds:.2g}")) if draw_seconds else "..."
    return note.replace("WAYS", ways).replace("FRAME_MS", frame_ms).replace("FRAME_FPS", frame_fps)


def step_back(i: int, height: float) -> None:
    """The back of a step's card: its note, and the button that opens its full text"""
    card_back(STEPS[i].name, step_note(i), height)
    if imgui.button(f"{icons_fontawesome_6.ICON_FA_BOOK_OPEN}  How it works"):
        NAV.go(BENCHMARK_PLACE, step=i)


def info_back(height: float) -> None:
    """The info card's back: what the page is, in a few points, and the ways to About and to the demo's files. A
    browser and the desktop app each have their note."""
    if IN_BROWSER:
        card_back("What is this page?", section_text("Info in short"), height)
    else:  # its note names the threads' card as its own title does: with this machine's count
        threads_card = next(step.name for step in STEPS if step.section == "Threads")
        note = section_text("Info in short, in the app").replace("C++ N threads", threads_card)
        card_back("What is this app?", note, height)
    nav_buttons()


def turned_card_box(card_box: Box, cards_box: Box, in_place: bool) -> Box:
    """Where a turned card shows: as large as a note needs, and never smaller than its card.
    in_place: around its card, as far as the cards' frames allow. Or in the middle of the cards, where every turned
    card then shows. Always inside the window."""
    viewport, margin = imgui.get_main_viewport(), em_size(0.75)
    window_min, window_max = viewport.pos + ImVec2(margin, margin), viewport.pos + viewport.size - ImVec2(margin, margin)
    card_size = card_box[1] - card_box[0]
    size = ImVec2(min(max(em_size(TURNED_EM[0]), card_size.x), window_max.x - window_min.x),
                  min(max(em_size(TURNED_EM[1]), card_size.y), window_max.y - window_min.y))
    within = cards_box if in_place else (window_min, window_max)
    around = card_box if in_place else (ImVec2(max(cards_box[0].x, window_min.x), max(cards_box[0].y, window_min.y)),
                                        ImVec2(min(cards_box[1].x, window_max.x), min(cards_box[1].y, window_max.y)))
    top_left = (around[0] + around[1] - size) * 0.5
    for low, high in ((within[0], within[1] - size), (window_min, window_max - size)):  # the window has the last word
        top_left = ImVec2(max(low.x, min(top_left.x, high.x)), max(low.y, min(top_left.y, high.y)))
    return top_left, top_left + size


def turned_card(turn: CardTurn, in_place: bool) -> None:
    """The card that is turned over, in a window of its own, over the cards. On its way, it turns around its vertical
    axis while it glides to the place of a turned card: it shows its front for the first quarter turn, then its
    back. A click on the back sends it back to its place, and so does a click on the cards behind it.
    Called out of the cards' layout, as card_frames(): the button behind the turned card would take a place in it."""
    global TURN
    assert card_look is not None
    seconds = min(imgui.get_io().delta_time, 0.05)  # a late frame (the page idles when nothing moves) skips nothing
    share = 1.0 if hello_imgui.prefers_reduced_motion() else seconds / TURN_SECONDS
    turn.turned = min(1.0, max(0.0, turn.turned + (-share if turn.turns_back else share)))
    if turn.turns_back and turn.turned == 0:
        TURN = None
        return
    on_its_way, way = turn.turned < 1, eased(turn.turned)
    if on_its_way:
        hello_imgui.request_refresh()  # its frames follow each other at once: no idling meanwhile

    boxes, card_box = list(card_boxes.values()), card_boxes[turn.step]
    cards_box = (ImVec2(min(box[0].x for box in boxes), min(box[0].y for box in boxes)),
                 ImVec2(max(box[1].x for box in boxes), max(box[1].y for box in boxes)))
    veil = imgui.get_style_color_vec4(imgui.Col_.window_bg)
    imgui.get_window_draw_list().add_rect_filled(*cards_box, imgui.get_color_u32((veil.x, veil.y, veil.z, VEIL * way)))
    if area_button("the cards behind the turned one", *cards_box):  # between the cards: each card has its own button
        turn.turns_back = True

    turned_box = turned_card_box(card_box, cards_box, in_place)
    shows_back = way > 0.5
    drawn_in = turned_box if shows_back else card_box  # the window's own place: where its content is laid out
    shown_in = (card_box[0] + (turned_box[0] - card_box[0]) * way, card_box[1] + (turned_box[1] - card_box[1]) * way)
    padding = em_size(0.9 if shows_back else CARD_PAD_EM)
    imgui.set_next_window_pos(drawn_in[0])
    imgui.set_next_window_size(drawn_in[1] - drawn_in[0])
    imgui.push_style_var(imgui.StyleVar_.window_rounding, em_size(0.4))
    imgui.push_style_var(imgui.StyleVar_.window_border_size, em_size(0.1))
    imgui.push_style_var(imgui.StyleVar_.window_padding, ImVec2(padding, padding))
    if shows_back:
        imgui.push_style_color(imgui.Col_.window_bg, ground(SHEET_CONTRAST))
        imgui.push_style_color(imgui.Col_.border, ACCENT)
    flags = (imgui.WindowFlags_.no_decoration | imgui.WindowFlags_.no_move | imgui.WindowFlags_.no_saved_settings
             | imgui.WindowFlags_.no_focus_on_appearing | imgui.WindowFlags_.no_nav)
    imgui.begin("##the turned card", None, flags)
    is_info = turn.step == INFO_CARD
    if shows_back:
        if area_button("back", *drawn_in, under_other_items=True):
            turn.turns_back = True
        back, height = info_back if is_info else partial(step_back, turn.step), drawn_in[1].y - drawn_in[0].y
        back(height)
    elif is_info:
        info_ground(drawn_in)
        info_face(card_look)
    else:
        card_face(turn.step, card_look, in_turned_card=True)
    if on_its_way:
        turn_drawing(drawn_in, shown_in, math.pi * way)
    imgui.end()
    if shows_back:
        imgui.pop_style_color(2)
    imgui.pop_style_var(3)


def cards_fit(width: float, height: float) -> tuple[int, float]:
    """How many cards per row, and the width of their pictures: the largest pictures that show all the cards in
    this width and this height, in one, two or three rows"""
    gap, pad, spacing = em_size(CARD_GAP_EM), em_size(CARD_PAD_EM), imgui.get_style().item_spacing.y
    rows = np.array([1, 2, 3])
    per_rows = -(-(1 + len(STEPS)) // rows)  # the cards per row, rounded up: the steps', and the info card
    widths = by_width = (width - 2 * pad - gap * (per_rows - 1)) / per_rows
    card_heights = (height - 2 * pad - gap * (rows - 1)) / rows
    lines = 3  # of text, beside the speedup: its name, its speed, a play's line (the cards stay put when one starts)
    for _ in range(3):  # a card's texts depend a little on its width, through the speedup's font: it settles fast
        texts = em_size() * (lines + speedup_font(widths)) + (lines + 1) * spacing
        widths = np.minimum(by_width, (card_heights - texts) * WIDTH / HEIGHT)
    best = int(widths.argmax())
    return int(per_rows[best]), max(float(widths[best]), em_size(2))


def cards(width: float, height: float) -> None:
    """The info card, then the steps' cards, in rows centered in this width"""
    global card_look
    card_boxes.clear()
    per_row, picture_width = cards_fit(width, height)
    # The names keep to one line: all smaller together, when the longest is wider than a picture
    name_font = min(1.0, 0.95 * picture_width / max(imgui.calc_text_size(step.name).x for step in STEPS))

    def fits(text: str) -> bool:  # on one line, under a picture
        return imgui.calc_text_size(text).x <= picture_width

    speed_unit = next((unit for unit in SPEED_UNITS if fits(f"888 M {unit}")), SPEED_UNITS[-1])
    widest = f"at {max(PLAY_MAX_ITERS)}: {ROUGHLY}{count_text(88_800)}x, 888 M"  # a play's line, at its longest
    play_units = (unit for unit in SPEED_UNITS if fits(f"{widest} {unit}"))
    look = card_look = CardLook(picture_width, name_font, speed_unit, play_unit=next(play_units, None))
    in_order = [INFO_CARD, *range(len(STEPS))]
    for first in range(0, len(in_order), per_row):
        imgui.spring(0, em_size(CARD_GAP_EM if first else CARD_PAD_EM))  # between two rows, or above the first
        with imgui_ctx.begin_horizontal(f"row {first}", ImVec2(width, 0)):
            imgui.spring(1, 0)
            for place, i in enumerate(in_order[first:first + per_row]):
                if place > 0:
                    imgui.spring(0, em_size(CARD_GAP_EM))
                card(i, look)
            imgui.spring(1, 0)


def band(width: float) -> None:
    """The band under the cards: the benchmark, or a play at one of the limits of iterations, and Run again"""
    global PLAY
    imgui.push_style_color(imgui.Col_.child_bg, ground(BAND_CONTRAST))
    imgui.push_style_var(imgui.StyleVar_.child_rounding, em_size(0.4))
    flags = imgui.ChildFlags_.always_use_window_padding | imgui.ChildFlags_.auto_resize_y
    if imgui.begin_child("band", ImVec2(width, 0), flags):
        with imgui_kit.flow("band"):
            style, labels = imgui.get_style(), [str(max_iter) for max_iter in PLAY_MAX_ITERS]
            # "Iterations" before the limits, where it fits on the band's first line
            first_line = (imgui.calc_text_size("Benchmark").x + 2 * style.frame_padding.x + style.item_spacing.x
                          + imgui.calc_text_size("Iterations").x + style.item_spacing.x
                          + imgui_kit.segmented_switch_width(labels))
            with_label = first_line <= imgui.get_content_region_avail().x

            imgui_kit.flow_next()  # the benchmark: in the accent color while the cards show it alone
            if PLAY is None:
                accent_button("Benchmark")
            elif imgui.button("Benchmark"):
                PLAY = None
                if GPU is not None:  # the GPU keeps one picture: the benchmark's is computed again
                    GPU.draw(*grid(), FAST_MAX_ITER)

            imgui_kit.flow_next()  # or a play: all the steps at one of these limits
            imgui.begin_group()
            if with_label:
                imgui.align_text_to_frame_padding()
                imgui.text("Iterations")
                imgui.same_line()
            imgui.begin_disabled(BENCHMARK.running() is not None)  # a play starts once the benchmark is done
            play_max_iter = current_race().play_max_iter
            choice = PLAY_MAX_ITERS.index(play_max_iter) if play_max_iter else -1  # -1: no limit is filled
            # The current limit in the accent color, as the Benchmark button when it is the choice: one blue item
            changed, choice = accent_switch("##iterations", choice, labels)
            if changed:
                PLAY = Race(PLAY_MAX_ITERS[choice])
            imgui.end_disabled()
            imgui.end_group()

            imgui_kit.flow_next()
            if imgui.button(icons_fontawesome_6.ICON_FA_ARROW_ROTATE_RIGHT):
                current_race().start()
            imgui.set_item_tooltip("Run again")
    imgui.end_child()
    imgui.pop_style_var()
    imgui.pop_style_color()


def race(width: float, height: float) -> None:
    """The cards, and the band at the bottom of this height"""
    global band_height
    with imgui_ctx.begin_vertical("race", ImVec2(width, height)):
        cards(width, height - band_height - em_size(CARD_GAP_EM))
        imgui.spring()
        band(width)
        band_height = imgui.get_item_rect_size().y


def files_view() -> None:
    """One of the demo's files, in full. Above it: where else the code is, and the list of the files."""
    rich_md.render(f"""
        The code of this demo: browse its files below, see them [on GitHub]({GITHUB_URL}), or
        [edit and run the demo in the playground]({PLAYGROUND_URL}).
        """)
    if not IN_BROWSER:
        dimmed_text(f"On this machine: {HERE}")
    with imgui_kit.flow("files"):
        for name in SOURCES:
            imgui_kit.flow_next()
            if name == NAV.file:
                accent_button(name)
            elif imgui.button(name):
                NAV.file, NAV.just_opened = name, True
    rich_md.render_file(str(HERE / NAV.file))


@contextmanager
def tinted_box(str_id: str) -> Iterator[None]:
    """A box as wide as the room it has, and as tall as what is drawn in it, on a tint of the accent color"""
    imgui.push_style_color(imgui.Col_.child_bg, mix(ground(SHEET_CONTRAST), ImVec4(*ACCENT), FACTS_TINT))
    imgui.push_style_var(imgui.StyleVar_.child_rounding, em_size(0.4))
    flags = imgui.ChildFlags_.always_use_window_padding | imgui.ChildFlags_.auto_resize_y
    imgui.begin_child(str_id, ImVec2(0, 0), flags)
    imgui.pop_style_var()
    imgui.pop_style_color()
    try:
        yield
    finally:
        imgui.end_child()


def best_run(i: int) -> None:
    """Under a step's title: its best run in the race that the cards show, worked out from the pixels to the speed.
    Nothing until that run is done."""
    race = current_race()
    max_iter, best, speed = race.max_iter(i), race.results[i].best, race.speed(i)
    if not best or not speed:
        return
    with tinted_box("best run"):
        rich_md.render(f"*Its best run.* The picture has {count_text(WIDTH * HEIGHT)} pixels. Each one is iterated "
                       f"until it escapes, {max_iter} times at most. That makes **{speed_text(WORK[max_iter])} "
                       f"iterations**, done in "
                       f"**{seconds_text(best)}**: {speed_text(speed)} iterations per second.")


def keep_tag_characters(typed: imgui.InputTextCallbackData) -> int:
    """The callback of the tag's text input, for each character typed and at each frame: it keeps the characters
    that a tag may hold, and no more of them than a tag's length"""
    if typed.event_flag == imgui.InputTextFlags_.callback_char_filter:
        return 0 if speed_runs.clean_tag(chr(typed.event_char)) else 1  # 1 drops the character
    if typed.buf_text_len > speed_runs.MAX_TAG:
        typed.delete_chars(speed_runs.MAX_TAG, typed.buf_text_len - speed_runs.MAX_TAG)
    return 0


def own_run_box(own: dict[str, Any] | None) -> None:
    """This machine's run: what the page tells of the machine, its name, an optional tag, and the button that shares
    it. The name is the page's guess from the hardware, in a field: the visitor may type a better one."""
    with tinted_box("own run"):
        if own is None:
            rich_md.render("*Your run.* The benchmark is still running.")
            return
        rich_md.render(f"*Your run.* {speed_runs.machine_text(own)}")
        guess = speed_runs.run_from_json(own | {"id": 0, "name": "", "created": ""}).hardware_name()
        imgui.align_text_to_frame_padding()
        imgui.text_disabled(icons_fontawesome_6.ICON_FA_PEN)  # the name can be edited: a filled field reads as fixed
        imgui.same_line()
        imgui.set_next_item_width(min(imgui.get_content_region_avail().x, em_size(16)))
        was_typed, typed = imgui.input_text_with_hint("##machine", "a name for this machine", RUNS.name or guess)
        if was_typed:  # emptied, or typed back as it was: the guess, which the list builds by itself
            RUNS.name = "" if typed.strip() in ("", guess) else typed.strip()[:speed_runs.MAX_TYPED_NAME]
        imgui.set_next_item_width(em_size(9))
        flags = imgui.InputTextFlags_.callback_char_filter | imgui.InputTextFlags_.callback_always
        _, RUNS.tag = imgui.input_text_with_hint("##tag", "a tag (optional)", RUNS.tag, flags, keep_tag_characters)
        dimmed_text(f"In the list: {own_as_run(own).shown_name()}")  # plain text: a tag may hold markdown's signs
        imgui.begin_disabled(RUNS.sending is not None)
        if accent_button("Send my results"):
            RUNS.send(own)
        imgui.end_disabled()
        imgui.same_line()
        if RUNS.sending is not None:
            imgui.text("Sending...")
        elif RUNS.send_error:
            imgui.text_colored(ImVec4(1.0, 0.4, 0.4, 1.0), f"Not sent: {RUNS.send_error}")
        elif RUNS.own_id is not None:
            imgui.text("Shared. Send again to replace it.")
        else:
            imgui.text("")
        dimmed_text("What is sent: the speeds, the first line above, the name and the tag. Nothing leaves this "
                    "machine before your click.")


def choice_combo(str_id: str, all_label: str, choices: list[str], current: str) -> str:
    """A list of choices that drops down, the first one for all of them (its value is ""). Returns the choice."""
    imgui.set_next_item_width(em_size(9))
    if imgui.begin_combo(str_id, current or all_label):
        for choice in ["", *choices]:
            if imgui.selectable(choice or all_label, choice == current)[0]:
                current = choice
        imgui.end_combo()
    return current


def runs_filters(runs: list[speed_runs.Run]) -> list[speed_runs.Run]:
    """The plot's kind, and the filters that the plot and the table share, in a row that wraps. Returns the runs
    that pass the filters."""
    with imgui_kit.flow("runs filters"):
        imgui_kit.flow_next()
        _, LOOK.kind = accent_switch("##plot kind", LOOK.kind, PLOT_KINDS)
        imgui_kit.flow_next()
        if LOOK.kind == YOU_ARE_HERE:
            LOOK.here_step = choice_combo("##here step", "All steps", SPEED_TITLES, LOOK.here_step)
        else:
            _, scale = accent_switch("##plot scale", int(LOOK.linear), ["Log", "Linear"])
            LOOK.linear = scale == 1
        imgui_kit.flow_next()
        _, LOOK.device = accent_switch("##device", LOOK.device, DEVICE_FILTERS)
        imgui_kit.flow_next()
        LOOK.runs_in = choice_combo("##runs in", "All browsers", sorted({run.runs_in_family() for run in runs}),
                                    LOOK.runs_in)
        imgui_kit.flow_next()
        LOOK.system = choice_combo("##system", "All systems", sorted({run.system for run in runs}), LOOK.system)
    return [run for run in runs if LOOK.shows(run)]


def run_line(label: str, speeds: list[float | None], color: tuple[float, float, float, float]) -> None:
    """A run in the plot: a line across the steps, with a dot at each. It stops at a step that did not run."""
    xs = np.arange(len(speeds), dtype=np.float64)
    ys = np.array([speed or np.nan for speed in speeds], np.float64)
    implot.plot_line(label, xs, ys, implot.Spec(line_color=ImVec4(*color), line_weight=em_size(0.16),
                                                marker=implot.Marker_.circle, marker_size=em_size(0.25)))


def linear_ticks(top: float) -> list[float]:
    """From 0 to `top`, three to six round values: 0, 500 G, 1 T, 1.5 T"""
    decade = 10.0 ** np.floor(np.log10(top))
    step = next(decade * share for share in (2, 1, 0.5, 0.2, 0.1) if top / (decade * share) >= 3)
    return [float(tick) for tick in np.arange(0.0, top, step)]


def runs_plot(own: dict[str, Any] | None, runs: list[speed_runs.Run]) -> None:
    """The speeds across the steps, on a log scale, or a linear one. The shared runs are dots, or lines. This
    machine's run is a line in the accent color, and the run picked in the table a line in orange."""
    flags = implot.Flags_.no_inputs | implot.Flags_.no_menus | implot.Flags_.no_box_select
    has_room = imgui.get_content_region_avail().x >= em_size(RUNS_PLOT_NAMES_EM)  # for the steps' names in full
    is_tight = imgui.get_content_region_avail().x < em_size(RUNS_PLOT_TIGHT_EM)  # even their short names touch
    imgui.push_font(None, imgui.get_font_size() * (RUNS_TABLE_FONT if is_tight else 1.0))
    if not implot.begin_plot("##shared runs plot", ImVec2(-1, em_size(RUNS_PLOT_EM)), flags):
        imgui.pop_font()
        return
    steps = np.arange(len(speed_runs.SPEEDS), dtype=np.float64)
    own_speeds = [own[speed] for speed in speed_runs.SPEEDS] if own is not None else []
    implot.setup_axes("", "iterations/s" if LOOK.linear else "iterations/s, log scale",
                      implot.AxisFlags_.no_grid_lines, implot.AxisFlags_.none)
    implot.setup_axis_limits(implot.ImAxis_.x1, -0.5, len(steps) - 0.5, implot.Cond_.always)
    if LOOK.linear:  # up to the fastest speed shown: on this scale, the slow steps all lie on the axis
        fastest = max([speed or 0.0 for run in runs for speed in run.speeds] + [speed or 0.0 for speed in own_speeds])
        top = 1.05 * fastest if fastest else PLOT_SPEEDS[1]
        ticks = linear_ticks(top)
        implot.setup_axis_limits(implot.ImAxis_.y1, 0.0, top, implot.Cond_.always)
    else:  # a fixed range: a filter leaves the axis in place
        ticks = [10.0 ** power for power in range(6, 14)]
        implot.setup_axis_scale(implot.ImAxis_.y1, implot.Scale_.log10)
        implot.setup_axis_limits(implot.ImAxis_.y1, PLOT_SPEEDS[0], PLOT_SPEEDS[1], implot.Cond_.always)
    names = ["Python" if has_room else "Py", "NumPy", "JS", "C++", "Threads" if has_room else "Thr.", "Tuned", "GPU"]
    assert len(names) == len(steps)  # ImPlot reads a name per tick, and does not check that it has one
    implot.setup_axis_ticks(implot.ImAxis_.x1, steps.tolist(), names, False)
    implot.setup_axis_ticks(implot.ImAxis_.y1, ticks,
                            [speed_text(tick).replace(".0", "") if tick else "0" for tick in ticks], False)
    implot.setup_legend(implot.Location_.north_west, implot.LegendFlags_.no_buttons | implot.LegendFlags_.no_menus)

    if runs:
        ink = imgui.get_style_color_vec4(imgui.Col_.text)
        crowded = 2 if len(runs) > 300 else 1 if len(runs) > 30 else 0  # the more runs, the fainter each one
        speeds = np.array([[speed or np.nan for speed in run.speeds] for run in runs], np.float64)
        if LOOK.kind == AS_LINES:  # one call for all the lines: a NaN after each run stops its line
            xs = np.tile(np.append(steps, np.nan), len(runs))
            ys = np.hstack([speeds, np.full((len(runs), 1), np.nan)]).ravel()
            color = ImVec4(ink.x, ink.y, ink.z, (0.55, 0.3, 0.1)[crowded])
            implot.plot_line("Others", xs, ys, implot.Spec(line_color=color))
        else:  # a run's dots stand a little aside, the same way at each step: the dots of a step do not pile up
            aside = np.array([run.id * 0.618 % 1.0 - 0.5 for run in runs]) * 0.5
            xs, ys = (steps[None, :] + aside[:, None]).ravel(), speeds.ravel()
            color = ImVec4(ink.x, ink.y, ink.z, (0.8, 0.55, 0.3)[crowded])
            dots = implot.Spec(marker=implot.Marker_.circle, marker_size=em_size((0.25, 0.18, 0.13)[crowded]),
                               marker_fill_color=color, marker_line_color=color, line_weight=0.0)
            implot.plot_scatter("Others", xs[~np.isnan(ys)], ys[~np.isnan(ys)], dots)
    picked = next((run for run in runs if run.id == LOOK.picked_id), None)
    if picked is not None:
        run_line(picked.shown_name(), picked.speeds, PICKED)
    if own is not None:
        run_line("You", own_speeds, ACCENT)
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


def here_all_steps(own_speeds: list[float | None] | None, runs: list[speed_runs.Run], crowded: int) -> None:
    """You are here, on every step at once: a line per step, from its slowest run at the left to its fastest at the
    right, a dot per run, and this machine's mark, with the share of the other runs that it beats. Under the
    plot, the average of these shares."""
    titles = SPEED_TITLES if imgui.get_content_region_avail().x >= em_size(RUNS_PLOT_NAMES_EM) else SPEED_SHORT_TITLES
    rows = np.arange(len(titles), dtype=np.float64)[::-1]  # the first step at the top
    shares: list[int] = []
    flags = implot.Flags_.no_inputs | implot.Flags_.no_menus | implot.Flags_.no_box_select | implot.Flags_.no_legend
    if implot.begin_plot("##you are here", ImVec2(-1, em_size(RUNS_PLOT_EM)), flags):
        implot.setup_axes("", "", implot.AxisFlags_.no_decorations, implot.AxisFlags_.no_grid_lines)
        implot.setup_axis_limits(implot.ImAxis_.x1, -0.06, 1.24, implot.Cond_.always)  # room for the shares
        implot.setup_axis_limits(implot.ImAxis_.y1, -0.6, len(titles) - 0.4, implot.Cond_.always)
        implot.setup_axis_ticks(implot.ImAxis_.y1, rows[::-1].tolist(), titles[::-1], False)
        others_spec, you_spec = here_marks(crowded)
        xs, ys, own_xs, own_ys = [], [], [], []
        for step, row in enumerate(rows):
            others = [speed for run in runs if (speed := run.speeds_to_rank()[step])]
            own = own_speeds[step] if own_speeds else None
            every = others + ([own] if own else [])
            if not every:
                continue
            slowest, fastest = np.log10(min(every)), np.log10(max(every))

            def place(speed: float, slowest: float = slowest, fastest: float = fastest) -> float:
                return float((np.log10(speed) - slowest) / (fastest - slowest)) if fastest > slowest else 0.5

            implot.plot_line(f"##line {step}", np.array([0.0, 1.0]), np.array([row, row]),
                             implot.Spec(line_color=imgui.get_style_color_vec4(imgui.Col_.border)))
            xs += [place(speed) for speed in others]
            ys += [float(row)] * len(others)
            share = share_beaten(own, others) if own else None
            if own:
                own_xs.append(place(own))
                own_ys.append(float(row))
            if share is not None:
                shares.append(share)
                implot.plot_text(f"{share}%", 1.13, float(row))
        if xs:
            implot.plot_scatter("Others", np.array(xs), np.array(ys), others_spec)
        if own_xs:
            implot.plot_scatter("You", np.array(own_xs), np.array(own_ys), you_spec)
        implot.end_plot()
    if own_speeds is None:
        dimmed_text("Each line runs from the slowest run of a step to its fastest. Your mark comes with your run.")
    elif shares:
        imgui.text_wrapped(f"Over these {len(shares)} steps, you are faster than {round(sum(shares) / len(shares))}% of "
                           "the other runs, on average.")
        dimmed_text("Each line runs from the slowest run of a step to its fastest. At its right: the share of the "
                    "other runs that you beat.")
    else:
        dimmed_text("No other run to compare with yet.")


def here_one_step(step: int, own_speeds: list[float | None] | None, runs: list[speed_runs.Run], crowded: int) -> None:
    """You are here, on one step: every run on a line of speeds, on a log scale. The runs that fall at the same
    place pile up. Above the plot: this machine's speed, and the share of the other runs that it beats."""
    others = [speed for run in runs if (speed := run.speeds_to_rank()[step])]
    own = own_speeds[step] if own_speeds else None
    share = share_beaten(own, others) if own else None
    if own and share is not None:
        imgui.text_wrapped(f"{SPEED_TITLES[step]}: {speed_text(own)} iterations/s, faster than {share}% of the other "
                           "runs.")
    elif own:
        imgui.text_wrapped(f"{SPEED_TITLES[step]}: {speed_text(own)} iterations/s. No other run to compare with yet.")
    else:
        dimmed_text(f"{SPEED_TITLES[step]}: no speed of yours for this step" + (" yet." if own_speeds is None else "."))
    every = others + ([own] if own else [])
    flags = implot.Flags_.no_inputs | implot.Flags_.no_menus | implot.Flags_.no_box_select | implot.Flags_.no_legend
    if not every or not implot.begin_plot("##you are here", ImVec2(-1, em_size(RUNS_PLOT_EM)), flags):
        return
    slowest, fastest = min(every) / 1.25, max(every) * 1.25
    # Round ticks: 1, 2 and 5 times a power of 10, or the powers of 10 alone where they would be too many
    ticks = [m * 10.0 ** power for power in range(int(np.floor(np.log10(slowest))), int(np.ceil(np.log10(fastest))) + 1)
             for m in (1, 2, 5) if slowest <= m * 10.0 ** power <= fastest]
    if len(ticks) > 5:
        ticks = [tick for tick in ticks if float(np.log10(tick)).is_integer()]
    # The runs that fall in the same slot of the line pile up
    slots = np.floor(60 * (np.log10(others) - np.log10(slowest)) / (np.log10(fastest) - np.log10(slowest))).astype(int)
    levels = [1 + int(np.sum(slots[:k] == slot)) for k, slot in enumerate(slots)]
    implot.setup_axes("iterations/s, log scale", "", implot.AxisFlags_.none, implot.AxisFlags_.no_decorations)
    implot.setup_axis_scale(implot.ImAxis_.x1, implot.Scale_.log10)
    implot.setup_axis_limits(implot.ImAxis_.x1, slowest, fastest, implot.Cond_.always)
    implot.setup_axis_limits(implot.ImAxis_.y1, -1.0, max(levels + [6]) + 1.0, implot.Cond_.always)
    if ticks:
        implot.setup_axis_ticks(implot.ImAxis_.x1, ticks, [speed_text(tick).replace(".0", "") for tick in ticks], False)
    others_spec, you_spec = here_marks(crowded)
    if others:
        implot.plot_scatter("Others", np.array(others, np.float64), np.array(levels, np.float64), others_spec)
    if own:
        implot.plot_scatter("You", np.array([own], np.float64), np.array([0.0]), you_spec)
    implot.end_plot()


def here_plot(own: dict[str, Any] | None, runs: list[speed_runs.Run]) -> None:
    """You are here: this machine's place among the shared runs that pass the filters, on every step, or on the
    one chosen"""
    own_speeds = own_as_run(own).speeds_to_rank() if own is not None else None
    crowded = 2 if len(runs) > 300 else 1 if len(runs) > 30 else 0  # the more runs, the fainter each one
    if LOOK.here_step:
        here_one_step(SPEED_TITLES.index(LOOK.here_step), own_speeds, runs, crowded)
    else:
        here_all_steps(own_speeds, runs, crowded)


def own_as_run(own: dict[str, Any]) -> speed_runs.Run:
    """This machine's run as a row of the table, where it comes first, shared or not"""
    return speed_runs.run_from_json(own | {"id": 0, "name": RUNS.name, "tag": RUNS.tag, "created": ""})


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


def where_it_ran(run: speed_runs.Run) -> str:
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


def speed_cell(top_left: ImVec2, width: float, speed: float, unit: str, at_right: bool) -> None:
    """A speed in a table: its number, in its column's unit, and under it a thin bar on its track. The bar is the
    longer the faster, on one log scale for every column (BAR_SPEEDS): from Python to the GPU, the jump shows as a
    length. Its color tells the unit. at_right: the number at the right of this width, as numbers in a column."""
    draw, font_size = imgui.get_window_draw_list(), imgui.get_font_size()
    number = speed_in_unit(speed, unit)
    x = top_left.x + (width - imgui.calc_text_size(number).x if at_right else 0.0)
    draw.add_text(ImVec2(x, top_left.y), imgui.get_color_u32(imgui.Col_.text), number)
    slowest, fastest = np.log10(BAR_SPEEDS)
    share = float(np.clip((np.log10(speed) - slowest) / (fastest - slowest), 0.015, 1.0))  # a slow one still shows
    bar_top = top_left.y + imgui.get_text_line_height() + 0.15 * font_size
    bar_bottom, rounding = bar_top + BAR_EM * font_size, 0.07 * font_size
    draw.add_rect_filled(ImVec2(top_left.x, bar_top), ImVec2(top_left.x + width, bar_bottom),
                         imgui.get_color_u32(imgui.Col_.text, 0.15), rounding)  # the track
    draw.add_rect_filled(ImVec2(top_left.x, bar_top), ImVec2(top_left.x + share * width, bar_bottom),
                         unit_color(unit), rounding)


def sort_from_slanted_title(slanted: range, sorted_column: int, direction: imgui.SortDirection) -> None:
    """A click on a slanted title sorts by its column: the fastest first, then the slowest first, then no more.
    Dear ImGui sorts from the row under these titles only. Called inside the table, once its titles are drawn.
    slanted: the columns with a slanted title. sorted_column, direction: the table's present sort (-1: none)."""
    column = imgui.table_get_hovered_column()  # under a slanted title, it follows the slant
    is_over_slanted_titles = imgui.internal.table_get_hovered_row() == 0  # their row is the table's first
    if not (is_over_slanted_titles and imgui.is_mouse_clicked(0) and column in slanted):
        return
    order = [imgui.SortDirection.descending, imgui.SortDirection.ascending, imgui.SortDirection.none]
    following = order[(order.index(direction) + 1) % len(order)] if column == sorted_column else order[0]
    imgui.internal.table_set_column_sort_direction(column, following, False)


def runs_table(own: dict[str, Any] | None, runs: list[speed_runs.Run]) -> None:
    """The runs in a table, a machine per row: its name, over its system and its browser, then its speeds, each
    over its bar. A column has one unit, told in its title: its cells hold numbers only. This machine's run comes
    first, shared or not. A click on another row picks its run: the plot draws its line. The speeds' titles are
    slanted, over columns as narrow as a speed, and the Machine column takes the room they leave. A click on a title
    sorts the table."""
    flags = (imgui.TableFlags_.sortable | imgui.TableFlags_.sort_tristate | imgui.TableFlags_.row_bg
             | imgui.TableFlags_.borders_inner | imgui.TableFlags_.no_borders_in_body | imgui.TableFlags_.scroll_y
             | imgui.TableFlags_.sizing_fixed_fit)
    height = max(imgui.get_content_region_avail().y, em_size(RUNS_TABLE_EM))
    if not imgui.begin_table("##shared runs", 1 + len(SPEED_TITLES) + 1, flags, ImVec2(0, height)):
        return
    imgui.table_setup_scroll_freeze(0, 2)  # the titles stay in view: the slanted ones, and the row under them
    imgui.table_setup_column("Machine", imgui.TableColumnFlags_.width_stretch)
    speed_flags = (imgui.TableColumnFlags_.angled_header | imgui.TableColumnFlags_.no_resize
                   | imgui.TableColumnFlags_.prefer_sort_descending | imgui.TableColumnFlags_.width_fixed)
    titles = [f"{title} ({unit}/s)" for title, unit in zip(SPEED_TITLES, SPEED_UNITS_IN_TABLE, strict=True)]
    speed_width = imgui.calc_text_size(count_text(8880)).x  # the widest number: four digits
    for title in titles:
        imgui.table_setup_column(title, speed_flags, speed_width)
    # An empty last column: the last slanted title leans over it, by less than the longest title's width
    imgui.table_setup_column("", imgui.TableColumnFlags_.width_fixed | imgui.TableColumnFlags_.no_resize
                             | imgui.TableColumnFlags_.no_sort,
                             max(imgui.calc_text_size(title).x for title in titles))
    # The slanted titles, each in the color of its column's unit (imgui.table_angled_headers_row() draws them all
    # in the text's color)
    ground_color = imgui.get_color_u32(imgui.Col_.table_header_bg)
    slanted = [imgui.internal.TableHeaderData(1 + k, unit_color(unit), ground_color, ground_color)
               for k, unit in enumerate(SPEED_UNITS_IN_TABLE)]
    try:
        imgui.internal.table_angled_headers_row_ex(imgui.get_id("##slanted titles"),
                                                   imgui.get_style().table_angled_headers_angle, 0.0, slanted)
    except TypeError:  # imgui-bundle 1.93.101 and older: the call takes one title, not a list
        imgui.table_angled_headers_row()  # the titles in the text's color
    imgui.table_headers_row()

    runs = list(runs)
    sorted_column, direction = -1, imgui.SortDirection.none  # as the server lists them: the newest first
    specs = imgui.table_get_sort_specs()
    if specs is not None and specs.specs_count > 0:
        spec = specs.get_specs(0)
        sorted_column, direction = spec.column_index, spec.get_sort_direction()
        by_name = lambda run: run.shown_name().lower()  # noqa: E731
        by_speed = lambda run: run.speeds[sorted_column - 1] or 0.0  # noqa: E731
        runs.sort(key=by_name if sorted_column == 0 else by_speed, reverse=direction == imgui.SortDirection.descending)
    sort_from_slanted_title(range(1, 1 + len(SPEED_TITLES)), sorted_column, direction)
    if own is not None:
        runs.insert(0, own_as_run(own))

    line_height, text = imgui.get_text_line_height(), imgui.get_style_color_vec4(imgui.Col_.text)
    ink = imgui.get_color_u32(text)
    faint_ink = imgui.get_color_u32(ImVec4(text.x, text.y, text.z, 0.65 * text.w))  # under the name: still easy to read
    clipper = imgui.ListClipper()  # only the rows in view are drawn: the list can hold a thousand
    clipper.begin(len(runs))
    while clipper.step():
        for row in range(clipper.display_start, clipper.display_end):
            run, is_own = runs[row], own is not None and row == 0
            imgui.table_next_row()
            imgui.table_next_column()
            corner, width = imgui.get_cursor_screen_pos(), imgui.get_content_region_avail().x
            two_lines = ImVec2(0, 2 * line_height)
            if is_own:
                tint = mix(ground(SHEET_CONTRAST), ImVec4(*ACCENT), 2 * FACTS_TINT)
                imgui.table_set_bg_color(imgui.TableBgTarget_.row_bg0, imgui.get_color_u32(tint))
                imgui.dummy(ImVec2(width, two_lines.y))
            elif imgui.selectable(f"##{run.id}", run.id == LOOK.picked_id, imgui.SelectableFlags_.span_all_columns,
                                  two_lines)[0]:
                LOOK.picked_id = None if run.id == LOOK.picked_id else run.id
            # The machine's two lines are drawn over its row, which is one item to click
            draw_list = imgui.get_window_draw_list()
            draw_list.add_text(corner, ink, fitting(("You: " if is_own else "") + run.shown_name(), width))
            draw_list.add_text(corner + ImVec2(0, line_height), faint_ink, fitting(where_it_ran(run), width))
            for speed, unit in zip(run.speeds, SPEED_UNITS_IN_TABLE, strict=True):
                imgui.table_next_column()
                if speed:  # beside the middle of the machine's two lines
                    centered = imgui.get_cursor_screen_pos() + ImVec2(0, (two_lines.y - speed_cell_height()) / 2)
                    speed_cell(centered, imgui.get_content_region_avail().x, speed, unit, at_right=True)
    imgui.end_table()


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
    """The titles of the two-line table, one per step, each with its column's unit ("Python M/s"), in the unit's
    color. unit_under: the unit stands under its title. A click on a title sorts by its step: the fastest first,
    then the slowest first, then no more. A triangle after the title tells the order."""
    left, line = imgui.get_cursor_pos_x(), imgui.get_text_line_height()
    draw = imgui.get_window_draw_list()
    for step, title in enumerate(titles):
        if step > 0:
            imgui.same_line()
        imgui.set_cursor_pos_x(left + edges[step])
        corner, unit = imgui.get_cursor_screen_pos(), SPEED_UNITS_IN_TABLE[step]
        size = ImVec2(edges[step + 1] - edges[step], (2 if unit_under else 1) * line)
        if imgui.selectable(f"##sort {step}", False, 0, size)[0]:
            if LOOK.sort_step != step:
                LOOK.sort_step, LOOK.fastest_first = step, True
            elif LOOK.fastest_first:
                LOOK.fastest_first = False
            else:
                LOOK.sort_step = None
        # The title and its unit are drawn over the item that takes the click
        title_end = corner.x + imgui.calc_text_size(title).x
        unit_at = ImVec2(corner.x, corner.y + line) if unit_under else ImVec2(title_end + imgui.calc_text_size(" ").x,
                                                                             corner.y)
        draw.add_text(corner, unit_color(unit), title)
        draw.add_text(unit_at, unit_color(unit), f"{unit}/s")
        if LOOK.sort_step == step:  # the triangle points down when the fastest come first
            half = 0.22 * imgui.get_font_size()
            first_line_end = title_end if unit_under else unit_at.x + imgui.calc_text_size(f"{unit}/s").x
            x = first_line_end + 0.5 * SORT_MARK_EM * imgui.get_font_size()
            y = corner.y + 0.5 * line
            points = ([ImVec2(x - half, y - half), ImVec2(x + half, y - half), ImVec2(x, y + half)]
                      if LOOK.fastest_first else
                      [ImVec2(x - half, y + half), ImVec2(x, y - half), ImVec2(x + half, y + half)])
            draw.add_triangle_filled(points[0], points[1], points[2], imgui.get_color_u32(imgui.Col_.text))


def runs_two_lines(own: dict[str, Any] | None, runs: list[speed_runs.Run]) -> None:
    """The runs, two lines per machine: what it is, then its speeds under the steps' titles, each over its bar. A
    title's color tells its column's unit. Nothing scrolls sideways, whatever the window's width. This machine's run
    comes first, shared or not. A click on another machine picks its run: the plot draws its line."""
    runs = list(runs)
    if LOOK.sort_step is not None:  # else as the server lists them: the newest first
        step = LOOK.sort_step
        runs.sort(key=lambda run: run.speeds[step] or 0.0, reverse=LOOK.fastest_first)
    if own is not None:
        runs.insert(0, own_as_run(own))

    line_height, margin = imgui.get_text_line_height(), 0.25 * imgui.get_font_size()
    row_height = line_height + speed_cell_height() + 2 * margin
    # The titles' shape is chosen for the width that a scroll bar would leave: it decides their height
    narrowest = imgui.get_content_region_avail().x - imgui.get_style().scrollbar_size
    titles, unit_under, _ = two_line_columns(narrowest)
    titles_height = (2 if unit_under else 1) * line_height + imgui.get_style().item_spacing.y
    height = max(imgui.get_content_region_avail().y - titles_height, em_size(RUNS_TABLE_EM))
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
    imgui.begin_child("##shared runs, two lines", ImVec2(0, height))
    draw_list = imgui.get_window_draw_list()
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
            elif imgui.selectable(f"##{run.id}", run.id == LOOK.picked_id, 0, size)[0]:
                LOOK.picked_id = None if run.id == LOOK.picked_id else run.id
            # The texts are drawn over the machine's two lines, which are one item to click
            where = f", {where_it_ran(run)}"
            name = ("You: " if is_own else "") + run.shown_name()
            name = fitting(name, width - imgui.calc_text_size(where).x)  # the name gives way: the rest is short
            draw_list.add_text(corner + ImVec2(0, margin), ink, name)
            draw_list.add_text(corner + ImVec2(imgui.calc_text_size(name).x, margin), faint_ink, where)
            for step, speed in enumerate(run.speeds):
                if speed:
                    at = corner + ImVec2(edges[step], margin + line_height)
                    speed_cell(at, edges[step + 1] - edges[step] - 2 * margin, speed, SPEED_UNITS_IN_TABLE[step],
                               at_right=False)
    imgui.end_child()
    imgui.pop_style_var()


def runs_view() -> None:
    """The comparison with other machines: this machine's run, which a button shares, then the runs that others
    shared, in a plot and in a table"""
    rich_md.render("### Compare with other machines")
    own = own_run()
    own_run_box(own)
    others = [run for run in RUNS.runs if run.id != RUNS.own_id]  # this machine's former run: the present one shows
    shown = runs_filters(others)
    if LOOK.kind == YOU_ARE_HERE:
        here_plot(own, shown)
    else:
        runs_plot(own, shown)
    imgui.begin_disabled(RUNS.loading is not None)
    if imgui.button(icons_fontawesome_6.ICON_FA_ARROW_ROTATE_RIGHT + "##load the runs again"):
        RUNS.load()
    imgui.end_disabled()
    imgui.same_line()
    imgui.set_next_item_width(min(imgui.get_content_region_avail().x, em_size(16)))
    _, LOOK.search = imgui.input_text_with_hint("##search", "Search a machine", LOOK.search)
    if RUNS.load_error:
        dimmed_text(f"The shared runs are not available for now ({RUNS.load_error}).")
    else:
        dimmed_text(f"{len(shown)} of {len(others)} machines, and you. Speeds in iterations per second: M for "
                    "millions, G for billions. A click on a title sorts the table, a click on a row draws its line.")
    has_room_for_table = imgui.get_content_region_avail().x >= em_size(RUNS_TABLE_MIN_EM)
    imgui.push_font(None, imgui.get_font_size() * RUNS_TABLE_FONT)
    if has_room_for_table:
        runs_table(own, shown)
    else:
        runs_two_lines(own, shown)
    imgui.pop_font()


def read_source(path: str) -> str | None:
    """A file of the demo, for a text that embeds it"""
    file = Path(path)
    return file.read_text(encoding="utf-8") if file.is_file() else None


@cache
def step_text(section: str) -> list[tuple[bool, str]]:
    """A step's text, cut at its code blocks: its parts in order, each with whether it is code. A step's page draws
    the prose in a column, and the code across the window."""
    markdown = rich_md.resolve_transclusions(f"![[#{section}]]", read_source, __file__)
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


@contextmanager
def text_column(str_id: str) -> Iterator[None]:
    """A column for a text to read: PROSE_EM wide where the window has the room, and as tall as what is drawn in it"""
    width = min(em_size(PROSE_EM), imgui.get_content_region_avail().x)
    imgui.begin_child(str_id, ImVec2(width, 0), imgui.ChildFlags_.auto_resize_y)
    try:
        yield
    finally:
        imgui.end_child()


def step_card(i: int) -> None:
    """On a step's page: its picture and its figures, as on its card. The cards are out of view while one reads."""
    step, result, width = STEPS[i], current_race().results[i], em_size(STEP_CARD_EM)
    with imgui_ctx.begin_vertical(f"step card {i}"):
        if step.on_gpu and GPU is not None:
            imgui.image(imgui.ImTextureRef(GPU.texture_id), (width, width * HEIGHT / WIDTH))
        else:  # its picture may still fill in: the race goes on behind the page
            immvision.image_display(f"##page {step.name}", result.rgb, (int(width), 0),
                                    refresh_image=current_race().running() is not None)
        lack = step_lack(step)
        speedup, speed = card_figures(BENCHMARK, i, SPEED_UNITS[0])
        imgui.push_font(None, em_size(SPEEDUP_FONT))
        imgui.text(lack.in_short if lack else speedup)
        imgui.pop_font()
        imgui.text(lack.reason if lack else speed)
    pad = ImVec2(em_size(CARD_PAD_EM), em_size(CARD_PAD_EM))
    imgui.get_window_draw_list().add_rect(imgui.get_item_rect_min() - pad, imgui.get_item_rect_max() + pad,
                                          imgui.get_color_u32(imgui.Col_.border), em_size(0.4))


def step_page(i: int, wide: bool) -> None:
    """A step's page: its best run, its note (the four points of its card's back), then its text in a column, and
    its code across the window. On a wide window, the step's card sits beside the start of the text."""
    step, parts = STEPS[i], step_text(STEPS[i].section)
    opening = 1 if parts and not parts[0][0] else 0  # the parts before the first code block: one text, or none
    imgui.dummy(ImVec2(0, em_size(CARD_PAD_EM)))  # the room of the card's frame, above its picture
    with text_column("opening"):
        best_run(i)
        rich_md.render(step_note(i))
        for _, markdown in parts[:opening]:
            rich_md.render_raw(markdown)
    if wide:
        imgui.same_line(0, em_size(3))
        step_card(i)
    for k, (is_code, markdown) in enumerate(parts[opening:]):
        if is_code:
            rich_md.render_raw(markdown)
        else:
            with text_column(f"text {k}"):
                rich_md.render_raw(markdown)
    if step.on_gpu:
        rich_md.render(f"The shader, for one pixel:\n```glsl\n{FRAGMENT_SHADER}```\n")
    for name in step.files:
        if imgui.collapsing_header(name):
            rich_md.render_file(str(HERE / name))


def reading_bar(name: str) -> None:
    """At the top of a step's page: the way back to the cards, and the step's name"""
    imgui.push_style_color(imgui.Col_.child_bg, ground(BAND_CONTRAST))
    imgui.push_style_var(imgui.StyleVar_.child_rounding, em_size(0.4))
    flags = imgui.ChildFlags_.always_use_window_padding | imgui.ChildFlags_.auto_resize_y
    if imgui.begin_child("reading bar", ImVec2(0, 0), flags):
        with imgui_kit.flow("reading bar"):
            imgui_kit.flow_next()
            if imgui.button(f"{icons_fontawesome_6.ICON_FA_ARROW_LEFT}  Back"):
                NAV.go(BENCHMARK_PLACE)
            imgui_kit.flow_next()
            beside_button = (imgui.get_frame_height() - imgui.get_font_size() * PAGE_NAME_FONT) / 2
            imgui.push_font(None, imgui.get_font_size() * PAGE_NAME_FONT)
            imgui.set_cursor_pos_y(imgui.get_cursor_pos_y() + beside_button)
            imgui.text(name)
            imgui.pop_font()
    imgui.end_child()
    imgui.pop_style_var()
    imgui.pop_style_color()


def about_opening() -> None:
    """How About opens: the page's thesis, then what the first runs told"""
    ways = {6: "six", 7: "seven"}.get(len(STEPS), str(len(STEPS)))
    lines = ["One Python program,", f"{ways} ways to run the same loop."]
    fits = imgui.get_content_region_avail().x / max(imgui.calc_text_size(line).x for line in lines)
    imgui.push_font(None, imgui.get_font_size() * min(THESIS_FONT, fits))
    for line in lines:
        imgui.text(line)
    imgui.pop_font()
    imgui.spacing()
    rich_md.render_this_file("Welcome")


def more_like_this(width: float) -> None:
    """The demos to see next, as pictures with their links, in this width: the Mandelbrot guide, then two smaller
    ones side by side"""
    half = (width - imgui.get_style().item_spacing.x) / 2
    for k, (section, section_width) in enumerate((("The guide", width), ("Medical imaging", half), ("Rotor monitor", half))):
        if k == 1:
            imgui.dummy(ImVec2(0, em_size(0.5)))
            rich_md.render("##### More like this")
        elif k == 2:
            imgui.same_line()
        imgui.begin_child(section, ImVec2(section_width, 0), imgui.ChildFlags_.auto_resize_y)
        rich_md.render_this_file(section)
        imgui.end_child()


def about_text() -> None:
    """What the page is, and how its speeds are measured"""
    rich_md.render_this_file("About")
    rich_md.render(f"Drawing this page takes **{1000 * draw_seconds:.2f} ms** per frame, Python and Dear ImGui "
                   "together. A frame lasts 16.7 ms at 60 frames per second.")


def about_page(wide: bool) -> None:
    """About: the thesis, the demos to see next, then what the page is and how it measures. On a wide window, the
    text scrolls beside the pictures, which stay in view."""
    if wide:
        gap = em_size(3)
        text_width = min(em_size(PROSE_EM) + imgui.get_style().scrollbar_size, imgui.get_content_region_avail().x / 2)
        imgui.begin_child("about text", ImVec2(text_width, 0))
        with text_column("text"):
            about_opening()
            imgui.dummy(ImVec2(0, em_size(1)))
            about_text()
        imgui.end_child()
        imgui.same_line(0, gap)
        imgui.begin_child("more like this")
        more_like_this(min(em_size(PROSE_EM), imgui.get_content_region_avail().x))
        imgui.end_child()
    else:
        imgui.begin_child("about")
        about_opening()
        more_like_this(imgui.get_content_region_avail().x)
        imgui.dummy(ImVec2(0, em_size(1)))
        about_text()
        imgui.end_child()


def step_reading(i: int, wide: bool) -> None:
    """A step's page: its bar, then its content, which scrolls under the bar"""
    reading_bar(STEPS[i].name)
    if NAV.step is None:
        return  # the bar's button was clicked: the cards show at the next frame
    if NAV.just_opened:
        imgui.set_next_window_scroll((0, 0))
    imgui.begin_child(f"step page {i}")
    step_page(i, wide)
    imgui.end_child()


def home(wide: bool) -> None:
    """The title, the cards with their band and, on a wide window, the comparison with other machines beside them.
    The cards and the band always fit in the window."""
    title()
    available = imgui.get_content_region_avail()
    race(available.x * CARDS_SHARE if wide else available.x, available.y)
    card_frames()
    if TURN is not None:
        # On a wide window, a card turns around its place. On a narrow one, it goes to the middle of the cards.
        turned_card(TURN, in_place=wide)
    if wide:
        imgui.same_line()
        # The comparison is a sheet: a ground of its own, with a frame
        imgui.push_style_color(imgui.Col_.child_bg, ground(SHEET_CONTRAST))
        imgui.push_style_var(imgui.StyleVar_.child_rounding, em_size(0.4))
        flags = imgui.ChildFlags_.always_use_window_padding | imgui.ChildFlags_.borders
        imgui.begin_child("comparison", ImVec2(0, 0), flags)
        imgui.pop_style_var()
        imgui.pop_style_color()
        runs_view()
        imgui.end_child()


def place_content(wide: bool) -> None:
    """What the current place shows, in the room left by the bar or the rail"""
    if NAV.place == BENCHMARK_PLACE:
        if NAV.step is not None:
            step_reading(NAV.step, wide)
        else:
            home(wide)
    elif NAV.place == COMPARE_PLACE:
        runs_view()
    elif NAV.place == CODE_PLACE:
        files_view()
    else:
        about_page(wide)


def gui() -> None:
    """The current place, with the bar at the bottom of a narrow window, or the rail at the left of a wide one. The
    race goes on whatever the place."""
    global draw_seconds, TURN
    if GPU is None and not GPU_ERROR:
        make_gpu()
    if not RUNS.owner:
        RUNS.start()
    RUNS.poll()  # at each frame, whatever shows: the list arrives while the visitor reads a page
    AUTOMATION.follow(RUNS, own_run())
    current_race().advance()
    if current_race().is_computing():
        hello_imgui.request_refresh()  # the race goes on by itself: no idling meanwhile
    if not NAV.shows_cards():
        TURN = None  # the cards are out of view: a turned card is back in its place when they show again
    start = time.perf_counter()
    page = (imgui.get_window_pos(), imgui.get_window_pos() + imgui.get_window_size())
    wide = imgui.get_content_region_avail().x >= em_size(WIDE_EM)
    if wide:
        nav_rail(page)
        imgui.set_cursor_pos_x(em_size(RAIL_EM) + imgui.get_style().window_padding.x)
    height = imgui.get_content_region_avail().y - (0 if wide else em_size(NAV_BAR_EM))
    if NAV.just_opened:
        imgui.set_next_window_scroll((0, 0))
    imgui.begin_child(f"place {NAV.place}", ImVec2(0, height))  # a place keeps its own scroll
    place_content(wide)
    imgui.end_child()
    if not wide:
        nav_bar(page)
    NAV.just_opened = False
    draw_seconds = 0.95 * draw_seconds + 0.05 * (time.perf_counter() - start)


def main() -> None:
    params = hello_imgui.RunnerParams()
    params.callbacks.show_gui = gui
    params.callbacks.default_icon_font = hello_imgui.DefaultIconFont.font_awesome6  # the open book is not in version 4
    params.callbacks.setup_imgui_style = tuned_theme
    params.app_window_params.window_title = TITLE
    params.app_window_params.window_geometry.size = (1600, 860)
    immapp.run(params, immapp.AddOnsParams(with_markdown=True, with_implot=True))


if __name__ == "__main__":
    main()

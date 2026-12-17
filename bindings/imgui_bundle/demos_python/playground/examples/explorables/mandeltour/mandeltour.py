"""A guided tour of the Mandelbrot set, down to 10^30

Tours deep into the Mandelbrot set, with a story at each view, down to a zoom of 10^28. The Sun King plays when the
page opens: zoom and drag to explore on your own, or pick another tour.
The GPU draws the tour at 60 frames per second. Four strategies on the CPU compute the same pictures:
Python, NumPy, C++, and a C++ deep zoom down to 10^300. Open "Advanced" to compare them, and read how each one works
beside its code.

This file is its own narrative (narrative programming, see imgui_rich_md): the ::md sections below are the texts
shown beside the picture, next to the code they explain. The C++ loops are in tour_kernels.cpp.
"""

r"""::md Intro
# A guided tour of the Mandelbrot set
Every pixel is a number $c$. Iterate $z \leftarrow z^2 + c$ from $z = 0$, and count the steps until $|z| > 16$:
the count gives the color. Points that never escape are in the set, in black.

The tours dive into the set, a view at a time. Pick one with the place's name: in the bar at the bottom, or at the
top left on a phone. The gauge on the right shows how deep we are.

Several strategies can compute the picture. **Automatic** picks the fastest one that stays exact. Open
**Advanced** (the gear) to pick another one and watch its time. On the gauge, the white part, down to a zoom of
10^13, is where every strategy works. The orange part is for the perturbation only.
"""

r"""::md Manual
**Moving around**
* **Wheel** or **pinch**: zoom. **Drag**: move the view.
* **Double click** or **double tap**: dive towards that point.
* The arrow at the left of the bar, or **Backspace**: back to the view before your last jump, zoom or drag.

**The bar at the bottom**
* **Play** shows the tour's views in turn, from the whole set. A tap on the picture pauses it.
* **Previous** and **next**, or the **arrow keys**: the views one by one. The line above them has a tick per view:
  a tap goes there.
* The **place's name** (at the top left on a phone) is a menu: the tours, the places, and my places.
* **?**: how to move around, in short.

**Advanced** (the gear)
* **How it works**: the explanations, beside the picture (on a phone, instead of it): the equation, how each strategy
  works, and its code.
* **The strategy**: Automatic, or one of the strategies, with its time.
* **Split**: a second strategy draws the right part of the picture. Drag the divider; each side has its own menu at
  its top.
* **The settings**: the iterations, and the colors.
* **Save this place**: this view, with a name and a note. Your places are in the places menu, under "My places".
* **Build a tour…**: a tour, view after view, each with a title and what to see there. A tap on a step goes there,
  and the next view is added after it, with the colors chosen in Advanced. The pen edits a step, the bin removes
  it. Your tours are in the places menu, under "My tours", with their description. The tour's menu in the card
  renames yours, and "Edit an existing tour" makes a tour of the page one of yours. Your places and tours are saved
  beside the demo on the desktop, and in the browser on the web.
* **Share this view**: a link to this view (on a phone, the share sheet; with a mouse, a copy). In a browser, the
  page's address is that link too, once the view rests.
* At the foot of **Build a tour…**, and at the end of any tour: **Share this tour**, a link that plays it, which its
  visitor can save to their tours; and for your own tours, **Propose this tour…**, a prefilled issue on GitHub that
  asks for it to join the page's tours, with your name as its author.

**The strategies**
* Every strategy gets the same time for a picture: 0.3 s, and much less while the view moves.
* A strategy that cannot afford all the pixels computes one out of 4, 16 or 64. **All the pixels** then computes
  them all, a little at each frame: the picture fills in, with its progress and a button to cancel. It starts by
  itself when it would take less than 2.5 s.

**The gauge** on the right (on a phone, tap the depth at the top right): how deep the view is. White: every
strategy works. Orange: the perturbation only.
"""

r"""::md Mouse
**With a mouse**
* **Wheel**: zoom, around the mouse.
* **Drag**: move the view.
* **Double click**: dive towards that point.
* **Backspace**, or the arrow at the left of the bar: back to the view before.
"""

r"""::md Finger
**With a finger**
* **Pinch**: zoom.
* **Drag**: move the view.
* **Double tap**: dive towards that point.
* **Tap** the picture during a tour: pause.
"""

r"""::md Controls
**The tour**
* **Play** plays it, **previous** and **next** step through it, a tick on the line above them jumps to a view.
* The place's name picks another tour, or a place.
* The gear holds the strategies, Split and the settings.
"""

# ruff: noqa: E402  # the story comes first
import base64
import copy
import ctypes
import functools
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import urllib.parse
import webbrowser
import zlib
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import dataclass
from decimal import Decimal, getcontext
from pathlib import Path
from typing import Any, Callable, Iterator

import numpy as np
from imgui_bundle import (em_size, hello_imgui, icons_fontawesome_6, imgui, imgui_kit, imgui_touch, immapp, immvision,
                          rich_md)
from tour_facts import FACTS, GROUPS, PICTURES
from tour_shader import PHONE_MAX_ITER

START_TRIP = "The Sun King"  # the tour that plays when the page opens ("": none)
THREADS = os.cpu_count() or 4  # the bands of rows computed at once by the C++ strategies (in a browser: one)
MOVING_BUDGET = 0.04  # seconds for a picture while the view moves. A strategy that cannot afford all the pixels
STILL_BUDGET = 0.3  # in its budget computes one out of 4, 16 or 64. This one: once the view stopped
BAND_ROWS = 4  # the C++ strategies compute the picture in bands of this many rows
USE_WEB_WORKERS = True  # in a browser, "All the pixels" of the C++ strategies on all the cores
USE_GPU = True  # the GPU draws the picture at each frame: WebGL in a browser, OpenGL on the desktop (see below)
GPU_PLAIN_PIXEL = 1e-7  # the GPU's plain loop for pixels larger than this (float32's limit), perturbation below
GPU_DEEPEST_PIXEL = 1e-36  # and the CPU strategies below this (float32's smallest numbers, about 1e-38)
GPU_PROBE = 48  # the width of the GPU's small picture of counts, read back: where the palette starts
GPU_MOVING_SCALE = 2  # while the view moves, the GPU computes one pixel out of this many, in each direction, or more
GPU_MOVING_SCALE_MAX = 16  # when the pixels are costly: GPU_MOVING_BUDGET sets how many it computes a frame
GPU_MOVING_BUDGET = 5e8  # while the view moves, the GPU's iterations a frame (counted, not timed: Safari's clock lies)
GPU_MOVING_BUDGET_TOUCH = 2e8  # on a phone or a tablet
GPU_PROBE_KEPT_ZOOM = 1.1  # while the view moves, the last probe serves until the zoom changed by this factor
WORKERS_EFFICIENCY = 0.67  # n Web Workers compute about 0.67 n times as fast as the page's thread (measured)
SLICE_SECONDS = 0.03  # "All the pixels" computes this long at each frame
QUICK_SECONDS = 2.5  # and starts by itself, once the view stopped, when it would take less than this
REPAINT_SECONDS = 0.4  # and its picture fills in at this pace
WHOLE_SET = ("-0.6", "0", 3.4)  # a view: the center (re, im), with as many digits as needed, and the width
ESCAPE2 = 256.0  # |z| > 16, squared
IN_BROWSER = sys.platform == "emscripten"
HERE = Path(__file__).parent

Counts = tuple[np.ndarray, np.ndarray]  # for each pixel: its number of steps, and |z|^2 at the last one
# A strategy computes step by step. At each step it gives: how far it is (0 to 1), its arrays so far, and which rows
# of them are ready. So a long picture can be computed a little at each frame: the page stays alive, and fills in.
Step = tuple[float, Counts, np.ndarray]
Steps = Iterator[Step]


def whole(steps: Steps) -> Counts:
    """Runs a strategy to its end, at once"""
    *_, (_fraction, counts, _ready) = steps
    return counts


r"""::md GPU
### The tour on the GPU
The GPU draws the tour: a shader computes all the pixels at once, at each step of a glide (`tour_shader.py`).
In a browser WebGL runs it (`tour_webgl.py`), on the desktop OpenGL (`tour_opengl.py`).
* The shader computes in float32, which holds about 7 digits. For pixels larger than about 1e-7, the shader runs the
  plain loop.
* Deeper, it runs the perturbation, as the C++ strategy below: Python computes the reference orbit once per glide,
  and the shader iterates each pixel's small difference from it. A float32 holds tiny numbers down to 1e-38: the
  tour goes down to a zoom of about 10^32.
* While the view moves, the shader computes one pixel out of 4. Once it stops, all of them.

Pick a strategy in **Advanced**: the CPU strategies draw the same pictures, more slowly.
"""

r"""::md View
### What a strategy receives, and returns
Every strategy is one function. It receives a **view**: the rectangle of the plane to compute, as a center, the
size of a pixel, and a grid of `w` x `h` pixels. It fills two arrays of that shape: for each pixel, its count
of steps, and $|z|^2$ at the last one (which smooths the colors). The page turns them into a picture.

A strategy works step by step (a Python generator): at each `yield` it says how far it is, and which rows are
ready. A quick picture runs it to its end at once. **All the pixels** runs it a little at each frame: the page
stays alive, shows the progress, and the picture fills in.
::code
"""
@dataclass
class View:
    """What to compute: a rectangle of the plane, on a grid of pixels. The center is a Decimal: at a zoom of
    1e-100, it needs more than 100 digits."""
    center_re: Decimal
    center_im: Decimal
    pixel: float  # the size of a pixel, in the plane
    w: int
    h: int
    max_iter: int
    background: bool = False  # computed over several frames ("All the pixels"): in a browser, by Web Workers

    def corner(self) -> tuple[float, float]:
        """The top left pixel, in double precision"""
        return float(self.center_re) - self.w / 2 * self.pixel, float(self.center_im) + self.h / 2 * self.pixel
# ::endcode


# ======================================================================================================================
#                                           The four strategies
# ======================================================================================================================

r"""::md Python
### Python
The definition, as two loops. It is the slowest by far: in the time given to a picture, it can only afford
one pixel out of 16 or 64.
::code
"""
def python_strategy(view: View) -> Steps:
    x0, y0 = view.corner()
    count, size2 = np.zeros((view.h, view.w), np.int32), np.zeros((view.h, view.w), np.float32)
    ready = np.zeros(view.h, bool)
    for row in range(view.h):
        for col in range(view.w):
            c = complex(x0 + col * view.pixel, y0 - row * view.pixel)
            z, n = 0j, 0
            while n < view.max_iter and z.real * z.real + z.imag * z.imag <= ESCAPE2:
                z = z * z + c
                n += 1
            count[row, col], size2[row, col] = n, min(z.real * z.real + z.imag * z.imag, 1e30)
        ready[row] = True
        yield (row + 1) / view.h, (count, size2), ready  # a row is done
# ::endcode


r"""::md numpy
### NumPy
All the pixels advance together, one step per line of Python. The pixels that escaped leave the computation.
Its progress is the iterations done: while it computes, the black recedes.
::code
"""
def numpy_strategy(view: View) -> Steps:
    x0, y0 = view.corner()
    c = ((x0 + np.arange(view.w) * view.pixel)[None, :] + 1j * (y0 - np.arange(view.h) * view.pixel)[:, None]).ravel()
    z = np.zeros_like(c)
    count, size2 = np.full(c.shape, view.max_iter, np.int32), np.zeros(c.shape, np.float32)
    alive = np.arange(c.size)  # the pixels still iterating
    counts, ready = (count.reshape(view.h, view.w), size2.reshape(view.h, view.w)), np.ones(view.h, bool)
    for n in range(1, view.max_iter + 1):
        z[alive] = z[alive] * z[alive] + c[alive]
        s = z[alive].real ** 2 + z[alive].imag ** 2
        size2[alive] = s
        out = s > ESCAPE2
        count[alive[out]] = n
        alive = alive[~out]
        yield n / view.max_iter, counts, ready  # an iteration is done, for all the pixels
# ::endcode


r"""::md Cpp
### C++
The same two loops as the Python strategy, in C++ (`mandel_double`, below). Python gives it two numpy arrays to
fill, through `ctypes`: no copy, no wrapper to generate.

*On the desktop*, `ctypes` releases Python's lock during the call, so a pool of threads computes several bands
of rows at once. *In a browser*, Python has one thread: the same C++, compiled to WebAssembly, computes the quick
pictures on it. **All the pixels** goes to Web Workers instead, one per core, each with its own copy of the C++
(see `tour_web_workers.py`): on a machine with ten cores, about ten times faster.

It is fast, but a `double` holds 16 digits. Below a pixel size of about 1e-13, pixels start to be wrong; at
1e-16, neighbours get the same $c$ and the picture turns into blocks.
::code
"""
def cpp_strategy(view: View) -> Steps:
    x0, y0 = view.corner()
    return run_in_bands(view, "mandel_double", [x0, y0, view.pixel])
# ::endcode


r"""::md Perturbation
### C++ with perturbation: the deep zoom
Neighbouring pixels have almost the same orbit. So compute **one** orbit with many digits, the reference
$Z_n$ of the center $C$, and for each pixel only its small difference $d_n$ from it. For a pixel at $C + dc$:

$$d_{n+1} = 2 Z_n d_n + d_n^2 + dc$$

The differences are tiny, but a `double` stores tiny numbers very well (down to 1e-308): it is the sum
$C + dc$ that needs many digits, and it is never computed.

* The reference orbit takes `max_iter` steps in total. Python computes it with `decimal`, from its standard
  library: no big number library on the C++ side.
* The loop over the pixels (`mandel_perturbation`, below) is plain `double` arithmetic.
* The trap: when $z_n$ comes close to 0, $d_n$ has lost its digits. The fix is one line, *rebasing*: restart
  the reference at $Z_0 = 0$, with $d = z$.

It zooms down to a pixel size of 1e-300. Checked against a computation with 300 digits per pixel: the same
counts, where the C++ strategy in `double` already has 20% of wrong pixels at 1e-12.
::code
"""
def reference_orbit(view: View) -> np.ndarray:
    getcontext().prec = digits_for(view.pixel)
    x = y = Decimal(0)
    orbit = [(0.0, 0.0)]
    for _ in range(view.max_iter):
        x, y = x * x - y * y + view.center_re, 2 * x * y + view.center_im
        orbit.append((float(x), float(y)))
        if x * x + y * y > ESCAPE2:
            break
    return np.array(orbit)


def perturbation_strategy(view: View) -> Steps:
    ref = reference_orbit(view)
    dx0, dy0 = -view.w / 2 * view.pixel, view.h / 2 * view.pixel  # the top left pixel, from the center
    return run_in_bands(view, "mandel_perturbation", [ref, len(ref), dx0, dy0, view.pixel])
# ::endcode


r"""::md Pattern
### The pattern
The C++ part knows nothing about the GUI: it fills arrays. Python turns them into a picture and shows it with
one call. A C++ library that draws with Dear ImGui by itself would need the very same Dear ImGui as the Python
package (version, options, compiler). An array has no such needs.

The C++ file is compiled once, into a small library: on the desktop by your compiler at the first run, and
for the browser into a WebAssembly module of 1.3 KB (`tour_kernels.wasm`, beside this file), loaded the same
way by `ctypes`. A second build of it (`tour_kernels_standalone.wasm`, 8 KB) runs in the Web Workers.
"""


def digits_for(pixel: float) -> int:
    """The decimal digits that a coordinate needs at this zoom"""
    return int(-math.log10(pixel)) + 25


# ======================================================================================================================
#                                  Loading the C++ loops, and calling them in bands
# ======================================================================================================================
D, PTR = ctypes.c_double, ctypes.c_void_p


def load_kernels() -> ctypes.CDLL | None:
    """The library compiled from tour_kernels.cpp. In the browser: a WebAssembly module of this folder.
    On the desktop: shipped beside this file by a package of this demo, or else compiled at the first run into the
    temporary folder (it needs a C++ compiler)."""
    source = HERE / "tour_kernels.cpp"
    if IN_BROWSER:
        try:
            return ctypes.CDLL(str(HERE / "tour_kernels.wasm"))
        except OSError:
            return None
    prebuilt = HERE / ("tour_kernels_prebuilt" + (".dll" if sys.platform == "win32" else ".so"))
    library = prebuilt if prebuilt.exists() else \
        Path(tempfile.gettempdir()) / f"tour_kernels_{int(source.stat().st_mtime)}.lib"
    try:
        if not library.exists():
            if sys.platform == "win32":
                command = ["cl", "/O2", "/LD", "/nologo", "/std:c++20", str(source),
                           f"/Fe{library}", f"/Fo{library}.obj"]
            else:
                command = ["c++", "-O3", "-std=c++20", "-shared", "-fPIC", "-o", str(library), str(source)]
            subprocess.run(command, check=True, capture_output=True)
        return ctypes.CDLL(str(library))
    except (OSError, subprocess.CalledProcessError):
        return None


KERNELS: Any = load_kernels()  # None without a C++ compiler
POOL = None if IN_BROWSER else ThreadPoolExecutor(THREADS)
WORKERS: Any = None  # in a browser: Web Workers, for "All the pixels" (see tour_web_workers.py)
if IN_BROWSER and USE_WEB_WORKERS and KERNELS is not None:
    try:
        from tour_web_workers import WorkerPool
        WORKERS = WorkerPool()
    except Exception as error:  # noqa: BLE001  # then one thread, as without
        print("Web Workers are not available:", error)


r"""::md Bands
`run_in_bands` is what both C++ strategies call. It creates the two arrays, cuts the picture into bands of a few
rows, and calls the C++ loop on each band, with pointers to the arrays: no copy.
* *On the desktop*, all the bands go to a pool of threads, and a step waits for some of them to finish.
  `ctypes` releases Python's lock during a call, so the bands truly run at once.
* *In a browser* Python has no threads (`POOL` is `None`): a step computes one band. Except for
  **All the pixels**: the bands go to Web Workers (`WORKERS`), and arrive between two frames.
* The C++ has no thread of its own: on the desktop, the parallelism is these few lines of Python.
::code
"""
def run_in_bands(view: View, kernel: str, args: list[Any]) -> Steps:
    """Calls the C++ function `kernel`, with args then (w, h, row0, row1, max_iter, count, size2), for each band of
    rows: a step is some bands done"""
    count, size2 = np.zeros((view.h, view.w), np.int32), np.zeros((view.h, view.w), np.float32)
    ready = np.zeros(view.h, bool)
    bands = [(row0, min(row0 + BAND_ROWS, view.h)) for row0 in range(0, view.h, BAND_ROWS)]
    if WORKERS is not None and view.background:  # in a browser: Web Workers, one per core
        job = WORKERS.start(kernel, args, view.w, view.h, view.max_iter, bands, count, size2)
        try:
            while job.waiting:
                for row0, row1 in job.take_finished():  # the bands arrive between two frames
                    ready[row0:row1] = True
                yield 1 - job.waiting / job.total, (count, size2), ready
            yield 1.0, (count, size2), np.ones(view.h, bool)
        finally:  # left before the end (a cancelled picture): the workers stop
            WORKERS.cancel()
        return
    c_args = [arg.ctypes.data_as(PTR) if isinstance(arg, np.ndarray) else D(arg) if isinstance(arg, float) else arg
              for arg in args]
    function = getattr(KERNELS, kernel)

    def compute(row0: int, row1: int) -> None:
        function(*c_args, view.w, view.h, row0, row1, view.max_iter,
                 count.ctypes.data_as(PTR), size2.ctypes.data_as(PTR))

    if POOL is None:  # in a browser: one band after the other
        for i, (row0, row1) in enumerate(bands):
            compute(row0, row1)
            ready[row0:row1] = True
            yield (i + 1) / len(bands), (count, size2), ready
        return
    waiting = {POOL.submit(compute, row0, row1): (row0, row1) for row0, row1 in bands}

    try:
        while waiting:
            for future in wait(waiting, timeout=0.005, return_when=FIRST_COMPLETED).done:
                row0, row1 = waiting.pop(future)
                future.result()
                ready[row0:row1] = True
            yield 1 - len(waiting) / len(bands), (count, size2), ready
    finally:  # left before the end (a cancelled picture): the bands not started yet are dropped
        for future in waiting:
            future.cancel()
# ::endcode


@dataclass
class Strategy:
    """A strategy on the CPU"""
    name: str
    short: str  # its name where the room is short: a half of the split view on a phone
    exact_to: str  # the zoom where it stops being exact, in its menu
    section: str  # its ::md section in this file
    compute: Callable[[View], Steps]
    cpp_region: str = ""  # its function in tour_kernels.cpp (empty: a strategy in Python only)


STRATEGIES = [
    Strategy("Python", "Python", "10^12", "Python", python_strategy),
    Strategy("NumPy", "NumPy", "10^12", "numpy", numpy_strategy),
    Strategy("C++", "C++", "10^12", "Cpp", cpp_strategy, cpp_region="Double"),
    Strategy("C++ with perturbation", "Perturbation", "10^300", "Perturbation", perturbation_strategy,
           cpp_region="Perturbation"),
]

# The page's tours and places, in tours.json (version 2): each tour has its name, its author, a description, the
# tour that follows it ("next"), then its views in order; each place is one view. A view: its center (re, im, as
# text: their digits limit the zoom, 110 digits for 10^100), its width, its iterations, a title, and what to see there.
# "Build a tour" makes tours of the same form (my_places.json), and promote_places.py moves them here.
TOURS_FILE = HERE / "tours.json"
TOURS_VERSION = 2  # a file of another version (an older form) is not read
TOURS_DATA: dict[str, Any] = json.loads(TOURS_FILE.read_text(encoding="utf-8"))
WHOLE_PLACE = "The whole set"  # the first place, in code: where the page and the tours start

# My tours and my places ("Build a tour", "Save this place"), in the same form. On the desktop, in a file beside this
# one (git ignores it); in a browser, in its local storage (a lasting pref of hello_imgui), since the page's files
# are lost at a reload.
MY_PLACES_FILE = HERE / "my_places.json"
MY_PLACES_PREF = "my_places"
MY_DATA: dict[str, Any] = {}  # {"version", "tours", "places"}: see read_my_data()
SHARED_TOURS: list[dict[str, Any]] = []  # a tour opened from a link ("Share this tour"), not saved: none or one
Zoom = tuple[float, int, str, str, tuple[str, str]]  # a width, iterations, a title, what to see, its point
PLACES: list[tuple[str, tuple[str, str], list[Zoom]]] = []  # every place and tour, with its views: see load_places()
TOUR_INFO: dict[str, dict[str, Any]] = {}  # each tour's entry (author, description, next, views), by its name
VIEW_PALETTES: dict[tuple[str, int], str] = {}  # a tour's view (its name, its index as it plays): its palette


def no_places() -> dict[str, Any]:
    return {"version": TOURS_VERSION, "tours": [], "places": []}


def read_my_data() -> dict[str, Any]:
    """My tours and places, as saved by save_my_data(). None, when nothing of this version is saved."""
    try:
        if IN_BROWSER:  # the lasting prefs exist once the app runs: load_places() runs again at the first frame
            text = hello_imgui.load_lasting_pref(MY_PLACES_PREF) if imgui.get_current_context() else ""
        else:
            text = MY_PLACES_FILE.read_text(encoding="utf-8") if MY_PLACES_FILE.exists() else ""
        data = json.loads(text) if text else None
    except Exception:  # noqa: BLE001  # nothing readable: no places of mine
        data = None
    return data if isinstance(data, dict) and data.get("version") == TOURS_VERSION else no_places()


def save_my_data() -> None:
    text = json.dumps(MY_DATA, indent=1, ensure_ascii=False) + "\n"
    if IN_BROWSER:
        hello_imgui.save_lasting_pref(MY_PLACES_PREF, text)
    else:
        MY_PLACES_FILE.write_text(text, encoding="utf-8")


def my_places_where() -> str:
    """Where my places are kept, for the card"""
    return "Saved in this browser" if IN_BROWSER else f"Saved in {MY_PLACES_FILE}"


def view_zoom(view: dict[str, Any]) -> Zoom:
    return view["width"], view["iterations"], view["title"], view["text"], (view["re"], view["im"])


def load_places() -> None:
    """Fills PLACES: the whole set, the page's tours, mine, a tour opened from a link, then the page's places and
    mine. A tour of mine replaces the page's tour of its name ("Edit an existing tour" copies it). A tour that does
    not start at the whole set gets it as its first view."""
    MY_DATA.clear()
    MY_DATA.update(read_my_data())
    mine = {tour["name"] for tour in MY_DATA["tours"]}
    tours = [tour for tour in TOURS_DATA["tours"] if tour["name"] not in mine] + MY_DATA["tours"] + SHARED_TOURS
    whole_center = (WHOLE_SET[0], WHOLE_SET[1])
    whole: Zoom = (WHOLE_SET[2], 300, "The whole set", "The tour starts here: press Play, or step with the arrow keys.",
                   whole_center)
    PLACES[:] = [(WHOLE_PLACE, whole_center, [(WHOLE_SET[2], 300, "", "", whole_center)])]
    VIEW_PALETTES.clear()
    for tour in tours:
        zooms = [view_zoom(view) for view in tour["views"]]
        first = 1 if zooms and zooms[0][0] < WHOLE_SET[2] / 2 else 0  # the whole set comes first
        if first:
            zooms.insert(0, whole)
        if zooms:
            PLACES.append((tour["name"], zooms[-1][4], zooms))
        palettes = [tour.get("palette")] * first + [view.get("palette") or tour.get("palette")
                                                    for view in tour["views"]]
        VIEW_PALETTES.update({(tour["name"], i): palette for i, palette in enumerate(palettes) if palette})
    for place in (*TOURS_DATA["places"], *MY_DATA["places"]):
        PLACES.append((place["name"], (place["re"], place["im"]), [view_zoom(place)]))
    TOUR_INFO.clear()
    TOUR_INFO.update({tour["name"]: tour for tour in tours})


load_places()


# A debug of the GPU on a phone: "&gpu_debug=1" in the page's address shows the figures of the last pictures over
# the picture, and prints them in the browser's console (Safari's Web Inspector shows it)
GPU_DEBUG = False
if IN_BROWSER:
    import js  # type: ignore
    GPU_DEBUG = "gpu_debug=1" in str(js.location.search)
DEBUG_LINES: list[str] = []  # the last lines, shown over the picture

# A view as a link: the page's address carries it ("&view=re,im,width,iterations") and follows the view when it
# rests. On the desktop, "Copy link" links to the tour's own page.
PAGE_URL = "https://codeballads.studio/mandeltour/"
VIEW_PARAM = "view"
MAX_LINK_ITERATIONS = 500000  # a link asks at most for this many iterations (the slider's end)
COPIED_SECONDS = 3.0  # "Copy link": its outcome shows this long
# In a browser, "Copy link" opens the share sheet on a touch screen (a phone), else copies the link. The outcome
# arrives later: the JS sets window.mandelLinkOutcome to "shared", "cancelled", "copied" or "failed".
SHARE_OR_COPY_JS = """(url, title) => {
    window.mandelLinkOutcome = "";
    const done = (outcome) => { window.mandelLinkOutcome = outcome; };
    const copy = () => navigator.clipboard.writeText(url).then(() => "copied", () => "failed");
    if (navigator.share && matchMedia("(pointer: coarse)").matches)
        navigator.share({url: url, title: title}).then(() => done("shared"),
                                         (e) => e.name === "AbortError" ? done("cancelled") : copy().then(done));
    else
        copy().then(done);
}"""


def view_in_address() -> str:
    """In a browser: the view in the page's address, or "" """
    return str(js.URLSearchParams.new(js.location.search).get(VIEW_PARAM) or "")


def link_to(param: str, value: str, drop: tuple[str, ...] = ()) -> str:
    """The address of the page with param=value, and without the params of `drop`: in a browser, this very page
    (its other params kept); on the desktop, the tour's page. The value is put as is: a view's commas stay legible."""
    if not IN_BROWSER:
        return f"{PAGE_URL}?{param}={value}" if value else PAGE_URL
    params = js.URLSearchParams.new(js.location.search)
    for name in (param, *drop):
        params.delete(name)
    others = str(params.toString()).replace("%2C", ",")  # a view's commas, legible
    new = f"{param}={value}" if value else ""
    query = "&".join(part for part in (others, new) if part)
    return f"{js.location.origin}{js.location.pathname}{'?' + query if query else ''}"


# A whole tour as a link ("&tour=..."): its name, its author and its views, as JSON, deflated, in base64url. It plays
# on opening, and "Save to my tours" keeps it. "Propose this tour" opens a prefilled issue in the tour's repository.
TOUR_PARAM = "tour"
AUTHOR_PREF = "tour_author"  # a lasting pref: the author's name typed in "Build a tour"
# A proposal is a new discussion in the "Tours" category: others can try the tour, reply and vote. Without that
# category (or Discussions), GitHub shows its "new discussion" page, or a 404.
DISCUSSION_URL = "https://github.com/pthom/mandeltour/discussions/new?category=tours"
PROPOSAL_URL_LIMIT = 8000  # GitHub refuses longer addresses: the discussion gets the tour's link, its data apart
PROPOSAL_DATA_LIMIT = 6000  # a tour's views beyond this, in JSON: to the clipboard rather than in the issue
PAGE_AUTHOR = "Pascal Thomet"  # the author of the page's tours that name none
ANONYMOUS = "an anonymous explorer"  # a visitor's tour with no author
SHARE_GLYPH = icons_fontawesome_6.ICON_FA_ARROW_UP_RIGHT_FROM_SQUARE  # the share family's buttons
PROPOSE_GLYPH = icons_fontawesome_6.ICON_FA_ENVELOPE
END_CARD_SECONDS = 4.0  # a tour's last view rested this long: the end card shows
SAVED_SECONDS = 3.0  # a shared tour saved: "Saved in My tours" shows this long in its banner
MAX_SHARED_VIEWS = 100
MAX_SHARED_BYTES = 200_000  # a link's tour, once inflated


def tour_as_text(tour: dict[str, Any]) -> str:
    """A tour, for a link: its entry in the format of tours.json, its views as rows"""
    rows = [[view["re"], view["im"], view["width"], view["iterations"], view["title"], view["text"],
             *([view["palette"]] if view.get("palette") else [])] for view in tour["views"]]
    data = json.dumps({"v": TOURS_VERSION, "name": tour["name"], "author": tour.get("author", ""),
                       "description": tour.get("description", ""), "palette": tour.get("palette", ""), "views": rows},
                      ensure_ascii=False, separators=(",", ":"))
    deflate = zlib.compressobj(9, zlib.DEFLATED, -15)  # raw deflate: no header, no checksum
    packed = deflate.compress(data.encode()) + deflate.flush()
    return base64.urlsafe_b64encode(packed).rstrip(b"=").decode()


def tour_from_text(text: str) -> dict[str, Any] | None:
    """A link's tour, as an entry of tours.json. None: the text is not one (or a link of an older version)."""
    try:
        inflate = zlib.decompressobj(-15)
        data = json.loads(inflate.decompress(base64.urlsafe_b64decode(text + "=" * (-len(text) % 4)),
                                             MAX_SHARED_BYTES))
        if data.get("v") != TOURS_VERSION:
            return None
        views: list[dict[str, Any]] = [
            {"re": str(row[0]), "im": str(row[1]), "width": float(row[2]), "iterations": int(row[3]),
             "title": str(row[4]), "text": str(row[5]), **({"palette": str(row[6])} if row[6:] else {})}
            for row in data["views"][:MAX_SHARED_VIEWS]]
        for view in views:
            Decimal(view["re"]), Decimal(view["im"])
            if not 10.0 ** -DEEPEST < view["width"] < 8 or not 1 <= view["iterations"] <= MAX_LINK_ITERATIONS:
                return None
        name = str(data["name"]).strip()
        tour = {"name": name, "author": str(data.get("author", "")).strip(),
                "description": str(data.get("description", "")).strip(), "views": views,
                **({"palette": str(data["palette"])} if data.get("palette") else {})}
        return tour if name and views else None
    except (ValueError, ArithmeticError, KeyError, TypeError, IndexError, AttributeError, zlib.error):
        return None


def open_shared_tour() -> tuple[str, bool]:
    """In a browser: the tour of the page's address, if any. Returns its name ("": none, or a link that cannot be
    read), and whether it is new: one of the tours here, unchanged, is that tour; a new one joins the places (not
    saved), and a name already taken gets " (shared)"."""
    tour = tour_from_text(str(js.URLSearchParams.new(js.location.search).get(TOUR_PARAM) or ""))
    if tour is None:
        return "", False
    here = TOUR_INFO.get(tour["name"])
    same = [(view["width"], view["re"], view["im"]) for view in tour["views"]]
    if here is not None and [(view["width"], view["re"], view["im"]) for view in here["views"]] == same:
        return tour["name"], False
    if here is not None:
        tour["name"] += " (shared)"
    SHARED_TOURS[:] = [tour]
    load_places()
    return tour["name"], True


def link_cannot_open() -> bool:
    """In a browser: the page's address has a tour that cannot be read (a link of an older version of the tour)"""
    text = str(js.URLSearchParams.new(js.location.search).get(TOUR_PARAM) or "")
    return bool(text) and tour_from_text(text) is None


def tour_author(name: str) -> str:
    """Who made a tour: its "author"; else a visitor's tour is anonymous, and the page's are Pascal's"""
    author = str(TOUR_INFO.get(name, {}).get("author", ""))
    if author:
        return author
    visitors = set(my_tours()) | {tour["name"] for tour in SHARED_TOURS}
    return ANONYMOUS if name in visitors else PAGE_AUTHOR


def tour_link(name: str) -> str:
    """The link that plays a tour (in a browser, on this page; on the desktop, on the tour's page)"""
    return link_to(TOUR_PARAM, tour_as_text(TOUR_INFO[name]), drop=(VIEW_PARAM,))


def family_button(glyph: str, text: str, enabled: bool = True) -> bool:
    """A button of the share family: its glyph in the accent's light blue, then its text"""
    style = imgui.get_style()
    label = f"{glyph}  {text}"
    imgui.begin_disabled(not enabled)
    clicked = imgui.button(f"##{text}", imgui.calc_text_size(label) + style.frame_padding * 2)
    low = imgui.get_item_rect_min() + style.frame_padding
    alpha = 1.0 if enabled else style.disabled_alpha
    draw_list = imgui.get_window_draw_list()
    draw_list.add_text((low.x, low.y + em_size(ICON_NUDGE_EM)),
                       imgui.get_color_u32(imgui.ImVec4(LIGHT_ACCENT.x, LIGHT_ACCENT.y, LIGHT_ACCENT.z, alpha)), glyph)
    draw_list.add_text((low.x + imgui.calc_text_size(f"{glyph}  ").x, low.y), imgui.get_color_u32(imgui.Col_.text),
                       text)
    imgui.end_disabled()
    return clicked


def share_or_copy(link: str, title: str) -> float:
    """A link to share: the share sheet on a touch screen, else the clipboard. Returns the time, for link_note()."""
    if IN_BROWSER:
        js.Function.new(f"return {SHARE_OR_COPY_JS}")()(link, title)
    else:
        imgui.set_clipboard_text(link)
    return imgui.get_time()


def link_note(shared_at: float, copied: str, failed: str) -> None:
    """Under the button that called share_or_copy(): its outcome, a moment (nothing for the share sheet)"""
    if imgui.get_time() - shared_at > COPIED_SECONDS:
        return
    outcome = str(js.window.mandelLinkOutcome) if IN_BROWSER else "copied"
    if outcome == "copied":
        imgui.text_disabled(f"{icons_fontawesome_6.ICON_FA_CHECK}  {copied}")
    elif outcome == "failed":
        imgui.text_disabled(failed)


def proposal(tour: dict[str, Any], author: str, word: str, link: str) -> tuple[str, str]:
    """A new discussion in the tour's repository, prefilled: the tour's name, its author, the visitor's word, its link,
    and its entry for tours.json. Returns the discussion's address, and the entry's JSON when it does not fit in the
    address (it then goes to the clipboard, and the discussion asks for it), else "". """
    name = tour["name"]
    title = f"Tour proposal: {name}"
    entry = {key: value for key, value in tour.items() if key not in PICTURE_KEYS}
    views_json = json.dumps({**entry, "author": author}, indent=1, ensure_ascii=False)
    head = f"**{name}**, a tour by {author}.\n\n{word.strip() or '(A word about the tour, if you like.)'}\n\n" \
           f"Play it: {link}\n"
    data = f"\n<details><summary>Its entry, for tours.json</summary>\n\n```json\n{views_json}\n```\n</details>\n"
    url = f"{DISCUSSION_URL}&title={urllib.parse.quote(title)}&body={urllib.parse.quote(head + data)}"
    if len(views_json) <= PROPOSAL_DATA_LIMIT and len(url) <= PROPOSAL_URL_LIMIT:
        return url, ""
    asked = "\nIts entry, for tours.json: paste it here (it is in your clipboard).\n"
    return f"{DISCUSSION_URL}&title={urllib.parse.quote(title)}&body={urllib.parse.quote(head + asked)}", views_json


def debug(line: str) -> None:
    """A line of the GPU's debug: in the browser's console, and over the picture"""
    if not GPU_DEBUG:
        return
    import js  # type: ignore
    from tour_webgl import MEMORY_TEXT
    line = f"f{imgui.get_frame_count() if imgui.get_current_context() else 0} {line} {MEMORY_TEXT()}"
    js.console.log("[tour] " + line)
    js.globalThis.tourLastLine = line
    DEBUG_LINES[:] = [*DEBUG_LINES[-3:], line]


GPU: Any = None  # the shader of the tour: see tour_shader.py, and make_gpu()


def make_gpu() -> None:
    """The GPU's picture, made at the first frame: on the desktop, the app's OpenGL context exists only once the app
    runs. Where it fails (no PyOpenGL, a driver older than the shader...), the CPU strategies draw."""
    global GPU
    if not USE_GPU:
        return
    try:
        if IN_BROWSER:
            from tour_webgl import GpuPicture
            GPU = GpuPicture()
        else:
            from tour_opengl import GpuPicture as OpenGlPicture
            GPU = OpenGlPicture()
        debug("load: " + GPU.device_text())
    except Exception as error:  # noqa: BLE001  # then the CPU strategies only
        print("The GPU is not available:", error)
        debug(f"load: no GPU ({error})")


# ======================================================================================================================
#                                           From counts to colors
# ======================================================================================================================
# The palettes: cyclic gradients (the last color is the first), as (position, color) stops
Stops = list[tuple[float, tuple[int, int, int]]]
PALETTES: dict[str, Stops] = {
    "Night and gold": [(0.0, (0, 7, 100)), (0.16, (32, 107, 203)), (0.42, (237, 255, 255)), (0.64, (255, 170, 0)),
                       (0.86, (0, 2, 0)), (1.0, (0, 7, 100))],
    "Fire": [(0.0, (10, 0, 0)), (0.25, (150, 10, 0)), (0.5, (255, 110, 0)), (0.7, (255, 225, 90)),
             (0.82, (255, 255, 240)), (1.0, (10, 0, 0))],
    "Lagoon": [(0.0, (68, 1, 84)), (0.25, (59, 82, 139)), (0.5, (33, 145, 140)), (0.72, (94, 201, 98)),
               (0.88, (253, 231, 37)), (1.0, (68, 1, 84))],
    "Twilight": [(0.0, (226, 217, 226)), (0.25, (104, 132, 196)), (0.5, (48, 20, 56)), (0.75, (186, 92, 98)),
                 (1.0, (226, 217, 226))],
    "Ink": [(0.0, (250, 248, 240)), (0.5, (20, 22, 30)), (1.0, (250, 248, 240))],
}


def palette_colors(stops: Stops, t: np.ndarray) -> np.ndarray:
    """The colors of a palette at t (0 to 1), as an array of RGB values"""
    return np.stack([np.interp(t, [at for at, _ in stops], [color[k] for _, color in stops]) for k in range(3)],
                    axis=-1)


def blended_palette(start: Stops, end: Stops, part: float) -> Stops:
    """Between two palettes (part: 0 is the first, 1 the second): at each stop of either, the mix of their colors"""
    at = sorted({stop for stop, _ in start} | {stop for stop, _ in end})
    first, second = palette_colors(start, np.array(at)), palette_colors(end, np.array(at))
    mixed = np.rint(first + (second - first) * part).astype(int)
    return [(stop, (int(r), int(g), int(b))) for stop, (r, g, b) in zip(at, mixed, strict=True)]


def smooth_counts(counts: Counts) -> np.ndarray:
    """The count, minus log2(log2|z|): it varies smoothly from a pixel to the next, with no bands"""
    count, size2 = counts
    smooth: np.ndarray = count + 1 - np.log2(np.log2(np.maximum(size2, 4.0)) / 2)
    return smooth


def colors(counts: Counts, max_iter: int, palette: Stops, lowest: float | None = None) -> np.ndarray:
    """An RGB picture. The palette starts at the lowest count of the picture (or at `lowest`, for a picture
    that is not complete yet): a deep zoom, where all counts are high, keeps its contrast."""
    count = counts[0]
    smooth = smooth_counts(counts)
    lowest = smooth.min() if lowest is None else lowest
    rgb = palette_colors(palette, 0.45 * np.log2(1 + np.maximum(smooth - lowest, 0) / 6) % 1.0)
    rgb[count >= max_iter] = 0
    return rgb.astype(np.uint8)


# ======================================================================================================================
#                                           The GUI
# ======================================================================================================================
@dataclass
class TitleCard:
    """A tour's title card while it shows: see title_card()"""
    tour: str
    shown_at: float  # when it started to slide in
    seconds: float  # how long it stays
    left: float  # its seconds left: they stop while "more" shows the whole description
    unfolded: bool = False  # "more" was tapped
    leaving_at: float | None = None  # when it started to lift out
    height: float = 0.0  # its content's height, at the last frame: the tap that closes it covers it


@dataclass
class AllPixels:
    """All the pixels of one strategy's picture, computed a little at each frame: the page stays alive, shows the
    progress, fills the picture in, and can cancel"""
    side: int  # 0, or 1 for the right side of a split view
    steps: Steps
    wanted: tuple[Any, ...]  # the view and the strategies it was asked for
    start_time: float
    last: Step | None = None  # its latest step
    fraction: float = 0.0
    painted_at: float = 0.0


Leg = tuple[Decimal, Decimal, float]  # an end of a journey's leg: a center and a width


class State:
    def __init__(self) -> None:
        self.strategy = STRATEGIES[2 if KERNELS else 1]
        self.max_iter = 300
        self.image = np.zeros((2, 2, 3), np.uint8)
        self.counts: list[Any] = []  # the counts behind the image, per strategy: a new palette only recolors them
        self.each_seconds: list[float] = []  # the time of each strategy
        self.sides: list[np.ndarray] = []  # the picture of each strategy
        self.composed: tuple[Any, ...] | None = None  # what the image is made of
        self.other: Strategy | None = None  # the split view: a second strategy, on the right of a divider
        self.split = 0.5  # the place of the divider, 0 to 1
        self.dragging_split = False
        self.palette = next(iter(PALETTES))
        # A journey to a view of another palette: the palette it leaves, and when the blend starts and ends
        self.palette_blend: tuple[str, float, float] | None = None
        self.painted: tuple[Any, ...] | None = None  # what the image shows: the computation, and its palette
        self.computed: tuple[str, Decimal, Decimal, float, int, int, int] | None = None  # what the image shows
        self.where: tuple[Decimal, Decimal, float, int, int] | None = None  # the view at the last frame
        self.shrinks: list[int] = []  # what each strategy's picture holds: 1 after "All the pixels"
        self.all_pixels: AllPixels | None = None  # the picture being computed frame after frame, see the button
        self.lowest: list[float] = []  # the lowest count of each strategy's picture: the start of its palette
        self.cancelled: tuple[Any, int] | None = None  # the picture and the side of the last cancel
        self.gesture_at = -1e9  # the time of the last move of the view by hand
        self.copied_at = -1e9  # when "Copy link" was pressed: its outcome shows a moment
        self.tour_shared_at = -1e9  # when "Share this tour" was pressed
        self.propose_tour = ""  # the tour that "Propose this tour…" shows in its dialog ("": closed)
        self.proposal_word = ""  # the dialog's "A word for Pascal"
        self.picture_done = ""  # the proposal's picture: "shared", "saved", the file's path on the desktop, or its copy
        # to the clipboard: "copied", "failed", "copying" (in a browser, until the page tells)
        self.end_card_closed: tuple[str, float] | None = None  # the arrival (tour, time) whose end card was closed
        self.banner_tour = ""  # a tour opened from a link: its banner shows ("": closed)
        self.shared_saved_at = -1e9  # when "Save to my tours" was pressed: the banner says so a moment
        self.end_card_size = imgui.ImVec2(em_size(30), em_size(7))  # measured at the last frame
        self.author = hello_imgui.load_lasting_pref(AUTHOR_PREF)  # the name typed in "Build a tour": A tour by ...
        self.view_in_address = ""  # in a browser: the view that the page's address holds
        self.new_view = ["", "", ""]  # "Build a tour"'s fields: the tour, the step's title, what to see there
        self.tour_card_open = False  # "Build a tour"
        self.tour_card_folded = False  # on a phone: folded to one line, while the view moves and after an add
        self.card_foot_height = em_size(3)  # the card's footer, measured at the last frame: the sections scroll above it
        self.steps_scroll_to: int | None = None  # a step just added or brought back: the list scrolls to it
        self.card_tour = ""  # the tour the card showed at the last frame: another one drops the selection
        self.selected_step: int | None = None  # the step tapped in the card: the next Add goes after it
        self.edited_step: int | None = None  # the step whose texts are in the card's fields
        self.removed_step: tuple[dict[str, Any], int, float, str] | None = None  # for Undo: my tours and places before,
        # the step's number, when it was removed, and its tour
        self.helps_open: set[str] = set()  # the card's helps opened with their ?
        self.focus_tour_name = False  # the card just opened on a new tour: its name field takes the keyboard
        self.narrow = False  # the picture is a phone's, at the last frame
        self.rename_refused_at = -1e9  # when a tour of mine was renamed to a taken name: the card says so a moment
        self.renaming = False  # the card's name field is typing a new name for a tour of mine
        # "Build a tour" on a desktop: where its user moved it (from the picture's top left) and its width, remembered
        self.card_offset, self.card_width = card_rect_remembered()
        self.card_dragged: str = ""  # "move" or "resize" while the card's grip or corner is dragged
        self.place_card_open = False  # "Save this place", above Advanced
        self.new_place = ["", ""]  # its fields: the name, a note
        self.place_card_size = imgui.ImVec2(em_size(20), em_size(8))  # measured at the last frame
        self.place_saved_at = -1e9  # when the last place was saved: "Saved in My places" shows a moment
        self.costs: dict[str, dict[int, float]] = {}  # for each strategy, at this view: the seconds its pictures took,
        # by their number of pixels. Two sizes tell the fixed part of a picture's time from the part per pixel.
        self.moved_at = 0.0  # when the view last changed
        # A journey to a view: its legs, one after the other, each from a view (re, im, width) to another.
        # A leg moves and zooms in one go. None: the view is still.
        self.dive: list[tuple[Leg, Leg]] | None = None
        self.leg_start = 0.0  # when the current leg started
        self.stop: int | None = None  # the view of the place we are at, in its list: its caption shows
        self.arrived_at = 0.0  # when the journey to it ended, or its picture got sharp: the time to look at it starts
        self.landed_at = 0.0  # when the journey to it ended: its subtitle fades in
        self.playing = False  # the views of the place, one after the other
        self.title_card: TitleCard | None = None  # a tour's start: its name and description, at the top
        self.tour_details_open: bool | None = None  # on a phone, "The tour" in the card: as the author left it (None: the
        # default, folded once the tour has a name and a step)
        self.fade: tuple[np.ndarray, float] | None = None  # a fade from this picture, since this time
        self.center_re, self.center_im, self.width = Decimal(0), Decimal(0), float(WHOLE_SET[2])
        self.place = ""
        self.history: list[tuple[Decimal, Decimal, float, int]] = []  # the views to come back to
        self.auto_iterations = True  # the page adapts the iterations when the view is moved by hand
        self.by_hand = False  # the view was moved by hand since the last place
        self.late: float | None = None  # in the last picture: the count below which 90% of the escaped pixels are
        self.notes_open = False  # the explanations beside the picture
        self.bar_height = em_size(5.0)  # the sizes of the panels over the picture, measured at the last frame
        self.chip_height = em_size(2.0)
        self.side_widths = [em_size(10), em_size(10)]
        self.explained = self.strategy  # the strategy that the explanations are about: it follows the strategy chosen
        self.shown_tab: Strategy | None = None  # the tab open at the last frame
        self.automatic = True  # the strategy follows the depth: the GPU while it holds, then C++, then perturbation
        self.automatic_before_split = True  # Split picks the strategies by hand: closing it gives Automatic back
        self.picked_gpu = False  # picked by hand: the GPU draws the picture
        self.on_gpu = False  # the GPU drew the last picture
        self.journey_at = -1e9  # when the last journey to a view started: the subtitle fades out
        self.subtitled: int | None = None  # the view whose subtitle shows (or fades out)
        self.subtitle_unfolded: int | None = None  # the view whose long subtitle was unfolded with "more"
        self.gauge_open = False  # on a phone: the gauge, opened from the depth chip
        self.advanced_open = False  # the advanced panel, above the bar
        self.advanced_size = imgui.ImVec2(em_size(24), em_size(14))  # its size, measured at the last frame
        self.help_resumes = False  # the help card paused the tour: it plays again when the card closes
        self.facts_open = False  # the facts page, over the whole window
        self.picker_hint_at: float | None = None  # when the hint for the tour picker showed
        self.picker_rect = (imgui.ImVec2(0, 0), imgui.ImVec2(0, 0))  # the tour picker, at the last frame
        self.facts_resume = False  # it paused the tour: the tour plays again when the page closes
        self.popup_seen_at: dict[str, float] = {}  # for each popup, the last time it was open
        self.press_closed_popup: dict[str, bool] = {}  # for each popup: the press on its button closed it
        self.gpu_ref: tuple[Decimal, Decimal, int, float] | None = None  # the GPU's reference orbit: its point,
        # its iterations, and the pixel size it has the digits for
        self.gpu_drawn: tuple[Any, ...] | None = None  # what the GPU's texture shows: a still view is not drawn again
        self.gpu_probe: GpuProbe | None = None  # the GPU's last probe of the counts
        self.go_to(WHOLE_SET, 300, animate=False)
        # A tour from a link: it plays, with a banner. A new one is not saved yet (shared_tour).
        shared, is_new = open_shared_tour() if IN_BROWSER else ("", False)
        self.shared_tour, self.banner_tour = shared if is_new else "", shared
        self.old_link = IN_BROWSER and link_cannot_open()  # its banner says so
        opening = shared or START_TRIP
        trip = next((zooms for name, _point, zooms in PLACES if name == opening), None)
        if IN_BROWSER and self.go_to_link(view_in_address()):  # a link to a view: the page opens on it, paused
            trip = None
        if trip:  # the page opens on a trip, which plays from its first view
            self.start_tour(opening, animate=False)

    def tour_strategy(self) -> "Strategy":
        """The fastest strategy that draws this view right: C++ in double precision, the perturbation deeper"""
        if KERNELS is None:
            return STRATEGIES[1]
        return STRATEGIES[3] if self.width < WHOLE_SET[2] / 10.0 ** (DOUBLE_ENDS - 1) else STRATEGIES[2]

    def seconds_for(self, strategy: "Strategy", pixels: int) -> float | None:
        """The time a picture of this many pixels should take, from the pictures already computed here"""
        taken = sorted(self.costs.get(strategy.name, {}).items())
        if not taken:
            return None
        (small, t_small), (large, t_large) = taken[0], taken[-1]
        per_pixel = (t_large - t_small) / (large - small) if large > small else t_large / large
        return max(t_large + per_pixel * (pixels - large), 0.0)

    def all_pixels_seconds(self, strategy: "Strategy") -> float | None:
        """The time all the pixels of the view should take. In a browser, the C++ strategies have Web Workers."""
        if self.where is None:
            return None
        seconds = self.seconds_for(strategy, self.where[3] * self.where[4])
        if seconds is not None and WORKERS is not None and strategy.cpp_region:
            seconds /= WORKERS.size * WORKERS_EFFICIENCY
        return seconds

    def start_all_pixels(self, side: int, strategy: "Strategy") -> None:
        """All the pixels of a strategy's picture, from now on computed a little at each frame"""
        if self.where is not None and self.computed is not None:
            center_re, center_im, width, w, h = self.where
            full = View(center_re, center_im, width / w, w, h, self.max_iter, background=True)
            self.all_pixels = AllPixels(side, strategy.compute(full), self.computed, time.perf_counter())
            debug(f"all the pixels: {strategy.name} {w}x{h} workers={WORKERS.size if WORKERS is not None else 0}")

    def view_here(self, title: str, text: str) -> dict[str, Any]:
        """The current view, as a view of tours.json"""
        digits = max(6, int(-math.log10(self.width)) + 8)  # enough to find the view again
        return {"re": f"{self.center_re:.{digits}f}", "im": f"{self.center_im:.{digits}f}", "width": self.width,
                "iterations": self.max_iter, "title": title, "text": text, "palette": self.palette}

    def save_shared_tour(self) -> None:
        """The tour opened from a link joins my tours. The page's address forgets it: it is in my tours now."""
        MY_DATA["tours"].extend(SHARED_TOURS)
        SHARED_TOURS.clear()
        save_my_data()
        load_places()
        if IN_BROWSER:
            js.history.replaceState(js.history.state, "", link_to(TOUR_PARAM, ""))
        self.shared_tour, self.shared_saved_at = "", imgui.get_time()

    def save_place(self, name: str, note: str) -> None:
        """The current view joins my places, alone: "Save this place" """
        MY_DATA["places"].append({"name": name, **self.view_here(name, note)})
        save_my_data()
        load_places()
        self.place = name

    def view_text(self) -> str:
        """The current view in a link: "re,im,width,iterations" """
        digits = max(6, int(-math.log10(self.width)) + 8)  # enough to find the view again
        return f"{self.center_re:.{digits}f},{self.center_im:.{digits}f},{self.width:.6g},{self.max_iter}"

    def go_to_link(self, text: str) -> bool:
        """At once to the view of a link (view_text's format), paused. False: the text is not one."""
        try:
            center_re, center_im, width, max_iter = text.split(",")
            Decimal(center_re), Decimal(center_im)
            width_in_plane, iterations = float(width), int(max_iter)
        except (ValueError, ArithmeticError):
            return False
        if not 10.0 ** -DEEPEST < width_in_plane < 8 or not 1 <= iterations <= MAX_LINK_ITERATIONS:
            return False
        self.playing = False
        self.go_to((center_re, center_im, width_in_plane), iterations, animate=False)
        return True

    def gesture(self) -> None:
        """Called at each move of the view by hand (the wheel, a drag). The moves that follow each other without
        a pause are one gesture: the view before it is remembered once, for Back."""
        now = imgui.get_time()
        if now - self.gesture_at > GESTURE_PAUSE:
            self.remember()
        self.gesture_at = now
        self.stop, self.playing, self.dive = None, False, None  # by hand: no caption, and the trip stops
        self.tour_card_folded = self.tour_card_folded or self.narrow  # on a phone, the card folds while the view moves

    def remember(self) -> None:
        self.history.append((self.center_re, self.center_im, self.width, self.max_iter))

    def back(self) -> None:
        self.center_re, self.center_im, self.width, self.max_iter = self.history.pop()
        self.dive, self.stop, self.playing = None, None, False
        self.costs.clear()

    def go_to(self, place: tuple[str, str, float], max_iter: int, name: str = "", animate: bool = True,
              stop: int | None = None) -> None:
        """To a view (its center and its width). Animated: one zoom towards it, or out then in when it is far."""
        self.palette_blend = None
        getcontext().prec = digits_for(min(place[2], self.width) / 2000)
        target_re, target_im, target_width = Decimal(place[0]), Decimal(place[1]), place[2]
        self.max_iter = max_iter
        self.costs.clear()  # a new place: new costs
        self.place = name  # the place we went to: its name shows while its point is in view
        self.stop, self.by_hand = stop, False
        self.journey_at = imgui.get_time()
        if not animate:
            self.center_re, self.center_im, self.width, self.dive = target_re, target_im, target_width, None
            self.arrive()
            return
        self.remember()
        here, there = (self.center_re, self.center_im, self.width), (target_re, target_im, target_width)
        distance = float(max(abs(target_re - self.center_re), abs(target_im - self.center_im)))
        if distance < 0.5 * max(self.width, target_width):  # one view holds the other's center: one zoom
            self.dive = [(here, there)]
        else:  # out towards the middle until both fit, then in
            high = min(max(self.width, target_width, 2.5 * distance), float(WHOLE_SET[2]))
            middle = ((self.center_re + target_re) / 2, (self.center_im + target_im) / 2, high)
            self.dive = [(here, middle), (middle, there)]
        leg_end = self.dive[0][1]
        if math.log10(leg_end[2] / self.width) > FADE_DECADES:  # a long zoom out: a fade to its end instead
            self.fade = (self.image.copy(), imgui.get_time())
            self.center_re, self.center_im, self.width = leg_end
            self.dive.pop(0)
        self.leg_start = imgui.get_time()
        palette = VIEW_PALETTES.get((name, stop)) if stop is not None else None
        if palette in PALETTES and palette != self.palette:  # the palettes blend while the view travels
            seconds = sum(leg_seconds(start[2], end[2], self.playing) for start, end in self.dive)
            self.palette_blend = (self.palette, self.leg_start, self.leg_start + seconds)
            self.palette = str(palette)

    def palette_stops(self) -> Stops:
        """The palette now: during a journey to a view of another palette, a blend of the two"""
        if self.palette_blend is not None:
            leaving, start, end = self.palette_blend
            part = (imgui.get_time() - start) / max(end - start, 1e-6)
            if part < 1:
                return blended_palette(PALETTES[leaving], PALETTES[self.palette], max(part, 0.0))
            self.palette_blend = None
        return PALETTES[self.palette]

    def arrive(self) -> None:
        """The journey to a view has ended: the time to look at it starts, and a tour's view takes its palette"""
        self.arrived_at = self.landed_at = imgui.get_time()
        palette = VIEW_PALETTES.get((self.place, self.stop)) if self.stop is not None else None
        if palette in PALETTES:  # a name this page knows
            self.palette = palette

    def step(self, by: int) -> None:
        """To the next or the previous view of the place we are in"""
        views = next((zooms for name, _point, zooms in PLACES if name == self.place), None)
        if not views or len(views) < 2:
            return
        if self.stop is None:  # moved by hand since: the first view deeper than this one, or the last wider
            deeper = [i for i, view in enumerate(views) if view[0] < self.width * 0.99]
            index = (deeper[0] if deeper else len(views)) - (1 if by < 0 else 0)
        else:
            index = self.stop + by
        if 0 <= index < len(views):
            width, max_iter, _short, _story, point = views[index]
            self.go_to((*point, width), max_iter, self.place, stop=index)

    def play(self, views: list[Zoom]) -> None:
        """Plays the tour on: from the view we are at, from the next one when we left the views, or from the start
        at its end"""
        self.playing = True
        at_end = self.stop == len(views) - 1
        if self.stop is None:
            self.step(1)
        if at_end or self.stop is None:
            self.start_tour(self.place)

    def start_tour(self, name: str, animate: bool = True) -> None:
        """A tour from its first view, with its title card at the top. It plays when it has several views."""
        views = next((zooms for title, _point, zooms in PLACES if title == name), [])
        if not views:
            return
        width, max_iter, _short, _story, point = views[0]
        self.playing = len(views) > 1
        self.go_to((*point, width), max_iter, name, animate=animate, stop=0)
        if self.playing:
            self.show_title_card(name)

    def show_title_card(self, name: str) -> None:
        """A tour's title card (see title_card()), for its reading time"""
        seconds = title_card_seconds(tour_description(name))
        self.title_card = TitleCard(name, imgui.get_time(), seconds, seconds)

    def pause(self) -> None:
        """Stops the tour, and its journey where it is, as a video"""
        self.playing = False
        if self.dive:
            self.dive, self.stop = None, None

    def next_view(self, views: list[Zoom]) -> None:
        """To the next view. During a journey: at once to the view it goes to."""
        if self.dive and self.stop is not None:
            width, max_iter, _short, _story, point = views[self.stop]
            self.go_to((*point, width), max_iter, self.place, animate=False, stop=self.stop)
        else:
            self.step(1)

    def move(self, d_re: float, d_im: float) -> None:
        getcontext().prec = digits_for(self.width / 2000)
        self.center_re += Decimal(d_re)
        self.center_im += Decimal(d_im)


STATE: State | None = None
JOURNEY_SECONDS, JOURNEY_POWER = 1.45, 0.46  # the time of a journey: JOURNEY_SECONDS * decades ** JOURNEY_POWER
CLICK_SPEED = 2.0  # a journey asked with a click is this many times faster than one of a trip that plays


def leg_seconds(start_width: float, end_width: float, playing: bool) -> float:
    """The time of a journey's leg. It grows with the gap between its zooms, but less than in proportion: 2 s for 2
    decades, 7 s for 30. A journey asked with a click goes faster than one of a trip that plays."""
    decades = abs(math.log10(start_width / end_width))
    seconds = JOURNEY_SECONDS * decades ** JOURNEY_POWER if decades > 0.004 else PAN_SECONDS
    return max(0.4, seconds / (1 if playing else CLICK_SPEED))


ALL_BLACK_LIMIT = 50000  # the automatic iterations stop here when no pixel escapes
HANDLE_EM = 1.8  # the split view's handle: this far from the top of the picture, in em (on a phone: at mid-height)
GESTURE_PAUSE = 0.5  # seconds without a move of the view: the next wheel or drag is a new step for Back
PAN_SECONDS = 0.9  # a journey between two views of the same width: a slide (or a pause, when they are the same)
PLAY_SECONDS = 5.0  # playing a tour: the time to look at each view, once its picture is complete (more for a long text)
PLAY_WHOLE_SECONDS = 1.5  # and at the whole set, where a trip starts
READING_CHARS_PER_SECOND = 20.0  # a text shown while a tour plays stays this long: a brisk pace of subtitles
READING_MOST_SECONDS = 10.0  # and never longer: a long text can be paused, or read on the next views


def reading_seconds(text: str) -> float:
    """The time to read a text, while a tour plays"""
    return min(1.0 + len(text) / READING_CHARS_PER_SECOND, READING_MOST_SECONDS)


def view_seconds(place: str, stop: int | None, width: float) -> float:
    """While a tour plays: how long a view stays, to look at it and read its subtitle"""
    views = next((zooms for name, _point, zooms in PLACES if name == place), [])
    story = views[stop][3] if stop is not None and stop < len(views) else ""
    return max(PLAY_WHOLE_SECONDS if width >= WHOLE_SET[2] else PLAY_SECONDS, reading_seconds(story))


def tour_description(name: str) -> str:
    """A tour's description, from its entry (tours.json, or my tours): empty for a place"""
    return str(TOUR_INFO.get(name, {}).get("description", ""))
FADE_DECADES = 2.0  # a journey that would zoom out by more decades fades instead
FADE_SECONDS = 0.7
DOUBLE_CLICK_ZOOM = 6.0  # a double click zooms in by this factor, around the clicked point
WHEEL_ZOOM = 1.25  # a notch of the wheel zooms in by this factor
STILL_SECONDS = 0.3  # the GPU computes all the pixels once the view stopped for this long
NARROW_EM = 36  # a picture narrower than this, in em (a phone): the place and the depth as chips at the top
DEEPEST = 300  # the deepest zoom, in decades: a double holds numbers down to 1e-308
GAUGE_DECADES = 60  # the gauge's last decade: deeper pictures take minutes
DOUBLE_ENDS = 13  # the decade where the strategies in double precision start to be wrong
MARGIN_EM = 0.6  # between the panels over the picture and its edges, in em
BAR_MAX_EM = 46  # the player's bar, on a wide picture: centered, and at most this wide, in em
BAR_ROW_EM = 2.6  # the height of its row of buttons, in em: the play disc's diameter
BAR_BUTTON_EM = 2.3  # its other buttons, in em
BAR_TAP_PX = 34.0  # on a phone, the buttons are a thumb's size, in pixels
PLAY_TAP_PX = 40.0  # and the play disc
BAR_GAP_PX = 4.0  # and the gap between two buttons
BAR_ALPHA = 0.8  # the bar's ground: this opaque. The picture shows through it.
LINE_EM = 0.28  # the tour's progress line: its thickness, in em
TICK_EM = 0.7  # a tick's height, in em
KNOB_EM = 1.0  # the knob's diameter, in em
ICON_NUDGE_EM = 0.1  # Font Awesome's glyphs sit this high in a frame: they are drawn this much lower
GAUGE_EM = 5.2  # the width kept for the gauge, along the right edge of a wide picture, in em
SUBTITLES_EM = 54  # the subtitles' panel: at most this wide, in em
SUBTITLES_ALPHA = 0.74  # its ground: this opaque
TITLE_FONT, STORY_FONT = 1.28, 1.14  # a view's name and its story, in multiples of the text's size
TITLE_FONT_PHONE, STORY_FONT_PHONE = 1.07, 1.0  # and on a phone
CREDIT_FONT = 0.85  # "a tour by ..." in a tour's title card: this much of the story's font
FOOT_FONT_PHONE = 0.8  # the footer of "Build a tour" on a phone: its buttons' text, smaller, to fit one row
TITLE_CARD_EM = 35  # a tour's title card, on a wide picture: this wide, in em
TITLE_CARD_MOVE = 0.45  # it slides in and lifts out in this many seconds
TITLE_CARD_LINES, TITLE_CARD_LINES_PHONE = 3, 4  # its description: this many lines, then "more"
TITLE_CARD_WORD_SECONDS = 0.3  # it stays 2 s plus this for each word of the description, 4 to 12 s


def title_card_seconds(description: str) -> float:
    """How long a tour's title card stays: the time to read its description (3 s with none)"""
    if not description:
        return 3.0
    return min(max(2.0 + TITLE_CARD_WORD_SECONDS * len(description.split()), 4.0), 12.0)
SUBTITLE_LINES = 3  # on a phone, a view's story shows this many lines, then "more"
SUBTITLE_FADE_OUT = 0.3  # seconds: a subtitle fades out when a journey starts
SUBTITLE_FADE_IN = 0.5  # and the next one fades in once it arrived
HELP_EM = 26  # the help card's width, in em
TOUR_CARD_EM = 22  # "Build a tour", on a wide picture: this wide, in em
TOUR_CARD_LINES = 2  # its "What to see there": this many lines (it becomes the view's subtitle)
TOUR_CARD_ALPHA = 0.94  # its ground: nearly opaque, since its fields are read over the picture
END_CARD_EM = 30  # the end card, on a wide picture: this wide, in em
BANNER_EM = 34  # a shared tour's banner, on a wide picture
TOURS_LIST_EM = 26  # the tours' list, on a wide picture: this wide, in em
PLACES_MENU_HEIGHT = 0.75  # the places menu, at most this much of the window's height: then it scrolls
TOUR_PICTURE_EM = (4.0, 2.5)  # a tour's picture in it, in em
TOUR_PICTURE_PIXELS = (128, 80)  # computed at this size: twice as many pixels as shown, for sharp screens
PROPOSAL_PICTURE_PIXELS = (1200, 750)  # the last view's picture, for a proposal's discussion
PROPOSE_EM = 30  # "Propose this tour…", on a wide picture
CARD_RECT_PREF = "tour_card_rect"  # a lasting pref: where the card was moved on a desktop, and its width
CARD_MIN_WIDTH, CARD_MAX_WIDTH = 300.0, 760.0  # the card's width, when resized by its corner
CARD_CORNER_EM = 1.0  # the corner that resizes the card
TOUR_CARD_ROWS = 8  # its steps: this many rows, then they scroll (on a phone: half as many)
UNDO_SECONDS = 6.0  # a step removed: "Undo" shows this long
WHOLE_STEP = ("Full Mandelbrot set", "We start from the full Mandelbrot set.")  # "Start from the whole set": step 1
PLACE_CARD_EM = 20  # "Save this place", on a wide picture: this wide, in em
PLACE_SAVED_SECONDS = 3.0  # a place saved: "Saved in My places" shows this long, in Advanced
FACTS_EM = 44  # the facts page's column, at most, in em: about 90 characters
FACT_PICTURE_EM = 13  # a fact's picture beside its text, in em. On a narrow column: above it, as wide as the card.
FACT_PICTURE_BESIDE_EM = 32  # the column's width from which the pictures go beside the texts, in em
FACT_PICTURE_RATIO = 0.625  # a fact's picture is at most this high, for its width: a portrait gets narrower
PICKER_HINT_SECONDS = 6.0  # at the end of the first tour, "Pick another tour here" shows this long, or until a tap
PICKER_HINT_PREF = "tour_picker_hint_done"  # a lasting pref: the hint was shown, or the visitor found the picker
POPUP_CLOSE_FRAMES = 5  # a press on a popup's button within this many frames after the popup was open closed it


def picture(size: imgui.ImVec2) -> tuple[imgui.ImVec2, int, int]:
    """The picture, its mouse handling, and its computation when something changed. Returns its place."""
    state = STATE
    assert state is not None
    w, h = max(int(size.x), 16), max(int(size.y), 16)
    pixel = state.width / w

    # The mouse: an invisible button under the picture takes the wheel, the drags and the double clicks
    top_left = imgui.get_cursor_screen_pos()
    imgui.invisible_button("##picture", imgui.ImVec2(w, h))
    imgui.set_item_key_owner(imgui.Key.mouse_wheel_y)
    imgui_touch.set_item_takes_drags()  # on a touch screen: a finger's drag moves the view
    imgui_touch.set_item_pinch_as_wheel(WHEEL_ZOOM)  # and a pinch zooms, as the wheel
    io = imgui.get_io()
    mx, my = io.mouse_pos.x - top_left.x - w / 2, io.mouse_pos.y - top_left.y - h / 2  # the mouse, from the center
    on_divider = state.other is not None and imgui.is_item_hovered() and \
        abs(io.mouse_pos.x - (top_left.x + state.split * w)) < em_size(0.8)
    if imgui.is_item_activated() and on_divider:
        state.dragging_split = True
    if not imgui.is_item_active():
        state.dragging_split = False
    if on_divider or state.dragging_split:
        imgui.set_mouse_cursor(imgui.MouseCursor_.resize_ew)
    if state.dragging_split:  # the split view's divider follows the mouse
        state.split = min(max((io.mouse_pos.x - top_left.x) / w, 0.03), 0.97)
    elif imgui.is_item_active() and (io.mouse_delta.x or io.mouse_delta.y):
        state.gesture()
        state.move(-io.mouse_delta.x * pixel, io.mouse_delta.y * pixel)
    if imgui.is_item_hovered() and io.mouse_wheel and state.dive is None:
        factor = WHEEL_ZOOM ** -io.mouse_wheel
        if 10.0 ** -DEEPEST < state.width * factor < 8:  # zoom around the mouse: the point under it stays there
            state.gesture()
            state.move(mx * pixel * (1 - factor), -my * pixel * (1 - factor))
            state.width *= factor
            state.by_hand = True
    if imgui.is_item_hovered() and imgui.is_mouse_double_clicked(0) and state.width > 10.0 ** (3 - DEEPEST) \
            and not on_divider:
        state.remember()  # the view dives towards the clicked point, which comes to the center
        here = (state.center_re, state.center_im, state.width)
        state.move(mx * pixel, -my * pixel)
        there = (state.center_re, state.center_im, state.width / DOUBLE_CLICK_ZOOM)
        state.center_re, state.center_im = here[0], here[1]
        state.dive, state.leg_start = [(here, there)], imgui.get_time()
        state.stop, state.playing = None, False
        state.by_hand = True
    tapped = imgui.is_item_deactivated() and io.mouse_drag_max_distance_sqr[0] < io.mouse_drag_threshold ** 2
    if tapped and state.advanced_open:  # a tap on the picture closes the advanced panel
        state.advanced_open = False
    elif tapped and state.playing:  # or pauses a tour that plays, as a video
        state.pause()
    elif tapped:  # or closes the end card
        state.end_card_closed = (state.place, state.landed_at)

    # A journey: its current leg moves the view
    if state.dive:
        (re0, im0, w0), (re1, im1, w1) = state.dive[0]
        elapsed = imgui.get_time() - state.leg_start
        time_part = min(1.0, elapsed / leg_seconds(w0, w1, state.playing))
        progress = time_part * time_part * (3 - 2 * time_part)  # slow at both ends
        state.width = w0 * (w1 / w0) ** progress
        # In the picture, the point the view zooms towards drifts to the center while the zoom goes on: its
        # distance to the center, in widths of the view, goes from its first value to 0. Zooming out, the same
        # backwards: the point the view leaves drifts away from the center.
        if w1 <= w0:
            left = Decimal((1 - progress) * state.width / w0)
            state.center_re, state.center_im = re1 + (re0 - re1) * left, im1 + (im0 - im1) * left
        else:
            gone = Decimal(progress * state.width / w1)
            state.center_re, state.center_im = re0 + (re1 - re0) * gone, im0 + (im1 - im0) * gone
        if time_part >= 1.0:
            state.center_re, state.center_im, state.width = re1, im1, w1
            state.dive.pop(0)
            state.leg_start = imgui.get_time()
    if state.dive is not None and not state.dive:
        state.dive = None
        state.arrive()
    # Playing: once the picture of a view is complete and was shown for a while, on to the next
    if state.playing and state.dive is None:
        complete = state.all_pixels is None and state.shrinks and max(state.shrinks) == 1
        if not complete:
            state.arrived_at = imgui.get_time()  # the time to look starts once the picture is sharp
        elif imgui.get_time() - state.arrived_at > view_seconds(state.place, state.stop, state.width):
            before = state.stop
            state.step(1)
            state.playing = state.stop != before  # the last view: the trip is over
            if not state.playing and not picker_known():  # the end of the first tour: where the others are
                state.picker_hint_at = imgui.get_time()
                remember_picker_known()
        state.playing = state.playing and state.stop is not None

    # The strategy: Automatic follows the depth (the GPU while float32 holds, then the fastest CPU strategy that is
    # right), else the one picked by hand, even where it stops being exact. The GPU only up to its iterations.
    gpu_affords = GPU is not None and state.max_iter <= GPU.max_iter
    on_gpu = gpu_affords and (state.width / w > GPU_DEEPEST_PIXEL if state.automatic else state.picked_gpu)
    if (state.automatic or state.picked_gpu) and state.tour_strategy() is not state.strategy:
        state.strategy = state.explained = state.tour_strategy()  # the CPU's strategy, when the GPU does not draw
    # Compute, when the view or the strategy changed, and again once the view stopped, with a larger budget
    where = (state.center_re, state.center_im, state.width, w, h)
    if where != state.where:
        state.where, state.moved_at = where, imgui.get_time()
    moving = imgui.get_time() - state.moved_at < 0.15
    if not moving and state.auto_iterations and state.by_hand and state.late is not None:
        # Many pixels escape late: the boundary needs more iterations. Nearly all escape early: fewer will do.
        # No pixel escapes (a black picture): more too, up to a point, since the inside of the set stays black.
        # On the GPU, up to its cap: beyond it, the CPU would draw, seconds a picture near the cusp
        most = GPU.max_iter if state.on_gpu and GPU is not None else MAX_LINK_ITERATIONS
        if state.late > 0.4 * state.max_iter and (state.late < math.inf or state.max_iter < ALL_BLACK_LIMIT) and \
                state.max_iter < most:
            state.max_iter, state.late = min(int(state.max_iter * 1.5), most), None
            debug(f"iterations up: {state.max_iter}")
        elif state.late < 0.05 * state.max_iter and state.max_iter > 300:
            state.max_iter, state.late = max(int(state.max_iter / 1.5), 300), None
            debug(f"iterations down: {state.max_iter}")
    state.on_gpu = on_gpu and state.other is None  # the split view composes two pictures of the CPU
    if state.on_gpu and state.fade is None:
        gpu_picture(top_left, w, h)
        return top_left, w, h
    strategies = [state.strategy] + ([state.other] if state.other is not None else [])  # two: a split view
    budget = (MOVING_BUDGET if moving else STILL_BUDGET) / len(strategies)  # each strategy has its own

    def affordable_shrink(strategy: Strategy) -> int:
        """One pixel out of shrink x shrink: what the strategy can compute in its budget"""
        if strategy.name not in state.costs:
            return 8  # a first, coarse picture measures the cost
        return next((k for k in (1, 2, 4) if (state.seconds_for(strategy, (w // k) * (h // k)) or 0) <= budget), 8)

    shrinks = [affordable_shrink(strategy) for strategy in strategies]
    wanted = ("/".join(strategy.name for strategy in strategies), *where, state.max_iter)
    same_view = wanted == state.computed and len(state.shrinks) == len(strategies)
    job = state.all_pixels
    if job is not None and job.wanted != wanted:  # the view moved, or a strategy changed: its picture is dropped
        job.steps.close()
        state.all_pixels = job = None
    if job is None and same_view and not moving and state.dive is None:
        # Once the view stopped: all the pixels by themselves, for the first strategy that can have them quickly
        for side, strategy in enumerate(strategies):
            quick = (state.all_pixels_seconds(strategy) or math.inf) < QUICK_SECONDS
            if state.shrinks[side] > 1 and (quick or state.playing) and state.cancelled != (wanted, side):
                state.start_all_pixels(side, strategy)
                break
        job = state.all_pixels
    if job is not None:  # "All the pixels": a slice of its computation, at each frame
        all_pixels_slice(job, w, h)
    elif not same_view or any(new < old for new, old in zip(shrinks, state.shrinks, strict=True)):
        if not same_view:
            state.counts, state.each_seconds, state.shrinks = [None] * len(strategies), [0.0] * len(strategies), []
        for i, (strategy, shrink) in enumerate(zip(strategies, shrinks, strict=True)):
            if same_view and state.shrinks[i] <= shrink:
                continue  # this side is already as fine: only the other one is computed again
            view = View(state.center_re, state.center_im, state.width / w * shrink, w // shrink, h // shrink,
                        state.max_iter)
            start_time = time.perf_counter()
            state.counts[i] = whole(strategy.compute(view))
            state.each_seconds[i] = time.perf_counter() - start_time
            state.costs.setdefault(strategy.name, {})[view.w * view.h] = state.each_seconds[i]
            debug(f"cpu {strategy.name} {view.w}x{view.h} (1/{shrink * shrink}) max_iter={state.max_iter} "
                  f"zoom={depth_text(state.width)}")
            if same_view:
                state.shrinks[i] = shrink
        if not same_view:
            state.shrinks = shrinks
        state.computed = wanted
        escaped = state.counts[0][0][state.counts[0][0] < state.max_iter]
        state.late = float(np.percentile(escaped, 90)) if escaped.size else math.inf

    # Color the counts, when they or the palette changed: one picture per strategy
    palette = state.palette_stops()
    painted = (state.computed, tuple(state.shrinks), tuple(palette))
    if painted != state.painted and state.counts and state.computed is not None:
        state.sides, state.lowest = [], []
        for counts in state.counts:  # each with its own colors: a strategy that is wrong does not spoil the other
            image = colors(counts, state.computed[-1], palette)
            rows, columns = np.arange(h) * image.shape[0] // h, np.arange(w) * image.shape[1] // w
            state.sides.append(image[rows][:, columns])  # stretched to the size of the picture
            state.lowest.append(float(smooth_counts(counts).min()))
        state.painted = painted
    # The image: one picture, or the left of the first and the right of the second
    composed = (state.painted, state.split if len(state.sides) > 1 else None)
    recompose = composed != state.composed and bool(state.sides)
    if recompose:
        column = int(state.split * w)
        state.image = np.ascontiguousarray(
            state.sides[0] if len(state.sides) == 1 else
            np.hstack([state.sides[0][:, :column], state.sides[1][:, column:]]))
        state.composed = composed
    # A fade from the picture we left (a long zoom out) to this one
    shown, refresh = state.image, recompose
    if state.fade is not None:
        left_picture, start = state.fade
        mix = int(256 * min(1.0, (imgui.get_time() - start) / FADE_SECONDS))
        if mix >= 256 or left_picture.shape != state.image.shape:
            state.fade, refresh = None, True
        else:
            mixed = left_picture.astype(np.uint16) * (256 - mix) + state.image.astype(np.uint16) * mix
            shown = (mixed // 256).astype(np.uint8)
            refresh = True
    imgui.set_cursor_screen_pos(top_left)
    immvision.image_display("##mandelbrot", shown, (w, h), refresh_image=refresh)
    if state.fade is not None or state.dive:
        hello_imgui.set_item_is_live()  # a fade or a journey goes on by itself: no idling meanwhile
    if state.other is not None and len(state.each_seconds) > 1 and len(state.shrinks) > 1:
        divider(top_left, w, h)
    return top_left, w, h


def gpu_reference(pixel: float) -> tuple[Decimal, Decimal]:
    """The point of the GPU's reference orbit, computed again when the view left it: during a journey, the end of
    its leg (or its start, zooming out), else the view's center"""
    state = STATE
    assert state is not None
    ref = state.gpu_ref
    in_view = ref is not None and ref[2] == state.max_iter and pixel > ref[3] and \
        max(abs(ref[0] - state.center_re), abs(ref[1] - state.center_im)) < Decimal(state.width)
    if ref is None or not in_view:
        point, ref_pixel = (state.center_re, state.center_im), pixel / 1e6  # digits for zooming in a little
        if state.dive:
            (re0, im0, w0), (re1, im1, w1) = state.dive[0]
            point = (re1, im1) if w1 <= w0 else (re0, im0)
            ref_pixel = min(ref_pixel, pixel * min(w0, w1) / state.width)
        GPU.set_reference(reference_orbit(View(point[0], point[1], ref_pixel, 1, 1, state.max_iter)))
        debug(f"reference orbit: {GPU.ref_count} points, digits={getcontext().prec}")
        state.gpu_ref = ref = (point[0], point[1], state.max_iter, ref_pixel)
    return ref[0], ref[1]


def gpu_picture(top_left: imgui.ImVec2, w: int, h: int) -> None:
    """The picture by the GPU, drawn again when the view changes: while it moves, at a lower resolution"""
    state = STATE
    assert state is not None
    if state.all_pixels is not None:
        state.all_pixels.steps.close()
        state.all_pixels = None
    moving = bool(state.dive) or imgui.get_time() - state.moved_at < STILL_SECONDS
    drawn = (state.where, state.max_iter, tuple(state.palette_stops()), moving)
    if drawn != state.gpu_drawn:
        gpu_draw(w, h, moving)
        state.gpu_drawn = drawn
    imgui.set_cursor_screen_pos(top_left)
    imgui.image(imgui.ImTextureRef(GPU.texture_id), (w, h))
    if state.dive:
        hello_imgui.set_item_is_live()  # a journey goes on by itself: no idling meanwhile
    # What the CPU's path reads: a complete picture (a trip plays on), and nothing to reuse when it takes over
    state.shrinks, state.computed, state.painted, state.composed = [1], None, None, None


def moving_scale(w: int, h: int, iterations_a_pixel: float) -> int:
    """While the view moves, the GPU computes one pixel out of scale x scale: at least GPU_MOVING_SCALE, more when the
    pixels are costly (near the cusp, tens of thousands of iterations each), to stay within the budget of a frame"""
    budget = GPU_MOVING_BUDGET_TOUCH if GPU.touch else GPU_MOVING_BUDGET
    scale = math.ceil(math.sqrt(w * h * iterations_a_pixel / budget))
    return min(max(scale, GPU_MOVING_SCALE), GPU_MOVING_SCALE_MAX)


@dataclass
class GpuProbe:
    """What the GPU's small picture of counts tells, read back"""
    width: float  # the view's width it was taken at
    max_iter: int
    lowest: float  # the lowest count: where the palette starts
    late: float  # 90% of the pixels escape before this count: for the automatic iterations
    iterations_a_pixel: float  # the mean cost of a pixel (a black one: all the iterations): the resolution while moving


def gpu_probe(center: tuple[float, float], w: int, h: int, perturbation: bool) -> GpuProbe:
    """A small picture of the view's counts, computed and read back: the GPU's work so far must end first"""
    state = STATE
    assert state is not None
    probe_h = max(GPU_PROBE * h // w, 1)
    counts = GPU.probe_counts(GPU_PROBE, probe_h, center, state.width / GPU_PROBE, state.max_iter, perturbation)
    escaped = counts[~np.isnan(counts)]
    debug(f"gpu probe black={1 - escaped.size / counts.size:.2f} perturbation={perturbation} ref={GPU.ref_count} "
          f"zoom={depth_text(state.width)}")
    return GpuProbe(state.width, state.max_iter, float(escaped.min()) if escaped.size else 0.0,
                    float(np.percentile(escaped, 90)) if escaped.size else math.inf,
                    float(np.nan_to_num(counts, nan=state.max_iter).mean()))


def gpu_draw(w: int, h: int, moving: bool) -> None:
    """Queues the GPU's picture, after a probe of its counts (gpu_probe). While the view moves: at a lower resolution,
    and with the last probe while the zoom stays about the same (a pan): its read back would wait for the GPU at each
    frame, as long as its slowest pixel (near the cusp, tens of thousands of iterations one after the other)."""
    state = STATE
    assert state is not None
    pixel = state.width / w
    perturbation = pixel < GPU_PLAIN_PIXEL
    if perturbation:  # the view's center, from the reference point
        ref_re, ref_im = gpu_reference(pixel)
        center = (float(state.center_re - ref_re), float(state.center_im - ref_im))
    else:
        center = (float(state.center_re), float(state.center_im))
    probe = state.gpu_probe
    kept = moving and probe is not None and probe.max_iter == state.max_iter and \
        1 / GPU_PROBE_KEPT_ZOOM < probe.width / state.width < GPU_PROBE_KEPT_ZOOM
    if not kept or probe is None:
        probe = state.gpu_probe = gpu_probe(center, w, h, perturbation)
    state.late = probe.late
    scale = moving_scale(w, h, probe.iterations_a_pixel) if moving else 1
    debug(f"gpu {strategy_label()} {w}x{h} drawn={w // scale}x{h // scale} max_iter={state.max_iter} "
          f"probe {'kept' if kept else 'new'}")
    GPU.draw(GPU.picture, w // scale, h // scale, center, pixel * scale, state.max_iter, perturbation, probe.lowest,
             state.palette_stops())


def all_pixels_slice(job: AllPixels, w: int, h: int) -> None:
    """Computes "All the pixels" for a moment, and from time to time paints the rows that are ready over the
    coarse picture. At the end, its arrays become the picture's."""
    state = STATE
    assert state is not None and state.computed is not None
    stop_at, complete = time.perf_counter() + SLICE_SECONDS, False
    while time.perf_counter() < stop_at and not complete:
        step = next(job.steps, None)
        if step is None:  # the end: the last step holds the complete arrays
            complete = True
        else:
            progressed = job.last is None or step[0] > job.last[0]
            job.last = step
            if not progressed:  # waiting for threads or workers: the frame can go on
                break
    if job.last is None:
        return
    job.fraction, counts, ready = job.last
    if complete:  # the usual painting takes over
        state.counts[job.side], state.shrinks[job.side] = counts, 1
        state.each_seconds[job.side] = time.perf_counter() - job.start_time
        state.all_pixels = None
    elif time.perf_counter() - job.painted_at > REPAINT_SECONDS and job.side < len(state.sides):
        image = colors(counts, state.computed[-1], state.palette_stops(), state.lowest[job.side])
        rows, columns = np.arange(h) * image.shape[0] // h, np.arange(w) * image.shape[1] // w
        filled = ready[rows]  # the rows of the picture whose pixels are ready
        state.sides[job.side][filled] = image[rows[filled]][:, columns]
        job.painted_at, state.composed = time.perf_counter(), None


def divider(top_left: imgui.ImVec2, w: int, h: int) -> None:
    """The split view's divider: a line with a handle"""
    state = STATE
    assert state is not None and state.other is not None
    draw_list = imgui.get_window_draw_list()
    white, black = imgui.IM_COL32(255, 255, 255, 255), imgui.IM_COL32(0, 0, 0, 255)
    narrow = w < em_size(NARROW_EM)  # a phone: the handle at mid-height, clear of the chips and the pickers
    x, r = top_left.x + state.split * w, em_size(0.75)
    y = top_left.y + (h / 2 if narrow else HANDLE_EM * em_size(1))
    draw_list.add_line((x, top_left.y), (x, top_left.y + h), black, 4)
    draw_list.add_line((x, top_left.y), (x, top_left.y + h), white, 2)
    draw_list.add_circle_filled((x, y), r + 2, black)
    draw_list.add_circle_filled((x, y), r, white)
    for sign in (-1, 1):  # two small arrows in the handle: it moves left and right
        tip = x + sign * r * 0.72
        back = tip - sign * r * 0.45
        draw_list.add_triangle_filled((tip, y), (back, y - r * 0.4), (back, y + r * 0.4), black)

# To picture a zoom: if the whole set were as wide as the observable universe, what would the picture be as wide as?
UNIVERSE = 8.8e26  # meters
SIZES = [(8.8e26, "the observable universe"), (1e21, "a galaxy"), (9e12, "the solar system"), (1.3e7, "the Earth"),
         (4e4, "a city"), (1.7, "a person"), (1e-4, "a hair's width"), (1e-6, "a bacterium"), (1e-10, "an atom"),
         (1.7e-15, "a proton"), (1.6e-35, "the Planck length, the smallest length that physics describes")]


def zoom_number(width: float) -> str:
    zoom = WHOLE_SET[2] / width
    exponent = math.floor(math.log10(zoom))
    return f"{zoom:,.0f}" if zoom < 1e6 else f"{zoom / 10 ** exponent:.1f} x 10^{exponent}"


def zoom_in_words(width: float) -> str:
    """A zoom, as a comparison of sizes"""
    size = UNIVERSE * width / WHOLE_SET[2]
    reference, name = min((entry for entry in SIZES if entry[0] >= size / 3), key=lambda entry: entry[0])
    ratio = reference / size  # the smallest thing that is not smaller than the picture
    if ratio < 30:
        thing = f"about as wide as {name}"
    elif ratio < 1e6:
        thing = f"{round(ratio, -int(math.log10(ratio))):,.0f} times smaller than {name}".replace(",", " ")
    else:
        thing = f"10^{round(math.log10(ratio))} times smaller than {name}"
    return f"If the whole set were as wide as the observable universe, this picture would be {thing}."


def count_text(count: int) -> str:
    """A count, its thousands apart: 16 000"""
    return f"{count:,}".replace(",", " ")


def depth_text(width: float) -> str:
    """A zoom, as a power of ten: 10^3.0"""
    return f"10^{max(math.log10(WHOLE_SET[2] / width), 0.0):.1f}"


# ======================================================================================================================
#                             The panels over the picture, and the explanations beside it
# ======================================================================================================================
# The page's one theme, the speed page's: Dear ImGui Bundle's dark theme (Darcula, darker), with these colors
# The controls (buttons, sliders, fields, checkboxes) sit on translucent panels, over bright pictures and dark ones:
# opaque grounds, darker than a panel over a bright picture, and a soft 1 px border (white at 16%) that reads over a
# dark one. The frames are the darkest, the buttons a step lighter.
THEME_COLORS = {"window_bg": "#1f2023", "popup_bg": "#2d3035", "border": "#ffffff29", "frame_bg": "#141518",
                "frame_bg_hovered": "#1c1e22", "frame_bg_active": "#22252a", "button": "#25282e",
                "button_hovered": "#333740", "button_active": "#3d424b", "text": "#e8e9eb", "text_disabled": "#a3a8b0"}
PANEL_BORDER = "#3a3d43"  # a panel's own border, darker than its controls'
ACCENT = imgui.ImVec4(0.247, 0.478, 0.839, 1.0)  # the tour's progress, the depth on the gauge
LIGHT_ACCENT = imgui.ImVec4(0.553, 0.702, 0.941, 1.0)  # the share family's glyphs
GOLD = imgui.ImVec4(0.949, 0.784, 0.420, 1.0)  # a tour's credit in its title card: "a tour by ..."
PANEL_ALPHA = 0.82  # the panels over the picture: their ground, this opaque


def hex_color(color: str) -> imgui.ImVec4:
    """A color written #rrggbb (opaque) or #rrggbbaa"""
    red, green, blue, alpha = (int(color[k:k + 2], 16) / 255 if len(color) > k else 1.0 for k in (1, 3, 5, 7))
    return imgui.ImVec4(red, green, blue, alpha)


FIELD_BORDER, FIELD_BORDER_HOVERED = hex_color("#ffffff29"), hex_color("#ffffff4d")  # a control's border (the theme's)
STEPS_WELL = imgui.ImVec4(0, 0, 0, 0.28)  # the steps' list in "Build a tour": a darker ground, on either theme
WARNING, DANGER = hex_color("#f2a63b"), hex_color("#e5606c")  # amber, red
ADVANCED_NOTE = hex_color("#bcc1c9")  # Advanced's notes and headings: dimmer than its labels, brighter than elsewhere
# A text of several lines wraps its long lines in its field (Dear ImGui 1.92.3, beta); its line breaks stay, and the
# subtitles show them
WRAPPED = imgui.InputTextFlags_.word_wrap


def field_border() -> None:
    """After a text field: its 1 px border, lighter when hovered, in the accent while typing. Over the picture, a field
    then reads as a field at a glance."""
    color = ACCENT if imgui.is_item_active() else FIELD_BORDER_HOVERED if imgui.is_item_hovered() else FIELD_BORDER
    imgui.get_window_draw_list().add_rect(imgui.get_item_rect_min(), imgui.get_item_rect_max(),
                                          imgui.get_color_u32(color), imgui.get_style().frame_rounding)


def tuned_theme() -> None:
    """The page's one theme: Dear ImGui Bundle's dark one, with THEME_COLORS. The pictures shine on a dark ground."""
    tweaked_theme = hello_imgui.get_runner_params().imgui_window_params.tweaked_theme
    tweaked_theme.theme = hello_imgui.ImGuiTheme_.darcula_darker
    hello_imgui.apply_tweaked_theme(tweaked_theme)
    style = imgui.get_style()
    for name, color in THEME_COLORS.items():
        style.set_color_(getattr(imgui.Col_, name), hex_color(color))
    style.frame_border_size = 1.0  # the controls' border


def begin_over_picture(name: str, pos: imgui.ImVec2, size: imgui.ImVec2 | None = None,
                       alpha: float = PANEL_ALPHA) -> None:
    """A semi-transparent panel at a fixed place over the picture (no size: as large as its content; a size with no
    height: as tall as its content). To be closed with end_over_picture(), which returns its size."""
    background = imgui.get_style_color_vec4(imgui.Col_.window_bg)
    imgui.set_cursor_screen_pos(pos)
    imgui.push_style_color(imgui.Col_.child_bg, imgui.ImVec4(background.x, background.y, background.z, alpha))
    fit = 0
    if size is None:
        fit = imgui.ChildFlags_.auto_resize_x | imgui.ChildFlags_.auto_resize_y | imgui.ChildFlags_.always_auto_resize
    elif size.y == 0:
        fit = imgui.ChildFlags_.auto_resize_y | imgui.ChildFlags_.always_auto_resize
    imgui.push_style_color(imgui.Col_.border, hex_color(PANEL_BORDER))
    imgui.begin_child(name, size or (0, 0), imgui.ChildFlags_.borders | fit)
    imgui.pop_style_color(2)


def end_over_picture() -> imgui.ImVec2:
    imgui.end_child()
    return imgui.get_item_rect_size()


def popup_button(label: str, popup: str, size: imgui.ImVec2 | None = None) -> bool:
    """A button that opens a popup, or closes it. Returns True when it opened the popup."""
    return toggle_popup(imgui.button(label, size or imgui.ImVec2(0, 0)), popup)


def toggle_popup(clicked: bool, popup: str) -> bool:
    """After a button: its click opens the popup. A press outside an open popup closes it before the button sees
    the click: the button then leaves it closed. Returns True when it opened the popup."""
    state = STATE
    assert state is not None
    if imgui.is_item_activated():
        frames_since_open = imgui.get_frame_count() - state.popup_seen_at.get(popup, -1000)
        state.press_closed_popup[popup] = frames_since_open <= POPUP_CLOSE_FRAMES
    if clicked and not state.press_closed_popup.get(popup, False):
        imgui.open_popup(popup)
        return True
    return False


def begin_popup(popup: str, flags: int = 0) -> bool:
    """imgui.begin_popup, which remembers when the popup was open (see popup_button)"""
    state = STATE
    assert state is not None
    shown = imgui.begin_popup(popup, flags)
    if shown:
        state.popup_seen_at[popup] = imgui.get_frame_count()
    return shown


def menu_button(label: str, popup: str, upwards: bool = True) -> None:
    """A text with a small arrow, which opens a menu above it or under it: `if begin_popup(popup): ...` follows"""
    imgui.push_style_color(imgui.Col_.button, imgui.ImVec4(0, 0, 0, 0))
    popup_button(f"{label}  {icons_fontawesome_6.ICON_FA_CARET_DOWN}###{popup}", popup)
    imgui.pop_style_color()
    low, high = imgui.get_item_rect_min(), imgui.get_item_rect_max()
    imgui.set_next_window_pos((low.x, low.y if upwards else high.y), imgui.Cond_.always, (0, 1 if upwards else 0))


def menu_item(label: str, note: str, selected: bool, note_at: float) -> bool:
    """A line of a menu: a label, and a note in a lighter color at note_at. Whether it was picked."""
    clicked = imgui.selectable(f"{label}##{note}", selected)[0]
    imgui.same_line(note_at)
    imgui.text_disabled(note)
    return clicked


def exact_note(deepest: str, narrow: bool, wide_note: str = "") -> str:
    """Where a strategy stays exact, in its menu: shorter on a phone"""
    return f"to {deepest}" if narrow else wide_note or f"exact to {deepest}"


def heading(text: str) -> None:
    """A section's title in a panel: small capitals, dimmed"""
    imgui.text_disabled(text.upper())


def strategy_label() -> str:
    """The strategy, as its picker shows it: "Automatic: GPU", or the one picked by hand"""
    state = STATE
    assert state is not None
    if not state.automatic:
        return "GPU" if state.picked_gpu else state.strategy.name
    return f"Automatic: {'GPU' if state.on_gpu else state.strategy.name}"


def strategy_menu(popup: str, narrow: bool) -> None:
    """The strategies: Automatic first, then the strategies of the CPU, each with how deep it stays exact, then the
    GPU. On a phone, shorter notes."""
    state = STATE
    assert state is not None
    if not begin_popup(popup):
        return
    note_at = em_size(11 if narrow else 12)
    automatic = "Automatic" if narrow else "Automatic: the fastest that stays exact"
    if menu_item(automatic, f"here: {'GPU' if state.on_gpu else state.strategy.name}", state.automatic,
                 note_at if narrow else em_size(18)):
        state.automatic, state.picked_gpu = True, False
    heading("On the CPU")
    for strategy in STRATEGIES:
        imgui.begin_disabled(bool(strategy.cpp_region) and KERNELS is None)
        if menu_item(strategy.name, exact_note(strategy.exact_to, narrow), not state.automatic and not state.picked_gpu
                     and strategy is state.strategy, note_at):
            state.automatic, state.picked_gpu = False, False
            state.strategy = state.explained = strategy  # the explanations follow the strategy, when it changes
        imgui.end_disabled()
    if KERNELS is None:
        imgui.text_disabled("The C++ strategies need a C++ compiler (c++ or cl) at the first run.")
    if GPU is not None:
        heading("On the GPU")
        if menu_item("GPU", exact_note("10^36", narrow, "float32, with perturbation, to 10^36"),
                     not state.automatic and state.picked_gpu, note_at):
            state.automatic, state.picked_gpu = False, True
    imgui.end_popup()


def split_strategy_menu(popup: str, current: Strategy, other: Strategy | None, narrow: bool) -> Strategy:
    """A side of the split view: the strategies of the CPU, opened by a menu_button. Returns the chosen one."""
    chosen = current
    if begin_popup(popup):
        for strategy in STRATEGIES:
            imgui.begin_disabled(strategy is other or (bool(strategy.cpp_region) and KERNELS is None))
            if menu_item(strategy.name, exact_note(strategy.exact_to, narrow), strategy is current,
                         em_size(11 if narrow else 12)):
                chosen = strategy
            imgui.end_disabled()
        imgui.end_popup()
    return chosen


def time_text(side: int, short: bool = False) -> str:
    """The time of a side's picture, and its share of the pixels when the budget did not afford them all"""
    state = STATE
    assert state is not None
    if side == 0 and state.on_gpu:
        return "all the pixels, at each frame"
    if side >= len(state.shrinks) or side >= len(state.each_seconds):
        return ""
    milliseconds, shrink = state.each_seconds[side] * 1000, state.shrinks[side]
    if short:
        return f"{milliseconds:.0f} ms" + (f", 1/{shrink * shrink}" if shrink > 1 else "")
    return f"{milliseconds:.0f} ms, " + ("all the pixels" if shrink == 1 else f"1 pixel out of {shrink * shrink}")


def palette_swatches() -> None:
    """A row of gradients: a click picks the palette. The picture is recolored at once, not computed again."""
    state = STATE
    assert state is not None
    gap = em_size(0.35)
    width = min(em_size(5.3), (imgui.get_content_region_avail().x - gap * (len(PALETTES) - 1)) / len(PALETTES))
    draw_list, size, steps = imgui.get_window_draw_list(), imgui.ImVec2(width, em_size(1.3)), 48
    for name in PALETTES:
        if imgui.invisible_button(f"##palette {name}", size):
            state.palette, state.palette_blend = name, None
        imgui.set_item_tooltip(name)
        low, high = imgui.get_item_rect_min(), imgui.get_item_rect_max()
        for i, (r, g, b) in enumerate(palette_colors(PALETTES[name], (np.arange(steps) + 0.5) / steps)):
            x0, x1 = low.x + size.x * i / steps, low.x + size.x * (i + 1) / steps
            draw_list.add_rect_filled((x0, low.y), (x1 + 1, high.y), imgui.IM_COL32(int(r), int(g), int(b), 255))
        if name == state.palette:  # the chosen one: a frame
            draw_list.add_rect((low.x - 1, low.y - 1), (high.x + 1, high.y + 1), imgui.get_color_u32(imgui.Col_.text),
                               thickness=2.5)
        elif imgui.is_item_hovered():
            draw_list.add_rect(low, high, imgui.get_color_u32(imgui.Col_.text_disabled))
        imgui.same_line(0, gap)
    imgui.new_line()


def where_we_are() -> str:
    """The name of the place in view: the first place with a point in the picture"""
    state = STATE
    assert state is not None
    if state.stop is not None and state.place:  # on a view of a place, or on the way to it: at any zoom
        return state.place
    if state.where is None or state.width > WHOLE_SET[2] / 10:
        return PLACES[0][0]
    center_re, center_im, width, w, h = state.where
    half_w, half_h = width / 2, width / 2 * h / w

    def inside(point: tuple[str, str]) -> bool:
        return abs(Decimal(point[0]) - center_re) < half_w and abs(Decimal(point[1]) - center_im) < half_h

    in_view = [name for name, _point, zooms in PLACES[1:] if any(inside(zoom[4]) for zoom in zooms)]
    if state.place in in_view:  # the place we went to, while its point is in view (places can overlap)
        return state.place
    return in_view[0] if in_view else "Uncharted waters"


def my_tours() -> list[str]:
    """My tours: their names, in the order they were made. A tour of the page that I edited is one of them."""
    return [tour["name"] for tour in MY_DATA["tours"]]


def my_tour(name: str) -> dict[str, Any] | None:
    """My tour of that name: its entry, to change it in place (then save_steps())"""
    return next((tour for tour in MY_DATA["tours"] if tour["name"] == name), None)


def accent_button(label: str) -> bool:
    """A button in the accent color, with white text"""
    for col in (imgui.Col_.button, imgui.Col_.button_hovered, imgui.Col_.button_active):
        imgui.push_style_color(col, ACCENT)
    imgui.push_style_color(imgui.Col_.text, imgui.ImVec4(1, 1, 1, 1))
    clicked = imgui.button(label)
    imgui.pop_style_color(4)
    return clicked


def same_line_if_fits(label: str) -> None:
    """Before a button: on the line of the previous item, or on the next line when it would not fit"""
    style = imgui.get_style()
    needed = imgui.calc_text_size(label.split("##")[0]).x + 2 * style.frame_padding.x
    imgui.same_line()
    if imgui.get_content_region_avail().x < needed:
        imgui.new_line()


def tour_steps(name: str) -> list[dict[str, Any]]:
    """A tour's steps, as views: those of my tour, or those of another tour as it plays (its first view the whole
    set), or none (a new tour)"""
    tour = my_tour(name)
    if tour is not None:
        return list(tour["views"])
    zooms = next((zooms for title, _point, zooms in PLACES[1:] if title == name and name in TOUR_INFO), [])
    return [{"re": point[0], "im": point[1], "width": width, "iterations": max_iter, "title": title, "text": text}
            for width, max_iter, title, text, point in zooms]


def editable_views(name: str, author: str) -> list[dict[str, Any]]:
    """The views of my tour of that name, to change them in place (then save_steps()). Another tour of the page is
    first copied into my tours, where it replaces the page's one: the page's tour itself never changes. A new name
    makes a new tour, by this author."""
    tour = my_tour(name)
    if tour is None:
        info = TOUR_INFO.get(name, {})
        tour = {"name": name, "author": info.get("author", author), "description": info.get("description", ""),
                **({"next": info["next"]} if "next" in info else {}), "views": tour_steps(name)}
        MY_DATA["tours"].append(tour)
    views: list[dict[str, Any]] = tour["views"]
    return views


def save_steps() -> None:
    """Saves my tours and places, and the places' list follows. A tour of mine with no view left is no more."""
    MY_DATA["tours"] = [tour for tour in MY_DATA["tours"] if tour["views"]]
    save_my_data()
    load_places()


def go_to_step(tour: str, step: dict[str, Any]) -> None:
    """To a step of a tour, as its tick on the bar goes there"""
    state = STATE
    assert state is not None
    zooms = next((zooms for name, _point, zooms in PLACES if name == tour), [])
    point = (step["re"], step["im"])
    stop = next((i for i, zoom in enumerate(zooms) if (zoom[0], zoom[4]) == (step["width"], point)), None)
    state.playing = False
    state.go_to((*point, step["width"]), step["iterations"], tour, stop=stop)


HELP_FILL = hex_color("#223050")  # the help's disc on a light ground: navy, its ? white
HELP_FILL_ON_DARK = hex_color("#4d6aa8")  # on a dark ground, where navy would vanish


def help_toggle(key: str) -> None:
    """A ? that opens a help inside the card, or closes it: a tap works on a phone, where a tooltip does not. A white ?
    on a filled disc (Font Awesome's circle-question, its ? cut out over a white disc), in the accent while open."""
    state = STATE
    assert state is not None
    opened = key in state.helps_open
    size = imgui.get_frame_height()
    if imgui.invisible_button(f"##help {key}", (size, size)):
        state.helps_open ^= {key}
    low, high = imgui.get_item_rect_min(), imgui.get_item_rect_max()
    glyph = imgui.get_font_baked().find_glyph(ord(icons_fontawesome_6.ICON_FA_CIRCLE_QUESTION))
    glyph_w, glyph_h = glyph.x1 - glyph.x0, glyph.y1 - glyph.y0
    center = imgui.ImVec2((low.x + high.x) / 2, (low.y + high.y) / 2)
    ground = imgui.get_style_color_vec4(imgui.Col_.window_bg)
    dark = 0.3 * ground.x + 0.6 * ground.y + 0.1 * ground.z < 0.5
    fill = ACCENT if opened or imgui.is_item_hovered() else HELP_FILL_ON_DARK if dark else HELP_FILL
    draw_list = imgui.get_window_draw_list()
    draw_list.add_circle_filled(center, min(glyph_w, glyph_h) * 0.42, imgui.IM_COL32(255, 255, 255, 255))
    draw_list.add_text((center.x - glyph_w / 2 - glyph.x0, center.y - glyph_h / 2 - glyph.y0),
                       imgui.get_color_u32(fill), icons_fontawesome_6.ICON_FA_CIRCLE_QUESTION)


CARD_HELPS = {  # the helps of "Build a tour", opened with their ?
    "card": ["Build a tour, view by view: move to a view, give it a title and what to see there, then Add.",
             "Your tours are in the places menu, under My tours."],
    "steps": ["A tap on a step goes back to it. The next Add goes after it.",
              f"{icons_fontawesome_6.ICON_FA_PEN} edits a step, {icons_fontawesome_6.ICON_FA_TRASH} removes it."],
    "tour": ["A new tour starts empty. The menu lists your tours.",
             "Edit an existing tour (advanced): a tour of the page becomes one of your tours at its first change. "
             "The page's own tour stays as it is."],
    "step": ["The title shows above the subtitles, and \"What to see there\" becomes the subtitle: two short lines "
             "read best."],
}


def card_section(title: str, help_key: str, note: str = "") -> None:
    """A section of "Build a tour", under a line: its title in small capitals, its ?, a note at the right. Then its
    help, when open."""
    imgui.separator()
    imgui.align_text_to_frame_padding()
    heading(title)
    imgui.same_line()
    help_toggle(help_key)
    if note:  # at the right, before the scrollbar, if any
        imgui.same_line()
        imgui.set_cursor_pos_x(imgui.get_cursor_pos_x() + imgui.get_content_region_avail().x
                               - imgui.calc_text_size(note).x)
        imgui.text_disabled(note)
    card_help(help_key)


def card_help(key: str) -> None:
    """The help that help_toggle(key) opens: a framed text in the card"""
    state = STATE
    assert state is not None
    if key not in state.helps_open:
        return
    imgui.push_style_color(imgui.Col_.child_bg, imgui.ImVec4(ACCENT.x, ACCENT.y, ACCENT.z, 0.15))
    imgui.begin_child(f"##help {key}", (0, 0), imgui.ChildFlags_.borders | imgui.ChildFlags_.auto_resize_y)
    for paragraph in CARD_HELPS[key]:
        imgui.text_wrapped(paragraph)
    imgui.end_child()
    imgui.pop_style_color()


def index_after_removal(step: int | None, removed: int) -> int | None:
    """A step's index once another step is removed: None when it was that one"""
    if step is None or step == removed:
        return None
    return step - 1 if step > removed else step


def new_tour_name() -> str:
    """A name for a tour started without one"""
    taken = {name for name, _point, _zooms in PLACES}
    return next(name for name in ["My first tour", *(f"My tour {n}" for n in range(2, 1000))] if name not in taken)


def steps_list(tour: str, steps: list[dict[str, Any]], narrow: bool) -> int | None:
    """The tour's steps, numbered: a tap goes to a step and selects it (a blue line shows where the next Add
    goes), the pen edits it (an orange frame), the bin removes it. Returns the step to remove."""
    state = STATE
    assert state is not None
    style = imgui.get_style()
    row = imgui.get_frame_height()
    rows = min(len(steps), TOUR_CARD_ROWS // (2 if narrow else 1))
    padding = imgui.ImVec2(em_size(0.25), em_size(0.25))
    # A well: a darker ground and a border, so that the steps read apart from the fields around them
    imgui.push_style_color(imgui.Col_.child_bg, STEPS_WELL)
    imgui.push_style_color(imgui.Col_.border, FIELD_BORDER)
    imgui.push_style_var(imgui.StyleVar_.child_rounding, em_size(0.4))
    imgui.push_style_var(imgui.StyleVar_.window_padding, padding)
    imgui.begin_child("##steps", (0, rows * row + (rows - 1) * style.item_spacing.y + 2 * padding.y),
                      imgui.ChildFlags_.borders)
    imgui.pop_style_var(2)
    imgui.pop_style_color(2)
    draw_list = imgui.get_window_draw_list()
    actions = 2 * row + 2 * style.item_spacing.x  # the pen and the bin, at the right of a step
    remove = None
    imgui.push_style_var(imgui.StyleVar_.selectable_text_align, (0, 0.5))
    for k, step in enumerate(steps):
        label = f"{k + 1}. {step['title'] or 'The whole set'}##step {k}"
        row_size = (imgui.get_content_region_avail().x - actions, row)
        if imgui.selectable(label, k == state.selected_step, size=row_size)[0]:
            state.selected_step = None if k == state.selected_step else k
            if state.selected_step is not None:
                go_to_step(tour, step)
        low, high = imgui.get_item_rect_min(), imgui.get_item_rect_max()
        if k == state.steps_scroll_to:
            imgui.set_scroll_here_y(0.5)
            state.steps_scroll_to = None
        if k == state.edited_step:
            draw_list.add_rect(low, high, imgui.get_color_u32(WARNING), style.frame_rounding)
        if k == state.selected_step and state.edited_step is None and k < len(steps) - 1:  # the next Add goes here
            y = high.y + style.item_spacing.y / 2
            draw_list.add_line((low.x, y), (high.x + actions, y), imgui.get_color_u32(ACCENT), 2.0)
        imgui.same_line()
        if imgui.button(f"{icons_fontawesome_6.ICON_FA_PEN}##edit {k}", (row, row)):
            state.edited_step = state.selected_step = k
            state.new_view[1:] = [step["title"], step["text"]]
            go_to_step(tour, step)
        imgui.same_line()
        if imgui.button(f"{icons_fontawesome_6.ICON_FA_TRASH}##remove {k}", (row, row)):
            remove = k
    imgui.pop_style_var()
    imgui.end_child()
    return remove


def author_field(name: str) -> None:
    """In "Build a tour": the author's name, remembered for the next tours. A tour of mine gets it at once."""
    state = STATE
    assert state is not None
    imgui.text_disabled("Your name, as the author")
    imgui.set_next_item_width(imgui.get_content_region_avail().x)
    changed, state.author = imgui.input_text_with_hint("##author", "Credited as: A tour by …", state.author)
    field_border()
    if changed:
        hello_imgui.save_lasting_pref(AUTHOR_PREF, state.author)
    tour = my_tour(name)
    if imgui.is_item_deactivated_after_edit() and tour is not None:
        tour["author"] = state.author.strip()
        save_steps()
    if tour is None:
        return
    imgui.text_disabled("About this tour")
    lines = imgui.get_text_line_height() * TOUR_CARD_LINES + imgui.get_style().frame_padding.y * 2
    _, tour["description"] = imgui.input_text_multiline("##description", tour.get("description", ""),
                                                        (imgui.get_content_region_avail().x, lines), WRAPPED)
    field_border()
    if imgui.is_item_deactivated_after_edit():
        tour["description"] = tour["description"].strip()
        save_steps()


def card_rect_remembered() -> tuple[imgui.ImVec2, float]:
    """Where the card of "Build a tour" was moved, and its width, as card_rect_remember() kept them (a lasting pref)"""
    try:
        x, y, width = (float(v) for v in hello_imgui.load_lasting_pref(CARD_RECT_PREF).split(","))
        return imgui.ImVec2(x, y), width
    except (ValueError, RuntimeError):
        return imgui.ImVec2(em_size(MARGIN_EM), em_size(MARGIN_EM)), em_size(TOUR_CARD_EM)


def card_rect_remember() -> None:
    state = STATE
    assert state is not None
    hello_imgui.save_lasting_pref(CARD_RECT_PREF,
                                  f"{state.card_offset.x:.0f},{state.card_offset.y:.0f},{state.card_width:.0f}")


def card_corner(pos: imgui.ImVec2, size: imgui.ImVec2) -> None:
    """On a desktop, the card's bottom right corner: dragged, it resizes the card (its width; its height follows its
    content). Drawn as two short lines; the mouse alone (there is no touch on a desktop)."""
    state = STATE
    assert state is not None
    grip = em_size(CARD_CORNER_EM)
    low = imgui.ImVec2(pos.x + size.x - grip, pos.y + size.y - grip)
    high = imgui.ImVec2(pos.x + size.x, pos.y + size.y)
    hovered = imgui.is_mouse_hovering_rect(low, high)
    if hovered and imgui.is_mouse_clicked(0):
        state.card_dragged = "resize"
    if hovered or state.card_dragged == "resize":
        imgui.set_mouse_cursor(imgui.MouseCursor_.resize_nwse)
    color = imgui.get_color_u32(ACCENT if hovered or state.card_dragged == "resize" else FIELD_BORDER_HOVERED)
    draw_list = imgui.get_foreground_draw_list()
    for k in (0.35, 0.7):
        draw_list.add_line((high.x - grip * k, high.y - 2), (high.x - 2, high.y - grip * k), color, 1.5)


def card_drags() -> None:
    """While the card's grip or corner is dragged: it moves, or its width changes. On release: remembered."""
    state = STATE
    assert state is not None
    if not state.card_dragged:
        return
    delta = imgui.get_io().mouse_delta
    if state.card_dragged == "move":
        state.card_offset = imgui.ImVec2(state.card_offset.x + delta.x, state.card_offset.y + delta.y)
    else:
        state.card_width = min(max(state.card_width + delta.x, CARD_MIN_WIDTH), CARD_MAX_WIDTH)
    if not imgui.is_mouse_down(0):
        state.card_dragged = ""
        card_rect_remember()


def iterations_meter(narrow: bool) -> None:
    """In "Build a tour": the iterations the step keeps, on a meter whose mark is a phone's GPU cap (16 000). The
    accent, amber from 80% of it, red beyond, with what it means for a phone (on a phone, only near the cap)."""
    state = STATE
    assert state is not None
    count, cap = state.max_iter, PHONE_MAX_ITER
    color = ACCENT if count < 0.8 * cap else WARNING if count <= cap else DANGER
    imgui.align_text_to_frame_padding()
    imgui.text_disabled("Iterations")
    imgui.same_line()
    imgui.text(count_text(count))
    imgui.same_line()
    low = imgui.get_cursor_screen_pos()
    width = imgui.get_content_region_avail().x
    imgui.dummy((width, imgui.get_frame_height()))
    full = cap * 1.5  # the meter's end: the mark at two thirds
    y, thick = low.y + imgui.get_frame_height() / 2, em_size(0.3)
    draw_list = imgui.get_window_draw_list()
    draw_list.add_rect_filled((low.x, y - thick / 2), (low.x + width, y + thick / 2),
                              imgui.get_color_u32(imgui.Col_.text, 0.15), thick / 2)
    draw_list.add_rect_filled((low.x, y - thick / 2), (low.x + width * min(count / full, 1.0), y + thick / 2),
                              imgui.get_color_u32(color), thick / 2)
    mark = low.x + width * cap / full
    draw_list.add_line((mark, y - thick * 1.5), (mark, y + thick * 1.5), imgui.get_color_u32(imgui.Col_.text, 0.7), 2)
    if count < 0.8 * cap:
        if not narrow:  # on a phone, the room goes to "Add this view"
            imgui.text_disabled(f"A phone's GPU draws up to {count_text(cap)}.")
    else:
        imgui.push_style_color(imgui.Col_.text, color)
        imgui.text_wrapped(f"Close to a phone's GPU limit, {count_text(cap)}." if count <= cap else
                           f"Over a phone's {count_text(cap)}: it draws this view on its CPU, slowly.")
        imgui.pop_style_color()


def scroll_fade(low: imgui.ImVec2, high: imgui.ImVec2, scrollbar: float) -> None:
    """Over the bottom of a scrolling area, left of its scrollbar: a fade to the card's ground, a cue that more is
    below"""
    ground = imgui.get_style_color_vec4(imgui.Col_.window_bg)
    clear, solid = (imgui.get_color_u32(imgui.ImVec4(ground.x, ground.y, ground.z, alpha)) for alpha in (0.0, 0.98))
    top = max(high.y - em_size(2.1), low.y)
    imgui.get_window_draw_list().add_rect_filled_multi_color((low.x, top), (high.x - scrollbar, high.y),
                                                             clear, clear, solid, solid)


def card_end(top_left: imgui.ImVec2, offset: imgui.ImVec2, narrow: bool) -> float:
    """Ends the card of "Build a tour" (on a desktop, with its corner, which resizes it). Returns its bottom."""
    pos, size = imgui.get_window_pos(), imgui.get_window_size()
    end_over_picture()
    if not narrow:
        card_corner(pos, size)
    return top_left.y + offset.y + size.y


def tour_card_foot(name: str, steps: list[dict[str, Any]], narrow: bool) -> None:
    """The footer of "Build a tour", always in view: Play from step 1, Share and Propose (greyed before a tour of mine
    has two steps: one view is a place), then Delete apart on the right. On a phone: one row of smaller buttons."""
    state = STATE
    assert state is not None
    if narrow:  # one row: smaller buttons
        imgui.push_font(None, imgui.get_style().font_size_base * FOOT_FONT_PHONE)
        imgui.push_style_var(imgui.StyleVar_.frame_padding, (em_size(0.28), imgui.get_style().frame_padding.y))
        imgui.push_style_var(imgui.StyleVar_.item_spacing, (em_size(0.2), imgui.get_style().item_spacing.y))
    style = imgui.get_style()
    playable = len(steps) > 1
    imgui.begin_disabled(not playable)
    if accent_button(f"{icons_fontawesome_6.ICON_FA_PLAY}  Play from step 1"):  # as a visitor sees it
        state.tour_card_folded = True
        state.start_tour(name)
    imgui.end_disabled()
    ready = name in my_tours() and playable
    same_line_if_fits(f"{SHARE_GLYPH}  Share")
    if family_button(SHARE_GLYPH, "Share", ready):
        state.tour_shared_at = share_or_copy(tour_link(name), name)
    same_line_if_fits(f"{PROPOSE_GLYPH}  Propose…")
    if family_button(PROPOSE_GLYPH, "Propose…", ready):
        state.propose_tour = name
    right = imgui.get_window_width() - style.window_padding.x
    delete = icons_fontawesome_6.ICON_FA_TRASH if narrow else f"{icons_fontawesome_6.ICON_FA_TRASH}  Delete…"
    if name in my_tours():
        imgui.same_line()
        delete_width = imgui.calc_text_size(delete).x + 2 * style.frame_padding.x
        if right - imgui.get_cursor_pos_x() < delete_width:  # on a line of its own, at the right
            imgui.new_line()
            imgui.set_cursor_pos_x(right - delete_width)
        else:
            imgui.same_line(right - delete_width)
        imgui.push_style_color(imgui.Col_.button, imgui.ImVec4(0, 0, 0, 0))
        imgui.push_style_color(imgui.Col_.text, DANGER)
        if imgui.button(f"{delete}###delete tour"):
            imgui.open_popup("delete tour")
        imgui.pop_style_color(2)
        low = imgui.get_item_rect_min()
        imgui.set_next_window_pos((imgui.get_item_rect_max().x, low.y - style.item_spacing.y), imgui.Cond_.appearing,
                                  (1.0, 1.0))
        confirm_tour_deletion(name, len(steps))
    if narrow:
        imgui.pop_style_var(2)
        imgui.pop_font()
    link_note(state.tour_shared_at, "Link copied: whoever opens it plays your tour", "The copy failed")


def confirm_tour_deletion(name: str, steps: int) -> None:
    """Above "Delete…", once pressed: Delete the tour, or Cancel (Escape or a tap outside cancels too). A tour of the
    page that I edited is not deleted: my changes are, and the page's tour comes back."""
    state = STATE
    assert state is not None
    if not begin_popup("delete tour"):
        return
    of_the_page = any(tour["name"] == name for tour in TOURS_DATA["tours"])
    imgui.text(f"Drop your changes to \"{name}\"?" if of_the_page else f"Delete \"{name}\"?")
    imgui.text_disabled("The page's tour comes back." if of_the_page else
                        f"Its {steps} step{'' if steps == 1 else 's'} go too. This can't be undone.")
    if imgui.button("Cancel"):
        imgui.close_current_popup()
    imgui.same_line()
    for col in (imgui.Col_.button, imgui.Col_.button_hovered, imgui.Col_.button_active):
        imgui.push_style_color(col, DANGER)
    imgui.push_style_color(imgui.Col_.text, imgui.ImVec4(1, 1, 1, 1))
    if imgui.button("Drop them" if of_the_page else "Delete"):
        MY_DATA["tours"] = [tour for tour in MY_DATA["tours"] if tour["name"] != name]
        save_steps()
        if not of_the_page:  # the card: a new tour
            state.new_view = ["", "", ""]
        imgui.close_current_popup()
    imgui.pop_style_color(4)
    imgui.end_popup()


def tour_name_field(name: str, field: float, close: float) -> None:
    """In "Build a tour": the tour's name, and the menu of tours (a new one, mine, the page's to edit). Typing in it
    renames a tour of mine, when the typing ends; a name taken is refused."""
    state = STATE
    assert state is not None
    imgui.text_disabled("Name")
    imgui.set_next_item_width(field - close - 1)
    if state.focus_tour_name:
        imgui.set_keyboard_focus_here()
        state.focus_tour_name = False
    tour_of_mine = my_tour(name)
    hint = "The tour's name" if tour_of_mine is not None else "Name of the new tour"
    _, state.new_view[0] = imgui.input_text_with_hint("##tour", hint, state.new_view[0])
    field_border()
    state.renaming = tour_of_mine is not None and imgui.is_item_active()
    if tour_of_mine is not None and imgui.is_item_deactivated():
        new = state.new_view[0].strip()
        if new != name and new and not any(title == new for title, _point, _zooms in PLACES):
            tour_of_mine["name"] = new
            save_steps()
        elif new != name:  # empty, or taken: the old name stays
            state.new_view[0] = name
            state.rename_refused_at = imgui.get_time() if new else state.rename_refused_at
    imgui.same_line(0, 1)
    if imgui.arrow_button("##pick a tour", imgui.Dir.down):
        imgui.open_popup("pick a tour")
    if begin_popup("pick a tour"):
        if imgui.selectable(f"{icons_fontawesome_6.ICON_FA_PLUS}  New tour", False)[0]:
            state.new_view = ["", "", ""]
        mine = my_tours()
        if mine:
            heading("My tours")
        for title in mine:
            if imgui.selectable(title, title == name)[0]:
                state.new_view[0] = title
        page_tours = [title for title in TOUR_INFO if title not in mine]
        if page_tours and imgui.begin_menu("Edit an existing tour (advanced)"):
            for title in page_tours:
                if imgui.selectable(title, False)[0]:
                    state.new_view[0] = title
            imgui.end_menu()
        imgui.end_popup()
    if imgui.get_time() - state.rename_refused_at < COPIED_SECONDS:
        imgui.text_disabled("A tour by this name exists")


def tour_details_line(name: str, opened: bool) -> bool:
    """On a phone, "The tour" in "Build a tour" folded to one line: "▸ The tour · its name · by its author", and its ?.
    Returns whether it was tapped (it opens, or folds)."""
    state = STATE
    assert state is not None
    tour = my_tour(name)
    author = str(tour.get("author", "")) if tour is not None else state.author.strip()
    caret = icons_fontawesome_6.ICON_FA_CARET_DOWN if opened else icons_fontawesome_6.ICON_FA_CARET_RIGHT
    label = f"{caret}  The tour · {name}" + (f" · by {author}" if author else "")
    room = imgui.get_content_region_avail().x - imgui.get_frame_height() - imgui.get_style().item_spacing.x
    while imgui.calc_text_size(label).x > room - imgui.get_style().frame_padding.x and len(label) > 4:
        label = label[:-2].rstrip() + "…"
    imgui.align_text_to_frame_padding()
    tapped = imgui.selectable(f"{label}###tour details", False, 0, (room, imgui.get_frame_height()))[0]
    imgui.same_line()
    help_toggle("tour")
    return tapped


def tour_card(top_left: imgui.ImVec2, w: int, narrow: bool, bar_top: float) -> float:
    """"Build a tour", docked at the top left (a phone: at the top, folded to one line while the view moves): the
    tour's name and its steps, then the form of a step, whose Add adds this view. Each ? opens a help in the card.
    It stays above the bar (it scrolls when taller), and open between adds: x or Escape closes it. Returns its
    bottom."""
    state = STATE
    assert state is not None
    margin = em_size(MARGIN_EM)
    style = imgui.get_style()
    # The tour: the name in the card's field. While that field renames a tour of mine, the tour stays.
    name = state.card_tour if state.renaming else state.new_view[0].strip()
    steps = tour_steps(name)
    if name != state.card_tour:  # another tour: no step selected
        state.card_tour, state.selected_step, state.edited_step = name, None, None
    if state.selected_step is not None and state.selected_step >= len(steps):
        state.selected_step = None
    if narrow:  # docked at the top, the picture's width
        width, offset = w - 2 * margin, imgui.ImVec2(margin, margin)
    else:  # where its user moved it, as wide as they made it, inside the picture
        card_drags()
        width = min(state.card_width, w - 2 * margin)
        offset = imgui.ImVec2(min(max(state.card_offset.x, margin), w - width - margin),
                              min(max(state.card_offset.y, margin), max(bar_top - top_left.y - em_size(6), margin)))
    imgui.set_next_window_size_constraints((width, 0), (width, bar_top - top_left.y - offset.y - margin))
    begin_over_picture("##tour card", imgui.ImVec2(top_left.x + offset.x, top_left.y + offset.y),
                       imgui.ImVec2(width, 0), TOUR_CARD_ALPHA)
    close = imgui.get_frame_height()
    folded = state.tour_card_folded
    if not narrow:  # the grip: dragged, it moves the card
        imgui.push_style_color(imgui.Col_.button, imgui.ImVec4(0, 0, 0, 0))
        imgui.button(f"{icons_fontawesome_6.ICON_FA_GRIP_VERTICAL}###move card", (close * 0.7, close))
        imgui.pop_style_color()
        if imgui.is_item_activated():
            state.card_dragged = "move"
        if imgui.is_item_hovered() or state.card_dragged == "move":
            imgui.set_mouse_cursor(imgui.MouseCursor_.resize_all)
        imgui.same_line(0, 2)
    if folded:  # one line: a tap unfolds it, and stops a tour that plays
        label = f"{icons_fontawesome_6.ICON_FA_PEN}  {name or 'A new tour'}, {len(steps)} step" \
                f"{'' if len(steps) == 1 else 's'}"
        imgui.push_style_color(imgui.Col_.button, imgui.ImVec4(0, 0, 0, 0))
        if imgui.button(f"{label}###unfold", (imgui.get_content_region_avail().x - close - style.item_spacing.x, 0)):
            state.tour_card_folded = False
            if state.playing:
                state.pause()
        imgui.pop_style_color()
    else:
        imgui.push_font(rich_md.get_font(rich_md.MarkdownFontSpec(bold_=True)).font, imgui.get_style().font_size_base)
        imgui.align_text_to_frame_padding()
        imgui.text(f"{icons_fontawesome_6.ICON_FA_MAP}  Build a tour")
        imgui.pop_font()
        imgui.same_line(imgui.get_window_width() - style.window_padding.x - 3 * close - 2 * style.item_spacing.x)
        help_toggle("card")
        imgui.same_line()
        imgui.push_style_color(imgui.Col_.button, imgui.ImVec4(0, 0, 0, 0))
        if imgui.button(f"{icons_fontawesome_6.ICON_FA_CHEVRON_UP}##fold card", (close, close)):
            state.tour_card_folded = True
        imgui.pop_style_color()
        imgui.set_item_tooltip("Fold the card: a tap on its title unfolds it")
    imgui.same_line(imgui.get_window_width() - style.window_padding.x - close)
    escape = imgui.is_key_pressed(imgui.Key.escape)
    if imgui.button(f"{icons_fontawesome_6.ICON_FA_XMARK}##close card", (close, close)) or \
            (escape and state.edited_step is None):
        state.tour_card_open = False
    elif escape:  # Escape first leaves the edit of a step
        state.edited_step, state.new_view[1:] = None, ["", ""]
    if folded:
        return card_end(top_left, offset, narrow)
    # The sections scroll as one when the card is too tall for the place; the footer stays under them
    card_most = bar_top - top_left.y - offset.y - margin - 2 * style.window_padding.y
    body_most = card_most - (imgui.get_cursor_pos_y() - style.window_padding.y) - state.card_foot_height
    imgui.set_next_window_size_constraints((0, 0), (imgui.FLT_MAX, max(body_most, em_size(4))))
    # A thin scrollbar, always visible when the sections scroll, and a fade at their bottom while more is below
    imgui.push_style_var(imgui.StyleVar_.scrollbar_size, em_size(0.4))
    imgui.push_style_color(imgui.Col_.scrollbar_bg, imgui.ImVec4(0, 0, 0, 0))
    imgui.push_style_color(imgui.Col_.scrollbar_grab, imgui.ImVec4(1, 1, 1, 0.35))
    imgui.begin_child("##card body", (0, 0), imgui.ChildFlags_.auto_resize_y)
    imgui.pop_style_color(2)
    imgui.pop_style_var()
    card_help("card")

    details_open = not narrow or not name or not steps or bool(state.tour_details_open)  # a new tour needs its name
    if narrow:
        imgui.separator()
        if tour_details_line(name, details_open):
            state.tour_details_open = details_open = not details_open
        card_help("tour")
    else:
        card_section("The tour", "tour")
    field = imgui.get_content_region_avail().x
    if details_open:
        tour_name_field(name, field, close)
    else:
        state.renaming = False
    if not state.renaming and state.new_view[0].strip() != name:  # typed, picked or renamed: the steps of that tour
        name = state.new_view[0].strip()
        steps = tour_steps(name)
        state.card_tour, state.selected_step, state.edited_step = name, None, None
    if details_open:
        author_field(name)
    # A name of a place of one view is taken: a tour of that name would replace the place
    taken = name not in my_tours() and any(title == name and len(zooms) == 1 for title, _point, zooms in PLACES)

    card_section("Its steps", "steps", f"{len(steps)} step{'' if len(steps) == 1 else 's'}" if steps else "")
    if not steps:  # a new tour: its first step can be the whole set
        imgui.push_style_color(imgui.Col_.border, ACCENT)
        imgui.begin_child("##start", (0, 0), imgui.ChildFlags_.borders | imgui.ChildFlags_.auto_resize_y)
        imgui.text_wrapped("Start from the whole set: step 1 shows it, then move and add the next view.")
        if accent_button(f"{icons_fontawesome_6.ICON_FA_HOUSE}  Add the whole set as step 1"):
            name = name if name and not taken else new_tour_name()
            MY_DATA["tours"].append({"name": name, "author": state.author.strip(), "description": "", "views": [
                {"re": WHOLE_SET[0], "im": WHOLE_SET[1], "width": WHOLE_SET[2], "iterations": 300,
                 "title": WHOLE_STEP[0], "text": WHOLE_STEP[1]}]})
            save_steps()
            state.new_view[0] = state.card_tour = name
            steps, state.selected_step, state.removed_step, taken = tour_steps(name), 0, None, False
            go_to_step(name, steps[0])
        imgui.end_child()
        imgui.pop_style_color()
    else:
        remove = steps_list(name, steps, narrow)
        if remove is not None:  # at once, with Undo for a moment
            before = copy.deepcopy(MY_DATA)
            del editable_views(name, state.author.strip())[remove]
            save_steps()
            state.removed_step = (before, remove + 1, imgui.get_time(), name)
            state.selected_step = index_after_removal(state.selected_step, remove)
            state.edited_step = index_after_removal(state.edited_step, remove)
            if state.edited_step is None:
                state.new_view[1:] = ["", ""]
            steps = tour_steps(name)
    removed = state.removed_step
    if removed is not None and removed[3] == name and imgui.get_time() - removed[2] < UNDO_SECONDS:
        imgui.align_text_to_frame_padding()
        imgui.text_disabled(f"Step {removed[1]} removed")
        imgui.same_line()
        if imgui.button(f"{icons_fontawesome_6.ICON_FA_ROTATE_LEFT}  Undo"):
            MY_DATA.clear()
            MY_DATA.update(removed[0])
            save_steps()
            state.removed_step, state.selected_step, state.edited_step = None, removed[1] - 1, None
            state.steps_scroll_to = state.selected_step
            steps = tour_steps(name)

    k, selected = state.edited_step, state.selected_step
    after = selected if selected is not None and selected < len(steps) - 1 else None  # an Add inserts after it
    card_section("This view", "step", f"zoom {depth_text(state.width)}")  # the view that Add would add
    if k is not None:
        imgui.text_colored(WARNING, f"Editing step {k + 1}")
    iterations_meter(narrow)
    imgui.text_disabled("Title")
    imgui.set_next_item_width(field)
    _, state.new_view[1] = imgui.input_text_with_hint("##step title", "e.g. The second minibrot", state.new_view[1])
    field_border()
    imgui.text_disabled("What to see there")
    lines = imgui.get_text_line_height() * TOUR_CARD_LINES + style.frame_padding.y * 2
    _, state.new_view[2] = imgui.input_text_multiline("##what to see", state.new_view[2], (field, lines), WRAPPED)
    field_border()
    title, text = state.new_view[1].strip(), state.new_view[2].strip()
    if k is None:
        imgui.begin_disabled(not name or taken)
        add = f"Add after {after + 1}" if after is not None else "Add this view"
        if accent_button(f"{icons_fontawesome_6.ICON_FA_PLUS}  {add}"):
            views = editable_views(name, state.author.strip())
            views.insert(selected + 1 if selected is not None else len(views),
                         state.view_here(title or f"View {len(steps) + 1}", text))
            save_steps()
            state.selected_step = state.steps_scroll_to = selected + 1 if selected is not None else len(steps)
            state.new_view[1:], state.removed_step, state.tour_card_folded = ["", ""], None, narrow
        imgui.end_disabled()
    else:
        save_label, use_label = f"{icons_fontawesome_6.ICON_FA_CHECK}  Save step {k + 1}", \
            f"{icons_fontawesome_6.ICON_FA_CROSSHAIRS}  Use this view"
        saved = accent_button(save_label)
        same_line_if_fits(use_label)
        moved = imgui.button(use_label)  # the step moves to the view in the picture, with its texts
        same_line_if_fits("Cancel")
        if saved or moved:
            texts = {"title": title or f"View {k + 1}", "text": text}
            editable_views(name, state.author.strip())[k].update(state.view_here(**texts) if moved else texts)
            save_steps()
        if imgui.button("Cancel") or saved or moved:
            state.edited_step, state.new_view[1:], state.removed_step = None, ["", ""], None
    imgui.push_style_color(imgui.Col_.text, imgui.get_style_color_vec4(imgui.Col_.text_disabled))
    if taken:
        imgui.text_wrapped(f"\"{name}\" is a place of the page: give the tour another name.")
    imgui.text_wrapped(my_places_where())
    imgui.pop_style_color()
    more_below = imgui.get_scroll_y() < imgui.get_scroll_max_y() - 1
    scrollbar = style.scrollbar_size if imgui.get_scroll_max_y() > 0 else 0.0
    imgui.end_child()
    if more_below:
        scroll_fade(imgui.get_item_rect_min(), imgui.get_item_rect_max(), scrollbar)
    foot_top = imgui.get_cursor_pos_y()
    imgui.separator()
    tour_card_foot(name, steps, narrow)
    state.card_foot_height = imgui.get_cursor_pos_y() - foot_top
    return card_end(top_left, offset, narrow)


def tour_now() -> tuple[str, list[Zoom]] | None:
    """The tour in view: its name and its views. None: a place of one view, or elsewhere."""
    place = where_we_are()
    views = next((zooms for name, _point, zooms in PLACES[1:] if name == place), None)
    return (place, views) if views is not None and len(views) > 1 else None


def view_label(view: Zoom) -> str:
    """A view of a tour, by its zoom and its short name"""
    zoom = WHOLE_SET[2] / view[0]
    return f"Zoom 10^{math.floor(math.log10(zoom))}: {view[2]}" if zoom >= 1e6 else f"Zoom {zoom:.0f}: {view[2]}"


def truncated(text: str, width: float) -> str:
    """The text, cut with "…" to fit this width"""
    if imgui.calc_text_size(text).x <= width:
        return text
    while text and imgui.calc_text_size(text + "…").x > width:
        text = text[:-1]
    return text.rstrip() + "…"


def png_bytes(rgb: np.ndarray) -> bytes:
    """An RGB picture as a PNG file's bytes (no library: a header, the rows deflated, an end)"""
    height, width, _ = rgb.shape
    rows = b"".join(b"\x00" + rgb[y].tobytes() for y in range(height))  # each row: no filter, then its pixels

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)) + \
        chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b"")


def share_or_save_picture(png: bytes, file_name: str) -> str:
    """The last view's picture, for a discussion: on a touch screen that can share files, the share sheet (then Copy,
    and paste); in another browser, a download; on the desktop, a file in the Downloads folder. Returns what was done:
    "shared" (its outcome arrives later, see link_note), "saved" or the file's path."""
    if not IN_BROWSER:
        path = Path.home() / "Downloads" / file_name
        path.write_bytes(png)
        return str(path)
    from pyodide.ffi import to_js  # type: ignore  # noqa: PLC0415  # in a browser only
    shared = js.Function.new(f"return {SHARE_OR_SAVE_PICTURE_JS}")()(to_js(png), file_name)
    return "shared" if shared else "saved"


# The desktop's browser: "Copy the picture" writes the clipboard inside the click's own handler (WebKit refuses it
# later), while the mouse is over the button (window.mandelCopyArmed, set at each frame). The picture comes a moment
# later, when the app draws it: the handler leaves a promise (window.mandelCopyPending), which the app resolves. The
# outcome in window.mandelCopyOutcome: "copied" or "failed".
COPY_PICTURE_JS = """() => {
    if (window.mandelCopyArmed !== undefined) return;
    window.mandelCopyArmed = false; window.mandelCopyPending = null; window.mandelCopyOutcome = "";
    document.addEventListener("pointerup", (e) => {
        if (!window.mandelCopyArmed || e.button !== 0) return;
        window.mandelCopyOutcome = "";
        const picture = new Promise((resolve, reject) => {
            window.mandelCopyPending = {resolve: resolve};
            setTimeout(() => reject(new Error("no picture")), 10000);
        });
        navigator.clipboard.write([new ClipboardItem({"image/png": picture})]).then(
            () => { window.mandelCopyOutcome = "copied"; }, () => { window.mandelCopyOutcome = "failed"; });
    }, {capture: true, passive: true});
}"""
CAN_COPY_PICTURE_JS = """() => !matchMedia("(pointer: coarse)").matches && !!(navigator.clipboard &&
    navigator.clipboard.write) && typeof ClipboardItem !== 'undefined'"""
# Its picture, once drawn: to the promise the click left, else written now (Chrome allows it a moment after a click)
GIVE_PICTURE_JS = """(bytes) => {
    const blob = new Blob([bytes], {type: "image/png"}), pending = window.mandelCopyPending;
    window.mandelCopyPending = null;
    if (pending) { pending.resolve(blob); return; }
    navigator.clipboard.write([new ClipboardItem({"image/png": blob})]).then(
        () => { window.mandelCopyOutcome = "copied"; }, () => { window.mandelCopyOutcome = "failed"; });
}"""


@functools.cache
def can_copy_picture() -> bool:
    """A picture can go to the clipboard: in a desktop's browser, on macOS and Windows, and on Linux with wl-copy
    (Wayland) or xclip (X11), which keep it there for the pastes"""
    if IN_BROWSER:
        can = bool(js.Function.new(f"return {CAN_COPY_PICTURE_JS}")()())
        if can:
            js.Function.new(f"return {COPY_PICTURE_JS}")()()
        return can
    if sys.platform in ("darwin", "win32"):
        return True
    return bool(linux_copy_command())


def linux_copy_command() -> list[str]:
    """The command that puts a PNG from its input on the clipboard, on Linux: none when neither tool is installed"""
    if os.environ.get("WAYLAND_DISPLAY") and shutil.which("wl-copy"):
        return ["wl-copy", "--type", "image/png"]
    if os.environ.get("DISPLAY") and shutil.which("xclip"):
        return ["xclip", "-selection", "clipboard", "-t", "image/png", "-i"]
    return []


def copy_picture(rgb: np.ndarray) -> str:
    """A picture to the clipboard. Returns "copied", "failed", or in a browser "copying" (the outcome arrives later,
    in window.mandelCopyOutcome)."""
    png = png_bytes(rgb)
    if IN_BROWSER:
        from pyodide.ffi import to_js  # type: ignore  # noqa: PLC0415  # in a browser only
        js.Function.new(f"return {GIVE_PICTURE_JS}")()(to_js(png))
        return "copying"
    try:
        if sys.platform == "darwin":  # AppleScript's Standard Additions: no permission asked
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "picture.png"
                path.write_bytes(png)
                script = f'set the clipboard to (read (POSIX file "{path}") as «class PNGf»)'
                done = subprocess.run(["osascript", "-e", script], capture_output=True, timeout=10).returncode == 0
        elif sys.platform == "win32":
            done = copy_picture_windows(rgb, png)
        else:
            done = subprocess.run(linux_copy_command(), input=png, stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL, timeout=10).returncode == 0
    except (OSError, subprocess.SubprocessError):
        done = False
    return "copied" if done else "failed"


def copy_picture_windows(rgb: np.ndarray, png: bytes) -> bool:
    """On Windows, through user32: the picture as a DIB, which every app reads, and as a PNG, which browsers prefer"""
    if sys.platform != "win32":
        return False
    user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
    kernel32.GlobalAlloc.restype, kernel32.GlobalAlloc.argtypes = ctypes.c_void_p, [ctypes.c_uint, ctypes.c_size_t]
    kernel32.GlobalLock.restype, kernel32.GlobalLock.argtypes = ctypes.c_void_p, [ctypes.c_void_p]
    kernel32.GlobalUnlock.argtypes = kernel32.GlobalFree.argtypes = [ctypes.c_void_p]
    user32.SetClipboardData.restype, user32.SetClipboardData.argtypes = ctypes.c_void_p, [ctypes.c_uint, ctypes.c_void_p]
    user32.OpenClipboard.argtypes = [ctypes.c_void_p]
    height, width, _ = rgb.shape
    stride = (width * 3 + 3) // 4 * 4  # a DIB's rows: blue, green, red, from the bottom up, on 4 bytes
    rows = np.zeros((height, stride), np.uint8)
    rows[:, :width * 3] = rgb[::-1, :, ::-1].reshape(height, width * 3)
    header = struct.pack("<IiiHHIIiiII", 40, width, height, 1, 24, 0, rows.size, 0, 0, 0, 0)  # BITMAPINFOHEADER
    cf_dib, gmem_moveable = 8, 2
    formats = [(cf_dib, header + rows.tobytes()), (user32.RegisterClipboardFormatW("PNG"), png)]
    if not user32.OpenClipboard(None):
        return False
    try:
        user32.EmptyClipboard()
        for kind, data in formats:
            handle = kernel32.GlobalAlloc(gmem_moveable, len(data))
            ctypes.memmove(kernel32.GlobalLock(handle), data, len(data))
            kernel32.GlobalUnlock(handle)
            if not user32.SetClipboardData(kind, handle):  # the clipboard owns the handle only once it took it
                kernel32.GlobalFree(handle)
                return False
        return True
    finally:
        user32.CloseClipboard()


def can_share_files() -> bool:
    """A touch screen whose browser shares files (the share sheet takes the picture)"""
    return IN_BROWSER and bool(js.Function.new(f"return {CAN_SHARE_FILES_JS}")()())


def view_picture(view: dict[str, Any], size: tuple[int, int]) -> bytes | None:
    """A view as a PNG (see view_pixels)"""
    rgb = view_pixels(view, size)
    return None if rgb is None else png_bytes(rgb)


def view_pixels(view: dict[str, Any], size: tuple[int, int]) -> np.ndarray | None:
    """A view as a PNG, drawn by the GPU (up to its iterations: a phone's cap darkens a few pixels); by the CPU
    beyond the GPU's depth, or without a GPU. The GPU's reference orbit is the view's meanwhile: the main picture
    computes its own again."""
    state = STATE
    assert state is not None
    w, h = size
    pixel = view["width"] / w
    palette = str(view["palette"]) if view.get("palette") in PALETTES else state.palette
    if GPU is None or pixel < GPU_DEEPEST_PIXEL:
        cpu_view = View(Decimal(view["re"]), Decimal(view["im"]), pixel, w, h, view["iterations"])
        strategy = perturbation_strategy if pixel < WHOLE_SET[2] / 10.0 ** DOUBLE_ENDS / w else cpp_strategy
        if KERNELS is None:
            return None
        return colors(whole(strategy(cpu_view)), view["iterations"], PALETTES[palette])
    perturbation = pixel < GPU_PLAIN_PIXEL
    # Never past the GPU's cap: on a phone (16 000), one pixel's long loop kills the GPU, whatever the picture's size
    max_iter = min(view["iterations"], GPU.max_iter)
    center = (float(view["re"]), float(view["im"]))
    if perturbation:  # the view's own reference orbit, at its center
        GPU.set_reference(reference_orbit(View(Decimal(view["re"]), Decimal(view["im"]), pixel / 1e6, 1, 1, max_iter)))
        state.gpu_ref = state.gpu_drawn = None
        center = (0.0, 0.0)
    counts = GPU.probe_counts(GPU_PROBE, max(GPU_PROBE * h // w, 1), center, view["width"] / GPU_PROBE, max_iter,
                              perturbation)
    escaped = counts[~np.isnan(counts)]
    rgb: np.ndarray = GPU.small_picture(w, h, center, pixel, max_iter, perturbation,
                                        float(escaped.min()) if escaped.size else 0.0, PALETTES[palette])
    return rgb


TOUR_PICTURES: dict[str, Any] = {}  # each tour's picture (its last view), by its key: see tour_picture()
CAN_SHARE_FILES_JS = """() => matchMedia("(pointer: coarse)").matches && !!navigator.canShare &&
    navigator.canShare({files: [new File([new Uint8Array(8)], "a.png", {type: "image/png"})]})"""
# The share sheet with the picture (the outcome in window.mandelLinkOutcome, as for links), else a download. Returns
# whether it shares.
SHARE_OR_SAVE_PICTURE_JS = """(bytes, name) => {
    const file = new File([bytes], name, {type: "image/png"});
    window.mandelLinkOutcome = "";
    if (matchMedia("(pointer: coarse)").matches && navigator.canShare && navigator.canShare({files: [file]})) {
        navigator.share({files: [file]}).then(() => { window.mandelLinkOutcome = "shared"; },
            (e) => { window.mandelLinkOutcome = e.name === "AbortError" ? "cancelled" : "failed"; });
        return true;
    }
    const link = document.createElement("a");
    link.href = URL.createObjectURL(file);
    link.download = name;
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 10000);
    return false;
}"""
PICTURE_KEYS = ("picture", "picture_of")  # a tour of mine keeps its picture: a PNG in base64, and what it shows


def tour_picture(name: str, may_draw: bool) -> Any:
    """A tour's picture in the tours' list: its last view, drawn once (may_draw: the GPU draws one a frame). A tour of
    mine keeps it with it (saved); the page's are drawn once a visit. None: not drawn yet, or no GPU."""
    tour = TOUR_INFO.get(name)
    if tour is None or not tour["views"]:
        return None
    last = tour["views"][-1]
    key = f"tour picture {name} {last['re']} {last['im']} {last['width']} {last.get('palette', '')}"
    if key in TOUR_PICTURES:
        return TOUR_PICTURES[key]
    kept = tour.get("picture") if tour.get("picture_of") == key else None
    png = base64.b64decode(kept) if kept else view_picture(last, TOUR_PICTURE_PIXELS) if may_draw else None
    if png is None:
        return None
    TOUR_PICTURES[key] = hello_imgui.image_and_size_from_encoded_data(png, key)
    if not kept and my_tour(name) is tour:  # kept with my tour
        tour["picture"], tour["picture_of"] = base64.b64encode(png).decode(), key
        save_my_data()
    return TOUR_PICTURES[key]


def tour_row(name: str, description: str, byline: str, selected: bool, width: float, picture: Any) -> bool:
    """A tour in the tours' list: its picture, its name, two lines of its description, and its author when it is
    someone else's. Whether it was picked."""
    style = imgui.get_style()
    line = imgui.get_text_line_height()
    thumb = imgui.ImVec2(em_size(TOUR_PICTURE_EM[0]), em_size(TOUR_PICTURE_EM[1]))
    text_x = thumb.x + style.item_spacing.x
    text_width = width - text_x
    lines = wrapped_lines(description, text_width)
    if len(lines) > 2:
        lines = [lines[0], truncated(" ".join(lines[1:]), text_width)]
    height = max(thumb.y, line * (1 + len(lines) + (1 if byline else 0)))
    clicked = imgui.selectable(f"##tour {name}", selected, size=(width, height))[0]
    low = imgui.get_item_rect_min()
    draw_list = imgui.get_window_draw_list()
    top = low.y + (height - thumb.y) / 2
    if picture is not None:
        draw_list.add_image(imgui.ImTextureRef(picture.texture_id), (low.x, top), (low.x + thumb.x, top + thumb.y))
    else:  # not drawn yet: a frame
        draw_list.add_rect((low.x, top), (low.x + thumb.x, top + thumb.y), imgui.get_color_u32(FIELD_BORDER), 3)
    y = low.y
    imgui.push_font(rich_md.get_font(rich_md.MarkdownFontSpec(bold_=True)).font, style.font_size_base)
    draw_list.add_text((low.x + text_x, y), imgui.get_color_u32(imgui.Col_.text), truncated(name, text_width))
    imgui.pop_font()
    y += line
    for text in lines:
        draw_list.add_text((low.x + text_x, y), imgui.get_color_u32(imgui.Col_.text_disabled), text)
        y += line
    if byline:
        draw_list.add_text((low.x + text_x, y), imgui.get_color_u32(GOLD), byline)
    return clicked


def places_menu(popup: str, place: str) -> None:
    """The tours (several views, played in turn), the places, my places, and a location to paste"""
    state = STATE
    assert state is not None
    viewport = imgui.get_main_viewport().size
    imgui.set_next_window_size_constraints((0, 0), (viewport.x, viewport.y * PLACES_MENU_HEIGHT))  # then it scrolls
    if not begin_popup(popup):
        return
    if not picker_known():  # the visitor found the picker: no hint for it
        remember_picker_known()
    mine = my_tours()
    my_places = MY_DATA["places"]
    places_of_mine = {view["name"] for view in my_places}
    room = imgui.get_main_viewport().size.x - imgui.get_window_pos().x - 2 * imgui.get_style().window_padding.x
    width = min(em_size(TOURS_LIST_EM), room - em_size(MARGIN_EM))  # on a phone: up to the window's right margin
    may_draw = True  # a tour's picture a frame: drawing one waits for the GPU
    for title, tours in (("My tours", True), ("Tours", True), ("Places", False)):
        listed = [(name, zooms) for name, _point, zooms in PLACES if name not in places_of_mine and
                  (name in mine if title == "My tours" else name not in mine and (name in TOUR_INFO) == tours)]
        if listed:
            heading(title)
        for name, zooms in listed:  # a tour of mine is listed from its first view
            deepest = math.floor(math.log10(WHOLE_SET[2] / zooms[-1][0]))
            note = f"{len(zooms)} view{'' if len(zooms) == 1 else 's'}" if tours else ""
            if tours and deepest >= 1:
                note += f", to 10^{deepest}"
            if tours:
                author = tour_author(name)
                picture = tour_picture(name, may_draw)
                may_draw = may_draw and picture is not None
                picked = tour_row(name, str(TOUR_INFO[name].get("description", "")),
                                  f"by {author}" if author != PAGE_AUTHOR else "", name == place, width, picture)
            else:
                picked = menu_item(name, note, name == place, em_size(11))
            if picked:
                state.start_tour(name)
    if my_places and imgui.begin_menu("My places"):  # the views saved with "Save this place"
        for view in my_places:
            if imgui.selectable(f"{view['name']}##place", view["name"] == place,
                                imgui.SelectableFlags_.no_auto_close_popups)[0]:
                state.playing = False
                state.go_to((view["re"], view["im"], view["width"]), view["iterations"], view["name"], stop=0)
                imgui.close_current_popup()
            imgui.same_line()
            if imgui.small_button(f"{icons_fontawesome_6.ICON_FA_TRASH}##{view['name']}"):
                my_places.remove(view)
                save_my_data()
                load_places()
            imgui.set_item_tooltip("Remove this place")
        imgui.end_menu()
    imgui.separator()
    if imgui.selectable(f"{icons_fontawesome_6.ICON_FA_LIGHTBULB}  Facts about the Mandelbrot set", False)[0]:
        state.facts_open, state.facts_resume, state.playing = True, state.playing, False
    imgui.end_popup()


def tour_position(views: list[Zoom]) -> float:
    """Where we are in the tour, in views: at a view, its index; elsewhere (a journey, a view moved by hand),
    from the depth, between the views around it"""
    state = STATE
    assert state is not None
    if state.stop is not None and not state.dive:
        return float(state.stop)
    depths = [math.log10(WHOLE_SET[2] / view[0]) for view in views]
    return float(np.interp(math.log10(WHOLE_SET[2] / state.width), depths, np.arange(len(views))))


def steps_line(name: str, views: list[Zoom], width: float) -> None:
    """The tour's progress: a line with a tick per view, filled up to where we are. A tap goes to the nearest view;
    the mouse over it names that view."""
    state = STATE
    assert state is not None
    top_left, height, knob = imgui.get_cursor_screen_pos(), em_size(1.2), em_size(KNOB_EM) / 2
    x0, x1, y = top_left.x + knob, top_left.x + width - knob, top_left.y + height / 2
    clicked = imgui.invisible_button("##steps", (width, height))
    nearest = min(max(round((imgui.get_io().mouse_pos.x - x0) / (x1 - x0) * (len(views) - 1)), 0), len(views) - 1)
    if imgui.is_item_hovered() or imgui.is_item_active():
        imgui.set_tooltip(view_label(views[nearest]))
    if clicked:
        width_there, max_iter, _short, _story, point = views[nearest]
        state.go_to((*point, width_there), max_iter, name, stop=nearest)
    draw_list, thickness, tick = imgui.get_window_draw_list(), em_size(LINE_EM), em_size(TICK_EM) / 2
    at = x0 + (x1 - x0) * tour_position(views) / (len(views) - 1)
    draw_list.add_rect_filled((x0, y - thickness / 2), (x1, y + thickness / 2), imgui.IM_COL32(255, 255, 255, 72),
                              thickness / 2)
    draw_list.add_rect_filled((x0, y - thickness / 2), (at, y + thickness / 2), imgui.get_color_u32(ACCENT),
                              thickness / 2)
    for i in range(len(views)):
        x = x0 + (x1 - x0) * i / (len(views) - 1)
        draw_list.add_rect_filled((x - 1, y - tick), (x + 1, y + tick), imgui.IM_COL32(255, 255, 255, 205))
    draw_list.add_circle_filled((at, y), knob, imgui.IM_COL32(255, 255, 255, 255))


def lit_frame() -> None:
    """The last button's frame, in the accent while the mouse is over it"""
    if imgui.is_item_hovered():
        imgui.get_window_draw_list().add_rect(imgui.get_item_rect_min(), imgui.get_item_rect_max(),
                                              imgui.get_color_u32(ACCENT), imgui.get_style().frame_rounding)


def icon_button(str_id: str, size: imgui.ImVec2, glyph: str, label: str = "") -> bool:
    """A button of the bar: a glyph centered on it, then a label. Font Awesome's glyphs sit high in a frame: the
    glyph is drawn a little lower."""
    clicked = imgui.button(f"##{str_id}", size)
    lit_frame()
    low = imgui.get_item_rect_min()
    glyph_width = imgui.calc_text_size(glyph + ("  " if label else "")).x
    content = imgui.ImVec2(glyph_width + imgui.calc_text_size(label).x, imgui.get_font_size())
    at = low + (size - content) * 0.5
    draw_list, ink = imgui.get_window_draw_list(), imgui.get_color_u32(imgui.Col_.text)
    draw_list.add_text(at + imgui.ImVec2(0, em_size(ICON_NUDGE_EM)), ink, glyph)
    if label:
        draw_list.add_text(at + imgui.ImVec2(glyph_width, 0), ink, label)
    return clicked


def transport_button(str_id: str, side: float, forward: bool) -> bool:
    """Previous or next, as a video player's: a triangle against a bar, drawn on the button"""
    clicked = imgui.button(f"##{str_id}", (side, side))
    lit_frame()
    center = (imgui.get_item_rect_min() + imgui.get_item_rect_max()) * 0.5
    half, sign, ink = em_size(0.3), 1 if forward else -1, imgui.get_color_u32(imgui.Col_.text)
    draw_list = imgui.get_window_draw_list()
    tip, back = center.x + sign * half * 0.55, center.x - sign * half
    draw_list.add_triangle_filled((tip, center.y), (back, center.y - half), (back, center.y + half), ink)
    bar_x = tip + sign * half * 0.15
    draw_list.add_rect_filled((min(bar_x, bar_x + sign * half * 0.35), center.y - half),
                              (max(bar_x, bar_x + sign * half * 0.35), center.y + half), ink)
    return clicked


def play_button(diameter: float, playing: bool) -> bool:
    """The play button of a video player: a white disc, with play or pause drawn on it"""
    imgui.push_style_var(imgui.StyleVar_.frame_rounding, diameter / 2)
    imgui.push_style_color(imgui.Col_.button, imgui.ImVec4(1, 1, 1, 1))
    imgui.push_style_color(imgui.Col_.button_hovered, imgui.ImVec4(0.85, 0.88, 0.95, 1))
    imgui.push_style_color(imgui.Col_.button_active, imgui.ImVec4(0.7, 0.75, 0.85, 1))
    clicked = imgui.button("##play", (diameter, diameter))
    imgui.pop_style_color(3)
    imgui.pop_style_var()
    center = (imgui.get_item_rect_min() + imgui.get_item_rect_max()) * 0.5
    draw_list, half, ink = imgui.get_window_draw_list(), diameter * 0.2, imgui.IM_COL32(20, 20, 26, 255)
    if playing:  # two bars
        for x in (center.x - half * 0.6, center.x + half * 0.25):
            draw_list.add_rect_filled((x, center.y - half), (x + half * 0.35, center.y + half), ink, 1)
    else:  # a triangle, a little right of the center: it looks centered
        left = center.x - half * 0.7
        draw_list.add_triangle_filled((left, center.y - half), (left, center.y + half), (center.x + half, center.y),
                                      ink)
    return clicked


def help_button(side: float) -> bool:
    """A circled question mark, as the gear's icon"""
    clicked = imgui.button("##help", (side, side))
    lit_frame()
    center = (imgui.get_item_rect_min() + imgui.get_item_rect_max()) * 0.5
    draw_list, ink, radius = imgui.get_window_draw_list(), imgui.get_color_u32(imgui.Col_.text), em_size(0.5)
    draw_list.add_circle(center, radius, ink, 0, max(em_size(0.1), 1.5))
    size = imgui.calc_text_size("?")
    draw_list.add_text(center - size * 0.5, ink, "?")
    return clicked


def player_bar(top_left: imgui.ImVec2, w: int, h: int, narrow: bool) -> tuple[float, float, float]:
    """At the bottom, as a video player, on one row where every item is centered. In a tour: the steps' line, then
    back, previous, play, next and the step. Then the place (a menu; on a phone, the chip at the top left), the
    zoom, the help, and Advanced. Returns the bar's left, right and top."""
    state = STATE
    assert state is not None
    margin = em_size(MARGIN_EM)
    width = w - 2 * margin if narrow else min(em_size(BAR_MAX_EM), w - 2 * (em_size(GAUGE_EM) + margin))
    left, top = top_left.x + (w - width) / 2, top_left.y + h - margin - state.bar_height
    imgui.push_style_var(imgui.StyleVar_.child_rounding, em_size(0.55))
    begin_over_picture("##bar", imgui.ImVec2(left, top), imgui.ImVec2(width, state.bar_height), BAR_ALPHA)
    imgui.pop_style_var()
    padding = imgui.get_style().window_padding
    job = state.all_pixels
    if job is not None:  # "All the pixels" computes: its progress along the bar's top, as a video that loads
        hello_imgui.set_item_is_live()  # the computation goes on at each frame: no idling meanwhile
        imgui.get_window_draw_list().add_line((left, top + 1), (left + width * job.fraction, top + 1),
                                              imgui.get_color_u32(ACCENT), 3)
    tour = tour_now()
    if tour is not None:
        steps_line(tour[0], tour[1], width - 2 * padding.x)

    # The row: buttons of one height, the play disc as tall as the row, the texts centered on it
    side = BAR_TAP_PX if narrow else em_size(BAR_BUTTON_EM)
    row_height = PLAY_TAP_PX if narrow else em_size(BAR_ROW_EM)
    row_y = imgui.get_cursor_pos_y()
    spacing = BAR_GAP_PX if narrow else imgui.get_style().item_spacing.x
    imgui.push_style_var(imgui.StyleVar_.frame_rounding, em_size(0.45))
    imgui.push_style_var(imgui.StyleVar_.frame_padding, (imgui.get_style().frame_padding.x,
                                                         (side - imgui.get_font_size()) / 2))
    imgui.push_style_var(imgui.StyleVar_.item_spacing, (spacing, imgui.get_style().item_spacing.y))

    def on_row(height: float = side) -> None:  # the next item, centered on the row
        imgui.set_cursor_pos_y(row_y + (row_height - height) / 2)

    typing = imgui.get_io().want_text_input  # in a text field, the keys type
    on_row()
    imgui.begin_disabled(not state.history)
    back_key = not typing and (imgui.is_key_pressed(imgui.Key.backspace, False) or imgui.is_mouse_clicked(3))
    if icon_button("back", imgui.ImVec2(side, side), icons_fontawesome_6.ICON_FA_ARROW_LEFT) or \
            (back_key and state.history):
        state.back()
    imgui.end_disabled()
    imgui.set_item_tooltip("Back to the previous view (Backspace, or the mouse's back button)")
    if tour is not None:
        views = tour[1]
        imgui.same_line()
        on_row()
        if transport_button("previous", side, forward=False) or \
                (not typing and imgui.is_key_pressed(imgui.Key.left_arrow, False)):
            state.step(-1)
        imgui.set_item_tooltip("Previous view (the left arrow key)")
        imgui.same_line()
        on_row(row_height)
        if play_button(row_height, state.playing):
            if state.playing:
                state.pause()
            else:
                state.play(views)
        imgui.set_item_tooltip("Pause" if state.playing else "Play the tour")
        imgui.same_line()
        on_row()
        if transport_button("next", side, forward=True) or \
                (not typing and imgui.is_key_pressed(imgui.Key.right_arrow, False)):
            state.next_view(views)
        imgui.set_item_tooltip("Next view (the right arrow key)")
        if not narrow:  # on a phone, the step is in the chip at the top left
            imgui.same_line()
            on_row()
            imgui.align_text_to_frame_padding()
            imgui.text(f"{state.stop + 1} / {len(views)}" if state.stop is not None else f"{len(views)} views")
    place = where_we_are()
    if not narrow:
        imgui.same_line()
        on_row()
        menu_button(place, "places")
        state.picker_rect = (imgui.get_item_rect_min(), imgui.get_item_rect_max())
        places_menu("places", place)
        if has_title_card(place):
            title_card_button(place)

    # At the right end: the zoom, the help, Advanced. What does not fit is left out, or shorter.
    zoom = f"zoom {depth_text(state.width)}"
    gear = icons_fontawesome_6.ICON_FA_GEAR
    advanced_width = imgui.calc_text_size(f"{gear}  Advanced").x + 2 * imgui.get_style().frame_padding.x
    imgui.same_line()
    free = width - padding.x - imgui.get_cursor_pos_x()
    show_zoom = not narrow and advanced_width + 2 * side + imgui.calc_text_size(zoom).x + 4 * spacing <= free
    if narrow or advanced_width + 2 * side + 3 * spacing > free:
        advanced_width = side  # the gear alone
    right_items = (imgui.calc_text_size(zoom).x + spacing if show_zoom else 0) + side + spacing + advanced_width
    imgui.set_cursor_pos_x(max(width - padding.x - right_items, imgui.get_cursor_pos_x()))
    if show_zoom:
        on_row()
        imgui.align_text_to_frame_padding()
        imgui.text_disabled(zoom)
        imgui.set_item_tooltip(zoom_in_words(state.width))
        imgui.same_line()
    on_row()
    help_opened = toggle_popup(help_button(side), "help")
    imgui.set_item_tooltip("How to move around")
    imgui.same_line()
    on_row()
    lit = state.advanced_open  # the button stays lit while its panel is open
    if lit:
        imgui.push_style_color(imgui.Col_.button, imgui.ImVec4(ACCENT.x, ACCENT.y, ACCENT.z, 0.45))
    if icon_button("advanced", imgui.ImVec2(advanced_width, side), gear, "" if advanced_width == side else "Advanced"):
        state.advanced_open = not state.advanced_open
    if lit:
        imgui.pop_style_color()
    imgui.set_item_tooltip("The strategies, Split, the settings, and this view")
    imgui.pop_style_var(3)

    if help_opened:
        state.advanced_open = False
        if state.playing:
            state.playing, state.help_resumes = False, True  # the tour waits while the help is open
    help_card(imgui.ImVec2(top_left.x + w / 2, top_left.y + h / 2), narrow, min(em_size(HELP_EM), w - 2 * margin))
    state.bar_height = row_y + row_height + padding.y
    end_over_picture()
    return left, left + width, top


def greedy_lines(text: str, width: float) -> list[str]:
    """The text cut into lines of at most this width, at its spaces, in the current font: each line as full as
    possible"""
    lines: list[str] = []
    line = ""
    for word in text.split():
        longer = f"{line} {word}" if line else word
        if line and imgui.calc_text_size(longer).x > width:
            lines.append(line)
            line = word
        else:
            line = longer
    return lines + [line] if line else lines


def wrapped_lines(text: str, width: float) -> list[str]:
    """The text cut into lines of at most this width: at its line breaks, then each paragraph into even lines"""
    return [line for paragraph in text.split("\n") for line in even_lines(paragraph, width)]


def even_lines(text: str, width: float) -> list[str]:
    """The text cut into as few lines as at this width, but of even lengths: no word left alone on the last line"""
    count = len(greedy_lines(text, width))
    low, high = 0.0, width  # the narrowest width that still gives that many lines, by bisection
    for _ in range(12):
        middle = (low + high) / 2
        low, high = (low, middle) if len(greedy_lines(text, middle)) <= count else (middle, high)
    return greedy_lines(text, high)


def subtitles(top_left: imgui.ImVec2, w: int, bar_top: float, narrow: bool) -> float | None:
    """Above the bar, as a film's subtitles, in one rounded panel: the view's name, and what to see there. They fade
    out when a journey starts, and in once it arrived. On a phone, the story shows three lines, then "more"
    unfolds it. Returns the panel's top, once it is fully shown."""
    state = STATE
    assert state is not None
    now = imgui.get_time()
    views = next((zooms for name, _point, zooms in PLACES if name == state.place), [])
    if state.dive is None:
        state.subtitled = state.stop
        alpha = min((now - state.landed_at) / SUBTITLE_FADE_IN, 1.0)
    else:
        alpha = max(1.0 - (now - state.journey_at) / SUBTITLE_FADE_OUT, 0.0)
    index = state.subtitled
    hidden = state.advanced_open or (narrow and state.gauge_open)  # the panel or the gauge is over them
    if hidden or index is None or index >= len(views) or alpha <= 0:
        return None
    if alpha < 1:
        hello_imgui.set_item_is_live()  # a fade goes on by itself
    _width, _max_iter, short, story, _point = views[index]
    base = imgui.get_style().font_size_base
    title_size, story_size = base * (TITLE_FONT_PHONE if narrow else TITLE_FONT), \
        base * (STORY_FONT_PHONE if narrow else STORY_FONT)
    bold = rich_md.get_font(rich_md.MarkdownFontSpec(bold_=True)).font
    pad = imgui.ImVec2(em_size(0.75 if narrow else 1.1), em_size(0.45 if narrow else 0.55))
    width = (w - 2 * em_size(MARGIN_EM) if narrow else min(w - 2 * em_size(MARGIN_EM), em_size(SUBTITLES_EM))) \
        - 2 * pad.x
    gap = em_size(0.15)  # between two lines
    # The lines' heights: the fonts' sizes as drawn, which the DPI's scale multiplies (e.g. Windows at 150%)
    imgui.push_font(bold, title_size)
    titles = wrapped_lines(short, width)
    title_widths = [imgui.calc_text_size(title).x for title in titles]
    title_line = imgui.get_font_size() * 1.15 + gap
    imgui.pop_font()
    imgui.push_font(None, story_size)
    story_line = imgui.get_font_size() * 1.15 + gap
    lines = wrapped_lines(story, width)
    folded = narrow and len(lines) > SUBTITLE_LINES and state.subtitle_unfolded != index
    more = "  more"
    if folded:
        lines = lines[:SUBTITLE_LINES]
        while lines[-1] and imgui.calc_text_size(lines[-1] + "…" + more).x > width:
            lines[-1] = lines[-1].rsplit(" ", 1)[0] if " " in lines[-1] else lines[-1][:-1]
        lines[-1] += "…"
    line_widths = [imgui.calc_text_size(line + (more if folded and i == len(lines) - 1 else "")).x
                   for i, line in enumerate(lines)]
    imgui.pop_font()
    if not titles and not lines:
        return None
    panel = imgui.ImVec2(max(title_widths + line_widths) + 2 * pad.x,
                         len(titles) * title_line + len(lines) * story_line - gap + 2 * pad.y)
    center_x = top_left.x + w / 2
    y = bar_top - em_size(MARGIN_EM) - panel.y
    top = y
    draw_list = imgui.get_window_draw_list()
    draw_list.add_rect_filled((center_x - panel.x / 2, y), (center_x + panel.x / 2, y + panel.y),
                              imgui.IM_COL32(15, 18, 32, int(255 * SUBTITLES_ALPHA * alpha)), em_size(0.55))
    y += pad.y
    imgui.push_font(bold, title_size)
    for title, title_width in zip(titles, title_widths, strict=True):
        draw_list.add_text((center_x - title_width / 2, y), imgui.IM_COL32(255, 255, 255, int(255 * alpha)), title)
        y += title_line
    imgui.pop_font()
    imgui.push_font(None, story_size)
    ink = imgui.IM_COL32(225, 228, 234, int(255 * alpha))
    for i, (line, line_width) in enumerate(zip(lines, line_widths, strict=True)):
        x = center_x - line_width / 2
        draw_list.add_text((x, y), ink, line)
        if folded and i == len(lines) - 1:  # "more": a button of its own, so that a tap on it unfolds the story
            at = imgui.ImVec2(x + imgui.calc_text_size(line).x, y)
            more_size = imgui.ImVec2(imgui.calc_text_size(more).x, story_line)
            imgui.set_cursor_screen_pos(at)
            imgui.push_style_var(imgui.StyleVar_.window_padding, (0, 0))
            imgui.begin_child("##more", more_size)
            imgui.pop_style_var()
            if imgui.invisible_button("##more", more_size):
                state.subtitle_unfolded = index
            draw_list.add_text(at, imgui.get_color_u32(ACCENT), more)
            imgui.end_child()
        y += story_line
    imgui.pop_font()
    return top if alpha >= 1 else None


def title_card(top_left: imgui.ImVec2, w: int, top: float, narrow: bool) -> None:
    """At a tour's start, at the top center: its name, its author in gold, its description, beside its first view's
    subtitle (the tour does not wait). It stays its reading time, a thin line at its bottom counting down, then
    lifts out. A tap closes it. A long description shows 3 lines (4 on a phone), then "more" unfolds it and stops
    the time. ⓘ beside the tour's name shows it again."""
    state = STATE
    assert state is not None
    card = state.title_card
    if card is None:
        return
    if card.tour != state.place:  # another place since
        state.title_card = None
        return
    now = imgui.get_time()
    if card.leaving_at is None and not card.unfolded:
        card.left -= imgui.get_io().delta_time
        if card.left <= 0:
            card.leaving_at = now
    shown = min((now - card.shown_at) / TITLE_CARD_MOVE, 1.0)
    gone = 0.0 if card.leaving_at is None else (now - card.leaving_at) / TITLE_CARD_MOVE
    if gone >= 1:
        state.title_card = None
        return
    hello_imgui.set_item_is_live()  # its countdown and its slides go on by themselves
    margin = em_size(MARGIN_EM)
    width = w - 2 * margin if narrow else min(em_size(TITLE_CARD_EM), w - 2 * margin)
    slide = em_size(0.9) * ((1 - shown) + gone)
    imgui.set_cursor_screen_pos(imgui.ImVec2(top_left.x + (w - width) / 2, top + margin - slide))
    imgui.push_style_var(imgui.StyleVar_.alpha, shown * (1 - gone))
    imgui.push_style_var(imgui.StyleVar_.child_rounding, em_size(0.75))
    imgui.push_style_var(imgui.StyleVar_.window_padding, (em_size(1.1), em_size(0.7)))
    imgui.push_style_color(imgui.Col_.child_bg, imgui.ImVec4(15 / 255, 18 / 255, 32 / 255, 0.84))  # the subtitles'
    imgui.push_style_color(imgui.Col_.border, imgui.ImVec4(1, 1, 1, 0.08))
    imgui.begin_child("##title card", (width, 0), imgui.ChildFlags_.borders | imgui.ChildFlags_.auto_resize_y)
    imgui.pop_style_color(2)
    inner = imgui.get_content_region_avail().x
    start = imgui.get_cursor_pos()
    if card.height > 0:  # a tap anywhere closes it ("more" comes after, and takes its own taps)
        imgui.set_next_item_allow_overlap()
        if imgui.invisible_button("##close title card", (inner, card.height)) and card.leaving_at is None:
            card.leaving_at = now
        imgui.set_cursor_pos(start)
    base = imgui.get_style().font_size_base
    story_size = base * (STORY_FONT_PHONE if narrow else STORY_FONT)
    bold = rich_md.get_font(rich_md.MarkdownFontSpec(bold_=True)).font

    def centered(text: str, color: imgui.ImVec4) -> None:
        imgui.set_cursor_pos_x(start.x + (inner - imgui.calc_text_size(text).x) / 2)
        imgui.text_colored(color, text)
    imgui.push_font(bold, base * (TITLE_FONT_PHONE if narrow else TITLE_FONT) * 1.15)
    for line in wrapped_lines(card.tour, inner):
        centered(line, imgui.ImVec4(1, 1, 1, 1))
    imgui.pop_font()
    imgui.push_font(None, story_size * CREDIT_FONT)
    centered(f"a tour by {tour_author(card.tour)}", GOLD)
    imgui.pop_font()
    imgui.push_font(None, story_size)
    lines = wrapped_lines(tour_description(card.tour), inner)
    most = TITLE_CARD_LINES_PHONE if narrow else TITLE_CARD_LINES
    folded = len(lines) > most and not card.unfolded
    more = "  more"
    if folded:
        lines = lines[:most]
        while lines[-1] and imgui.calc_text_size(lines[-1] + "…" + more).x > inner:
            lines[-1] = lines[-1].rsplit(" ", 1)[0] if " " in lines[-1] else lines[-1][:-1]
        lines[-1] += "…"
    ink = imgui.ImVec4(0.875, 0.89, 0.918, 1.0)
    for i, line in enumerate(lines):
        if not (folded and i == len(lines) - 1):
            centered(line, ink)
            continue
        imgui.set_cursor_pos_x(start.x + (inner - imgui.calc_text_size(line + more).x) / 2)
        imgui.text_colored(ink, line)
        imgui.same_line(0, 0)
        imgui.push_style_color(imgui.Col_.text, ACCENT)
        if imgui.selectable(more, False, 0, imgui.calc_text_size(more))[0]:
            card.unfolded = True
        imgui.pop_style_color()
    imgui.pop_font()
    imgui.dummy((inner, em_size(0.35)))
    clock = imgui.get_cursor_screen_pos()  # its time left, a thin line that runs down
    imgui.dummy((inner, em_size(0.15)))
    draw_list = imgui.get_window_draw_list()
    draw_list.add_rect_filled(clock, (clock.x + inner * max(card.left, 0) / card.seconds, clock.y + em_size(0.12)),
                              imgui.IM_COL32(255, 255, 255, 115), em_size(0.06))
    card.height = imgui.get_cursor_pos_y() - start.y
    imgui.end_child()
    imgui.pop_style_var(3)


def title_card_button(place: str) -> None:
    """ⓘ, after the tour's name in the bar (on a phone, in its chip): its title card again"""
    state = STATE
    assert state is not None
    imgui.same_line(0, em_size(0.2))
    imgui.push_style_color(imgui.Col_.button, imgui.ImVec4(0, 0, 0, 0))
    imgui.push_style_color(imgui.Col_.text, LIGHT_ACCENT)
    if imgui.button(f"{icons_fontawesome_6.ICON_FA_CIRCLE_INFO}##about the tour"):
        state.show_title_card(place)
    imgui.pop_style_color(2)
    imgui.set_item_tooltip("About this tour")


def has_title_card(place: str) -> bool:
    """A tour we are in, which ⓘ can introduce again"""
    state = STATE
    assert state is not None
    return place == state.place and place in TOUR_INFO


def end_card(top_left: imgui.ImVec2, w: int, bar_top: float, narrow: bool) -> bool:
    """When a tour's last view has rested END_CARD_SECONDS, in the subtitles' place: "The end of <tour>", its author,
    then Replay, Share this tour, Propose (a tour of mine), and Next tour when the view names one (tours.json:
    "next"). A tap on the picture, or a move, closes it. Returns whether it shows."""
    state = STATE
    assert state is not None
    views = next((zooms for name, _point, zooms in PLACES if name == state.place), [])
    arrival = (state.place, state.landed_at)
    shows = len(views) > 1 and state.stop == len(views) - 1 and state.dive is None and not state.advanced_open \
        and imgui.get_time() - state.landed_at > END_CARD_SECONDS and state.end_card_closed != arrival
    if not shows:
        return False
    tour = state.place
    next_name = str(TOUR_INFO.get(tour, {}).get("next", ""))
    next_views = next((zooms for name, _point, zooms in PLACES if name == next_name), None)
    margin = em_size(MARGIN_EM)
    width = w - 2 * margin if narrow else min(em_size(END_CARD_EM), w - 2 * margin)
    size = state.end_card_size  # measured at the last frame: the card sits on the bar
    begin_over_picture("##end card", imgui.ImVec2(top_left.x + (w - width) / 2, bar_top - margin - size.y),
                       imgui.ImVec2(width, 0), TOUR_CARD_ALPHA)
    centered_text("The end of", imgui.get_style_color_vec4(imgui.Col_.text_disabled))
    imgui.push_font(rich_md.get_font(rich_md.MarkdownFontSpec(bold_=True)).font, imgui.get_style().font_size_base)
    centered_text(tour, imgui.get_style_color_vec4(imgui.Col_.text))
    imgui.pop_font()
    centered_text(f"a tour by {tour_author(tour)}", GOLD)
    description = str(TOUR_INFO.get(tour, {}).get("description", ""))
    if description:
        imgui.push_style_color(imgui.Col_.text, imgui.get_style_color_vec4(imgui.Col_.text_disabled))
        imgui.text_wrapped(description)
        imgui.pop_style_color()
    imgui.spacing()
    push_thumb_padding(narrow)
    if imgui.button(f"{icons_fontawesome_6.ICON_FA_ROTATE_RIGHT}  Replay"):
        state.start_tour(tour)
    same_line_if_fits(f"{SHARE_GLYPH}  Share this tour")
    if family_button(SHARE_GLYPH, "Share this tour"):
        state.tour_shared_at = share_or_copy(tour_link(tour), tour)
    if tour in my_tours():
        same_line_if_fits(f"{PROPOSE_GLYPH}  Propose…")
        if family_button(PROPOSE_GLYPH, "Propose…"):
            state.propose_tour = tour
    if next_views is not None:
        label = f"Next tour: {next_name}  {icons_fontawesome_6.ICON_FA_CARET_RIGHT}"
        same_line_if_fits(label)
        if accent_button(label):
            state.start_tour(next_name)
    imgui.pop_style_var()
    link_note(state.tour_shared_at, "Link copied: whoever opens it plays this tour", "The copy failed")
    state.end_card_size = end_over_picture()
    return True


def push_thumb_padding(narrow: bool) -> None:
    """On a phone, the next buttons are as tall as the bar's: a thumb's size. To be closed with pop_style_var()."""
    padding = imgui.get_style().frame_padding
    if narrow:
        padding = imgui.ImVec2(padding.x, max(padding.y, (BAR_TAP_PX - imgui.get_font_size()) / 2))
    imgui.push_style_var(imgui.StyleVar_.frame_padding, padding)


def centered_text(text: str, color: imgui.ImVec4) -> None:
    """A line, centered in the panel"""
    imgui.set_cursor_pos_x((imgui.get_window_width() - imgui.calc_text_size(text).x) / 2)
    imgui.text_colored(color, text)


def old_link_banner(top_left: imgui.ImVec2, w: int, narrow: bool) -> float:
    """At the top, for a tour's link that cannot be read (of an older version of the tour): a note, and x"""
    state = STATE
    assert state is not None
    margin = em_size(MARGIN_EM)
    width = w - 2 * margin if narrow else min(em_size(BANNER_EM), w - 2 * margin)
    begin_over_picture("##old link", imgui.ImVec2(top_left.x + (w - width) / 2, top_left.y + margin),
                       imgui.ImVec2(width, 0), TOUR_CARD_ALPHA)
    close = imgui.get_frame_height()
    imgui.push_text_wrap_pos(imgui.get_window_width() - imgui.get_style().window_padding.x - close - margin)
    imgui.text_wrapped("This tour's link comes from an older version of the page: it cannot be opened. Ask its "
                       "author for a new one.")
    imgui.pop_text_wrap_pos()
    imgui.same_line(imgui.get_window_width() - imgui.get_style().window_padding.x - close)
    if imgui.button(f"{icons_fontawesome_6.ICON_FA_XMARK}##close old link", (close, close)):
        state.old_link = False
    return top_left.y + margin + end_over_picture().y


def shared_banner(top_left: imgui.ImVec2, w: int, narrow: bool) -> float:
    """At the top, for a tour opened from a link: "<tour>", "a tour by <author>, shared with you", Save to my tours
    (a new tour), and x. Once saved: "Saved in My tours", a moment. Returns its bottom (the top, when it is closed)."""
    state = STATE
    assert state is not None
    if state.old_link:
        return old_link_banner(top_left, w, narrow)
    saved = imgui.get_time() - state.shared_saved_at < SAVED_SECONDS
    if not state.banner_tour or (not state.shared_tour and state.shared_saved_at > 0 and not saved):
        state.banner_tour = ""
        return top_left.y
    margin = em_size(MARGIN_EM)
    width = w - 2 * margin if narrow else min(em_size(BANNER_EM), w - 2 * margin)
    begin_over_picture("##shared banner", imgui.ImVec2(top_left.x + (w - width) / 2, top_left.y + margin),
                       imgui.ImVec2(width, 0), TOUR_CARD_ALPHA)
    close = imgui.get_frame_height()
    imgui.push_font(rich_md.get_font(rich_md.MarkdownFontSpec(bold_=True)).font, imgui.get_style().font_size_base)
    imgui.align_text_to_frame_padding()
    imgui.text(f"{icons_fontawesome_6.ICON_FA_MAP}  {state.banner_tour}")
    imgui.pop_font()
    imgui.same_line(imgui.get_window_width() - imgui.get_style().window_padding.x - close)
    if imgui.button(f"{icons_fontawesome_6.ICON_FA_XMARK}##close banner", (close, close)):
        state.banner_tour = ""  # the tour stays among the places, until the page reloads
    if saved:
        imgui.text_disabled(f"{icons_fontawesome_6.ICON_FA_CHECK}  Saved in My tours")
    else:
        imgui.text_disabled("a tour by ")
        imgui.same_line(0, 0)
        imgui.text_colored(GOLD, tour_author(state.banner_tour))
        imgui.same_line(0, 0)
        imgui.text_disabled(", shared with you.")
        push_thumb_padding(narrow)
        if state.shared_tour and accent_button(f"{icons_fontawesome_6.ICON_FA_FLOPPY_DISK}  Save to my tours"):
            state.banner_tour = state.shared_tour
            state.save_shared_tour()
        imgui.pop_style_var()
    return top_left.y + margin + end_over_picture().y


def proposal_picture(name: str, narrow: bool) -> None:
    """In "Propose this tour…": the last view's picture, and a button that shares it (a phone: then Copy, and paste
    it into the discussion) or saves it (to drag into the discussion), with what to do next"""
    state = STATE
    assert state is not None
    imgui.push_style_color(imgui.Col_.border, ACCENT)
    imgui.begin_child("##picture", (0, 0), imgui.ChildFlags_.borders | imgui.ChildFlags_.auto_resize_y)
    thumb = imgui.ImVec2(em_size(TOUR_PICTURE_EM[0]), em_size(TOUR_PICTURE_EM[1]))
    picture = tour_picture(name, True)
    if picture is not None:
        imgui.image(imgui.ImTextureRef(picture.texture_id), thumb)
        imgui.same_line()
    imgui.begin_group()
    sharing = can_share_files()
    copying = not sharing and can_copy_picture()
    if copying:
        if imgui.button(f"{icons_fontawesome_6.ICON_FA_COPY}  Copy the picture"):
            rgb = view_pixels(TOUR_INFO[name]["views"][-1], PROPOSAL_PICTURE_PIXELS)
            if rgb is not None:
                state.picture_done = copy_picture(rgb)
        if IN_BROWSER:
            js.window.mandelCopyArmed = imgui.is_item_hovered()  # a click starts the copy in the page's handler
        imgui.same_line()
    label = "Share the picture" if sharing else "Save the last view as PNG"
    if imgui.button(f"{icons_fontawesome_6.ICON_FA_CAMERA}  {label}"):
        png = view_picture(TOUR_INFO[name]["views"][-1], PROPOSAL_PICTURE_PIXELS)
        if png is not None:
            file_name = "".join(c if c.isalnum() else "_" for c in name).strip("_") + ".png"
            state.picture_done, state.copied_at = share_or_save_picture(png, file_name), imgui.get_time()
    done = state.picture_done
    if done == "copying":  # in a browser: the outcome arrives a moment later
        done = {"copied": "copied", "failed": "failed"}.get(str(js.window.mandelCopyOutcome), "copying")
    if sharing:
        note = "Then choose Copy, and paste it into the discussion."
    elif done == "copied":
        note = "Copied: paste it into the discussion."
    elif done == "failed":
        note = "The copy failed: save it instead, and drag it into the discussion."
    elif done == "copying":
        note = "Copying…"
    elif done:
        note = f"Saved in {done if not IN_BROWSER else 'your downloads'}: drag it into the discussion."
    elif narrow:  # a phone that cannot share a file
        note = "You can add a picture later, from a computer."
    elif copying:
        note = "Then paste it into the discussion. Or save it, and drag it there."
    else:
        note = "Then drag the picture into the discussion: GitHub can't take a file from this page."
    imgui.push_text_wrap_pos(imgui.get_window_width() - imgui.get_style().window_padding.x)  # in the window's own x
    imgui.text_disabled(note)
    imgui.pop_text_wrap_pos()
    imgui.end_group()
    imgui.end_child()
    imgui.pop_style_color()


def propose_dialog(top_left: imgui.ImVec2, w: int, narrow: bool) -> None:
    """"Propose this tour…": what happens (a GitHub discussion, an account needed), the name to credit, a word for
    Pascal, the last view's picture (shared, or saved, to add to the discussion), then Open the discussion. It opens
    in a new tab; a tour too long for its address goes to the clipboard."""
    state = STATE
    assert state is not None
    name = state.propose_tour
    if not name:
        return
    margin = em_size(MARGIN_EM)
    width = w - 2 * margin if narrow else min(em_size(PROPOSE_EM), w - 2 * margin)
    top = top_left.y + em_size(3 if narrow else 6)
    begin_over_picture("##propose", imgui.ImVec2(top_left.x + (w - width) / 2, top), imgui.ImVec2(width, 0),
                       TOUR_CARD_ALPHA)
    close = imgui.get_frame_height()
    imgui.push_font(rich_md.get_font(rich_md.MarkdownFontSpec(bold_=True)).font, imgui.get_style().font_size_base)
    imgui.align_text_to_frame_padding()
    imgui.text(f"{PROPOSE_GLYPH}  Propose \"{name}\"")
    imgui.pop_font()
    imgui.same_line(imgui.get_window_width() - imgui.get_style().window_padding.x - close)
    if imgui.button(f"{icons_fontawesome_6.ICON_FA_XMARK}##close propose", (close, close)) or \
            imgui.is_key_pressed(imgui.Key.escape):
        state.propose_tour = ""
    imgui.push_style_color(imgui.Col_.text, imgui.get_style_color_vec4(imgui.Col_.text_disabled))
    imgui.text_wrapped("It opens a new discussion in the Tours category of pthom/mandeltour on GitHub, with your "
                       "tour in it. Others can try it and vote for it. Pascal may add it to the tours, with your name. "
                       "A GitHub account is needed.")
    imgui.pop_style_color()
    field = imgui.get_content_region_avail().x
    imgui.text_disabled("Credited as")
    imgui.set_next_item_width(field)
    changed, state.author = imgui.input_text_with_hint("##credited as", ANONYMOUS, state.author)
    field_border()
    if changed:
        hello_imgui.save_lasting_pref(AUTHOR_PREF, state.author)
    imgui.text_disabled("A word for Pascal (optional)")
    lines = imgui.get_text_line_height() * 2 + imgui.get_style().frame_padding.y * 2
    _, state.proposal_word = imgui.input_text_multiline("##word", state.proposal_word, (field, lines), WRAPPED)
    field_border()
    proposal_picture(name, narrow)
    tour = {**TOUR_INFO[name], "author": state.author.strip()}
    steps = tour["views"]
    link = link_to(TOUR_PARAM, tour_as_text(tour), drop=(VIEW_PARAM,))
    url, data_apart = proposal(tour, state.author.strip() or ANONYMOUS, state.proposal_word, link)
    if IN_BROWSER and bool(js.matchMedia("(pointer: coarse)").matches):
        # A phone: through the tour's go.html, which redirects there. A tap on GitHub's own address would open
        # GitHub's app (iOS), which drops a new discussion's text and shows another repository.
        url = f"{js.location.origin}/mandeltour/go.html?to={urllib.parse.quote(url, safe='')}"
    if accent_button(f"Open the discussion  {icons_fontawesome_6.ICON_FA_ARROW_UP_RIGHT_FROM_SQUARE}"):
        if data_apart:  # the discussion asks for it: it goes to the clipboard
            imgui.set_clipboard_text(data_apart)
        if not IN_BROWSER:
            webbrowser.open(url)
        state.propose_tour, state.proposal_word, state.picture_done = "", "", ""
    imgui_touch.set_item_opens_url(url)  # in a browser, opened from the tap's own handler
    imgui.same_line()
    imgui.align_text_to_frame_padding()
    imgui.text_disabled(f"{len(steps)} views, {len(link) / 1000:.1f} KB")
    if data_apart:
        imgui.text_disabled("A long tour: its views go to your clipboard, to paste in the discussion.")
    end_over_picture()


def tour_chip(top_left: imgui.ImVec2, right_end: float) -> float:
    """On a phone, at the top left: the place (a menu of the tours and the places) and the step, its name shortened
    with "..." to end before right_end. Returns its bottom."""
    state = STATE
    assert state is not None
    margin, style = em_size(MARGIN_EM), imgui.get_style()
    place, tour = where_we_are(), tour_now()
    step = f"{state.stop + 1}/{len(tour[1])}" if tour is not None and state.stop is not None else ""
    info = has_title_card(place)
    around_name = imgui.calc_text_size(f"  {icons_fontawesome_6.ICON_FA_CARET_DOWN}").x + 2 * style.frame_padding.x \
        + 2 * style.window_padding.x + (imgui.calc_text_size(step).x + style.item_spacing.x if step else 0) \
        + (imgui.get_frame_height() + em_size(0.2) if info else 0)
    room = right_end - (top_left.x + margin) - around_name
    shown = place
    while imgui.calc_text_size(shown).x > room and len(shown) > 1:
        shown = shown[:-2].rstrip() + "…"
    begin_over_picture("##tour chip", imgui.ImVec2(top_left.x + margin, top_left.y + margin))
    menu_button(shown, "places", upwards=False)
    state.picker_rect = (imgui.get_item_rect_min(), imgui.get_item_rect_max())
    places_menu("places", place)
    if info:
        title_card_button(place)
    if step:
        imgui.same_line()
        imgui.align_text_to_frame_padding()
        imgui.text_disabled(step)
    size = end_over_picture()
    return top_left.y + margin + size.y


def depth_chip(right: float, top: float) -> float:
    """On a phone, at the top right: the depth, and a small gauge. A tap opens the whole gauge. Returns its left."""
    state = STATE
    assert state is not None
    margin, line = em_size(MARGIN_EM), em_size(3.2)
    text = depth_text(state.width)
    padding = imgui.get_style().window_padding
    content = imgui.ImVec2(imgui.calc_text_size(text).x + em_size(0.6) + line, imgui.get_frame_height())
    left = right - margin - content.x - 2 * padding.x
    begin_over_picture("##depth chip", imgui.ImVec2(left, top + margin), content + padding * 2)
    if imgui.invisible_button("##depth", content):
        state.gauge_open = not state.gauge_open
    low = imgui.get_item_rect_min()
    draw_list, y = imgui.get_window_draw_list(), low.y + content.y / 2
    draw_list.add_text((low.x, y - imgui.get_text_line_height() / 2), imgui.IM_COL32(255, 255, 255, 255), text)
    x0 = low.x + content.x - line
    x_double = x0 + line * DOUBLE_ENDS / GAUGE_DECADES
    draw_list.add_line((x0, y), (x_double, y), imgui.IM_COL32(255, 255, 255, 255), 3)  # where every strategy works
    draw_list.add_line((x_double, y), (x0 + line, y), imgui.IM_COL32(255, 170, 0, 255), 3)  # the perturbation only
    depth = min(max(math.log10(WHOLE_SET[2] / state.width), 0), GAUGE_DECADES)
    draw_list.add_circle_filled((x0 + line * depth / GAUGE_DECADES, y), em_size(0.35), imgui.IM_COL32(255, 255, 255,
                                                                                                    255))
    end_over_picture()
    return left


def help_card(center: imgui.ImVec2, narrow: bool, width: float) -> None:
    """The help, opened by "?": how to move around, with a mouse and with a finger (on a phone first), and the
    tour's controls. A tap outside it, its x, or Escape closes it. The tour waits meanwhile."""
    state = STATE
    assert state is not None
    imgui.set_next_window_pos(center, imgui.Cond_.always, (0.5, 0.5))
    imgui.set_next_window_size_constraints((width, 0), (width, imgui.FLT_MAX))
    if not begin_popup("help", imgui.WindowFlags_.always_auto_resize):
        if state.help_resumes:
            state.playing, state.help_resumes = True, False
        return
    imgui.push_font(None, imgui.get_style().font_size_base * 1.25)
    imgui.text("How to move around")
    imgui.pop_font()
    imgui.same_line(imgui.get_window_width() - imgui.get_style().window_padding.x - imgui.get_frame_height())
    if imgui.button(icons_fontawesome_6.ICON_FA_XMARK, (imgui.get_frame_height(), imgui.get_frame_height())) or \
            imgui.is_key_pressed(imgui.Key.escape):
        imgui.close_current_popup()
    for section in ("Finger", "Mouse", "Controls") if narrow else ("Mouse", "Finger", "Controls"):
        rich_md.render_this_file(section)
    if imgui.button("The whole manual, and how it works"):
        state.notes_open = True
        imgui.close_current_popup()
    imgui.end_popup()


def advanced_panel(left: float, right: float, bar_top: float, narrow: bool) -> None:
    """Above the bar, opened by Advanced: the strategy and its time, All the pixels, Split; the settings; this view,
    to keep or to copy. On a phone it takes the width."""
    state = STATE
    assert state is not None
    if not state.advanced_open:
        state.place_card_open = False
        return
    if imgui.is_key_pressed(imgui.Key.escape):
        state.advanced_open = False
    size = state.advanced_size  # measured at the last frame: the panel's bottom sits on the bar
    if narrow:
        begin_over_picture("##advanced", imgui.ImVec2(left, bar_top - size.y), imgui.ImVec2(right - left, 0))
    else:
        begin_over_picture("##advanced", imgui.ImVec2(right - size.x, bar_top - em_size(MARGIN_EM) - size.y))
    imgui.push_style_color(imgui.Col_.text_disabled, ADVANCED_NOTE)
    # The explanations, which are technical: from here rather than the bar
    opened = state.notes_open
    if opened:
        imgui.push_style_color(imgui.Col_.button, imgui.ImVec4(ACCENT.x, ACCENT.y, ACCENT.z, 0.45))
    if imgui.button(f"{icons_fontawesome_6.ICON_FA_BOOK_OPEN}  How it works"):
        state.notes_open = not state.notes_open
    if opened:
        imgui.pop_style_color()
    what = "the equation, the strategies, their code"
    imgui.same_line()
    if imgui.get_content_region_avail().x < imgui.calc_text_size(what).x:
        imgui.new_line()
    imgui.align_text_to_frame_padding()
    imgui.text_disabled(what)
    heading("Strategy")
    if state.other is None:
        menu_button(strategy_label(), "strategy")
        strategy_menu("strategy", narrow)
        imgui.same_line()
        imgui.align_text_to_frame_padding()
        imgui.text_disabled(time_text(0))
        if state.picked_gpu and not state.on_gpu and GPU is not None:  # beyond the GPU's iterations
            imgui.push_style_color(imgui.Col_.text, imgui.get_style_color_vec4(imgui.Col_.text_disabled))
            imgui.text_wrapped(f"The GPU draws up to {GPU.max_iter:,} iterations here: {state.strategy.name} draws "
                               "this view.".replace(",", " "))
            imgui.pop_style_color()
    else:
        imgui.align_text_to_frame_padding()
        imgui.text("Two strategies: pick each one at the top of its half")
    for side, strategy in enumerate([state.strategy] + ([state.other] if state.other is not None else [])):
        if needs_all_pixels(side):
            if state.other is not None:
                imgui.align_text_to_frame_padding()
                imgui.text(f"{strategy.short}:")
                imgui.same_line()
            all_pixels_control(side, strategy, em_size(17))
    split = state.other is not None
    if imgui.checkbox("Split: compare two strategies", split)[0]:
        if split:
            state.other, state.automatic = None, state.automatic_before_split
        else:  # a second strategy draws the right part of the picture
            state.automatic_before_split, state.automatic, state.picked_gpu = state.automatic, False, False
            fallback = STRATEGIES[3] if state.strategy is not STRATEGIES[3] else STRATEGIES[2]
            state.other = fallback if KERNELS is not None else STRATEGIES[1 - STRATEGIES.index(state.strategy)]

    heading("Settings")
    imgui.set_next_item_width(em_size(7 if narrow else 9))
    changed, state.max_iter = imgui.slider_int("iterations", state.max_iter, 50, 500000,
                                               flags=imgui.SliderFlags_.logarithmic)
    if changed:
        state.auto_iterations = False  # set by hand: the page stops adapting them
        state.costs.clear()
    imgui.same_line()
    _, state.auto_iterations = imgui.checkbox("automatic", state.auto_iterations)
    imgui.same_line()
    imgui_kit.help_marker("Automatic: while you move the view by hand, the page raises the iterations when the "
                          "boundary needs them (black where there should be detail), and lowers them when it can.")
    palette_swatches()

    heading("This view")
    save_label, build_label, share_label = f"{icons_fontawesome_6.ICON_FA_BOOKMARK}  Save this place", \
        f"{icons_fontawesome_6.ICON_FA_MAP}  Build a tour…", f"{SHARE_GLYPH}  Share this view"
    opened = state.place_card_open
    if opened:
        imgui.push_style_color(imgui.Col_.button, imgui.ImVec4(ACCENT.x, ACCENT.y, ACCENT.z, 0.45))
    if imgui.button(save_label):  # one view, to My places
        state.place_card_open = not state.place_card_open
    if opened:
        imgui.pop_style_color()
    same_line_if_fits(build_label)
    if imgui.button(build_label):  # several views, to My tours
        state.tour_card_open, state.tour_card_folded, state.advanced_open = True, False, False
        state.focus_tour_name = not state.new_view[0] and not narrow
    same_line_if_fits(share_label)
    if family_button(SHARE_GLYPH, "Share this view"):  # a link to this view: on a phone, the share sheet
        state.copied_at = share_or_copy(link_to(VIEW_PARAM, state.view_text(), drop=(TOUR_PARAM,)), where_we_are())
    link_note(state.copied_at, "Link copied: paste it anywhere to come back here",
              "The copy failed: the page's address is this view's link")
    if imgui.get_time() - state.place_saved_at < PLACE_SAVED_SECONDS:
        imgui.text_disabled(f"{icons_fontawesome_6.ICON_FA_CHECK}  Saved in My places, in the places menu")
    imgui.pop_style_color()
    state.advanced_size = end_over_picture()
    if state.place_card_open:
        panel_top = bar_top - (0 if narrow else em_size(MARGIN_EM)) - size.y
        place_card(left if narrow else right - state.place_card_size.x, panel_top, right - left, narrow)


def place_card(left: float, panel_top: float, panel_width: float, narrow: bool) -> None:
    """"Save this place", above Advanced: this view alone, with a name and a note, to My places"""
    state = STATE
    assert state is not None
    style = imgui.get_style()
    width = panel_width if narrow else em_size(PLACE_CARD_EM)
    top = panel_top - em_size(MARGIN_EM) - state.place_card_size.y
    begin_over_picture("##place card", imgui.ImVec2(left, top), imgui.ImVec2(width, 0), TOUR_CARD_ALPHA)
    close = imgui.get_frame_height()
    imgui.push_font(rich_md.get_font(rich_md.MarkdownFontSpec(bold_=True)).font, imgui.get_style().font_size_base)
    imgui.align_text_to_frame_padding()
    imgui.text(f"{icons_fontawesome_6.ICON_FA_BOOKMARK}  Save this place")
    imgui.pop_font()
    imgui.same_line()
    imgui.text_disabled(f"zoom {depth_text(state.width)}")
    imgui.same_line(imgui.get_window_width() - style.window_padding.x - close)
    if imgui.button(f"{icons_fontawesome_6.ICON_FA_XMARK}##close place", (close, close)):
        state.place_card_open = False
    field = imgui.get_content_region_avail().x
    imgui.set_next_item_width(field)
    _, state.new_place[0] = imgui.input_text_with_hint("##place name", "Name, e.g. A blue spiral", state.new_place[0])
    field_border()
    imgui.set_next_item_width(field)
    _, state.new_place[1] = imgui.input_text_with_hint("##place note", "A note (optional)", state.new_place[1])
    field_border()
    name = state.new_place[0].strip()
    taken = any(title == name for title, _point, _zooms in PLACES)  # a place or a tour of that name
    imgui.begin_disabled(not name or taken)
    if accent_button("Save"):
        state.save_place(name, state.new_place[1].strip())
        state.new_place, state.place_card_open, state.place_saved_at = ["", ""], False, imgui.get_time()
    imgui.end_disabled()
    imgui.same_line()
    imgui.align_text_to_frame_padding()
    imgui.text_disabled("This name is taken" if taken else "Goes to My places")
    state.place_card_size = end_over_picture()


def needs_all_pixels(side: int) -> bool:
    """Whether a side's picture misses pixels, or computes them all now"""
    state = STATE
    assert state is not None
    job = state.all_pixels
    computing = job is not None and job.side == side
    return not (side == 0 and state.on_gpu) and (computing or (side < len(state.shrinks) and state.shrinks[side] > 1))


def all_pixels_control(side: int, strategy: Strategy, width: float) -> None:
    """For one strategy's picture, when the budget did not afford all its pixels: a button to compute them, then
    their progress and a button to cancel"""
    state = STATE
    assert state is not None
    job = state.all_pixels
    if job is not None and job.side == side:
        seconds_left = (time.perf_counter() - job.start_time) * (1 - job.fraction) / max(job.fraction, 0.02)
        imgui.progress_bar(job.fraction, (width - em_size(5), 0), f"{job.fraction:.0%}, {seconds_left:.0f} s left")
        imgui.same_line()
        if imgui.button("Cancel", (em_size(4.4), 0)):
            job.steps.close()  # the strategy stops there
            state.all_pixels, state.painted = None, None  # and the coarse picture comes back
            state.cancelled = (job.wanted, side)  # it will not start again by itself
    elif state.where is not None:
        imgui.begin_disabled(job is not None)  # one at a time
        seconds = state.all_pixels_seconds(strategy) or 0.0
        if imgui.button(f"All the pixels (about {seconds:.0f} s)", (width, 0)):
            state.start_all_pixels(side, strategy)
        imgui.end_disabled()


def split_pickers(top_left: imgui.ImVec2, w: int, top: float, right_end: float, narrow: bool) -> None:
    """In a split view, at the top of each half: its strategy (a menu) and its time. On a phone, the short name,
    and the time under it."""
    state = STATE
    assert state is not None and state.other is not None
    x, inset = top_left.x + state.split * w, em_size(0.3)
    for side, (x0, x1) in enumerate(((top_left.x, x), (x, right_end))):
        width = state.side_widths[side]
        left = max(min((x0 + x1 - width) / 2, x1 - width - inset), x0 + inset)  # centered in its half, inside it
        begin_over_picture(f"##side {side}", imgui.ImVec2(left, top))
        strategies = [state.strategy, state.other]
        menu_button(strategies[side].short if narrow else strategies[side].name, f"strategy {side}", upwards=False)
        chosen = split_strategy_menu(f"strategy {side}", strategies[side], strategies[1 - side], narrow)
        if chosen is not strategies[side]:
            state.explained = chosen  # the explanations follow the strategy, when it changes
            if side == 0:
                state.strategy = chosen
            else:
                state.other = chosen
        text = time_text(side, short=narrow)
        if text:
            if narrow:  # under the name, centered
                imgui.set_cursor_pos_x(max((imgui.get_item_rect_size().x - imgui.calc_text_size(text).x) / 2, 0)
                                       + imgui.get_style().window_padding.x)
            else:
                imgui.same_line()
                imgui.align_text_to_frame_padding()
            imgui.text_disabled(text)
        state.side_widths[side] = end_over_picture().x


def depth_gauge(right: float, top: float, bottom: float) -> None:
    """Along the right edge: how deep we are, from a zoom of 1 to 10^60, and where double precision ends. The depth
    glides beside its mark. A deeper view stays at its bottom, with its decade."""
    state = STATE
    assert state is not None
    draw_list = imgui.get_window_draw_list()
    white, dim, orange = imgui.IM_COL32(255, 255, 255, 255), imgui.IM_COL32(255, 255, 255, 190), \
        imgui.IM_COL32(255, 170, 0, 255)
    x, line_height = right - em_size(0.9), imgui.get_text_line_height()

    def y_of(decade: float) -> float:
        return top + (bottom - top) * min(max(decade, 0), GAUGE_DECADES) / GAUGE_DECADES

    draw_list.add_rect_filled((right - em_size(4.6), top - em_size(0.8)), (right, bottom + em_size(0.8)),
                              imgui.IM_COL32(0, 0, 0, 170), em_size(0.4))
    draw_list.add_line((x, top), (x, y_of(DOUBLE_ENDS)), white, 3)  # where every strategy works
    draw_list.add_line((x, y_of(DOUBLE_ENDS)), (x, bottom), orange, 3)  # the perturbation only
    depth = math.log10(WHOLE_SET[2] / state.width)
    for decade in (DOUBLE_ENDS, *range(20, GAUGE_DECADES + 1, 10)):  # the end of double, then every 10 decades
        label, color = f"10^{decade}", white if decade == DOUBLE_ENDS else dim
        if decade == GAUGE_DECADES and depth > GAUGE_DECADES:  # deeper than the gauge: the view's decade
            label, color = f"10^{depth:.0f}", white
        draw_list.add_line((x - em_size(0.3), y_of(decade)), (x, y_of(decade)), color, 1)
        draw_list.add_text((x - em_size(0.6) - imgui.calc_text_size(label).x, y_of(decade) - line_height / 2),
                           color, label)
    here = y_of(depth)
    label = depth_text(state.width)  # the depth, on the accent, beside its mark
    size, pad = imgui.calc_text_size(label), em_size(0.25)
    corner = imgui.ImVec2(x - em_size(0.7) - size.x - pad, here - line_height / 2 - pad / 2)
    draw_list.add_rect_filled(corner, corner + size + imgui.ImVec2(2 * pad, pad), imgui.get_color_u32(ACCENT), pad)
    draw_list.add_text(corner + imgui.ImVec2(pad, pad / 2), white, label)
    draw_list.add_circle_filled((x, here), em_size(0.45), white)
    draw_list.add_circle_filled((x, here), em_size(0.28), orange if here > y_of(DOUBLE_ENDS) else imgui.IM_COL32(
        32, 107, 203, 255))


def explanations() -> None:
    """The side panel: the equation, the manual, then a tab per strategy: how it works, and its code"""
    state = STATE
    assert state is not None
    if imgui.button(icons_fontawesome_6.ICON_FA_ANGLES_RIGHT):
        state.notes_open = False
    imgui.set_item_tooltip("Hide the explanations: the picture takes the whole window")
    imgui.same_line()
    imgui.text_disabled("Explanations")
    imgui.begin_child("##explanations text")  # under the header, which stays: the text scrolls
    rich_md.render_this_file("Intro")
    if imgui.collapsing_header("How to use this page"):
        rich_md.render_this_file("Manual")
    if GPU is not None and imgui.collapsing_header("The tour on the GPU"):
        from tour_shader import FRAGMENT_SHADER
        rich_md.render_this_file("GPU")
        rich_md.render(f"The shader, for one pixel:\n```glsl\n{FRAGMENT_SHADER}```\n")
    rich_md.render_this_file("View")
    if imgui.collapsing_header("The view's code"):
        rich_md.render_this_file("View#code")
    if imgui.begin_tab_bar("##strategies"):
        follow = state.explained is not state.shown_tab  # the strategy changed: its tab comes forward
        for strategy in STRATEGIES:
            flags = imgui.TabItemFlags_.set_selected if follow and strategy is state.explained else 0
            if imgui.begin_tab_item(strategy.name, None, flags)[0]:
                if not follow:
                    state.explained = state.shown_tab = strategy  # the tab open, or just clicked by the reader
                elif strategy is state.explained:
                    state.shown_tab = strategy
                rich_md.render_this_file(strategy.section)
                if imgui.collapsing_header("Its code"):
                    rich_md.render_this_file(strategy.section + "#code")
                    if strategy.cpp_region:
                        if imgui.collapsing_header("run_in_bands: in bands, from several threads"):
                            rich_md.render_this_file("Bands")
                            rich_md.render_this_file("Bands#code")
                        rich_md.render("### The C++ loop")
                        rich_md.render_file(str(HERE / "tour_kernels.cpp"), strategy.cpp_region)
                        rich_md.render_this_file("Pattern")
                imgui.end_tab_item()
        imgui.end_tab_bar()


def go_to_view(place: str, short: str) -> None:
    """To a view of a place of the tour, by its short name (the first view if none has it)"""
    state = STATE
    assert state is not None
    zooms = next((zooms for name, _point, zooms in PLACES if name == place), None)
    if zooms is None:
        return
    index = next((k for k, zoom in enumerate(zooms) if zoom[2] == short), 0)
    width, max_iter, _short, _story, point = zooms[index]
    state.playing = False
    state.go_to((*point, width), max_iter, place, stop=index)


def source_link(label: str, url: str) -> None:
    """A source as a link that wraps, opened in a new tab by a tap or a click: in a browser the touch layer opens it
    from the tap's own handler (a browser opens no tab from Dear ImGui's frame loop)"""
    if not url:  # a reference with no link
        imgui.push_style_color(imgui.Col_.text, imgui.get_style_color_vec4(imgui.Col_.text_disabled))
        imgui.text_wrapped(label)
        imgui.pop_style_color()
        return
    imgui.push_style_color(imgui.Col_.text, rich_md.link_color())
    imgui.text_wrapped(label)
    imgui.pop_style_color()
    top_left, bottom_right = imgui.get_item_rect_min(), imgui.get_item_rect_max()
    if imgui.is_mouse_hovering_rect(top_left, bottom_right):
        imgui.set_mouse_cursor(imgui.MouseCursor_.hand)
    if not imgui_touch.set_rect_opens_url(top_left, bottom_right, url) and \
            imgui.is_mouse_hovering_rect(top_left, bottom_right) and imgui.is_mouse_released(0):
        webbrowser.open(url)  # on the desktop


FACT_TEXTURES: dict[str, hello_imgui.ImageAndSize] = {}  # the facts' pictures, by file: loaded once


def printout(text: str, width: float) -> None:
    """A 1980-style printout: the text in a monospace font on paper, scaled to this width"""
    lines = text.strip("\n").splitlines()
    code = rich_md.get_code_font()
    imgui.push_font(code.font, code.size)
    size = code.size * width / max(imgui.calc_text_size(max(lines, key=len)).x, 1.0)
    imgui.pop_font()
    imgui.push_font(code.font, size)
    line_height = imgui.get_font_size()  # as drawn, with the DPI's scale
    top_left, draw_list = imgui.get_cursor_screen_pos(), imgui.get_window_draw_list()
    draw_list.add_rect_filled(top_left, (top_left.x + width, top_left.y + len(lines) * line_height),
                              imgui.IM_COL32(246, 243, 232, 255))
    for k, line in enumerate(lines):
        draw_list.add_text((top_left.x, top_left.y + k * line_height), imgui.IM_COL32(30, 30, 30, 255), line)
    imgui.pop_font()
    imgui.dummy((width, len(lines) * line_height))


def fact_picture(picture_id: str, width: float) -> None:
    """A fact's picture, this wide, and its credit under it"""
    picture = PICTURES[picture_id]
    if picture.file.endswith(".txt"):
        printout((HERE / picture.file).read_text(), width)
    else:
        if picture.file not in FACT_TEXTURES:
            FACT_TEXTURES[picture.file] = hello_imgui.image_and_size_from_encoded_data(
                (HERE / picture.file).read_bytes(), picture.file)
        image = FACT_TEXTURES[picture.file]
        height = min(width * image.size.y / max(image.size.x, 1.0), width * FACT_PICTURE_RATIO)  # a portrait: lower
        imgui.image(imgui.ImTextureRef(image.texture_id), (height * image.size.x / max(image.size.y, 1.0), height))
    imgui.push_font(None, imgui.get_style().font_size_base * 0.75)
    imgui.push_text_wrap_pos(imgui.get_cursor_pos_x() + width)
    imgui.text_disabled(picture.credit)
    imgui.pop_text_wrap_pos()
    imgui.pop_font()


def facts_page() -> None:
    """Facts about the Mandelbrot set (tour_facts.py), over the whole window, by group: each one with its sources,
    and "Go there" when the tour has its view. The x, or Escape, gives the tour back."""
    state = STATE
    assert state is not None
    available = imgui.get_content_region_avail()
    base, bold = imgui.get_style().font_size_base, rich_md.get_font(rich_md.MarkdownFontSpec(bold_=True)).font
    imgui.begin_child("##facts", available)  # the whole page scrolls
    column = min(imgui.get_content_region_avail().x, em_size(FACTS_EM))  # a column to read, centered
    imgui.set_cursor_pos_x(imgui.get_cursor_pos_x() + (imgui.get_content_region_avail().x - column) / 2)
    imgui.begin_child("##facts column", (column, 0), imgui.ChildFlags_.auto_resize_y)
    close = imgui.get_frame_height() * 1.2
    imgui.push_font(bold, base * 1.3)
    imgui.text_wrapped("Facts about the Mandelbrot set")
    imgui.pop_font()
    imgui.same_line(column - close)
    if imgui.button(f"{icons_fontawesome_6.ICON_FA_XMARK}##close facts", (close, close)) or \
            imgui.is_key_pressed(imgui.Key.escape):
        state.facts_open, state.playing = False, state.facts_resume
    imgui.set_item_tooltip("Back to the tour")
    imgui.text_disabled("Each one checked against its sources.")
    card = imgui.ChildFlags_.borders | imgui.ChildFlags_.auto_resize_y | imgui.ChildFlags_.always_use_window_padding
    for group in GROUPS:
        imgui.dummy((0, em_size(0.4)))
        imgui.push_font(bold, base * 1.15)
        imgui.text_wrapped(group)
        imgui.pop_font()
        for fact in (fact for fact in FACTS if fact.group == group):
            imgui.push_style_color(imgui.Col_.child_bg, imgui.get_style_color_vec4(imgui.Col_.frame_bg))
            imgui.begin_child(f"##fact {fact.id}", (0, 0), card)
            imgui.pop_style_color()
            beside = fact.picture in PICTURES and column >= em_size(FACT_PICTURE_BESIDE_EM)
            if fact.picture in PICTURES and not beside:  # above the text, as wide as the card
                fact_picture(fact.picture, imgui.get_content_region_avail().x)
            shift = em_size(FACT_PICTURE_EM) + imgui.get_style().item_spacing.x * 2 if beside else 0.0
            if beside:  # at the left, and the text beside it
                top = imgui.get_cursor_pos()
                imgui.begin_group()
                fact_picture(fact.picture, em_size(FACT_PICTURE_EM))
                imgui.end_group()
                picture_bottom = imgui.get_item_rect_max().y
                imgui.set_cursor_pos(top)
                imgui.indent(shift)
            imgui.push_font(bold, base)
            imgui.text_wrapped(fact.title)
            imgui.pop_font()
            rich_md.render(fact.text)
            imgui.push_font(None, base * 0.85)
            imgui.text_disabled("Sources:" if len(fact.sources) > 1 else "Source:")
            for source in fact.sources:
                source_link(source.label, source.url)
            imgui.pop_font()
            if fact.view is not None and imgui.button(f"Go there##{fact.id}"):
                state.facts_open = False
                go_to_view(*fact.view)
            if beside:
                imgui.unindent(shift)
                below_picture = picture_bottom - imgui.get_cursor_screen_pos().y
                if below_picture > 0:
                    imgui.dummy((0, below_picture))
            imgui.end_child()
            imgui.dummy((0, em_size(0.2)))
    imgui.end_child()
    imgui.end_child()


def picker_known() -> bool:
    """Whether the hint for the tour picker was shown, or the visitor opened the picker: on this machine (a file
    beside the app's settings), or in this browser (its local storage)"""
    try:
        return hello_imgui.load_lasting_pref(PICKER_HINT_PREF) == "1"
    except Exception:  # noqa: BLE001  # no settings to read (an app with no ini): the hint shows
        return False


def remember_picker_known() -> None:
    try:
        hello_imgui.save_lasting_pref(PICKER_HINT_PREF, "1")
    except Exception:  # noqa: BLE001  # nowhere to keep it: the hint may show again at the next visit
        pass


def picker_hint(narrow: bool) -> None:
    """At the end of the first tour: "Pick another tour here", in a bubble that points at the tour picker (under the
    chip on a phone, above the bar's picker on a desktop). Until a tap, or PICKER_HINT_SECONDS."""
    state = STATE
    assert state is not None
    if state.picker_hint_at is None:
        return
    shown_for = imgui.get_time() - state.picker_hint_at
    if shown_for > PICKER_HINT_SECONDS or (shown_for > 0.2 and imgui.is_mouse_clicked(0)):
        state.picker_hint_at = None
        return
    hello_imgui.set_item_is_live()  # it goes away by itself
    alpha = min(shown_for / 0.3, 1.0, (PICKER_HINT_SECONDS - shown_for) / 0.3)  # fades in and out
    text, pad, tip = "Pick another tour here", em_size(0.6), em_size(0.5)
    size = imgui.calc_text_size(text) + imgui.ImVec2(2 * pad, 2 * pad)
    low, high = state.picker_rect
    viewport = imgui.get_main_viewport()
    x = min(max((low.x + high.x - size.x) / 2, viewport.pos.x + em_size(MARGIN_EM)),
            viewport.pos.x + viewport.size.x - em_size(MARGIN_EM) - size.x)
    tip_x = (low.x + high.x) / 2
    y = high.y + tip if narrow else low.y - tip - size.y  # under the chip, or above the bar
    draw_list = imgui.get_foreground_draw_list()
    fill, ink = imgui.get_color_u32(imgui.ImVec4(ACCENT.x, ACCENT.y, ACCENT.z, alpha)), \
        imgui.IM_COL32(255, 255, 255, int(255 * alpha))
    draw_list.add_rect_filled((x, y), (x + size.x, y + size.y), fill, em_size(0.4))
    if narrow:  # the tip points up at the chip
        draw_list.add_triangle_filled((tip_x, y - tip), (tip_x - tip, y), (tip_x + tip, y), fill)
    else:  # down at the bar's picker
        draw_list.add_triangle_filled((tip_x - tip, y + size.y), (tip_x + tip, y + size.y), (tip_x, y + size.y + tip),
                                      fill)
    draw_list.add_text((x + pad, y + pad), ink, text)


def address_follows_view() -> None:
    """In a browser, the page's address holds the view once it rests: a reload or a copied address comes back to it.
    The page's entry in the history is replaced, not added: Back still leaves the page. A tour that plays is not at
    rest: a reload during the opening tour plays it again."""
    state = STATE
    assert state is not None
    if not IN_BROWSER or state.playing or state.dive or imgui.get_time() - state.moved_at < STILL_SECONDS:
        return
    view = state.view_text()
    if view != state.view_in_address:
        js.history.replaceState(js.history.state, "", link_to(VIEW_PARAM, view))
        state.view_in_address = view


def gui() -> None:
    global STATE
    if STATE is None:
        make_gpu()
        if IN_BROWSER:  # my places, from the browser's storage: readable once the app runs
            load_places()
        STATE = State()
    state = STATE
    available = imgui.get_content_region_avail()
    spacing = imgui.get_style().item_spacing.x
    if state.facts_open:
        facts_page()
        return
    if state.notes_open and available.x < em_size(NARROW_EM):  # a phone: the explanations take the whole window
        imgui.begin_child("##explanations", available)
        explanations()
        imgui.end_child()  # the text
        imgui.end_child()
        return
    notes_width = min(em_size(34), available.x * 0.45) if state.notes_open else 0.0
    top_left, w, h = picture(imgui.ImVec2(available.x - notes_width - (spacing if state.notes_open else 0),
                                          available.y))
    right, bottom = top_left.x + w, top_left.y + h

    # Over the picture: the player's bar and the subtitles at the bottom, the gauge on the right (on a phone: the
    # place and the depth as chips at the top), and in a split view the strategy of each half
    narrow = state.narrow = w < em_size(NARROW_EM)
    margin = em_size(MARGIN_EM)
    bar_left, bar_right, bar_top = player_bar(top_left, w, h, narrow)
    advanced_panel(bar_left, bar_right, bar_top, narrow)
    ending = end_card(top_left, w, bar_top, narrow)  # in the subtitles' place
    if not ending and not (narrow and state.tour_card_open and not state.tour_card_folded):  # the card hides them
        subtitles(top_left, w, bar_top, narrow)
    top = shared_banner(top_left, w, narrow)
    if state.tour_card_open:  # "Build a tour", over the chips on a phone
        top = tour_card(top_left, w, narrow, bar_top)
    top_free = not state.tour_card_open and not state.place_card_open and not state.banner_tour and not state.old_link
    if narrow and top_free:  # the chips: nothing else at the top
        depth_left = depth_chip(right, top_left.y)
        top = tour_chip(top_left, depth_left - margin)
        if state.gauge_open:  # opened from the depth chip, over the picture, with the zoom in words beside it
            depth_gauge(right - margin, top + em_size(1.6), bar_top - em_size(1.6))
            begin_over_picture("##zoom in words", imgui.ImVec2(top_left.x + margin, top + margin),
                               imgui.ImVec2(w - em_size(4.6) - 3 * margin, 0))
            imgui.text_wrapped(zoom_in_words(state.width))
            end_over_picture()
    elif not narrow:
        depth_gauge(right - margin, top_left.y + em_size(1.6), bottom - em_size(1.6))
    if not (narrow and state.tour_card_open and not state.tour_card_folded):  # the card is over the top
        title_card(top_left, w, top, narrow)
    if DEBUG_LINES:  # "&gpu_debug=1": the figures of the last pictures, drawn under the panels: taps go through
        draw_list = imgui.get_window_draw_list()
        imgui.push_font(None, imgui.get_style().font_size_base * 0.75)
        size = imgui.get_font_size()  # as drawn, with the DPI's scale
        shown = DEBUG_LINES[-1:] if state.advanced_open else DEBUG_LINES  # the last one, above the panel
        lines = [part for line in shown for part in greedy_lines(line, w - 4 * margin)]
        y = top + margin
        draw_list.add_rect_filled((top_left.x + margin, y), (right - margin, y + len(lines) * size + 2 * margin),
                                  imgui.IM_COL32(0, 0, 0, 170), margin)
        for part in lines:
            draw_list.add_text((top_left.x + 2 * margin, y + margin), imgui.IM_COL32(255, 255, 255, 255), part)
            y += size
        imgui.pop_font()
    picker_hint(narrow)
    propose_dialog(top_left, w, narrow)
    address_follows_view()
    if state.other is not None and len(state.shrinks) > 1:
        split_pickers(top_left, w, top + margin, right - (0 if narrow else em_size(GAUGE_EM)) - margin, narrow)

    if state.notes_open:
        imgui.set_cursor_screen_pos(imgui.ImVec2(right + spacing, top_left.y))
        imgui.begin_child("##explanations", imgui.ImVec2(notes_width, available.y))
        explanations()
        imgui.end_child()  # the text
        imgui.end_child()


def main() -> None:
    params = hello_imgui.RunnerParams()
    params.callbacks.show_gui = gui
    params.callbacks.default_icon_font = hello_imgui.DefaultIconFont.font_awesome6
    params.callbacks.setup_imgui_style = tuned_theme
    params.app_window_params.window_title = "A guided tour of the Mandelbrot set"
    params.app_window_params.window_geometry.size = (1500, 900)
    immapp.run(params, immapp.AddOnsParams(with_markdown=True, with_latex=True))


if __name__ == "__main__":
    main()

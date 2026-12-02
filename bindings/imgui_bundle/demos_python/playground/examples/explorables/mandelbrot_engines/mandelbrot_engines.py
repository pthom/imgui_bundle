"""A guided tour of the Mandelbrot set, down to 10^30

Trips deep into the Mandelbrot set, with a story at each view, down to a zoom of 10^28. The Sun King plays when the
page opens: zoom and drag to explore on your own, or pick another trip.
In a browser, the GPU draws the tour at 60 frames per second. Four engines on the CPU compute the same pictures:
Python, numpy, C++, and a C++ deep zoom down to 10^300. Tick "Engines" to compare them, and read how each one works
beside its code.

This file is its own narrative (narrative programming, see imgui_rich_md): the ::md sections below are the texts
shown beside the picture, next to the code they explain. The C++ loops are in mandel_kernels.cpp.
"""

r"""::md Intro
# A guided tour of the Mandelbrot set
Every pixel is a number $c$. Iterate $z \leftarrow z^2 + c$ from $z = 0$, and count the steps until $|z| > 16$:
the count gives the color. Points that never escape are in the set, in black.

The trips dive into the set, a view at a time. Pick one in the menu of the place, on the card at the bottom left.
The gauge on the right shows how deep we are.

Four engines can compute the picture. Tick **Engines** on the card to pick one and watch its time. On the gauge,
the white part, down to a zoom of 10^13, is where every engine works. The orange part is for the perturbation
only.
"""

r"""::md Help
**Moving around**
* **Wheel** or **pinch**: zoom. **Drag**: move the view.
* **Double click**: dive towards the clicked point.
* The arrow, bottom left, or **Backspace**: back to the view before your last jump, zoom or drag.

**The card, bottom left**
* The **place's name** is a menu: the places, then the trips (a trip has several views, from the whole set).
* **Engines**: show the engine that computes the picture. Its name is a menu: pick another one, and watch its time.
  **Split**: a second engine draws the right part of the picture. Drag the divider; each side has its own menu.
* The gear: the iterations and the colors. The bookmark: add this view to my places (a file beside the demo).
* The copy button: this location as a line of text. The places menu pastes one, and travels there.

**A place's views, top left**
* The small arrows, or the **arrow keys**: the previous and the next view. The step between them ("3 / 7") is
  a menu of all the views. **Play** shows them in turn, from the whole set.

**Engines**
* Every engine gets the same time for a picture: 0.3 s, and much less while the view moves.
* An engine that cannot afford all the pixels computes one out of 4, 16 or 64.
  **All the pixels** then computes them all, a little at each frame: the picture fills in, with its
  progress and a button to cancel. It starts by itself when it would take less than 2.5 s.

**The gauge** on the right: how deep the view is. White: every engine works. Orange: the perturbation only.
"""

# ruff: noqa: E402  # the story comes first
import ctypes
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import dataclass
from decimal import Decimal, getcontext
from pathlib import Path
from typing import Any, Callable, Iterator

import numpy as np
from imgui_bundle import (em_size, hello_imgui, icons_fontawesome_6, imgui, imgui_kit, imgui_touch, immapp, immvision,
                          rich_md)

START_TRIP = "The Sun King"  # the trip that plays when the page opens ("": none)
SHOW_ENGINES = False  # the engines' controls at start (their menu, their times, the split view)
THREADS = os.cpu_count() or 4  # the bands of rows computed at once by the C++ engines (in a browser: one)
MOVING_BUDGET = 0.04  # seconds for a picture while the view moves. An engine that cannot afford all the pixels
STILL_BUDGET = 0.3  # in its budget computes one out of 4, 16 or 64. This one: once the view stopped
BAND_ROWS = 4  # the C++ engines compute the picture in bands of this many rows
USE_WEB_WORKERS = True  # in a browser, "All the pixels" of the C++ engines on all the cores
USE_GPU = True  # in a browser, during the tour: the GPU draws the picture at each frame (see mandel_webgl.py)
GPU_PLAIN_PIXEL = 1e-7  # the GPU's plain loop for pixels larger than this (float32's limit), perturbation below
GPU_DEEPEST_PIXEL = 1e-36  # and the CPU engines below this (float32's smallest numbers, about 1e-38)
GPU_PROBE = 48  # the width of the GPU's small picture of counts, read back: where the palette starts
GPU_MOVING_SCALE = 2  # while the view moves, the GPU computes one pixel out of this many, in each direction
WORKERS_EFFICIENCY = 0.67  # n Web Workers compute about 0.67 n times as fast as the page's thread (measured)
SLICE_SECONDS = 0.03  # "All the pixels" computes this long at each frame
QUICK_SECONDS = 2.5  # and starts by itself, once the view stopped, when it would take less than this
REPAINT_SECONDS = 0.4  # and its picture fills in at this pace
WHOLE_SET = ("-0.6", "0", 3.4)  # a view: the center (re, im), with as many digits as needed, and the width
ESCAPE2 = 256.0  # |z| > 16, squared
IN_BROWSER = sys.platform == "emscripten"
HERE = Path(__file__).parent

Counts = tuple[np.ndarray, np.ndarray]  # for each pixel: its number of steps, and |z|^2 at the last one
# An engine computes step by step. At each step it gives: how far it is (0 to 1), its arrays so far, and which rows
# of them are ready. So a long picture can be computed a little at each frame: the page stays alive, and fills in.
Step = tuple[float, Counts, np.ndarray]
Steps = Iterator[Step]


def whole(steps: Steps) -> Counts:
    """Runs an engine to its end, at once"""
    *_, (_fraction, counts, _ready) = steps
    return counts


r"""::md GPU
### The tour on the GPU
In a browser, the GPU draws the tour: a WebGL shader computes all the pixels at once, at each step of a glide
(`mandel_webgl.py`).
* WebGL computes in float32, which holds about 7 digits. For pixels larger than about 1e-7, the shader runs the
  plain loop.
* Deeper, it runs the perturbation, as the C++ engine below: Python computes the reference orbit once per glide,
  and the shader iterates each pixel's small difference from it. A float32 holds tiny numbers down to 1e-38: the
  tour goes down to a zoom of about 10^32.
* While the view moves, the shader computes one pixel out of 4. Once it stops, all of them.

Tick **Engines** on the card: the CPU engines draw the same pictures, more slowly.
"""

r"""::md View
### What an engine receives, and returns
Every engine is one function. It receives a **view**: the rectangle of the plane to compute, as a center, the
size of a pixel, and a grid of `w` x `h` pixels. It fills two arrays of that shape: for each pixel, its count
of steps, and $|z|^2$ at the last one (which smooths the colors). The page turns them into a picture.

An engine works step by step (a Python generator): at each `yield` it says how far it is, and which rows are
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
#                                           The four engines
# ======================================================================================================================

r"""::md Python
### Python
The definition, as two loops. It is the slowest by far: in the time given to a picture, it can only afford
one pixel out of 16 or 64.
::code
"""
def python_engine(view: View) -> Steps:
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
### numpy
All the pixels advance together, one step per line of Python. The pixels that escaped leave the computation.
Its progress is the iterations done: while it computes, the black recedes.
::code
"""
def numpy_engine(view: View) -> Steps:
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
The same two loops as the Python engine, in C++ (`mandel_double`, below). Python gives it two numpy arrays to
fill, through `ctypes`: no copy, no wrapper to generate.

*On the desktop*, `ctypes` releases Python's lock during the call, so a pool of threads computes several bands
of rows at once. *In a browser*, Python has one thread: the same C++, compiled to WebAssembly, computes the quick
pictures on it. **All the pixels** goes to Web Workers instead, one per core, each with its own copy of the C++
(see `mandel_web_workers.py`): on a machine with ten cores, about ten times faster.

It is fast, but a `double` holds 16 digits. Below a pixel size of about 1e-13, pixels start to be wrong; at
1e-16, neighbours get the same $c$ and the picture turns into blocks.
::code
"""
def cpp_engine(view: View) -> Steps:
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
counts, where the C++ engine in `double` already has 20% of wrong pixels at 1e-12.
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


def perturbation_engine(view: View) -> Steps:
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
for the browser into a WebAssembly module of 1.3 KB (`mandel_kernels.wasm`, beside this file), loaded the same
way by `ctypes`. A second build of it (`mandel_kernels_standalone.wasm`, 8 KB) runs in the Web Workers.
"""


def digits_for(pixel: float) -> int:
    """The decimal digits that a coordinate needs at this zoom"""
    return int(-math.log10(pixel)) + 25


# ======================================================================================================================
#                                  Loading the C++ loops, and calling them in bands
# ======================================================================================================================
D, PTR = ctypes.c_double, ctypes.c_void_p


def load_kernels() -> ctypes.CDLL | None:
    """The library compiled from mandel_kernels.cpp. In the browser: a WebAssembly module of this folder.
    On the desktop: compiled at the first run into the temporary folder (it needs a C++ compiler)."""
    source = HERE / "mandel_kernels.cpp"
    if IN_BROWSER:
        try:
            return ctypes.CDLL(str(HERE / "mandel_kernels.wasm"))
        except OSError:
            return None
    library = Path(tempfile.gettempdir()) / f"mandel_kernels_{int(source.stat().st_mtime)}.lib"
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
WORKERS: Any = None  # in a browser: Web Workers, for "All the pixels" (see mandel_web_workers.py)
if IN_BROWSER and USE_WEB_WORKERS and KERNELS is not None:
    try:
        from mandel_web_workers import WorkerPool
        WORKERS = WorkerPool()
    except Exception as error:  # noqa: BLE001  # then one thread, as without
        print("Web Workers are not available:", error)


r"""::md Bands
`run_in_bands` is what both C++ engines call. It creates the two arrays, cuts the picture into bands of a few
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
class Engine:
    name: str
    section: str  # its ::md section in this file
    compute: Callable[[View], Steps]
    cpp_region: str = ""  # its function in mandel_kernels.cpp (empty: an engine in Python only)


ENGINES = [
    Engine("Python", "Python", python_engine),
    Engine("numpy", "numpy", numpy_engine),
    Engine("C++", "Cpp", cpp_engine, cpp_region="Double"),
    Engine("C++ with perturbation", "Perturbation", perturbation_engine, cpp_region="Perturbation"),
]

# Places to visit: a name, a point (re, im), and its zooms: the width of the view, the iterations, a short name,
# and what to see there. The digits of a point limit its zooms: 110 digits for a zoom of 10^100.
SEAHORSE = ("-0.743916538692433356599334896378352022720811393898656056544159"
            "34462016366377146254866440653871761911999857422",
            "0.131688791359494617577789121421345189627001256552777831155761"
            "33333081667103570998513450421077334266471040041")
BUILT_IN_PLACES = [
    ("The whole set", WHOLE_SET[:2], [(WHOLE_SET[2], 300, "", "")]),
    ("Elephant valley", ("0.275", "0.0068"), [
        (WHOLE_SET[2], 300, "The whole set",
         "This trip starts from the whole set, then dives into the valley at its right end, near the cusp of the "
         "heart shape.")]),
    ("The Sun King", ("-0.7453", "0.1127"), [
        (WHOLE_SET[2], 300, "The whole set",
         "This trip starts from the whole set, then dives into the valley between its two largest bulbs."),
        (6.5e-4, 2000, "The double spiral", "A spiral made of spirals, at the entrance of Seahorse valley.")]),
    ("Feigenbaum point", ("-1.401155189092050593", "0"), [
        (0.06, 2000, "bulbs", "Each bulb carries a smaller one, about 4.669 times smaller: Feigenbaum's constant."),
        (6e-5, 6000, "the same, 1000 times smaller", "A thousand times closer: the cascade of bulbs goes on.")]),
    ("Seahorse valley", SEAHORSE, [
        (3e-9, 3000, "spirals",
         "Spirals within spirals. The C++ engine starts to drift here: compare it with the perturbation.")]),
    ("The point i", ("0", "1"), [
        (1e-8, 600, "a tree",
         "The point c = i is on the boundary: a branching tree, with detail at every scale."),
        (1e-57, 1200, "the same tree",
         "The same tree. A proton next to the observable universe is only a zoom of 10^41."),
        (1e-287, 2000, "the limit",
         "The same tree again, near the smallest number that a double can hold: the limit of this page.")]),
]


# Trips by Pascal Thomet, made with the card's bookmark button: views in the format of my_places.json
BUILT_IN_VIEWS: list[dict[str, Any]] = [
    {"name": "Needle Deep Dive", "width": 3.4, "iterations": 300,
     "re": "-0.60000000",
     "im": "0.00000000",
     "short": "The whole",
     "sentence": "This trip starts from the whole set, then zooms on the left end of the needle."},
    {"name": "Needle Deep Dive", "width": 9.371630623154783e-09, "iterations": 300,
     "re": "-1.9999858810619333",
     "im": "-0.0000000001894534",
     "short": "A mini Mandelbrot",
     "sentence": "A mini Mandelbrot appears on the far left edge of the needle."},
    {"name": "Needle Deep Dive", "width": 2.6032307286541063e-10, "iterations": 300,
     "re": "-1.99998588119244568",
     "im": "-0.00000000000122789",
     "short": "An amoeba around the mini Mandelbrot",
     "sentence": "When zooming, the mini Mandelbrot morphs into an amoeba."},
    {"name": "Needle Deep Dive", "width": 1.8776137166035917e-17, "iterations": 2277,
     "re": "-1.999985881240652195615686",
     "im": "0.000000000000432227361740",
     "short": "Neurons and dendrites",
     "sentence": "When we keep zooming, neuron-like structures appear."},
    {"name": "Needle Deep Dive", "width": 3.1293561943393195e-18, "iterations": 2277,
     "re": "-1.9999858812406521929502505",
     "im": "0.0000000000004322277392028",
     "short": "The amoeba spikes",
     "sentence": "Lifelike spikes around what looks like the tail of an amoeba."},
    {"name": "Needle Deep Dive", "width": 8.042892975399273e-31, "iterations": 5122,
     "re": "-1.99998588124065219219346279015941288390",
     "im": "0.00000000000043222799302968800564580248",
     "short": "The burning eye",
     "sentence": "At 4x10^30 zoom, an eye appears."},
    {"name": "Needle Deep Dive", "width": 2.2341369376109095e-32, "iterations": 7683,
     "re": "-1.999985881240652192193462790159410354691",
     "im": "0.000000000000432227993029688005649686627",
     "short": "The pupil: a mini Mandelbrot",
     "sentence": "Inside the pupil, the set again: the trip could start over from here."},
    {"name": "The Sun King", "width": 5.12860613056932e-07, "iterations": 2000,
     "re": "-0.74522928058969",
     "im": "0.11270944083319",
     "short": "The chameleon parade",
     "sentence": "Chameleons appear, their tails curled into spirals."},
    {"name": "The Sun King", "width": 1.4246128140470333e-08, "iterations": 2000,
     "re": "-0.745229291360684",
     "im": "0.112709494227371",
     "short": "The chameleon's tapestry",
     "sentence": "Fireworks in a chameleon's eye, woven like an ancient tapestry."},
    {"name": "The Sun King", "width": 3.053439673454718e-13, "iterations": 4500,
     "re": "-0.74522929143709509328",
     "im": "0.11270949473803368298",
     "short": "The golden wave",
     "sentence": "A breaking wave, like Hokusai's Great Wave. It is a spiral again, like the one we started from."},
    {"name": "The Sun King", "width": 2.2724238658972766e-19, "iterations": 6750,
     "re": "-0.74522929143718330264307401",
     "im": "0.11270949473799756675244593",
     "short": "The cosmic waltz",
     "sentence": "Two galaxies appear, dancing, with bright cores and interwoven spiral arms."},
    {"name": "The Sun King", "width": 1.9079184336612477e-24, "iterations": 10125,
     "re": "-0.7452292914371833026479430043569",
     "im": "0.1127094947379975667489267029874",
     "short": "The fabric of galaxies",
     "sentence": "A whole galaxy cluster: four large glowing cores around smaller ones, and a delicate double "
                 "spiral at the center. Their number doubles as we go."},
    {"name": "The Sun King", "width": 4.52247340694124e-27, "iterations": 15187,
     "re": "-0.7452292914371833026479430023859939",
     "im": "0.1127094947379975667489267183438913",
     "short": "At the heart of the galaxies",
     "sentence": "A labyrinth of eight galaxies, hiding a miniature Mandelbrot at its heart."},
    {"name": "The Sun King", "width": 1.2562426130392333e-28, "iterations": 15187,
     "re": "-0.74522929143718330264794300241443713",
     "im": "0.11270949473799756674892671834947836",
     "short": "The king and his court",
     "sentence": "A mini Mandelbrot crowned with golden rays, surrounded by its court of galaxies."},
    {"name": "Elephant valley", "width": 0.0007502998990046598, "iterations": 2000,
     "re": "0.27493485230",
     "im": "0.00619910634",
     "short": "Playful elephants",
     "sentence": "Elephants walk in a line along the right side of the set, trunks curled up."},
    {"name": "Elephant valley", "width": 8.651031794249195e-07, "iterations": 2000,
     "re": "0.27490961665873",
     "im": "0.00627086059034",
     "short": "A vulture",
     "sentence": "A vulture's head, facing right: a spiral for its eye, a hooked beak below it, and a long bare neck."},
    {"name": "Elephant valley", "width": 1.5510735245575236e-11, "iterations": 2000,
     "re": "0.274909745695731252",
     "im": "0.006270935898013176",
     "short": "A queue of blue goats",
     "sentence": "Blue goats wait in a long queue that winds into the center of a spiral."},
    {"name": "Elephant valley", "width": 1.5391152149831903e-18, "iterations": 2000,
     "re": "0.2749097456961807107890920",
     "im": "0.0062709358989466025573247",
     "short": "The eternal staircase",
     "sentence": "A spiral staircase seen from above: its steps wind down forever."},
    {"name": "Elephant valley", "width": 1.979314857118276e-22, "iterations": 2000,
     "re": "0.27490974569618071077444993133",
     "im": "0.00627093589894660255562656416",
     "short": "The elephants again",
     "sentence": "The elephants come back, 10^18 times smaller, and a goat has joined them."},
]

# My places: the views added with the card's bookmark button, kept in a file beside this one (git ignores it)
MY_PLACES_FILE = HERE / "my_places.json"
MY_VIEWS: list[dict[str, Any]] = []  # the file's content: a name, a point, a width, iterations, two texts
Zoom = tuple[float, int, str, str, tuple[str, str]]  # a width, iterations, a short name, what to see, its point
PLACES: list[tuple[str, tuple[str, str], list[Zoom]]] = []  # the built-in places and mine, see load_places()


def load_places() -> None:
    """Fills PLACES: the built-in places, the built-in views, then mine. A view named as a place is one more zoom
    of that place (with its own point); another name is a new place."""
    whole_center = (WHOLE_SET[0], WHOLE_SET[1])
    places = {name: (point, [(*zoom, whole_center if zoom[0] >= WHOLE_SET[2] else point) for zoom in zooms])
              for name, point, zooms in BUILT_IN_PLACES}
    MY_VIEWS[:] = json.loads(MY_PLACES_FILE.read_text()) if MY_PLACES_FILE.exists() else []
    for view in (*BUILT_IN_VIEWS, *MY_VIEWS):
        point = (view["re"], view["im"])
        zooms = places.setdefault(view["name"], (point, []))[1]
        zooms.append((view["width"], view["iterations"], view["short"], view["sentence"], point))
        zooms.sort(key=lambda zoom: -zoom[0])  # the widest view first
    whole: Zoom = (WHOLE_SET[2], 300, "The whole set", "The trip starts here: press Play, or step with the arrow keys.",
                   (WHOLE_SET[0], WHOLE_SET[1]))
    for _point, zooms in places.values():  # a trip (several views) starts at the whole set
        if len(zooms) > 1 and zooms[0][0] < WHOLE_SET[2] / 2:
            zooms.insert(0, whole)
    PLACES[:] = [(name, point, zooms) for name, (point, zooms) in places.items()]


load_places()


GPU: Any = None  # in a browser: the shader of the tour (see mandel_webgl.py)
if IN_BROWSER and USE_GPU:
    try:
        from mandel_webgl import GpuPicture
        GPU = GpuPicture()
    except Exception as error:  # noqa: BLE001  # then the CPU engines only
        print("WebGL is not available:", error)


# ======================================================================================================================
#                                           From counts to colors
# ======================================================================================================================
# The palettes: cyclic gradients (the last color is the first), as (position, color) stops
PALETTES: dict[str, list[tuple[float, tuple[int, int, int]]]] = {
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


def palette_colors(name: str, t: np.ndarray) -> np.ndarray:
    """The colors of the palette at t (0 to 1), as an array of RGB values"""
    stops = PALETTES[name]
    return np.stack([np.interp(t, [at for at, _ in stops], [color[k] for _, color in stops]) for k in range(3)],
                    axis=-1)


def smooth_counts(counts: Counts) -> np.ndarray:
    """The count, minus log2(log2|z|): it varies smoothly from a pixel to the next, with no bands"""
    count, size2 = counts
    return count + 1 - np.log2(np.log2(np.maximum(size2, 4.0)) / 2)


def colors(counts: Counts, max_iter: int, palette: str, lowest: float | None = None) -> np.ndarray:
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
class AllPixels:
    """All the pixels of one engine's picture, computed a little at each frame: the page stays alive, shows the
    progress, fills the picture in, and can cancel"""
    side: int  # 0, or 1 for the right side of a split view
    steps: Steps
    wanted: tuple[Any, ...]  # the view and the engines it was asked for
    start_time: float
    last: Step | None = None  # its latest step
    fraction: float = 0.0
    painted_at: float = 0.0


Leg = tuple[Decimal, Decimal, float]  # an end of a journey's leg: a center and a width


class State:
    def __init__(self) -> None:
        self.engine = ENGINES[2 if KERNELS else 1]
        self.max_iter = 300
        self.image = np.zeros((2, 2, 3), np.uint8)
        self.counts: list[Any] = []  # the counts behind the image, per engine: a new palette only recolors them
        self.each_seconds: list[float] = []  # the time of each engine
        self.sides: list[np.ndarray] = []  # the picture of each engine
        self.composed: tuple[Any, ...] | None = None  # what the image is made of
        self.other: Engine | None = None  # the split view: a second engine, on the right of a divider
        self.split = 0.5  # the place of the divider, 0 to 1
        self.dragging_split = False
        self.palette = next(iter(PALETTES))
        self.painted: tuple[Any, ...] | None = None  # what the image shows: the computation, and its palette
        self.computed: tuple[str, Decimal, Decimal, float, int, int, int] | None = None  # what the image shows
        self.where: tuple[Decimal, Decimal, float, int, int] | None = None  # the view at the last frame
        self.shrinks: list[int] = []  # what each engine's picture holds: 1 after "All the pixels"
        self.all_pixels: AllPixels | None = None  # the picture being computed frame after frame, see the button
        self.lowest: list[float] = []  # the lowest count of each engine's picture: the start of its palette
        self.cancelled: tuple[Any, int] | None = None  # the picture and the side of the last cancel
        self.gesture_at = -1e9  # the time of the last move of the view by hand
        self.copied_at, self.paste_failed_at = -1e9, -1e9  # the times of the last copy, and of a paste not understood
        self.new_view = ["", "", ""]  # the texts typed for a view to add: its place, its short name, a sentence
        self.costs: dict[str, dict[int, float]] = {}  # for each engine, at this view: the seconds its pictures took,
        # by their number of pixels. Two sizes tell the fixed part of a picture's time from the part per pixel.
        self.moved_at = 0.0  # when the view last changed
        # A journey to a view: its legs, one after the other, each from a view (re, im, width) to another.
        # A leg moves and zooms in one go. None: the view is still.
        self.dive: list[tuple[Leg, Leg]] | None = None
        self.leg_start = 0.0  # when the current leg started
        self.stop: int | None = None  # the view of the place we are at, in its list: its caption shows
        self.arrived_at = 0.0  # when the journey to it ended
        self.playing = False  # the views of the place, one after the other
        self.fade: tuple[np.ndarray, float] | None = None  # a fade from this picture, since this time
        self.center_re, self.center_im, self.width = Decimal(0), Decimal(0), float(WHOLE_SET[2])
        self.place = ""
        self.history: list[tuple[Decimal, Decimal, float, int]] = []  # the views to come back to
        self.auto_iterations = True  # the page adapts the iterations when the view is moved by hand
        self.by_hand = False  # the view was moved by hand since the last place
        self.late: float | None = None  # in the last picture: the count below which 90% of the escaped pixels are
        self.notes_open = False  # the explanations beside the picture
        self.caption_height = em_size(5.0)
        self.card_height = em_size(5.0)  # the sizes of the panels over the picture, measured at the last frame
        self.card_width = em_size(25.0)
        self.side_widths = [em_size(20), em_size(20)]
        self.explained = self.engine  # the engine that the explanations are about: it follows the engine chosen
        self.shown_tab: Engine | None = None  # the tab open at the last frame
        self.show_engines = SHOW_ENGINES  # the engines' controls. Hidden: the engine follows the depth
        self.gpu_ref: tuple[Decimal, Decimal, int, float] | None = None  # the GPU's reference orbit: its point,
        # its iterations, and the pixel size it has the digits for
        self.gpu_drawn: tuple[Any, ...] | None = None  # what the GPU's texture shows: a still view is not drawn again
        self.go_to(WHOLE_SET, 300, animate=False)
        trip = next((zooms for name, _point, zooms in PLACES if name == START_TRIP), None)
        if trip:  # the page opens on a trip, which plays from its first view
            self.playing = True
            self.go_to((*trip[0][4], trip[0][0]), trip[0][1], START_TRIP, animate=False, stop=0)

    def tour_engine(self) -> "Engine":
        """The fastest engine that draws this view right: C++ in double precision, the perturbation deeper"""
        if KERNELS is None:
            return ENGINES[1]
        return ENGINES[3] if self.width < WHOLE_SET[2] / 10.0 ** (DOUBLE_ENDS - 1) else ENGINES[2]

    def seconds_for(self, engine: "Engine", pixels: int) -> float | None:
        """The time a picture of this many pixels should take, from the pictures already computed here"""
        taken = sorted(self.costs.get(engine.name, {}).items())
        if not taken:
            return None
        (small, t_small), (large, t_large) = taken[0], taken[-1]
        per_pixel = (t_large - t_small) / (large - small) if large > small else t_large / large
        return max(t_large + per_pixel * (pixels - large), 0.0)

    def all_pixels_seconds(self, engine: "Engine") -> float | None:
        """The time all the pixels of the view should take. In a browser, the C++ engines have Web Workers."""
        if self.where is None:
            return None
        seconds = self.seconds_for(engine, self.where[3] * self.where[4])
        if seconds is not None and WORKERS is not None and engine.cpp_region:
            seconds /= WORKERS.size * WORKERS_EFFICIENCY
        return seconds

    def start_all_pixels(self, side: int, engine: "Engine") -> None:
        """All the pixels of an engine's picture, from now on computed a little at each frame"""
        if self.where is not None and self.computed is not None:
            center_re, center_im, width, w, h = self.where
            full = View(center_re, center_im, width / w, w, h, self.max_iter, background=True)
            self.all_pixels = AllPixels(side, engine.compute(full), self.computed, time.perf_counter())

    def add_view(self, name: str, short: str, sentence: str) -> None:
        """The current view joins my places, and their file"""
        digits = max(6, int(-math.log10(self.width)) + 8)  # enough to find the view again
        MY_VIEWS.append({"name": name, "re": f"{self.center_re:.{digits}f}", "im": f"{self.center_im:.{digits}f}",
                         "width": self.width, "iterations": self.max_iter, "short": short, "sentence": sentence})
        MY_PLACES_FILE.write_text(json.dumps(MY_VIEWS, indent=1) + "\n")
        load_places()
        self.place = name

    def location_text(self) -> str:
        """The current view as a line of text, to copy: its center, its width, its iterations"""
        digits = max(6, int(-math.log10(self.width)) + 8)  # enough to find the view again
        return (f"mandelbrot re={self.center_re:.{digits}f} im={self.center_im:.{digits}f} "
                f"width={self.width:.6g} iterations={self.max_iter}")

    def go_to_text(self, text: str) -> bool:
        """Travels to the view of such a line (the iterations are optional). False: the text is not one."""
        number = r"\s*=\s*([-+0-9.eE]+)"
        found = re.search(rf"re{number}.*?im{number}.*?width{number}(?:.*?iterations\s*=\s*(\d+))?", text, re.DOTALL)
        try:
            center_re, center_im, width = found.group(1), found.group(2), float(found.group(3))  # type: ignore
            Decimal(center_re), Decimal(center_im)
        except (AttributeError, ArithmeticError, ValueError):
            return False
        if not 10.0 ** -DEEPEST < width < 8:
            return False
        self.go_to((center_re, center_im, width), int(found.group(4) or self.max_iter))  # type: ignore
        self.by_hand = True  # the iterations adapt, if the text gave none
        return True

    def remove_view(self, name: str, width: float) -> None:
        kept = [view for view in MY_VIEWS if (view["name"], view["width"]) != (name, width)]
        MY_PLACES_FILE.write_text(json.dumps(kept, indent=1) + "\n")
        load_places()

    def gesture(self) -> None:
        """Called at each move of the view by hand (the wheel, a drag). The moves that follow each other without
        a pause are one gesture: the view before it is remembered once, for Back."""
        now = imgui.get_time()
        if now - self.gesture_at > GESTURE_PAUSE:
            self.remember()
        self.gesture_at = now
        self.stop, self.playing, self.dive = None, False, None  # by hand: no caption, and the trip stops

    def remember(self) -> None:
        self.history.append((self.center_re, self.center_im, self.width, self.max_iter))

    def back(self) -> None:
        self.center_re, self.center_im, self.width, self.max_iter = self.history.pop()
        self.dive, self.stop, self.playing = None, None, False
        self.costs.clear()

    def go_to(self, place: tuple[str, str, float], max_iter: int, name: str = "", animate: bool = True,
              stop: int | None = None) -> None:
        """To a view (its center and its width). Animated: one zoom towards it, or out then in when it is far."""
        getcontext().prec = digits_for(min(place[2], self.width) / 2000)
        target_re, target_im, target_width = Decimal(place[0]), Decimal(place[1]), place[2]
        self.max_iter = max_iter
        self.costs.clear()  # a new place: new costs
        self.place = name  # the place we went to: its name shows while its point is in view
        self.stop, self.by_hand = stop, False
        if KERNELS is not None:  # an engine that can draw the view
            if target_width < WHOLE_SET[2] / 10.0 ** (DOUBLE_ENDS - 1):  # too deep for double precision
                self.engine = self.explained = ENGINES[3]
            elif self.playing and stop is not None:  # a trip that plays shows the fastest engine that is right
                self.engine = self.explained = ENGINES[2]
            if self.other is self.engine:
                self.other = None
        if not animate:
            self.center_re, self.center_im, self.width, self.dive = target_re, target_im, target_width, None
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

    def move(self, d_re: float, d_im: float) -> None:
        getcontext().prec = digits_for(self.width / 2000)
        self.center_re += Decimal(d_re)
        self.center_im += Decimal(d_im)


STATE: State | None = None
JOURNEY_SECONDS, JOURNEY_POWER = 1.45, 0.46  # the time of a journey: JOURNEY_SECONDS * decades ** JOURNEY_POWER
CLICK_SPEED = 2.0  # a journey asked with a click is this many times faster than one of a trip that plays


ALL_BLACK_LIMIT = 50000  # the automatic iterations stop here when no pixel escapes
HANDLE_EM = 1.8  # the split view's handle and its two panels: this far from the top of the picture, in em
GESTURE_PAUSE = 0.5  # seconds without a move of the view: the next wheel or drag is a new step for Back
PAN_SECONDS = 0.9  # a journey between two views of the same width: a slide (or a pause, when they are the same)
PLAY_SECONDS = 5.0  # playing a place's views: the time to look at each, once its picture is complete
PLAY_WHOLE_SECONDS = 1.5  # and at the whole set, where a trip starts
FADE_DECADES = 2.0  # a journey that would zoom out by more decades fades instead
FADE_SECONDS = 0.7
DOUBLE_CLICK_ZOOM = 6.0  # a double click zooms in by this factor, around the clicked point
WHEEL_ZOOM = 1.25  # a notch of the wheel zooms in by this factor
STILL_SECONDS = 0.3  # "All the pixels" shows its button once the view stopped for this long
NARROW_EM = 36  # a picture narrower than this, in em (a phone), gets a slim gauge with no labels
DEEPEST = 300  # the deepest zoom, in decades: a double holds numbers down to 1e-308
GAUGE_DECADES = 60  # the gauge's last decade: deeper pictures take minutes
DOUBLE_ENDS = 13  # the decade where the engines in double precision start to be wrong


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

    # A journey: its current leg moves the view
    if state.dive:
        (re0, im0, w0), (re1, im1, w1) = state.dive[0]
        elapsed = imgui.get_time() - state.leg_start
        decades = abs(math.log10(w0 / w1))  # the gap between the two zooms
        # The time of a leg grows with its gap, but less than in proportion: 2 s for 2 decades, 7 s for 30.
        # A journey asked with a click goes faster than one of a trip that plays.
        seconds = JOURNEY_SECONDS * decades ** JOURNEY_POWER if decades > 0.004 else PAN_SECONDS
        seconds = max(0.4, seconds / (1 if state.playing else CLICK_SPEED))
        time_part = min(1.0, elapsed / seconds)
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
        state.dive, state.arrived_at = None, imgui.get_time()
    # Playing: once the picture of a view is complete and was shown for a while, on to the next
    if state.playing and state.dive is None:
        complete = state.all_pixels is None and state.shrinks and max(state.shrinks) == 1
        if not complete:
            state.arrived_at = imgui.get_time()  # the time to look starts once the picture is sharp
        elif imgui.get_time() - state.arrived_at > (PLAY_WHOLE_SECONDS if state.width >= WHOLE_SET[2]
                                                     else PLAY_SECONDS):
            before = state.stop
            state.step(1)
            state.playing = state.stop != before  # the last view: the trip is over
        state.playing = state.playing and state.stop is not None

    tour = state.tour_engine()
    if not state.show_engines and tour is not state.engine:  # the tour: the engine follows the depth
        state.engine = state.explained = tour
    # Compute, when the view or the engine changed, and again once the view stopped, with a larger budget
    where = (state.center_re, state.center_im, state.width, w, h)
    if where != state.where:
        state.where, state.moved_at = where, imgui.get_time()
    moving = imgui.get_time() - state.moved_at < 0.15
    if not moving and state.auto_iterations and state.by_hand and state.late is not None:
        # Many pixels escape late: the boundary needs more iterations. Nearly all escape early: fewer will do.
        # No pixel escapes (a black picture): more too, up to a point, since the inside of the set stays black.
        if state.late > 0.4 * state.max_iter and (state.late < math.inf or state.max_iter < ALL_BLACK_LIMIT):
            state.max_iter, state.late = min(int(state.max_iter * 1.5), 500000), None
        elif state.late < 0.05 * state.max_iter and state.max_iter > 300:
            state.max_iter, state.late = max(int(state.max_iter / 1.5), 300), None
    if GPU is not None and not state.show_engines and state.fade is None and state.width / w > GPU_DEEPEST_PIXEL:
        gpu_picture(top_left, w, h)
        return top_left, w, h
    engines = [state.engine] + ([state.other] if state.other is not None else [])  # two: a split view
    budget = (MOVING_BUDGET if moving else STILL_BUDGET) / len(engines)  # each engine has its own

    def affordable_shrink(engine: Engine) -> int:
        """One pixel out of shrink x shrink: what the engine can compute in its budget"""
        if engine.name not in state.costs:
            return 8  # a first, coarse picture measures the cost
        return next((k for k in (1, 2, 4) if (state.seconds_for(engine, (w // k) * (h // k)) or 0) <= budget), 8)

    shrinks = [affordable_shrink(engine) for engine in engines]
    wanted = ("/".join(engine.name for engine in engines), *where, state.max_iter)
    same_view = wanted == state.computed and len(state.shrinks) == len(engines)
    job = state.all_pixels
    if job is not None and job.wanted != wanted:  # the view moved, or an engine changed: its picture is dropped
        job.steps.close()
        state.all_pixels = job = None
    if job is None and same_view and not moving and state.dive is None:
        # Once the view stopped: all the pixels by themselves, for the first engine that can have them quickly
        for side, engine in enumerate(engines):
            quick = (state.all_pixels_seconds(engine) or math.inf) < QUICK_SECONDS
            if state.shrinks[side] > 1 and (quick or state.playing) and state.cancelled != (wanted, side):
                state.start_all_pixels(side, engine)
                break
        job = state.all_pixels
    if job is not None:  # "All the pixels": a slice of its computation, at each frame
        all_pixels_slice(job, w, h)
    elif not same_view or any(new < old for new, old in zip(shrinks, state.shrinks, strict=True)):
        if not same_view:
            state.counts, state.each_seconds, state.shrinks = [None] * len(engines), [0.0] * len(engines), []
        for i, (engine, shrink) in enumerate(zip(engines, shrinks, strict=True)):
            if same_view and state.shrinks[i] <= shrink:
                continue  # this side is already as fine: only the other one is computed again
            view = View(state.center_re, state.center_im, state.width / w * shrink, w // shrink, h // shrink,
                        state.max_iter)
            start_time = time.perf_counter()
            state.counts[i] = whole(engine.compute(view))
            state.each_seconds[i] = time.perf_counter() - start_time
            state.costs.setdefault(engine.name, {})[view.w * view.h] = state.each_seconds[i]
            if same_view:
                state.shrinks[i] = shrink
        if not same_view:
            state.shrinks = shrinks
        state.computed = wanted
        escaped = state.counts[0][0][state.counts[0][0] < state.max_iter]
        state.late = float(np.percentile(escaped, 90)) if escaped.size else math.inf

    # Color the counts, when they or the palette changed: one picture per engine
    painted = (state.computed, tuple(state.shrinks), state.palette)
    if painted != state.painted and state.counts and state.computed is not None:
        state.sides, state.lowest = [], []
        for counts in state.counts:  # each with its own colors: an engine that is wrong does not spoil the other
            image = colors(counts, state.computed[-1], state.palette)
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
        state.gpu_ref = ref = (point[0], point[1], state.max_iter, ref_pixel)
    return ref[0], ref[1]


def gpu_picture(top_left: imgui.ImVec2, w: int, h: int) -> None:
    """The picture by the GPU, drawn again when the view changes: while it moves, one pixel out of 4"""
    state = STATE
    assert state is not None
    if state.all_pixels is not None:
        state.all_pixels.steps.close()
        state.all_pixels = None
    moving = state.dive or imgui.get_time() - state.moved_at < STILL_SECONDS
    scale = GPU_MOVING_SCALE if moving else 1
    drawn = (state.where, state.max_iter, state.palette, scale)
    if drawn != state.gpu_drawn:
        gpu_draw(w, h, scale)
        state.gpu_drawn = drawn
    imgui.set_cursor_screen_pos(top_left)
    imgui.image(imgui.ImTextureRef(GPU.texture_id), (w, h))
    if state.dive:
        hello_imgui.set_item_is_live()  # a journey goes on by itself: no idling meanwhile
    # What the CPU's path reads: a complete picture (a trip plays on), and nothing to reuse when it takes over
    state.shrinks, state.computed, state.painted, state.composed = [1], None, None, None


def gpu_draw(w: int, h: int, scale: int) -> None:
    """Queues the GPU's picture (one pixel out of scale x scale), after a small picture of its counts, read back:
    the lowest count, where the palette starts, and the late counts, for the automatic iterations"""
    state = STATE
    assert state is not None
    pixel = state.width / w
    perturbation = pixel < GPU_PLAIN_PIXEL
    if perturbation:  # the view's center, from the reference point
        ref_re, ref_im = gpu_reference(pixel)
        center = (float(state.center_re - ref_re), float(state.center_im - ref_im))
    else:
        center = (float(state.center_re), float(state.center_im))
    probe_h = max(GPU_PROBE * h // w, 1)
    counts = GPU.probe_counts(GPU_PROBE, probe_h, center, state.width / GPU_PROBE, state.max_iter, perturbation)
    escaped = counts[~np.isnan(counts)]
    state.late = float(np.percentile(escaped, 90)) if escaped.size else math.inf
    GPU.draw(GPU.picture, w // scale, h // scale, center, pixel * scale, state.max_iter, perturbation,
             float(escaped.min()) if escaped.size else 0.0, PALETTES[state.palette])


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
        image = colors(counts, state.computed[-1], state.palette, state.lowest[job.side])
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
    x, y, r = top_left.x + state.split * w, top_left.y + HANDLE_EM * em_size(1), em_size(0.75)  # near the top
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
        thing = f"{round(ratio, -int(math.log10(ratio))):,.0f} times smaller than {name}"
    else:
        thing = f"10^{round(math.log10(ratio))} times smaller than {name}"
    return f"If the whole set were as wide as the observable universe, this picture would be {thing}."


def same_line_if_room(next_label: str) -> None:
    """Puts the next widget on the same line, when it fits"""
    imgui.same_line()
    if imgui.get_cursor_pos_x() + imgui.calc_text_size(next_label).x + em_size(2.5) > imgui.get_window_width():
        imgui.new_line()


# ======================================================================================================================
#                             The panels over the picture, and the explanations beside it
# ======================================================================================================================
def begin_over_picture(name: str, pos: imgui.ImVec2, size: imgui.ImVec2 | None = None) -> None:
    """A semi-transparent panel at a fixed place over the picture (no size: as large as its content).
    To be closed with end_over_picture(), which returns its size."""
    background = imgui.get_style_color_vec4(imgui.Col_.window_bg)
    imgui.set_cursor_screen_pos(pos)
    imgui.push_style_color(imgui.Col_.child_bg, imgui.ImVec4(background.x, background.y, background.z, 0.82))
    fit = imgui.ChildFlags_.auto_resize_x | imgui.ChildFlags_.auto_resize_y | imgui.ChildFlags_.always_auto_resize
    imgui.begin_child(name, size or (0, 0), imgui.ChildFlags_.borders | (0 if size else fit))
    imgui.pop_style_color()


def end_over_picture() -> imgui.ImVec2:
    imgui.end_child()
    return imgui.get_item_rect_size()


def menu_button(label: str, popup: str, title: bool = False, upwards: bool = True) -> None:
    """A text with a small arrow, which opens a menu above it (the card is at the bottom of the picture) or under
    it: `if imgui.begin_popup(popup): ...` follows"""
    imgui.push_style_color(imgui.Col_.button, imgui.ImVec4(0, 0, 0, 0))
    if title:
        imgui.push_font(None, imgui.get_style().font_size_base * 1.45)
    if imgui.button(f"{label}  {icons_fontawesome_6.ICON_FA_CARET_DOWN}###{popup}"):
        imgui.open_popup(popup)
    if title:
        imgui.pop_font()
    imgui.pop_style_color()
    low, high = imgui.get_item_rect_min(), imgui.get_item_rect_max()
    imgui.set_next_window_pos((low.x, low.y if upwards else high.y), imgui.Cond_.always, (0, 1 if upwards else 0))


def engine_menu(popup: str, current: Engine, other: Engine | None) -> Engine:
    """The menu of the engines, opened by a menu_button: returns the chosen one"""
    chosen = current
    if imgui.begin_popup(popup):
        for engine in ENGINES:
            imgui.begin_disabled(engine is other or (bool(engine.cpp_region) and KERNELS is None))
            if imgui.selectable(engine.name, engine is current)[0]:
                chosen = engine
            imgui.end_disabled()
        if KERNELS is None:
            imgui.text_disabled("The C++ engines need a C++ compiler (c++ or cl) at the first run.")
        imgui.end_popup()
    return chosen


def cost_text(side: int) -> str:
    state = STATE
    assert state is not None
    text = f"{state.each_seconds[side] * 1000:.0f} ms for {state.counts[side][0].size / 1e6:.2f} million pixels"
    return text + (f" (1 out of {state.shrinks[side] ** 2})" if state.shrinks[side] > 1 else "")


def palette_swatches() -> None:
    """A row of gradients: a click picks the palette. The picture is recolored at once, not computed again."""
    state = STATE
    assert state is not None
    draw_list, size, steps = imgui.get_window_draw_list(), imgui.ImVec2(em_size(5.3), em_size(1.3)), 48
    for name in PALETTES:
        if imgui.invisible_button(f"##palette {name}", size):
            state.palette = name
        imgui.set_item_tooltip(name)
        low, high = imgui.get_item_rect_min(), imgui.get_item_rect_max()
        for i, (r, g, b) in enumerate(palette_colors(name, (np.arange(steps) + 0.5) / steps)):
            x0, x1 = low.x + size.x * i / steps, low.x + size.x * (i + 1) / steps
            draw_list.add_rect_filled((x0, low.y), (x1 + 1, high.y), imgui.IM_COL32(int(r), int(g), int(b), 255))
        if name == state.palette:  # the chosen one: a frame
            draw_list.add_rect((low.x - 1, low.y - 1), (high.x + 1, high.y + 1), imgui.get_color_u32(imgui.Col_.text),
                               thickness=2.5)
        elif imgui.is_item_hovered():
            draw_list.add_rect(low, high, imgui.get_color_u32(imgui.Col_.text_disabled))
        imgui.same_line(0, em_size(0.35))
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


def add_view_popup() -> None:
    """Three texts, and the current view joins my places"""
    state = STATE
    assert state is not None
    imgui.set_next_window_pos(imgui.get_item_rect_min(), imgui.Cond_.always, (0, 1))  # above its button
    if not imgui.begin_popup("add view"):
        return
    imgui.text(f"Add this view to my places (zoom {zoom_number(state.width)})")
    labels = ["Place", "Name of this view", "What to see there"]
    hints = ["An existing place: one more of its zooms. A new name: a new place.", "A few words, for the menu.", ""]
    for i, (label, hint) in enumerate(zip(labels, hints, strict=True)):
        imgui.set_next_item_width(em_size(22 if i == 2 else 14))
        _, state.new_view[i] = imgui.input_text(f"##{label}", state.new_view[i])
        if i == 0:  # an arrow beside the place's field: the list of the existing places
            imgui.same_line(0, 1)
            if imgui.arrow_button("##pick a place", imgui.Dir.down):
                imgui.open_popup("pick a place")
            imgui.set_item_tooltip("Pick an existing place")
            if imgui.begin_popup("pick a place"):
                for name, _point, _zooms in PLACES[1:]:
                    if imgui.selectable(name, name == state.new_view[0])[0]:
                        state.new_view[0] = name
                imgui.end_popup()
        imgui.same_line()
        imgui.text(label)
        if hint:
            imgui.same_line()
            imgui_kit.help_marker(hint)
    name, short, sentence = (text.strip() for text in state.new_view)
    imgui.begin_disabled(not name or not short)
    if imgui.button("Add"):
        state.add_view(name, short, sentence)
        imgui.close_current_popup()
    imgui.end_disabled()
    imgui.same_line()
    imgui.text_disabled(f"Saved in {MY_PLACES_FILE.name}, beside this demo")
    imgui.end_popup()


def caption(top_left: imgui.ImVec2, width: float) -> None:
    """Top left, in a place with views: the trip's player. Previous, the step (a menu of the views), next, play;
    then, at a view, its name and what to see there."""
    state = STATE
    assert state is not None
    place = where_we_are()
    views = next((zooms for name, _point, zooms in PLACES[1:] if name == place), None)
    at_view = state.stop is not None and views is not None and state.stop < len(views)
    if views is None or (len(views) < 2 and not at_view):
        return
    margin = em_size(0.6)
    begin_over_picture("##caption", imgui.ImVec2(top_left.x + margin, top_left.y + margin),
                       imgui.ImVec2(width, state.caption_height))
    imgui.push_font(None, imgui.get_style().font_size_base * 1.45)  # the trip's name, first
    imgui.text(place)
    imgui.pop_font()
    if len(views) > 1:
        typing = imgui.get_io().want_text_input
        if imgui.button(icons_fontawesome_6.ICON_FA_CHEVRON_LEFT) or \
                (not typing and imgui.is_key_pressed(imgui.Key.left_arrow, False)):
            state.playing = False
            state.step(-1)
        imgui.set_item_tooltip("Previous view (the left arrow key)")
        imgui.same_line(0, em_size(0.2))
        menu_button(f"{state.stop + 1} / {len(views)}" if at_view and state.stop is not None else f"{len(views)} views",
                    "views", upwards=False)  # the step: a menu of the views, each with an (i) for what to see there
        imgui.set_next_window_size_constraints((em_size(23), 0), (imgui.FLT_MAX, imgui.FLT_MAX))  # room for the (i)
        if imgui.begin_popup("views"):
            for index, (width, max_iter, short, story, point) in enumerate(list(views)):
                zoom = math.floor(math.log10(WHOLE_SET[2] / width))
                label = f"Zoom 10^{zoom}: {short}" if zoom >= 6 else f"Zoom {WHOLE_SET[2] / width:,.0f}: {short}"
                if imgui.selectable(f"{label}##{width}", index == state.stop, size=(em_size(17), 0))[0]:
                    state.go_to((*point, width), max_iter, place, stop=index)
                if story:
                    imgui.same_line()
                    imgui_kit.help_marker(story)
                if any((view["name"], view["width"]) == (place, width) for view in MY_VIEWS):  # one of mine
                    imgui.same_line(em_size(20.5))
                    if imgui.small_button(f"{icons_fontawesome_6.ICON_FA_TRASH}##{width}"):
                        state.remove_view(place, width)
                    imgui.set_item_tooltip("Remove this view from my places")
            imgui.end_popup()
        imgui.same_line(0, em_size(0.2))
        if imgui.button(icons_fontawesome_6.ICON_FA_CHEVRON_RIGHT) or \
                (not typing and imgui.is_key_pressed(imgui.Key.right_arrow, False)):
            state.playing = False
            state.step(1)
        imgui.set_item_tooltip("Next view (the right arrow key)")
        imgui.same_line(0, em_size(0.6))
        if imgui.button(icons_fontawesome_6.ICON_FA_PAUSE if state.playing else icons_fontawesome_6.ICON_FA_PLAY):
            state.playing = not state.playing
            if state.playing and (state.stop is None or state.stop == len(views) - 1):
                view = views[0]  # from the start: the whole set
                state.go_to((*view[4], view[0]), view[1], place, stop=0)
        imgui.set_item_tooltip("Play: the views of this place, one after the other")
    if at_view and state.stop is not None:
        _width, _max_iter, short, story, _point = views[state.stop]
        if len(views) > 1:
            same_line_if_room(short)  # after the player, or under it on a narrow picture
        imgui.push_font(None, imgui.get_style().font_size_base * 1.15)
        imgui.align_text_to_frame_padding()
        imgui.text_wrapped(short)
        imgui.pop_font()
        if story:
            imgui.text_wrapped(story)
    state.caption_height = imgui.get_cursor_pos_y() + imgui.get_style().window_padding.y
    end_over_picture()


def title_card(top_left: imgui.ImVec2, h: int, narrow: bool) -> None:
    """Bottom left: where we are, and the controls. First line: back, the place (a menu) and its zoom, the help.
    Second line: the engines' toggle, the settings (and the zoom, on a narrow picture). Third line, with the engines:
    the engine (a menu) and its cost, the split view."""
    state = STATE
    assert state is not None
    margin = em_size(0.6)
    begin_over_picture("##card", imgui.ImVec2(top_left.x + margin, top_left.y + h - margin - state.card_height))
    place = where_we_are()

    # Back, in the height of the place's name
    imgui.push_font(None, imgui.get_style().font_size_base * 1.45)
    tall = imgui.get_frame_height()
    imgui.pop_font()
    imgui.begin_disabled(not state.history)
    typing = imgui.get_io().want_text_input  # in a text field, Backspace erases
    shortcut = not typing and (imgui.is_key_pressed(imgui.Key.backspace, False) or imgui.is_mouse_clicked(3))
    if imgui.button(icons_fontawesome_6.ICON_FA_ARROW_LEFT, (tall, tall)) or (shortcut and state.history):
        state.back()
    imgui.end_disabled()
    imgui.set_item_tooltip("Back to the previous view (Backspace, or the mouse's back button)")

    imgui.same_line()
    menu_button(place, "places", title=True)  # the place: a menu of the places
    if imgui.begin_popup("places"):
        for title, trips in (("Places", False), ("Trips", True)):  # a trip: several views, played in turn
            imgui.separator_text(title)
            for name, _point, zooms in PLACES:
                if (len(zooms) > 1) != trips:
                    continue
                if imgui.selectable(name, name == place)[0]:
                    state.playing = trips  # a trip plays from its start
                    state.go_to((*zooms[0][4], zooms[0][0]), zooms[0][1], name, stop=0)
                if trips:
                    imgui.same_line()
                    imgui.text_disabled(f"{len(zooms)} views")
        imgui.separator()
        if imgui.selectable(f"{icons_fontawesome_6.ICON_FA_PASTE}  Paste a location", False)[0]:
            if not state.go_to_text(imgui.get_clipboard_text() or ""):
                state.paste_failed_at = imgui.get_time()
        imgui.set_item_tooltip("Go to a location copied as text with the card's copy button")
        imgui.end_popup()
    if imgui.get_time() - state.paste_failed_at < 3:
        imgui.set_tooltip("The clipboard holds no location (a text with re=, im= and width=).")

    if not narrow:
        imgui.same_line()
        imgui.set_cursor_pos_y(imgui.get_cursor_pos_y() + tall - imgui.get_frame_height())  # on the name's baseline
        imgui.align_text_to_frame_padding()
        imgui.text(f"zoom {zoom_number(state.width)}")
    imgui.same_line(0, em_size(1.0))
    imgui.dummy((imgui_kit.help_marker_width() + em_size(0.5), 1))  # room for the (i), drawn last in this corner

    # Second line: the engines (shown on demand), the settings. Third line: the engine and its cost, the split view
    changed, state.show_engines = imgui.checkbox("Engines", state.show_engines)
    if changed and not state.show_engines:  # back to the tour: one engine, which follows the depth
        state.other = None
    imgui.set_item_tooltip("The engine that computes the picture, its time, and a split view to compare two")
    imgui.same_line(0, em_size(1.5))
    if imgui.button(icons_fontawesome_6.ICON_FA_GEAR):
        imgui.open_popup("settings")
    imgui.set_item_tooltip("Iterations and colors")
    imgui.same_line()
    if imgui.button(icons_fontawesome_6.ICON_FA_BOOKMARK):  # add this view to my places
        known = place not in (PLACES[0][0], "Uncharted waters")
        state.new_view = [place if known else "", "", ""]
        imgui.open_popup("add view")
    imgui.set_item_tooltip("Add this view to my places")
    add_view_popup()
    imgui.same_line()
    if imgui.button(icons_fontawesome_6.ICON_FA_COPY):  # this location, as text
        imgui.set_clipboard_text(state.location_text())
        state.copied_at = imgui.get_time()
    if imgui.get_time() - state.copied_at < 1.5:
        imgui.set_tooltip("Copied")
    else:
        imgui.set_item_tooltip("Copy this location as text (its center, its width, its iterations).\n"
                               "The places menu can paste it.")
    settings_at = imgui.get_item_rect_min()  # the settings' menu opens above the gear's line
    if narrow:
        imgui.same_line(0, em_size(1.0))
        imgui.text(f"zoom {zoom_number(state.width)}")
    if state.show_engines:
        engines_line()
    imgui.set_next_window_pos(settings_at, imgui.Cond_.always, (0, 1))
    if imgui.begin_popup("settings"):
        imgui.set_next_item_width(em_size(9))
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
        imgui.end_popup()
    padding = imgui.get_style().window_padding
    imgui.set_cursor_pos((imgui.get_window_width() - imgui_kit.help_marker_width() - padding.x, padding.y))
    with imgui_kit.help_marker_ctx("##help", width_em=28) as shown:  # an (i): the zoom in words, then the guide
        if shown:
            imgui.text_wrapped(zoom_in_words(state.width))
            imgui.separator()
            rich_md.render_this_file("Help")
    card = end_over_picture()
    state.card_width, state.card_height = card.x, card.y


def engines_line() -> None:
    """On the card, once "Engines" is ticked: the engine (a menu) and its cost, the split view"""
    state = STATE
    assert state is not None
    if state.other is None:
        menu_button(state.engine.name, "engine")
        chosen = engine_menu("engine", state.engine, None)
        if chosen is not state.engine:
            state.engine = state.explained = chosen  # the explanations follow the engine, when it changes
        if state.counts and state.shrinks:
            imgui.same_line()
            imgui.text(cost_text(0))
    else:
        imgui.align_text_to_frame_padding()
        imgui.text("Two engines: pick each one beside the divider")
    imgui.same_line(0, em_size(1.5))
    split = state.other is not None
    if imgui.checkbox("Split", split)[0]:  # a second engine draws the right part of the picture
        fallback = ENGINES[3] if state.engine is not ENGINES[3] else ENGINES[2]
        state.other = None if split else (fallback if KERNELS is not None else ENGINES[1 - ENGINES.index(state.engine)])


def all_pixels_control(side: int, width: float) -> None:
    """For one engine's picture, when the budget did not afford all its pixels: a button to compute them, then
    their progress and a button to cancel"""
    state = STATE
    assert state is not None
    job = state.all_pixels
    if job is not None and job.side == side:
        seconds_left = (time.perf_counter() - job.start_time) * (1 - job.fraction) / max(job.fraction, 0.02)
        imgui.progress_bar(job.fraction, (width - em_size(5), 0), f"{job.fraction:.0%}, {seconds_left:.0f} s left")
        hello_imgui.set_item_is_live()  # the computation goes on at each frame: no idling meanwhile
        imgui.same_line()
        if imgui.button("Cancel", (em_size(4.4), 0)):
            job.steps.close()  # the engine stops there
            state.all_pixels, state.painted = None, None  # and the coarse picture comes back
            state.cancelled = (job.wanted, side)  # it will not start again by itself
    elif side < len(state.shrinks) and state.shrinks[side] > 1 and state.where is not None:
        imgui.begin_disabled(job is not None)  # one at a time
        engine = state.engine if side == 0 else state.other
        assert engine is not None
        seconds = state.all_pixels_seconds(engine) or 0.0
        if imgui.button(f"All the pixels (about {seconds:.0f} s)", (width, 0)):
            state.start_all_pixels(side, engine)
        imgui.end_disabled()


def side_panel(side: int, x: float, y: float) -> None:
    """In a split view, beside the divider: the engine of this side (a menu), its cost, and "All the pixels".
    The left one ends at x, the right one starts there."""
    state = STATE
    assert state is not None and state.other is not None
    left = x - state.side_widths[side] if side == 0 else x
    begin_over_picture(f"##side {side}", imgui.ImVec2(left, y))
    engines = [state.engine, state.other]
    menu_button(engines[side].name, f"engine {side}", upwards=False)
    chosen = engine_menu(f"engine {side}", engines[side], engines[1 - side])
    if chosen is not engines[side]:
        state.explained = chosen  # the explanations follow the engine, when it changes
        if side == 0:
            state.engine = chosen
        else:
            state.other = chosen
    if side < len(state.shrinks) and side < len(state.counts):
        imgui.same_line()
        imgui.text(cost_text(side))
    all_pixels_control(side, em_size(17))
    state.side_widths[side] = end_over_picture().x


def depth_gauge(right: float, top: float, bottom: float, labels: bool) -> None:
    """Along the right edge: how deep we are, from a zoom of 1 to 10^60, and where double precision ends. A deeper
    view stays at its bottom, with its decade. Without labels: a slim gauge, for a narrow picture."""
    state = STATE
    assert state is not None
    draw_list = imgui.get_window_draw_list()
    white, dim, orange = imgui.IM_COL32(255, 255, 255, 255), imgui.IM_COL32(255, 255, 255, 190), \
        imgui.IM_COL32(255, 170, 0, 255)
    x, line_height = right - em_size(0.9), imgui.get_text_line_height()

    def y_of(decade: float) -> float:
        return top + (bottom - top) * min(max(decade, 0), GAUGE_DECADES) / GAUGE_DECADES

    draw_list.add_rect_filled((right - em_size(4.6 if labels else 1.8), top - em_size(0.8)),
                              (right, bottom + em_size(0.8)), imgui.IM_COL32(0, 0, 0, 170), em_size(0.4))
    draw_list.add_line((x, top), (x, y_of(DOUBLE_ENDS)), white, 3)  # where every engine works
    draw_list.add_line((x, y_of(DOUBLE_ENDS)), (x, bottom), orange, 3)  # the perturbation only
    depth = math.log10(WHOLE_SET[2] / state.width)
    for decade in (DOUBLE_ENDS, *range(20, GAUGE_DECADES + 1, 10)):  # the end of double, then every 10 decades
        label, color = f"10^{decade}", white if decade == DOUBLE_ENDS else dim
        if decade == GAUGE_DECADES and depth > GAUGE_DECADES:  # deeper than the gauge: the view's decade
            label, color = f"10^{depth:.0f}", white
        draw_list.add_line((x - em_size(0.3), y_of(decade)), (x, y_of(decade)), color, 1)
        if labels:
            draw_list.add_text((x - em_size(0.6) - imgui.calc_text_size(label).x, y_of(decade) - line_height / 2),
                               color, label)
    here = y_of(depth)
    draw_list.add_circle_filled((x, here), em_size(0.45), white)
    draw_list.add_circle_filled((x, here), em_size(0.28), orange if here > y_of(DOUBLE_ENDS) else imgui.IM_COL32(
        32, 107, 203, 255))


def explanations() -> None:
    """The side panel: the equation, then a tab per engine: how it works, and its code"""
    state = STATE
    assert state is not None
    if imgui.button(icons_fontawesome_6.ICON_FA_ANGLES_RIGHT):
        state.notes_open = False
    imgui.set_item_tooltip("Hide the explanations: the picture takes the whole window")
    imgui.same_line()
    imgui.text_disabled("Explanations")
    imgui.begin_child("##explanations text")  # under the header, which stays: the text scrolls
    rich_md.render_this_file("Intro")
    if GPU is not None and imgui.collapsing_header("The tour on the GPU"):
        from mandel_webgl import FRAGMENT_SHADER
        rich_md.render_this_file("GPU")
        rich_md.render(f"The shader, for one pixel:\n```glsl\n{FRAGMENT_SHADER}```\n")
    rich_md.render_this_file("View")
    if imgui.collapsing_header("The view's code"):
        rich_md.render_this_file("View#code")
    if imgui.begin_tab_bar("##engines"):
        follow = state.explained is not state.shown_tab  # the engine changed: its tab comes forward
        for engine in ENGINES:
            flags = imgui.TabItemFlags_.set_selected if follow and engine is state.explained else 0
            if imgui.begin_tab_item(engine.name, None, flags)[0]:
                if not follow:
                    state.explained = state.shown_tab = engine  # the tab open, or just clicked by the reader
                elif engine is state.explained:
                    state.shown_tab = engine
                rich_md.render_this_file(engine.section)
                if imgui.collapsing_header("Its code"):
                    rich_md.render_this_file(engine.section + "#code")
                    if engine.cpp_region:
                        if imgui.collapsing_header("run_in_bands: in bands, from several threads"):
                            rich_md.render_this_file("Bands")
                            rich_md.render_this_file("Bands#code")
                        rich_md.render("### The C++ loop")
                        rich_md.render_file(str(HERE / "mandel_kernels.cpp"), engine.cpp_region)
                        rich_md.render_this_file("Pattern")
                imgui.end_tab_item()
        imgui.end_tab_bar()


def gui() -> None:
    global STATE
    if STATE is None:
        STATE = State()
    state = STATE
    available = imgui.get_content_region_avail()
    spacing = imgui.get_style().item_spacing.x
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

    # Over the picture: the gauge, the title card with the controls, and "All the pixels"
    narrow = w < em_size(NARROW_EM)  # a phone: a slim gauge, and a narrower card
    gauge = em_size(2.4 if narrow else 5.2)  # the width kept for the gauge, along the right edge
    card_top = bottom - em_size(0.6) - state.card_height
    under_card = top_left.x + em_size(0.6) + state.card_width > right - gauge  # the card reaches the gauge
    depth_gauge(right - em_size(0.6), top_left.y + em_size(4.2),
                card_top - em_size(1.4) if under_card else bottom - em_size(4.2), labels=not narrow)
    title_card(top_left, h, narrow)
    caption(top_left, min(em_size(27), w - em_size(1.2) - gauge))
    if state.other is None:  # bottom right
        job = state.all_pixels
        still = imgui.get_time() - state.moved_at > STILL_SECONDS  # a quick "All the pixels" has started by then
        if job is not None or (state.shrinks and state.shrinks[0] > 1 and still):
            width = em_size(18)
            frame = imgui.get_frame_height() + 2 * imgui.get_style().window_padding.y
            at = imgui.ImVec2(top_left.x + em_size(0.6), card_top - em_size(0.6) - frame) if narrow else \
                imgui.ImVec2(right - gauge - em_size(1.8) - width, bottom - em_size(0.6) - frame)  # beside the card
            begin_over_picture("##all pixels", at)
            all_pixels_control(0, width)
            end_over_picture()
    elif len(state.shrinks) > 1:  # beside the divider: each side has its engine, its cost and its button
        x, y = top_left.x + state.split * w, top_left.y + (HANDLE_EM - 1.1) * em_size(1)
        side_panel(0, x - em_size(1.4), y)
        side_panel(1, x + em_size(1.4), y)
    if not state.notes_open:  # an arrow to bring the explanations back
        padding, side = imgui.get_style().window_padding, imgui.get_frame_height()
        begin_over_picture("##notes button", imgui.ImVec2(right - em_size(0.6) - side - 2 * padding.x,
                                                          top_left.y + em_size(0.6)),
                           imgui.ImVec2(side + 2 * padding.x, side + 2 * padding.y))
        if imgui.button(icons_fontawesome_6.ICON_FA_ANGLES_LEFT, (side, side)):
            state.notes_open = True
        imgui.set_item_tooltip("Show the explanations: the equation, how the engine works, its code")
        imgui.end_child()

    if state.notes_open:
        imgui.set_cursor_screen_pos(imgui.ImVec2(right + spacing, top_left.y))
        imgui.begin_child("##explanations", imgui.ImVec2(notes_width, available.y))
        explanations()
        imgui.end_child()  # the text
        imgui.end_child()


def main() -> None:
    immapp.run(gui, window_title="Mandelbrot engines", window_size=(1500, 900), with_markdown=True, with_latex=True)


if __name__ == "__main__":
    main()

"""Make Python fast: one Mandelbrot, five ways

The same picture, computed five times: in pure Python, with numpy, in C++ on one thread, in C++ on all the cores, and
on the GPU (in a browser). Each step shows how many times faster than Python it is, and its time. The notes explain
each step, beside its code.

The C++ (mandel_kernel.cpp) knows nothing of the GUI: it fills two numpy arrays, and Python shows them. So it needs
nothing from the imgui-bundle wheel: no headers, no matching version, no build against it. Python loads it with
ctypes, from its standard library.

This demo compiles the C++ at its first run: with `c++` on Linux and macOS, with MSVC on Windows (found through
vswhere.exe, or set VISUAL_STUDIO below). A real project builds it once with CMake, and ships the library in the
app's own wheel (or as a nanobind module, for a typed API).

In a browser (Pyodide), the C++ is compiled beforehand to WebAssembly (build_wasm.sh), and step 4 runs in Web
Workers (speed_web_workers.py, mandel_worker.js). Step 5 is a WebGL shader (speed_webgl.py): the desktop shows the
first four.
"""
import ctypes
import inspect
import io
import os
import shutil
import subprocess
import sys
import sysconfig
import tempfile
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterator

import numpy as np
from imgui_bundle import em_size, hello_imgui, icons_fontawesome_6, imgui, imgui_kit, immapp, immvision, rich_md

WIDTH, HEIGHT = 480, 320  # the picture that every step computes, in pixels
CENTER, VIEW_WIDTH = (-0.6, 0.0), 3.4  # the part of the plane it shows: its center, and its width
MAX_ITER = 256  # the iterations per pixel at start
ITERATION_CHOICES = [64, 256, 1024, 2048]  # the iterations per pixel that the buttons under the steps offer
ACCENT = (0.24, 0.45, 0.78, 1.0)  # the chosen iterations' button, with white text: it reads in dark and light themes
SLICE_SECONDS = 0.03  # a slow step computes this long at each frame: the window stays alive
REPEAT_SECONDS = 0.5  # a fast step runs again for this long, and keeps its best time
GPU_TIMING_SECONDS = 0.02  # the GPU computes the picture again and again for this long, and gives the time of one
THREADS = os.cpu_count() or 4  # the threads of the last step
VISUAL_STUDIO = ""  # Windows: Visual Studio's folder, if the demo does not find it (r"C:\Program Files\...")
NARROW_EM = 40  # a window narrower than this, in em (a phone), shows the notes as a tab beside the steps
SPEEDUP_FONT = 2.4  # the size of "477x" under each picture, in multiples of the text's
SPEEDUP_FONT_PHONE = 1.8  # the same, on a phone: its cards are narrower
ESCAPE_RADIUS = 16.0  # a pixel escapes when |z| > 16 (2 would do, 16 gives smoother colors)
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
def python_step(iterations: np.ndarray, last_abs_z: np.ndarray, max_iter: int) -> Progress:
    """Two loops over the pixels, then the iterations of each pixel"""
    left, top, pixel_size = grid()
    for row in range(HEIGHT):
        for col in range(WIDTH):
            c = complex(left + col * pixel_size, top - row * pixel_size)
            z, n = 0j, 0
            while n < max_iter and abs(z) <= ESCAPE_RADIUS:
                z = z * z + c
                n += 1
            iterations[row, col], last_abs_z[row, col] = n, abs(z)
        yield (row + 1) / HEIGHT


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


def cpp_step(iterations: np.ndarray, last_abs_z: np.ndarray, max_iter: int) -> Progress:
    """The same loops in C++: Python passes the addresses of the two arrays, and the C++ fills them"""
    left, top, pixel_size = grid()
    KERNEL.mandelbrot(left, top, pixel_size, WIDTH, 0, HEIGHT, max_iter,
                      iterations.ctypes.data, last_abs_z.ctypes.data)
    yield 1.0


def threads_step(iterations: np.ndarray, last_abs_z: np.ndarray, max_iter: int) -> Progress:
    """The same C++ on all the cores: each thread fills bands of rows"""
    left, top, pixel_size = grid()
    rows = np.linspace(0, HEIGHT, 4 * THREADS + 1).astype(int).tolist()  # 4 bands per thread: slow ones get shared

    def band(row0: int, row1: int) -> None:
        KERNEL.mandelbrot(left, top, pixel_size, WIDTH, row0, row1, max_iter,
                          iterations.ctypes.data, last_abs_z.ctypes.data)

    list(POOL.map(band, rows[:-1], rows[1:]))
    yield 1.0


def workers_step(iterations: np.ndarray, last_abs_z: np.ndarray, max_iter: int) -> Progress:
    """In a browser: the same C++ in Web Workers (speed_web_workers.py). The bands come back between two frames."""
    left, top, pixel_size = grid()
    rows = np.linspace(0, HEIGHT, 4 * WORKERS.size + 1).astype(int).tolist()  # 4 bands per worker
    bands = list(zip(rows[:-1], rows[1:], strict=True))
    job = WORKERS.start(left, top, pixel_size, max_iter, bands, iterations, last_abs_z)
    while job.waiting:
        yield 1 - job.waiting / job.total


def gpu_step(iterations: np.ndarray, last_abs_z: np.ndarray, max_iter: int) -> Progress:
    """In a browser: the same loop in a WebGL shader (speed_webgl.py). The GPU computes the pixels at once, into a
    texture that ImGui shows: the picture never comes back to Python, and the arrays stay empty."""
    left, top, pixel_size = grid()
    GPU.draw_timed(left, top, pixel_size, max_iter, GPU_TIMING_SECONDS)
    yield 1.0


# ======================================================================================================================
#    Loading the C++: compiled at the first run, into the temporary folder. In a browser, compiled beforehand.
# ======================================================================================================================
def msvc_setup() -> str | None:
    """Windows: the command that sets up MSVC before `cl`. Empty when `cl` is already there (a Developer
    Command Prompt). Else Visual Studio's vcvarsall.bat: in VISUAL_STUDIO, or where vswhere.exe finds it."""
    if shutil.which("cl"):
        return ""
    folder = VISUAL_STUDIO
    installer = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Microsoft Visual Studio"
    vswhere = installer / "Installer" / "vswhere.exe"  # installed with Visual Studio, always there
    if not folder and vswhere.exists():
        found = subprocess.run([str(vswhere), "-latest", "-products", "*", "-property", "installationPath"],
                               capture_output=True, text=True)
        folder = found.stdout.strip()
    vcvarsall = Path(folder) / "VC" / "Auxiliary" / "Build" / "vcvarsall.bat"
    if not folder or not vcvarsall.exists():
        return None
    arch = "arm64" if sysconfig.get_platform().endswith("arm64") else "x64"  # the library matches this Python
    return f'call "{vcvarsall}" {arch} >nul && '


def load_kernel() -> tuple[Any, str]:
    """Compiles mandel_kernel.cpp (once: again when it changes), and loads it. Returns the library and "", or
    None and the reason. In a browser: the WebAssembly module that build_wasm.sh compiled."""
    source = HERE / "mandel_kernel.cpp"
    # One library per version of the file, and per platform (an ARM64 and an x64 Python can share a machine)
    name = f"mandel_kernel_{int(source.stat().st_mtime)}_{sysconfig.get_platform()}"
    library = Path(tempfile.gettempdir()) / (name + (".dll" if sys.platform == "win32" else ".so"))
    if IN_BROWSER:
        library = HERE / "mandel_kernel.wasm"
    elif not library.exists():
        if sys.platform == "win32":
            setup = msvc_setup()
            if setup is None:
                return None, "No Visual Studio found: set VISUAL_STUDIO at the top of python_speed.py."
            obj = library.with_suffix(".obj")
            command = f'{setup}cl /O2 /LD /nologo "{source}" /Fe"{library}" /Fo"{obj}"'
        else:
            command = f'c++ -O3 -shared -fPIC "{source}" -o "{library}"'
        compiled = subprocess.run(command, shell=True, capture_output=True, text=True)
        if compiled.returncode != 0:
            return None, f"The C++ did not compile:\n{command}\n{compiled.stdout}{compiled.stderr}"
    kernel = ctypes.CDLL(str(library))
    kernel.mandelbrot.argtypes = [ctypes.c_double] * 3 + [ctypes.c_int] * 4 + [ctypes.c_void_p] * 2
    return kernel, ""


KERNEL, KERNEL_ERROR = load_kernel()
POOL = ThreadPoolExecutor(THREADS)  # its threads start at the first call (never, in a browser)
WORKERS: Any = None  # in a browser: the Web Workers
if IN_BROWSER:
    from speed_web_workers import WorkerPool

    WORKERS = WorkerPool()


# ======================================================================================================================
#    Running the steps in turn, and timing them
# ======================================================================================================================
@dataclass
class Step:
    name: str
    compute: Callable[[np.ndarray, np.ndarray, int], Progress]
    summary: str  # shown under its picture
    needs_cpp: bool = False
    on_gpu: bool = False  # its picture is a texture of the GPU, not the arrays
    # A step computed out of Python's thread (Web Workers) gives its own time, in seconds: the frames drawn while
    # it waits do not count. The GPU gives the time of one picture out of many.
    own_time: Callable[[], float] | None = None
    phone_name: str = ""  # a shorter name, for a phone's narrow cards (empty: the name)


STEPS = [
    Step("1. Python", python_step,
         "The definition, as loops: one over the pixels, then one over the iterations of each pixel. "
         "Python runs every step of them, millions in all."),
    Step("2. numpy", numpy_step,
         "All the pixels advance together: one line of Python per iteration, and numpy's C code loops "
         "over the pixels."),
    Step("3. C++", cpp_step,
         "The same loops as in Python, in C++. Python loads it with ctypes, and passes it the arrays to fill.",
         needs_cpp=True),
    Step(f"4. C++ on {WORKERS.size} Web Workers", workers_step,
         "The same C++ on all the cores. In a browser, Python has one thread: Web Workers run the C++, each "
         "one with its own copy, and fill bands of rows.",
         needs_cpp=True, own_time=lambda: float(WORKERS.job.seconds()), phone_name=f"4. {WORKERS.size} workers")
    if IN_BROWSER else
    Step(f"4. C++ on {THREADS} threads", threads_step,
         "The same C++ on all the cores: each thread fills bands of rows. The threads run at once: ctypes "
         "releases Python's lock (the GIL) during a call.",
         needs_cpp=True, phone_name=f"4. {THREADS} threads"),
]
if IN_BROWSER:
    STEPS.append(Step("5. GPU (WebGL)", gpu_step,
                      "The same loop in a shader: the GPU runs it on thousands of pixels at once, in float32. The "
                      "picture stays on the GPU, and ImGui shows it.",
                      on_gpu=True, own_time=lambda: float(GPU.seconds)))
STEPS_WINDOW = f"One picture, {len(STEPS)} ways"  # the window of the steps


@dataclass
class Result:
    """What a step computed, and its time"""
    iterations: np.ndarray = field(default_factory=lambda: np.full((HEIGHT, WIDTH), -1, np.int32))  # -1: not yet
    last_abs_z: np.ndarray = field(default_factory=lambda: np.zeros((HEIGHT, WIDTH), np.float32))
    rgb: np.ndarray = field(default_factory=lambda: np.zeros((HEIGHT, WIDTH, 3), np.uint8))
    progress: float = 0.0
    best: float | None = None  # its best time, in seconds
    changed: bool = True  # its picture must be shown again


class Race:
    """Runs the steps in turn, never at once: they would share the cores. A time counts the computation only,
    not the frames drawn meanwhile."""

    def __init__(self) -> None:
        self.max_iter = MAX_ITER
        self.start()

    def start(self) -> None:
        self.results = [Result() for _ in STEPS]
        self.waiting = list(reversed(range(len(STEPS))))  # the steps still to run, the fastest first: the first runs
        self.run: Progress | None = None
        self.run_seconds = 0.0  # the time of this run, so far
        self.step_start = time.perf_counter()  # when the first run of this step started

    def running(self) -> int | None:
        """The step that runs, or None once all are done"""
        return self.waiting[0] if self.waiting else None

    def next_step(self) -> None:
        self.waiting.pop(0)
        self.step_start = time.perf_counter()

    def advance(self) -> None:
        """Computes for SLICE_SECONDS at most: called at each frame"""
        slice_end = time.perf_counter() + SLICE_SECONDS
        while self.waiting and time.perf_counter() < slice_end:
            step, result = STEPS[self.waiting[0]], self.results[self.waiting[0]]
            if step.needs_cpp and KERNEL is None:
                self.next_step()
                continue
            if self.run is None:
                self.run = step.compute(result.iterations, result.last_abs_z, self.max_iter)
                self.run_seconds = 0.0
            result.changed = result.best is None  # the picture shows the first run: the others only time it
            start = time.perf_counter()
            progress = next(self.run, None)
            self.run_seconds += time.perf_counter() - start
            if progress is None:  # this run is done
                self.finish(self.run_seconds if step.own_time is None else step.own_time())
                continue
            result.progress = progress
            if step.own_time is not None:
                break  # its results arrive between two frames
        for result in self.results:
            if result.changed:
                result.rgb = colors(result.iterations, result.last_abs_z, self.max_iter)

    def finish(self, seconds: float) -> None:
        """A run is done. A fast step runs again, for REPEAT_SECONDS: its best time is less noisy."""
        result = self.results[self.waiting[0]]
        result.best = seconds if result.best is None else min(result.best, seconds)
        result.changed = True
        self.run = None
        if seconds > 0.1 or time.perf_counter() - self.step_start > REPEAT_SECONDS:
            self.next_step()


PALETTE = [(0.0, (0, 7, 100)), (0.16, (32, 107, 203)), (0.42, (237, 255, 255)), (0.64, (255, 170, 0)),
           (0.86, (0, 2, 0)), (1.0, (0, 7, 100))]  # the colors of the pixels that escape: a cycle, from 0 to 1
NOT_YET = (60, 60, 66)  # the color of the pixels not computed yet


def colors(iterations: np.ndarray, last_abs_z: np.ndarray, max_iter: int) -> np.ndarray:
    """The picture, in RGB. The iterations minus log2(log2|z|) vary smoothly from a pixel to the next: no bands."""
    smooth = iterations + 1 - np.log2(np.log2(np.maximum(last_abs_z, 2.0)))
    t = 0.45 * np.log2(1 + np.maximum(smooth, 0) / 6) % 1.0
    rgb = np.stack([np.interp(t, [at for at, _ in PALETTE], [color[k] for _, color in PALETTE]) for k in range(3)],
                   axis=-1)
    rgb[iterations >= max_iter] = 0  # the set itself, in black
    rgb[iterations < 0] = NOT_YET
    return rgb.astype(np.uint8)


GPU: Any = None  # in a browser: the shader of step 5 and its texture (speed_webgl.py)
if IN_BROWSER:
    from speed_webgl import GpuPicture

    GPU = GpuPicture(WIDTH, HEIGHT, PALETTE, ESCAPE_RADIUS, NOT_YET)

RACE = Race()
DRAW_SECONDS = {"steps": 0.0, "notes": 0.0}  # the time to draw each window, averaged over the last frames


def measured(window: str, start: float) -> None:
    DRAW_SECONDS[window] = 0.95 * DRAW_SECONDS[window] + 0.05 * (time.perf_counter() - start)


# ======================================================================================================================
#    The GUI: the steps side by side, and the notes
# ======================================================================================================================
def seconds_text(seconds: float) -> str:
    """Three digits: 2.41 s, 895 ms, 31.7 ms, 1.84 ms"""
    if seconds >= 1:
        return f"{seconds:.2f} s"
    ms = seconds * 1000
    return f"{ms:.0f} ms" if ms >= 100 else f"{ms:.1f} ms" if ms >= 10 else f"{ms:.2f} ms"


def step_panel(i: int, width: float, compact: bool) -> None:
    """A step's picture, its speedup and its time; then its summary (compact, on a phone: behind an (i))"""
    step, result, python = STEPS[i], RACE.results[i], RACE.results[0]
    imgui.begin_group()
    imgui.push_text_wrap_pos(imgui.get_cursor_pos_x() + width)
    imgui.text(step.phone_name if compact and step.phone_name else step.name)
    if step.on_gpu:
        imgui.image(imgui.ImTextureRef(GPU.texture_id), (width, width * HEIGHT / WIDTH))
    else:
        immvision.image_display(f"##{step.name}", result.rgb, (int(width), 0), refresh_image=result.changed)
    result.changed = False
    font = SPEEDUP_FONT_PHONE if compact else SPEEDUP_FONT
    imgui.push_font(None, imgui.get_style().font_size_base * font)  # the speedup, the story of the demo
    if step.needs_cpp and KERNEL is None:
        imgui.text("No C++")
    elif result.best is not None and python.best is not None:
        # A browser may tick its clock every millisecond only (a page without cross-origin isolation): a step faster
        # than one tick takes 0 ms
        imgui.text(f"{python.best / result.best:,.0f}x" if result.best > 0 else "Too fast to time")
    elif RACE.running() == i:
        imgui.text_disabled(f"{result.progress:.0%}")
    else:
        imgui.text_disabled("...")
    imgui.pop_font()
    if step.needs_cpp and KERNEL is None:
        imgui.text_wrapped(KERNEL_ERROR.splitlines()[0])
    elif result.best is not None:
        comment = "" if compact else ", the reference" if i == 0 else ", faster than Python"
        imgui.text(seconds_text(result.best) + comment)
    else:
        imgui.text_disabled("Waiting" if RACE.running() != i else "Computing")
    if compact:  # the summary behind an (i), after the time
        imgui.same_line()
        imgui_kit.help_marker(step.summary, width_em=18)
    else:
        imgui.spacing()
        imgui.text_wrapped(step.summary)
    imgui.pop_text_wrap_pos()
    imgui.end_group()


def phone_layout() -> None:
    """On a narrow window (a phone), once: the notes become a tab beside the steps, instead of a column at their
    right"""
    global layout_checked
    layout_checked = True
    docking = hello_imgui.get_runner_params().docking_params
    notes = docking.dockable_window_of_name("Notes and code")  # None: gui() shown by another app
    if imgui.get_main_viewport().size.x >= em_size(NARROW_EM) or notes is None:
        return
    docking.docking_splits = []
    notes.dock_space_name = "MainDockSpace"
    docking.layout_reset = True
    docking.dockable_window_of_name(STEPS_WINDOW).focus_window_at_next_frame = True  # the steps' tab shows first


layout_checked = False


def controls(compact: bool) -> None:
    """Run again, and the iterations per pixel: one button per choice, the current one highlighted"""
    imgui.push_style_var(imgui.StyleVar_.frame_padding, (em_size(0.8), em_size(0.35)))  # buttons for a finger
    imgui.push_style_var(imgui.StyleVar_.frame_rounding, em_size(0.3))
    if imgui.button(f"{icons_fontawesome_6.ICON_FA_PLAY}  Run again"):
        RACE.start()
    if not compact:  # on a phone, the iterations go to the next line
        imgui.same_line(0, em_size(1.5))
    imgui.align_text_to_frame_padding()
    imgui.text("Iterations" if compact else "Iterations per pixel")
    for choice in ITERATION_CHOICES:
        imgui.same_line(0, em_size(0.3))
        current = choice == RACE.max_iter
        if current:
            for col in (imgui.Col_.button, imgui.Col_.button_hovered, imgui.Col_.button_active):
                imgui.push_style_color(col, ACCENT)
            imgui.push_style_color(imgui.Col_.text, (1.0, 1.0, 1.0, 1.0))
        if imgui.button(str(choice)) and not current:
            RACE.max_iter = choice
            RACE.start()
        if current:
            imgui.pop_style_color(4)
    imgui.pop_style_var(2)
    running = RACE.running()
    if running is not None and not compact:  # on a phone, the step's card says it
        imgui.same_line(0, em_size(1.5))
        imgui.align_text_to_frame_padding()
        imgui.text_disabled(f"Computing: {STEPS[running].name}")


def gui() -> None:
    """The steps side by side, in one, two or three rows, whichever shows larger pictures: all fit in the window.
    On a phone, the cards leave out their summaries. Then the controls."""
    if not layout_checked:
        phone_layout()
    RACE.advance()
    start = time.perf_counter()
    spacing = imgui.get_style().item_spacing.x * 2
    available = imgui.get_content_region_avail()
    compact = available.x < em_size(NARROW_EM)
    text_height = em_size(6 if compact else 9.5)  # around each picture: its name, speedup, time (and summary)
    rows = np.array([1, 2, 3])
    per_rows = -(-len(STEPS) // rows)  # the steps per row, rounded up
    controls_height = em_size(5.5 if compact else 3.5)  # on a phone, two lines
    picture_height = (available.y - controls_height) / rows - text_height
    widths = np.minimum((available.x - spacing * (per_rows - 1)) / per_rows, picture_height * WIDTH / HEIGHT)
    per_row = int(per_rows[widths.argmax()])
    width = max(widths.max(), em_size(6))
    left = imgui.get_cursor_pos_x() + max(0.0, (available.x - per_row * width - spacing * (per_row - 1)) / 2)
    for i in range(len(STEPS)):
        if i % per_row:
            imgui.same_line(0, spacing)
        else:
            if i:
                imgui.dummy((0, em_size(0.5)))  # between two rows
            imgui.set_cursor_pos_x(left)  # the rows centered
        step_panel(i, width, compact)
    imgui.spacing()
    imgui.separator()
    imgui.spacing()
    controls(compact)
    measured("steps", start)


def code(function: Callable[..., Any]) -> str:
    return f"```python\n{inspect.getsource(function)}```\n"


CPP_CODE = f"```cpp\n{(HERE / 'mandel_kernel.cpp').read_text()}```\n"
NOTES = {
    "About": r"""
### One picture, {steps} ways
* Each step computes the same picture: {w} x {h} pixels, {max_iter} iterations at most per pixel.
* The steps run in turn, never at once: they would share the cores. The fastest runs first, Python last.
* A time counts the computation only, not the frames drawn meanwhile. A fast step runs several times, and shows its
  best time.

### C++ computes, Python shows
* The C++ fills two numpy arrays. It knows nothing of the GUI.
* Python turns them into a picture, and shows it with one call (`immvision.image_display`).
* So the C++ needs nothing from the imgui-bundle wheel: no headers, no matching version. Python loads it with
  `ctypes`, from its standard library.

### Would the whole app be faster in C++?
Very little: the heavy loop is already C++. What Python adds is the glue: the GUI calls, and the calls to the C++.

Drawing these two windows takes **{draw_ms:.2f} ms** per frame, Python and Dear ImGui together. A frame lasts
16.7 ms at 60 frames per second.

This holds while the heavy work stays in arrays, in numpy or in C++. A Python loop over the pixels at each frame
would be slow: step 1 shows how slow.

### In a real project
This demo compiles the C++ at its first run (`c++`, or MSVC on Windows). A real project builds it once with CMake,
and ships the library in its own wheel, or as a nanobind module for a typed API.

In a browser, Emscripten compiles the same file to WebAssembly (`build_wasm.sh`), and `ctypes` loads it the same
way.

### And numba, Cython, mypyc?
They turn Python-like code into machine code. On the desktop, they come close to step 3.

They are not on this page: they compile on your machine (numba when the code runs, Cython and mypyc when it is
installed), and a browser has no compiler. The C++ of steps 3 and 4 was compiled beforehand, to WebAssembly.
""",
    "Python": r"""
### 1. Python
The definition, as written in a book. Each iteration of each pixel is a few steps of the Python interpreter: it
reads the instruction, checks the types, makes a new number for each result.

A `yield` after each row lets the window draw a frame: the picture fills in, row by row.
""" + code(python_step),
    "numpy": r"""
### 2. numpy
The loop over the pixels moves into numpy: one line of Python computes one iteration for all the pixels, in C.
The pixels that escaped leave the arrays, so the later iterations get faster.

Its cost: each iteration writes whole new arrays in memory. A pixel that would stop at once still waits for the
others' line.
""" + code(numpy_step),
    "C++": r"""
### 3. C++
The same loops as in Python, in a C++ file of 30 lines, compiled into a small library. No library, no Dear ImGui:
just the loop.

Python loads it with `ctypes`, and passes it the addresses of the two numpy arrays: the C++ writes into them
directly, with no copy.

On one core, it is only a few times faster than numpy. Each iteration of a pixel needs the result of the one
before: a chain of multiplications, and the core waits for each. numpy computes many pixels at once, and hides
that wait. The C++ takes the lead on all the cores: step 4.
""" + code(cpp_step) + CPP_CODE + r"""
The compilation, at the first run. In a browser, the C++ was compiled beforehand to WebAssembly, by
`build_wasm.sh`.
""" + code(load_kernel),
    "Threads": r"""
### 4. C++ on all the cores
In a browser, Python has one thread. But the page can start Web Workers: one per core but one, each with its own
copy of the C++, compiled to WebAssembly (`speed_web_workers.py`, `mandel_worker.js`).

Each worker fills bands of rows, and sends them back as messages. They arrive between two frames, and land in the
arrays. On the desktop, this step is a pool of Python threads instead.
""" + code(workers_step) if IN_BROWSER else r"""
### 4. C++ on all the cores
The same C++ function, called from a pool of Python threads: each call fills a band of rows.

Threads do not speed up pure Python: only one thread at a time runs Python code (the GIL, Python's global lock).
But `ctypes` releases the GIL during a call to C++: the calls truly run at once, one per core.

There are 4 bands per thread: the rows through the set are slow, and the threads share them. In a browser, this
step runs in Web Workers instead.
""" + code(threads_step),
}
if IN_BROWSER:
    from speed_webgl import FRAGMENT_SHADER

    NOTES["GPU"] = r"""
### 5. The GPU
A GPU has thousands of small cores. A *fragment shader* is a function that the GPU runs once per pixel, on many
pixels at once. Here, it is the loop of step 1, written in GLSL, the language of shaders (`speed_webgl.py`).
* The shader writes the colors into a texture. ImGui shows that texture as an image: the picture never comes back
  to Python.
* WebGL has no 64-bit floats: the shader computes in float32. A few pixels on the boundary differ from the other
  steps. A deep zoom would need two floats per number.
* WebGL only queues the drawing, and returns at once. To time it, the step reads one pixel back, which waits until
  the GPU is done: the time includes that wait.
* One picture can take less than a millisecond, and a browser's clock may tick every millisecond only. So the step
  computes the picture again and again (`GPU_TIMING_SECONDS`), and divides.

Raise the iterations: the GPU's lead grows.
""" + code(gpu_step) + "\nThe shader, for one pixel:\n```glsl\n" + FRAGMENT_SHADER + "```\n"
LANGUAGES = {".py": "python", ".cpp": "cpp", ".js": "javascript", ".sh": "bash", ".html": "html"}  # of the code
SOURCES = sorted((path.relative_to(HERE).as_posix() for path in HERE.rglob("*") if path.suffix in LANGUAGES),
                 key=lambda name: (name != "python_speed.py", name))  # the files of the demo, this one first
shown_source = SOURCES[0]  # the file shown in the Source tab


def source_tab() -> None:
    """The files of the demo, each one in full. In a browser, a button downloads them all."""
    global shown_source
    if IN_BROWSER:
        if imgui.button("Download all the files (zip)"):
            download_zip()
    else:
        imgui.text_wrapped(f"The files are in {HERE}")
    imgui.set_next_item_width(em_size(16))
    if imgui.begin_combo("File", shown_source):
        for name in SOURCES:
            if imgui.selectable(name, name == shown_source)[0]:
                shown_source = name
        imgui.end_combo()
    text = (HERE / shown_source).read_text()
    rich_md.render(f"```{LANGUAGES[Path(shown_source).suffix]}\n{text}```\n")


def download_zip() -> None:
    """In a browser: the folder of the demo as a zip file, which the browser saves"""
    from js import URL, Blob, Uint8Array, document  # type: ignore

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(HERE.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                archive.write(path, f"python_speed/{path.relative_to(HERE).as_posix()}")
    data = buffer.getvalue()
    array = Uint8Array.new(len(data))
    array.assign(data)
    link = document.createElement("a")
    link.href = URL.createObjectURL(Blob.new([array]))
    link.download = "python_speed.zip"
    link.click()


def notes() -> None:
    """The notes of each step, and its code"""
    start = time.perf_counter()
    if imgui.begin_tab_bar("##notes"):
        for name, text in NOTES.items():
            if imgui.begin_tab_item_simple(name):
                if name == "About":
                    text = text.format(w=WIDTH, h=HEIGHT, max_iter=RACE.max_iter, steps=len(STEPS),
                                       draw_ms=1000 * sum(DRAW_SECONDS.values()))
                rich_md.render(text)
                imgui.end_tab_item()
        if imgui.begin_tab_item_simple("Source"):
            source_tab()
            imgui.end_tab_item()
        imgui.end_tab_bar()
    measured("notes", start)


def main() -> None:
    runner_params = hello_imgui.RunnerParams()
    runner_params.app_window_params.window_title = "Make Python fast: one Mandelbrot, five ways"
    runner_params.app_window_params.window_geometry.size = (1600, 860)
    runner_params.imgui_window_params.default_imgui_window_type = \
        hello_imgui.DefaultImGuiWindowType.provide_full_screen_dock_space
    runner_params.docking_params.docking_splits = [
        hello_imgui.DockingSplit("MainDockSpace", "NotesSpace", imgui.Dir.right, 0.4)]
    runner_params.docking_params.dockable_windows = [
        hello_imgui.DockableWindow(STEPS_WINDOW, "MainDockSpace", gui, can_be_closed_=False),
        hello_imgui.DockableWindow("Notes and code", "NotesSpace", notes, can_be_closed_=False),
    ]
    immapp.run(runner_params, immapp.AddOnsParams(with_markdown=True))


if __name__ == "__main__":
    main()

"""Your turn in C++, for mandelbench.py: the visitor's mandelbrot(), compiled, checked and timed against the official
C++ (bench_kernel.cpp).

The visitor starts from the simple mandelbrot(), which fills a band of rows, and tries to approach "C++ tuned". The
page runs it on all the cores, as "C++ N threads": Web Workers in a browser, Python threads on the desktop. In a
browser, the compiler is clang, fetched at the first run (bench_cpp_web.py); on the desktop, the machine's own.

The check is Python's: the C++ computes in doubles, so a rewrite keeps the counts exact. The tolerance allows a
compiler that fuses a multiply and an add (FMA) on the desktop.

No GUI here, and no browser: the compiler and the workers come as two small objects (Compiler, Workers), one pair for
the browser (bench_cpp_web.py), one for the desktop (below).
"""
import base64
import ctypes
import json
import math
import re
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator, Protocol

import numpy as np

import bench_challenge
from bench_challenge import BENCHMARK_VIEW, ERROR, TOO_SLOW, Failure, Outcome, Reading, Tolerance, View

HERE = Path(__file__).parent
MAX_ITER = 4096  # as the official C++ rows (mandelbench.py's FAST_MAX_ITER)
TOLERANCE = Tolerance(0.001, 1)  # as Python's: doubles


# ======================================================================================================================
#    The code: the starting code, and what the page adds after the visitor's
# ======================================================================================================================
# A free hint, not called: the visitor fills it in and calls it. [[maybe_unused]]: no warning before it is called
CARDIOID_HINT = """// A free hint for a first optimization: points inside the main cardioid never escape.
// A named function keeps the loop readable, and costs nothing once the compiler inlines it.
// "static" tells the compiler that no other file calls it, which makes inlining easy.
// Check it in Compiler Explorer: does the call disappear?
[[maybe_unused]] static bool is_inside_main_cardioid(double x, double y)
{
    return false;  // your test here
}

"""


def starting_code(kernel_source: str) -> str:
    """The official mandelbrot(), as the visitor starts from it: bench_kernel.cpp's "One pixel at a time" section, a
    plain C++ function (the page exports it: see WRAPPER), after the free hint"""
    section = kernel_source.split("// ::code One pixel at a time\n", 1)[1].split("// ::endcode", 1)[0]
    section = section.replace("EXPORT void mandelbrot(", "void mandelbrot(", 1)
    lines = section.splitlines()
    signature = next(k for k, line in enumerate(lines) if line.startswith("void mandelbrot("))
    # The parameters' second line, aligned under the first one's
    lines[signature + 1] = " " * len("void mandelbrot(") + lines[signature + 1].lstrip()
    return (str(bench_challenge.ai_note("//")) + "#include <cmath>\n\n" + CARDIOID_HINT + "\n".join(lines).rstrip()
            + "\n")


# Added after the visitor's code, in the same file: the editor's lines stay clang's. It exports the visitor's
# mandelbrot() under a C name, and its assignment fails to compile when the parameters changed. It flushes what the
# code printed: a band's text then comes with the band.
YOUR_FUNCTION = "your_mandelbrot"
WRAPPER = f"""

// ---- Added by the page: your mandelbrot(), as the page calls it
#include <cstdio>
#if defined(_WIN32)
extern "C" __declspec(dllexport)
#else
extern "C"
#endif
void {YOUR_FUNCTION}(double left, double top, double pixel_size, int width, int row0, int row1, int max_iter,
                     int* iterations, float* last_abs_z)
{{
    void (*yours)(double, double, double, int, int, int, int, int*, float*) = mandelbrot;  // its parameters
    yours(left, top, pixel_size, width, row0, row1, max_iter, iterations, last_abs_z);
    std::fflush(nullptr);
}}
"""
PARAMETERS = ("(double left, double top, double pixel_size, int width, int row0, int row1, int max_iter, "
              "int* iterations, float* last_abs_z)")
SIGNATURE = f"mandelbrot() must keep its name and its parameters: {PARAMETERS}"
COMPILER_FAILED = "The C++ compiler could not start"  # a failure's title: its download, or its start, failed


def full_source(code: str) -> str:
    """The file the compiler gets"""
    return code.rstrip("\n") + "\n" + WRAPPER


# In a browser: as build_wasm.sh's standalone module, which bench_cpp_worker.js runs. A WASI reactor: no main(), its
# functions called again and again. -msimd128: WebAssembly SIMD (2 doubles at once)
WASM_FILE = "your_code.wasm"
# Each worker's copy of the module grows its memory up to this, at most (a picture's arrays take 1.2 MB): past it, an
# allocation fails and the code stops, reported as a crash, before the workers together exhaust the tab's memory
WASM_MAX_MEMORY = 64 * 1024 * 1024  # a multiple of WebAssembly's page, 64 KB
# Clang's remarks on the loops: the loop vectorizer's (done, refused and why), and the SLP vectorizer's packs (its
# refusals are too many to read: 115 lines on the tuned version)
REMARK_ARGS = ["-Rpass=loop-vectorize", "-Rpass-missed=loop-vectorize", "-Rpass-analysis=loop-vectorize",
               "-Rpass=slp-vectorizer"]
WASM_ARGS = ["clang++", "-O3", "-msimd128", "-mexec-model=reactor", "-fno-exceptions",
             f"-Wl,--export={YOUR_FUNCTION}", "-Wl,--export=malloc", "-Wl,--export=free",
             f"-Wl,--max-memory={WASM_MAX_MEMORY}", *REMARK_ARGS, "your_code.cpp", "-o", WASM_FILE]

# clang's "your_code.cpp:38:20: error: expected ';'", MSVC's "your_code.cpp(38): error C2143: ..."
ERROR_LINE = re.compile(r"your_code\.cpp(?::(\d+):\d+:|\((\d+)\)\s*:)\s*(?:fatal )?error\s*\w*:\s*(.*)")


def compile_failure(log: str, code: str) -> Failure:
    """The compiler's messages, as a failure at the first error's line (in the editor). An error in the page's wrapper
    means a changed signature."""
    code_lines = len(code.rstrip("\n").splitlines())
    for line in log.splitlines():
        found = ERROR_LINE.search(line)
        if found:
            number = int(found.group(1) or found.group(2))
            if number > code_lines:
                return Failure("Your code did not compile", SIGNATURE)
            return Failure("Your code did not compile", f"Line {number}: {found.group(3).strip()}", number)
    first = log.strip().splitlines()[0] if log.strip() else "No message."
    return Failure("Your code did not compile", first)


def error_lines(log: str, code: str) -> list[tuple[int, str]]:
    """Every error at a line of the visitor's code: for the editor's markers"""
    code_lines = len(code.rstrip("\n").splitlines())
    found = [ERROR_LINE.search(line) for line in log.splitlines()]
    errors = [(int(one.group(1) or one.group(2)), one.group(3).strip()) for one in found if one]
    return [(number, text) for number, text in errors if number <= code_lines]


# ======================================================================================================================
#    Clang's remarks: what it did with each loop, at its line, in plain words
# ======================================================================================================================
REMARK_LINE = re.compile(r"your_code\.cpp:(\d+):\d+: remark: (.*?) \[-Rpass[^\]]*\]")
VECTORIZED = re.compile(r"vectorized loop \(vectorization width: (\d+)")
# The refusals of a loop whose steps depend on each other (its iterations, a pixel's chain): expected, not a mistake
UNCOUNTABLE = "its length is unknown: it can stop early"
USED_AFTER = "a value it computes (a count, a last value) is used after it, and is not a simple sum"
OFTEN_EXPECTED = "Often expected: a loop whose steps depend on each other cannot be vectorized anyway."
# Clang's words, and the plain ones (None: not worth a line)
GLOSSES = [("Cannot vectorize uncountable loop", UNCOUNTABLE),
           ("could not determine number of loop iterations", "its number of iterations is unknown"),
           ("value that could not be identified as reduction is used outside the loop", USED_AFTER),
           ("vectorization is not beneficial", "clang judged it slower vectorized"),
           ("call instruction cannot be vectorized", "it calls a function that clang cannot vectorize"),
           ("unsafe dependent memory operations", "an iteration may depend on another through memory"),
           ("control flow cannot be substituted for a select", "an if inside it cannot become a choice (a select)"),
           ("interleaving is not beneficial", None),
           ("loop not vectorized", None)]  # the last: the bare refusal, whose reasons come in other remarks


@dataclass
class Remark:
    """What clang did with the loop at a line of the visitor's code"""
    line: int  # from 1, in the editor
    vectorized: bool  # done, by the loop vectorizer or the SLP one
    gloss: str  # the plain words, in one line
    words: list[str] = field(default_factory=list)  # clang's own


def remarks(log: str, code: str) -> list[Remark]:
    """The remarks on the visitor's lines, one per line, in their order. Clang reports a function twice when it is
    inlined (the page's wrapper calls it): the same words are kept once. A vectorized loop that holds a loop clang
    did not vectorize is likely only a copy for a rare case (an inner loop that never runs): the gloss says so."""
    code_lines = code.splitlines()
    found: dict[int, list[str]] = {}
    for line in log.splitlines():
        match = REMARK_LINE.search(line)
        if not match or int(match.group(1)) > len(code_lines):
            continue
        words = found.setdefault(int(match.group(1)), [])
        if match.group(2) not in words:
            words.append(match.group(2))
    result = []
    for number in sorted(found):
        words = found[number]
        widths = [int(m.group(1)) for word in words if (m := VECTORIZED.search(word))]
        packed = any("SLP vectorized" in word for word in words)
        reasons = []  # in GLOSSES' order: the most telling first
        for word in words:
            gloss = next((plain for clang, plain in GLOSSES if clang in word), word)
            if gloss and gloss not in reasons and not VECTORIZED.search(word) and "SLP vectorized" not in word:
                reasons.append(gloss)
        order = [plain for _, plain in GLOSSES]
        reasons.sort(key=lambda gloss: order.index(gloss) if gloss in order else len(order))
        refused = any(word.startswith("loop not vectorized") for word in words)
        if not widths and not packed and not refused:
            continue  # only the cost model's notes: nothing done, nothing refused
        if widths:
            gloss = f"vectorized, {widths[0]} at a time"
        elif packed:
            gloss = "packed by the SLP vectorizer: several values in one instruction"
        else:
            gloss = "not vectorized" + (f": {'; '.join(reasons)}" if reasons else "")
        result.append(Remark(number, bool(widths) or packed, gloss, words))
    for remark in result:
        if remark.gloss.startswith("vectorized,"):
            inner = next((other for other in result if other.line > remark.line and not other.vectorized
                          and is_inside(code_lines, remark.line, other.line)), None)
            if inner is not None:
                remark.gloss += (f", but not the loop inside (line {inner.line}): likely only a copy of this loop "
                                 "for a rare case, such as max_iter 0. Your pixels do not use it")
    return result


def is_inside(code_lines: list[str], outer: int, inner: int) -> bool:
    """A line inside the loop at another line, by their indentation: every line between them is deeper"""
    def indent(line: str) -> int:
        return len(line) - len(line.lstrip())
    depth = indent(code_lines[outer - 1])
    between = [line for line in code_lines[outer:inner - 1] if line.strip()]
    return indent(code_lines[inner - 1]) > depth and all(indent(line) > depth or line.strip() == "{"
                                                         for line in between)


def remark_line(remark: Remark) -> str:
    """A remark in one line: "Line 23 ⚠ not vectorized: its length is unknown." """
    return f"Line {remark.line} {remark_mark(remark)} {remark.gloss}."


def often_expected(remark: Remark) -> bool:
    """A refusal that a loop whose steps depend on each other gets: OFTEN_EXPECTED goes under it"""
    return not remark.vectorized and any(gloss in remark.gloss for gloss in (UNCOUNTABLE, USED_AFTER))


def remarks_summary(found: list[Remark]) -> str:
    """The remarks in one line: "clang: 3 loops vectorized, 2 not" """
    done = sum(one.vectorized for one in found)
    refused = len(found) - done
    if not refused:
        return f"clang: {done} loop{'s' if done > 1 else ''} vectorized"
    if not done:
        return f"clang: {refused} loop{'s' if refused > 1 else ''} not vectorized"
    return f"clang: {done} loop{'s' if done > 1 else ''} vectorized, {refused} not"


def remark_mark(remark: Remark) -> str:
    """✓ done, ⚠ refused"""
    return "\u2713" if remark.vectorized else "\u26a0"


# ======================================================================================================================
#    Compiler Explorer: the code, compiled for WebAssembly (as here) and for x86-64, in a new tab
# ======================================================================================================================
COMPILER_EXPLORER = "https://godbolt.org/clientstate/"
# Its ids for clang for WebAssembly (trunk) and x86-64 clang 21, the page's clang's version (from
# https://godbolt.org/api/compilers/c++)
EXPLORER_COMPILERS = [("wasm32clang", "-O3 -msimd128 -fno-exceptions"), ("clang2110", "-O3 -march=x86-64-v3")]
# Compiler Explorer's clang for WebAssembly has no C++ library: in the code it gets, <cmath> becomes std::sqrt from
# clang's built-in (the other headers would fail there, not on x86-64)
EXPLORER_CMATH = ("// #include <cmath>: Compiler Explorer's WebAssembly clang has no C++ library. std::sqrt, clang's:\n"
                  "namespace std { inline double sqrt(double x) { return __builtin_sqrt(x); } "
                  "inline float sqrt(float x) { return __builtin_sqrtf(x); } }")


def compiler_explorer_url(code: str) -> str:
    """godbolt.org with this code and the two compilers, as a "client state" address: the code is in the address,
    and leaves the page only when the visitor opens it"""
    source = code.replace("#include <cmath>", EXPLORER_CMATH, 1)
    state = {"sessions": [{"id": 1, "language": "c++", "source": source,
                           "compilers": [{"id": compiler, "options": options}
                                         for compiler, options in EXPLORER_COMPILERS]}]}
    return COMPILER_EXPLORER + base64.urlsafe_b64encode(json.dumps(state).encode()).decode().rstrip("=")


# ======================================================================================================================
#    What a run needs: a compiler, and workers. One pair per platform
# ======================================================================================================================
@dataclass
class Compiled:
    """A compile's result"""
    module: object  # the module (bytes in a browser, a library on the desktop). None: it did not compile
    log: str  # the compiler's messages
    error: str = ""  # the compiler could not run (its download failed...)


class Compiler(Protocol):
    def start(self, source: str) -> None:
        """Compiles a file, in the background"""
        ...

    def progress(self) -> tuple[int, int] | None:
        """The compiler's download, in bytes: done, total (None: nothing to download)"""
        ...

    def result(self) -> Compiled | None:
        """The last compile's result, once done"""
        ...


class Job(Protocol):
    iterations: np.ndarray  # the picture's, filled as the bands come
    last_abs_z: np.ndarray
    waiting: int  # its bands still to come
    error: str  # a crash ("": none)

    def seconds(self) -> float:
        """From its start to its last band's end"""
        ...

    def printed(self) -> tuple[str, int]:
        """What it printed, its bands in row order, and how many lines"""
        ...


class Workers(Protocol):
    size: int

    def load(self, module: object) -> None:
        """The visitor's module: the next jobs of "yours" use it"""
        ...

    def start(self, module: str, function: str, view: View, max_iter: int, threads: int, repeat: int = 1) -> Job:
        """A picture, computed by this many workers (1, or size). module: "official" or "yours". repeat: the picture
        this many times, for a timed sample: its time counts them all"""
        ...

    def restart(self) -> None:
        """Ends the workers (an endless loop), and starts new ones"""
        ...


OFFICIAL, YOURS = "official", "yours"  # the modules
# The rows of the run, as (module, function)
OFFICIAL_ROW, TUNED_ROW, YOUR_ROW = (OFFICIAL, "mandelbrot"), (OFFICIAL, "mandelbrot_lanes"), (YOURS, YOUR_FUNCTION)


def bands(height: int, workers: int) -> list[tuple[int, int]]:
    """4 bands per worker, as the benchmark's: the slow rows get shared"""
    rows = np.linspace(0, height, 4 * workers + 1).astype(int).tolist()
    return [(row0, row1) for row0, row1 in zip(rows[:-1], rows[1:], strict=True) if row1 > row0]


# ======================================================================================================================
#    The run
# ======================================================================================================================
PICTURE_MAX_SECONDS = 5.0  # a version slower than this per picture is stopped (the official one: about 0.02 s)
JOB_MAX_FACTOR = 2.0  # a job not done after this many times its allowed time: an endless loop, the workers end
JOB_MIN_SECONDS = 3.0  # and at least this long, for a tiny view: a busy device starts its workers slowly
ROUNDS = 5  # the timing: this many samples of each row, in turn
# A timed sample computes the picture again and again until it lasts this long, then divides: a fast version's picture
# takes about 1 ms, and a browser's clock ticks every 0.1 ms (1 ms in some), with the workers' start and end around it
SAMPLE_MIN_SECONDS = 0.1
SAMPLE_MAX_REPEAT = 2000  # and never more pictures than this, per sample
COMPILING, CHECKING, TIMING = "compiling", "checking", "timing"  # a run's phases (the compile: its download too)
WARM_UP_ROUNDS = 1  # before them, untimed: new workers are slower at first


class CppRun:
    """The visitor's code: compiled, then run on the hidden views (small: their time tells how slow it is), then on
    the picture raced on, each checked against the official mandelbrot(). Then the three rows, the official one, the
    tuned one and the visitor's, timed in turn, ROUNDS times each. advance() at each frame: it never waits."""

    def __init__(self, code: str, compiler: Compiler, workers: Workers, official_readings: dict[View, Reading],
                 picture: View = BENCHMARK_VIEW, max_iter: int = MAX_ITER, threads: int | None = None) -> None:
        """official_readings: the official counts, per view, kept by the caller from a run to the next.
        threads: 1, or all the workers (None)"""
        self.code, self.compiler, self.workers, self.max_iter = code, compiler, workers, max_iter
        self.threads = workers.size if threads is None else threads
        self.official_readings = official_readings
        self.views = bench_challenge.check_views(picture)
        self.outcome = Outcome()
        self.tuned_best: float | None = None  # "C++ tuned", timed in the same run
        self.output = bench_challenge.Output()  # what the code printed on the picture raced on
        self.errors: list[tuple[int, str]] = []  # the compile errors, at their lines
        self.compile_log = ""
        self.downloading: tuple[int, int] | None = None  # the compiler's download, while it goes on
        self.progress = 0.0
        self.readings: dict[int, Reading] = {}  # the visitor's counts and |z|, by view (in self.views)
        # Where the run is, for the page's rows: COMPILING, CHECKING (self.view_checked: in self.views), TIMING (the
        # round, from 1, 0 while warming up; the row being timed; the rows timed so far)
        self.phase = COMPILING
        self.compile_seconds = 0.0  # since the compile started (the download excluded)
        self.view_checked = 0
        self.round = 0
        self.row: tuple[str, str] | None = None
        self.rows_timed: set[tuple[str, str]] = set()
        self.steps = self.all_steps()

    def stop(self, failure: Failure | None = None) -> None:
        self.outcome.failure, self.outcome.done = failure, True

    def advance(self) -> None:
        """A step: called at each frame"""
        if not self.outcome.done and next(self.steps, "done") == "done":
            self.stop(self.outcome.failure)

    def all_steps(self) -> Iterator[None]:
        self.compiler.start(full_source(self.code))
        compile_start = time.perf_counter()
        while (compiled := self.compiler.result()) is None:
            self.downloading = self.compiler.progress()
            if self.downloading is not None and self.downloading[0] < self.downloading[1]:
                compile_start = time.perf_counter()
            self.compile_seconds = time.perf_counter() - compile_start
            yield
        self.downloading, self.compile_log = None, compiled.log
        if compiled.error:
            self.stop(Failure(COMPILER_FAILED, compiled.error))
            return
        if compiled.module is None:
            self.errors = error_lines(compiled.log, self.code)
            self.stop(compile_failure(compiled.log, self.code))
            return
        self.workers.load(compiled.module)
        self.phase = CHECKING
        views = [*range(1, len(self.views)), 0]  # the hidden views first, the picture last
        rounds = len(views) + 1  # for the progress: the checks, then the timing
        for k, i in enumerate(views):
            self.progress, self.view_checked = k / rounds, i
            yield from self.check_view(i)
            if self.outcome.done:
                return
            if self.outcome.failed_check is not None:
                break  # the other views would not change the verdict: its time is still taken
        yield from self.official_reading(self.views[0])  # the rows' speeds: a failed check may have skipped it
        self.phase = TIMING
        repeats: dict[tuple[str, str], int] = {}  # per row, from its warm-up: the pictures of a sample
        for k in range(WARM_UP_ROUNDS + ROUNDS):
            self.progress = (len(views) + k / (WARM_UP_ROUNDS + ROUNDS)) / rounds
            self.round = k + 1 - WARM_UP_ROUNDS
            for row in (OFFICIAL_ROW, TUNED_ROW, YOUR_ROW):
                self.row = row
                repeat = repeats.get(row, 1)
                job = self.workers.start(*row, self.views[0], self.max_iter, self.threads, repeat)
                yield from self.wait(job, self.views[0], repeat)
                if self.outcome.done:
                    return
                if k >= WARM_UP_ROUNDS:
                    self.timed(row, job.seconds() / repeat)
                    self.rows_timed.add(row)
                else:
                    repeats[row] = sample_repeat(job.seconds())
        self.row = None

    def official_reading(self, view: View) -> Iterator[None]:
        """The official counts on a view, computed once"""
        if view in self.official_readings:
            return
        job = self.workers.start(*OFFICIAL_ROW, view, self.max_iter, self.workers.size)
        while job.waiting:
            yield
        self.official_readings[view] = Reading(job.iterations, job.last_abs_z)

    def check_view(self, i: int) -> Iterator[None]:
        """The visitor's counts on a view, checked. Stops the run when it is too slow, or crashed"""
        view = self.views[i]
        yield from self.official_reading(view)
        job = self.workers.start(*YOUR_ROW, view, self.max_iter, self.threads)
        yield from self.wait(job, view)
        if self.outcome.done:
            return
        self.readings[i] = Reading(job.iterations, job.last_abs_z)
        if i == 0:
            text, count = job.printed()
            self.output.write(text)
            self.output.count += max(0, count - text.count("\n"))  # the lines that the workers did not send
        whole = job.seconds() * pixels(self.views[0]) / pixels(view)  # the whole picture, about
        if whole > PICTURE_MAX_SECONDS:
            self.stop(Failure("Stopped: too slow", f"Your code would take about {whole:.1f} s per picture: the page "
                              f"stops at {PICTURE_MAX_SECONDS:g} s. Your code is saved.", kind=TOO_SLOW))
            return
        self.outcome.checks.append(bench_challenge.check(self.readings[i], self.official_readings[view], TOLERANCE, i,
                                                         self.max_iter))
        self.outcome.checks.sort(key=lambda one: one.view)

    def wait(self, job: Job, view: View, repeat: int = 1) -> Iterator[None]:
        """Until the job is done, and a frame at least (on the desktop, a job is done at once: the page still shows the
        run's progress). A crash, or a job far too long (an endless loop: the workers end), stops the run"""
        limit = max(JOB_MIN_SECONDS, JOB_MAX_FACTOR * PICTURE_MAX_SECONDS * pixels(view) / pixels(self.views[0]),
                    JOB_MAX_FACTOR * 2 * SAMPLE_MIN_SECONDS if repeat > 1 else 0.0)
        start = time.perf_counter()
        while job.waiting and not job.error:
            if time.perf_counter() - start > limit:
                self.workers.restart()
                self.stop(Failure("Stopped: an endless loop, or too slow", f"A band of rows did not come back within "
                                  f"{limit:.0f} s. Your code is saved; the next Run starts fresh.", kind=TOO_SLOW))
                return
            yield
        if not job.error:
            yield
            return
        if job.error:
            self.stop(Failure("Your code crashed", f"In mandelbrot(): {job.error}. No line: a crash in WebAssembly "
                              "does not say where. The usual causes: an index past an array's end, or more memory "
                              f"than the page allows ({WASM_MAX_MEMORY // (1024 * 1024)} MB).", kind=ERROR))

    def timed(self, row: tuple[str, str], seconds: float) -> None:
        outcome = self.outcome
        if row == OFFICIAL_ROW:
            outcome.official_best = seconds if outcome.official_best is None else min(outcome.official_best, seconds)
        elif row == TUNED_ROW:
            self.tuned_best = seconds if self.tuned_best is None else min(self.tuned_best, seconds)
        else:
            outcome.best = seconds if outcome.best is None else min(outcome.best, seconds)
            outcome.runs += 1


def sample_repeat(picture_seconds: float) -> int:
    """How many pictures a timed sample computes, to last SAMPLE_MIN_SECONDS at least"""
    return max(1, min(SAMPLE_MAX_REPEAT, math.ceil(SAMPLE_MIN_SECONDS / max(picture_seconds, 1e-5))))


def pixels(view: View) -> int:
    return int(view.pixels[0] * view.pixels[1])


# ======================================================================================================================
#    On the desktop: the machine's compiler, and Python threads
# ======================================================================================================================
class DesktopCompiler:
    """Compiles with a command, at once (about half a second): `command(source, library)` gives it (mandelbench.py
    knows the machine's compiler: c++, or MSVC)"""

    def __init__(self, command: "CommandMaker") -> None:
        self.command = command
        self.compiled: Compiled | None = None
        self.folder = Path(tempfile.mkdtemp(prefix="mandelbench_your_cpp_"))
        self.count = 0  # a new library per compile: a loaded one cannot be replaced

    def start(self, source: str) -> None:
        self.count += 1
        source_path = self.folder / "your_code.cpp"
        source_path.write_text(source, encoding="utf-8")
        library = self.folder / f"your_code_{self.count}{'.dll' if _windows() else '.so'}"
        # The file by its name, in its folder: the messages read "your_code.cpp:29:27: error", as in a browser
        done = subprocess.run(self.command(Path(source_path.name), library), shell=True, capture_output=True,
                              text=True, cwd=self.folder)
        log = done.stdout + done.stderr
        if done.returncode != 0 or not library.exists():
            self.compiled = Compiled(None, log)
            return
        loaded = ctypes.CDLL(str(library))
        function = getattr(loaded, YOUR_FUNCTION)
        function.argtypes = [ctypes.c_double] * 3 + [ctypes.c_int] * 4 + [ctypes.c_void_p] * 2
        self.compiled = Compiled(loaded, log)

    def progress(self) -> tuple[int, int] | None:
        return None

    def result(self) -> Compiled | None:
        return self.compiled


class CommandMaker(Protocol):
    def __call__(self, source: Path, library: Path) -> str: ...


def _windows() -> bool:
    import sys
    return sys.platform == "win32"


@dataclass
class DesktopJob:
    """A picture computed by the threads: done when start() returns"""
    iterations: np.ndarray
    last_abs_z: np.ndarray
    duration: float = 0.0
    waiting: int = 0
    error: str = ""

    def seconds(self) -> float:
        return self.duration

    def printed(self) -> tuple[str, int]:
        return "", 0  # the C++ prints to the terminal


@dataclass
class DesktopWorkers:
    """Python threads, as "C++ N threads": ctypes releases the GIL during a call. official: the page's library of
    bench_kernel.cpp"""
    official: object
    size: int
    yours: object = None
    pool: ThreadPoolExecutor = field(init=False)

    def __post_init__(self) -> None:
        self.pool = ThreadPoolExecutor(self.size)

    def load(self, module: object) -> None:
        self.yours = module

    def start(self, module: str, function: str, view: View, max_iter: int, threads: int,
              repeat: int = 1) -> DesktopJob:
        width, height = view.pixels
        job = DesktopJob(np.full((height, width), -1, np.int32), np.zeros((height, width), np.float32))
        fill = getattr(self.official if module == OFFICIAL else self.yours, function)
        left, top, pixel_size = view.grid()

        def band(rows: tuple[int, int]) -> None:
            fill(left, top, pixel_size, width, rows[0], rows[1], max_iter, job.iterations.ctypes.data,
                 job.last_abs_z.ctypes.data)

        start = time.perf_counter()
        for _ in range(repeat):
            if threads == 1:
                band((0, height))
            else:
                list(self.pool.map(band, bands(height, self.size)))
        job.duration = time.perf_counter() - start
        return job

    def restart(self) -> None:
        pass  # never needed: a job is done when start() returns

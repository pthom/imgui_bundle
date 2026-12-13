"""Your turn in C++, in a browser: the compiler (bench_cpp_compiler.js) and the workers (bench_cpp_worker.js), as
bench_challenge_cpp.py's Compiler and Workers.

The compiler runs in a Worker of its own, started at the first compile: it downloads clang once (17.5 MB), and takes
several hundred MB while loaded. So the page ends it when it is idle: at once on a phone, after a few minutes on a
computer. The next compile then starts it again, from the browser's cache.

The workers run the visitor's module and the official one, by name, on all the cores but one, as the benchmark's
Web Workers (bench_web_workers.py). An endless loop in the visitor's code holds a worker for ever: restart() ends them
all, and starts new ones.
"""
from pathlib import Path
from typing import Any

import numpy as np
from js import Blob, URL, Uint8Array, Worker, navigator, setTimeout  # type: ignore
from pyodide.ffi import create_once_callable, create_proxy, jsnull  # type: ignore

import bench_challenge_cpp as cpp
from bench_challenge import View
from bench_web_workers import js_object, now_us

HERE = Path(__file__).parent
# The compiler: clang for WebAssembly, by YoWASP (https://yowasp.org), from npm through jsDelivr. Pinned: a version
# on npm never changes
COMPILER_URL = "https://cdn.jsdelivr.net/npm/@yowasp/clang@21.1.4-3/gen/bundle.js"
IDLE_SECONDS = (180.0, 0.0)  # the compiler's worker ends after this long without a compile: a computer, a phone


def script_url(name: str) -> Any:
    """A script of this folder, as an address a Worker can start from"""
    script = (HERE / name).read_text()
    return URL.createObjectURL(Blob.new([script], js_object({"type": "text/javascript"})))


class CompileWorker:
    """The compiler, in a module Worker, started on demand. The same code compiled again gives the last result"""

    def __init__(self, on_phone: bool) -> None:
        self.idle_seconds = IDLE_SECONDS[1 if on_phone else 0]
        self.worker: Any = None
        self.compile_id = 0
        self.source = ""  # the last code sent
        self.compiled: cpp.Compiled | None = None  # its result, once done
        self.downloaded: tuple[int, int] | None = None  # the compiler's download, while it goes on
        self.on_message = create_proxy(self.received)

    def start(self, source: str) -> None:
        if source == self.source and self.compiled is not None and not self.compiled.error:
            return
        self.compile_id += 1
        self.source, self.compiled, self.downloaded = source, None, None
        if self.worker is None:
            self.worker = Worker.new(script_url("bench_cpp_compiler.js"), js_object({"type": "module"}))
            self.worker.onmessage = self.on_message
        self.worker.postMessage(js_object({"compile": self.compile_id, "compilerUrl": COMPILER_URL, "source": source,
                                           "args": cpp.WASM_ARGS, "output": cpp.WASM_FILE}))

    def progress(self) -> tuple[int, int] | None:
        return self.downloaded

    def result(self) -> cpp.Compiled | None:
        return self.compiled

    def received(self, event: Any) -> None:
        data = event.data
        if int(data.compile) != self.compile_id:  # a compile replaced since
            return
        if data.kind == "progress":
            self.downloaded = (int(data.done), int(data.total))
            return
        if data.kind == "error":
            self.compiled = cpp.Compiled(None, "", str(data.error))
        else:
            module = None if data.wasm is jsnull else data.wasm  # a JavaScript array: it goes to the workers as is
            self.compiled = cpp.Compiled(module, str(data.log))
        self.end_when_idle(self.compile_id)

    def end_when_idle(self, compile_id: int) -> None:
        def end() -> None:
            if self.worker is not None and compile_id == self.compile_id:  # no compile since
                self.worker.terminate()
                self.worker = None
        if self.idle_seconds == 0:
            end()
        else:
            setTimeout(create_once_callable(end), int(self.idle_seconds * 1000))


class CppJob:
    """A picture, computed by the workers: its bands land in the arrays as they come"""

    def __init__(self, bands: int, view: View) -> None:
        width, height = view.pixels
        self.iterations = np.full((height, width), -1, np.int32)
        self.last_abs_z = np.zeros((height, width), np.float32)
        self.waiting = bands
        self.error = ""
        self.start = self.end = now_us()  # end: when the last band was done, in the worker that did it
        self.printed_bands: dict[int, str] = {}  # by first row
        self.printed_lines = 0

    def seconds(self) -> float:
        return float(self.end - self.start) / 1_000_000

    def printed(self) -> tuple[str, int]:
        return "".join(self.printed_bands[row0] for row0 in sorted(self.printed_bands)), self.printed_lines


class CppWorkers:
    """One worker per core but one, each with the official module and the visitor's"""

    def __init__(self) -> None:
        self.size = max(1, int(navigator.hardwareConcurrency or 4) - 1)
        self.job: CppJob | None = None
        self.job_id = 0
        self.load_error = ""  # the visitor's module could not start in a worker ("": it did, or not yet)
        self.on_message = create_proxy(self.received)
        self.script_url = script_url("bench_cpp_worker.js")
        wasm_bytes = (HERE / "bench_kernel_standalone.wasm").read_bytes()
        self.official = Uint8Array.new(len(wasm_bytes))
        self.official.assign(wasm_bytes)
        self.workers: list[Any] = []
        self.start_workers()

    def start_workers(self) -> None:
        for _ in range(self.size):
            worker = Worker.new(self.script_url)
            worker.onmessage = self.on_message
            worker.postMessage(js_object({"module": cpp.OFFICIAL, "wasm": self.official}))
            self.workers.append(worker)

    def load(self, module: Any) -> None:
        self.load_error = ""
        for worker in self.workers:
            worker.postMessage(js_object({"module": cpp.YOURS, "wasm": module}))

    def start(self, module: str, function: str, view: View, max_iter: int, threads: int, repeat: int = 1) -> CppJob:
        """Each worker gets one band out of `size`: the slow bands are shared. On 1 thread: the first worker, all the
        rows in one band. repeat: the picture this many times (a timed sample), its last one sent"""
        bands = cpp.bands(view.pixels[1], self.size) if threads > 1 else [(0, view.pixels[1])]
        self.job_id += 1
        self.job = CppJob(len(bands), view)
        self.job.error = self.load_error
        left, top, pixel_size = view.grid()
        for k, worker in enumerate(self.workers[:threads]):
            worker.postMessage(js_object({
                "job": self.job_id, "module": module, "function": function, "left": left, "top": top,
                "pixelSize": pixel_size, "width": view.pixels[0], "height": view.pixels[1], "maxIter": max_iter,
                "bands": [list(band) for band in bands[k::threads]], "repeat": repeat}))
        return self.job

    def restart(self) -> None:
        for worker in self.workers:
            worker.terminate()
        self.workers, self.job = [], None
        self.start_workers()

    def received(self, event: Any) -> None:
        """A band is done, or crashed (called between two frames)"""
        data, job = event.data, self.job
        if data.kind == "load error":
            self.load_error = f"Your module could not start: {data.error}"
            if job is not None:
                job.error = self.load_error
            return
        if job is None or int(data.job) != self.job_id:  # a band of a picture started again since
            return
        if data.kind == "error":
            job.error = str(data.error)
            return
        row0, row1 = int(data.row0), int(data.row1)
        data.iterations.assign_to(job.iterations[row0:row1])
        data.lastAbsZ.assign_to(job.last_abs_z[row0:row1])
        if data.printed:
            job.printed_bands[row0] = str(data.printed)
        job.printed_lines += int(data.lines)
        job.end = max(job.end, int(data.end))
        job.waiting -= 1

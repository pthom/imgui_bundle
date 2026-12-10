"""Web Workers for python_speed.py, in a browser: C++ N threads and C++ tuned, on all the cores.

In a browser, Python has one thread. But the page can start Web Workers, one per core but one: each one runs
mandel_worker.js, which loads the same C++ compiled as a standalone WebAssembly module, and computes bands of rows.
The bands come back as messages, between two frames, and are copied into the picture's arrays.
"""
from pathlib import Path
from typing import Any

import numpy as np
from js import Blob, Function, Object, URL, Uint8Array, Worker, navigator  # type: ignore
from pyodide.ffi import create_proxy, to_js  # type: ignore

HERE = Path(__file__).parent
# The time in microseconds since 1970, as a string: Safari can corrupt a fractional number read from Python.
# The workers send theirs the same way (mandel_worker.js): their clock is the same.
NOW_US = Function.new("return String(Math.round((performance.timeOrigin + performance.now()) * 1000))")


def js_object(value: dict[str, Any]) -> Any:
    return to_js(value, dict_converter=Object.fromEntries)


def now_us() -> int:
    return int(NOW_US())


class Job:
    """The bands of a picture, computed by the workers: they land in the arrays as they come"""

    def __init__(self, bands: int, iterations: np.ndarray, last_abs_z: np.ndarray) -> None:
        self.total = self.waiting = bands
        self.iterations, self.last_abs_z = iterations, last_abs_z
        self.start = now_us()
        self.end = self.start  # when the last band was done, in the worker that did it

    def seconds(self) -> float:
        return (self.end - self.start) / 1_000_000


class WorkerPool:
    """One Web Worker per core but one (left to the page), started at once: each compiles the C++ module"""

    def __init__(self) -> None:
        self.size = max(1, int(navigator.hardwareConcurrency or 4) - 1)
        self.job: Job | None = None
        self.job_id = 0
        self.on_message = create_proxy(self.received)
        script = (HERE / "mandel_worker.js").read_text()
        script_url = URL.createObjectURL(Blob.new([script], js_object({"type": "text/javascript"})))
        wasm_bytes = (HERE / "mandel_kernel_standalone.wasm").read_bytes()
        wasm = Uint8Array.new(len(wasm_bytes))
        wasm.assign(wasm_bytes)
        self.workers = []
        for _ in range(self.size):
            worker = Worker.new(script_url)
            worker.onmessage = self.on_message
            worker.postMessage(js_object({"wasm": wasm}))
            self.workers.append(worker)

    def start(self, left: float, top: float, pixel_size: float, max_iter: int, bands: list[tuple[int, int]],
              iterations: np.ndarray, last_abs_z: np.ndarray, lanes: bool = False) -> Job:
        """Each worker gets one band out of `size`: the slow bands are shared.
        lanes: with the kernel that computes 4 or 8 pixels together (mandelbrot_lanes)"""
        self.job_id += 1
        self.job = Job(len(bands), iterations, last_abs_z)
        height, width = iterations.shape
        for k, worker in enumerate(self.workers):
            worker.postMessage(js_object({
                "job": self.job_id, "left": left, "top": top, "pixelSize": pixel_size, "width": width,
                "height": height, "maxIter": max_iter, "bands": [list(band) for band in bands[k::self.size]],
                "lanes": lanes}))
        return self.job

    def received(self, event: Any) -> None:
        """A band is done (called between two frames)"""
        data, job = event.data, self.job
        if job is None or data.job != self.job_id:  # a band of a picture started again since
            return
        row0, row1 = int(data.row0), int(data.row1)
        data.iterations.assign_to(job.iterations[row0:row1])
        data.lastAbsZ.assign_to(job.last_abs_z[row0:row1])
        job.end = max(job.end, int(data.end))
        job.waiting -= 1

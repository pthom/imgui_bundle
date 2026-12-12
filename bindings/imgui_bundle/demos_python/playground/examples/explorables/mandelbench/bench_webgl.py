"""The GPU for mandelbench.py, in a browser: the same loop in a WebGL2 fragment shader (bench_shader.py).

The GPU runs the shader once per pixel, on thousands of pixels at once, and writes the colors into a texture.
ImGui shows that texture as an image (imgui_bundle.webgl.register_texture): the picture never comes back to Python.
Its twin on the desktop: bench_opengl.py.

"Your turn" compiles a visitor's escape() beside the official one: it times it the same way, and reads its counts back.
"""
import time
from dataclasses import dataclass
from typing import Any

import numpy as np
from imgui_bundle import webgl
from js import Function, Uint8Array, document  # type: ignore

from bench_shader import ESCAPE_FUNCTION, VERTEX_SHADER, WEBGL_HEADER, fragment_shader


TILES = 8  # the timing draws up to TILES x TILES pictures side by side, into one large texture, then waits once
BATCH_SECONDS = 0.02  # and as many of them as last this long, where the texture has room: the wait is small beside
TIMING_MAX_BATCHES = 32  # and this many batches at most, whatever the clock says (a fast card needs about 16)
FENCE_MAX_PICTURES = 64 * 64  # a fenced batch: this many pictures at most (64 draw calls of 64)
FENCE_IN_FLIGHT = 3  # fenced batches queued at once: the GPU keeps working until the page's next frame
FENCE_MAX_BATCHES = 200  # and this many at most, whatever the clock says

# Watches a fence between the browser's tasks (WebGL updates a fence's status only there), and notes when it signals,
# in performance.now()'s milliseconds: {at: -1, failed: false} until then
WATCH_FENCE = Function.new("gl", "sync", """
    const record = {at: -1, failed: false};
    const poll = () => {
        const status = gl.clientWaitSync(sync, 0, 0);
        if (status === gl.ALREADY_SIGNALED || status === gl.CONDITION_SATISFIED) record.at = performance.now();
        else if (status === gl.WAIT_FAILED || gl.isContextLost()) record.failed = true;
        else setTimeout(poll, 0);
    };
    setTimeout(poll, 0);
    return record;""")


@dataclass
class Shaders:
    """An escape() function, compiled twice: the program that colors the pixels, and the one that writes their counts"""
    colors: Any
    counts: Any
    pictures: int = 1  # how many pictures its timing draws before it waits: it grows while they take too little


class GpuPicture:
    """A texture of width x height pixels, which the shader fills, and its ImGui id.

    The timing has a texture of its own, of TILES x TILES pictures. Waiting for the GPU costs about as much as one
    picture on a fast card: so the timing draws many pictures, each beside the others, and waits once."""

    def __init__(self, width: int, height: int, palette: list[tuple[float, tuple[int, int, int]]],
                 escape_radius: float, not_yet: tuple[int, int, int]) -> None:
        self.gl = document.getElementById("canvas").getContext("webgl2")  # the context ImGui draws with
        gl = self.gl
        self.width, self.height = width, height
        self.palette, self.escape_radius, self.not_yet = palette, escape_radius, not_yet
        self.texture_id, self.framebuffer = self.new_picture()  # the picture that ImGui shows
        self.tiles = min(TILES, int(gl.getParameter(gl.MAX_TEXTURE_SIZE)) // width)  # per side
        _, self.timing_framebuffer = self.new_target(self.tiles * width, self.tiles * height)
        self.counts_targets: dict[tuple[int, int], Any] = {}  # by size: the framebuffers of the counts read back
        self.vertex_array = gl.createVertexArray()  # empty: the shader needs no vertex data
        self.official = self.compile(ESCAPE_FUNCTION)
        self.pixel = Uint8Array.new(4)  # one pixel read back: it waits for the GPU to finish
        self.seconds = 0.0  # the time of one official picture, at the last draw_timed()

    def new_picture(self) -> tuple[Any, Any]:
        """A texture of a picture's size, in the color of a picture not computed yet: its ImGui id, and its
        framebuffer"""
        gl = self.gl
        texture, framebuffer = self.new_target(self.width, self.height)
        gl.bindFramebuffer(gl.FRAMEBUFFER, framebuffer)
        gl.clearColor(*(channel / 255 for channel in self.not_yet), 1.0)
        gl.clear(gl.COLOR_BUFFER_BIT)
        gl.bindFramebuffer(gl.FRAMEBUFFER, None)
        return webgl.register_texture(texture), framebuffer

    def new_target(self, width: int, height: int) -> tuple[Any, Any]:
        """A texture of this size, and the framebuffer that draws into it"""
        gl = self.gl
        texture = gl.createTexture()
        gl.bindTexture(gl.TEXTURE_2D, texture)
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, width, height, 0, gl.RGBA, gl.UNSIGNED_BYTE, None)
        for parameter in (gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER):
            gl.texParameteri(gl.TEXTURE_2D, parameter, gl.LINEAR)
        gl.bindTexture(gl.TEXTURE_2D, None)
        framebuffer = gl.createFramebuffer()
        gl.bindFramebuffer(gl.FRAMEBUFFER, framebuffer)
        gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, texture, 0)
        gl.bindFramebuffer(gl.FRAMEBUFFER, None)
        return texture, framebuffer

    def compile(self, escape_function: str) -> Shaders:
        """An escape() function's two programs. A shader that does not compile raises RuntimeError, with the
        compiler's log: its line numbers are escape_function's"""
        gl = self.gl
        programs = []
        for counts in (False, True):
            program = gl.createProgram()
            for kind, source in ((gl.VERTEX_SHADER, VERTEX_SHADER),
                                 (gl.FRAGMENT_SHADER, fragment_shader(escape_function, counts))):
                shader = gl.createShader(kind)
                gl.shaderSource(shader, WEBGL_HEADER + source)
                gl.compileShader(shader)
                if not gl.getShaderParameter(shader, gl.COMPILE_STATUS):
                    log = str(gl.getShaderInfoLog(shader))
                    gl.deleteShader(shader)
                    raise RuntimeError(log)
                gl.attachShader(program, shader)
                gl.deleteShader(shader)  # it goes with the program
            gl.linkProgram(program)
            if not gl.getProgramParameter(program, gl.LINK_STATUS):
                raise RuntimeError(str(gl.getProgramInfoLog(program)))
            gl.useProgram(program)
            gl.uniform1f(gl.getUniformLocation(program, "u_escape_radius"), self.escape_radius)
            if not counts:
                for i, (stop, rgb) in enumerate(self.palette):
                    gl.uniform1f(gl.getUniformLocation(program, f"u_stops[{i}]"), stop)
                    gl.uniform3f(gl.getUniformLocation(program, f"u_colors[{i}]"), *rgb)
            gl.useProgram(None)
            programs.append(program)
        return Shaders(*programs)

    def delete(self, shaders: Shaders) -> None:
        """The programs of an escape() that is no longer needed"""
        self.gl.deleteProgram(shaders.colors)
        self.gl.deleteProgram(shaders.counts)

    def is_lost(self) -> bool:
        """The browser took the GPU back: a shader ran too long, or the device needed its memory"""
        return bool(self.gl.isContextLost())

    def renderer(self) -> str:
        """What WebGL calls the GPU: its name, more or less wrapped (a browser may also hide it behind a family)"""
        gl = self.gl
        unmasked = gl.getExtension("WEBGL_debug_renderer_info")
        return str(gl.getParameter(unmasked.UNMASKED_RENDERER_WEBGL if unmasked else gl.RENDERER) or "")

    def draw(self, left: float, top: float, pixel_size: float, max_iter: int, shaders: Shaders | None = None,
             framebuffer: Any = None) -> None:
        """Computes the picture into a texture that ImGui shows (the official one's by default), and waits until the
        GPU is done"""
        self.draw_pictures(self.framebuffer if framebuffer is None else framebuffer, 1, 1, left, top, pixel_size,
                           max_iter, (shaders or self.official).colors)

    def draw_pictures(self, framebuffer: Any, tiles: int, pictures: int, left: float, top: float,
                      pixel_size: float, max_iter: int, program: Any, size: tuple[int, int] | None = None,
                      wait: bool = True) -> None:
        """Computes the same picture `pictures` times, side by side in the framebuffer's texture (`tiles` per row),
        then waits once until the GPU is done (unless wait is False: a fence waits). A picture's size: the
        benchmark's, unless given."""
        gl = self.gl
        width, height = size or (self.width, self.height)
        gl.bindFramebuffer(gl.FRAMEBUFFER, framebuffer)
        gl.disable(gl.SCISSOR_TEST)
        gl.disable(gl.BLEND)
        gl.viewport(0, 0, tiles * width, tiles * height)
        gl.useProgram(program)
        gl.uniform1f(gl.getUniformLocation(program, "u_left"), left)
        gl.uniform1f(gl.getUniformLocation(program, "u_top"), top)
        gl.uniform1f(gl.getUniformLocation(program, "u_pixel_size"), pixel_size)
        gl.uniform1i(gl.getUniformLocation(program, "u_max_iter"), max_iter)
        gl.uniform1i(gl.getUniformLocation(program, "u_tiles"), tiles)
        gl.uniform2f(gl.getUniformLocation(program, "u_picture_size"), width, height)
        gl.uniform2f(gl.getUniformLocation(program, "u_texture_size"), tiles * width, tiles * height)
        gl.bindVertexArray(self.vertex_array)
        gl.drawArraysInstanced(gl.TRIANGLES, 0, 6, pictures)  # a rectangle per picture: one call for them all
        # WebGL only queues the drawings. Reading a pixel back waits for them: the time then counts the computation
        if wait:
            gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, self.pixel)
        gl.bindVertexArray(None)
        gl.useProgram(None)
        gl.bindFramebuffer(gl.FRAMEBUFFER, None)

    def draw_timed(self, left: float, top: float, pixel_size: float, max_iter: int, min_seconds: float,
                   shaders: Shaders | None = None, framebuffer: Any = None) -> float:
        """Computes the picture again and again, for min_seconds at least, and returns the time of one: the whole
        time, divided by the pictures drawn (the official one's also goes to self.seconds). The whole time, not a
        batch's: a browser's clock may tick every millisecond only, and a fast card draws a full batch in a few of
        them. The pictures go by batches, with one wait per batch: a batch that lasts too little for its wait to be
        small makes the next one twice as large."""
        shaders = shaders or self.official
        self.draw(left, top, pixel_size, max_iter, shaders, framebuffer)  # the picture that the row shows
        start, drawn = time.perf_counter(), 0
        for _ in range(TIMING_MAX_BATCHES):  # a count too: a clock that reads wrong must not hold the GPU
            batch_start = time.perf_counter()
            self.draw_pictures(self.timing_framebuffer, self.tiles, shaders.pictures, left, top, pixel_size,
                               max_iter, shaders.colors)
            drawn += shaders.pictures
            now = time.perf_counter()
            if now - batch_start < BATCH_SECONDS:
                shaders.pictures = min(2 * shaders.pictures, self.tiles * self.tiles)
            if now - start >= min_seconds:
                break
        seconds = (now - start) / drawn
        if shaders is self.official:
            self.seconds = seconds
        return seconds

    def start_timing(self, left: float, top: float, pixel_size: float, max_iter: int, min_seconds: float,
                     shaders: Shaders | None = None, framebuffer: Any = None) -> "FencedTiming":
        """Starts timing the picture, as draw_timed() does, but waits with fences: on some GPUs (a Mali, in Brave),
        reading one pixel back does not wait for the whole batch. Call advance() at each frame until it is done."""
        shaders = shaders or self.official
        self.draw(left, top, pixel_size, max_iter, shaders, framebuffer)  # the picture that the row shows
        return FencedTiming(self, shaders, (left, top, pixel_size, max_iter), min_seconds)

    def read_back(self, shaders: Shaders, left: float, top: float, pixel_size: float, max_iter: int, width: int,
                  height: int) -> tuple[np.ndarray, np.ndarray]:
        """Each pixel's count, as escape() gives it, and |z| then, for a picture of this size: two arrays, their first
        row the top"""
        gl = self.gl
        if (width, height) not in self.counts_targets:
            self.counts_targets[(width, height)] = self.new_target(width, height)[1]
        framebuffer = self.counts_targets[(width, height)]
        self.draw_pictures(framebuffer, 1, 1, left, top, pixel_size, max_iter, shaders.counts, (width, height))
        data = Uint8Array.new(width * height * 4)
        gl.bindFramebuffer(gl.FRAMEBUFFER, framebuffer)
        gl.readPixels(0, 0, width, height, gl.RGBA, gl.UNSIGNED_BYTE, data)
        gl.bindFramebuffer(gl.FRAMEBUFFER, None)
        rgba = np.frombuffer(data.to_py(), np.uint8).reshape(height, width, 4).astype(np.int32)
        log_z = (rgba[:, :, 2] + 256 * rgba[:, :, 3]) / 65535 * 16
        return rgba[:, :, 0] + 256 * rgba[:, :, 1], np.exp2(log_z).astype(np.float32)


class FencedTiming:
    """The time of one picture, with fences: batches of pictures, each followed by a fence that WATCH_FENCE stamps when
    the GPU is done. FENCE_IN_FLIGHT batches stay queued, so the GPU never waits for the page. The time runs from a
    batch's end to the last one's: the GPU's work only. A batch shorter than BATCH_SECONDS doubles the next ones, and
    the time starts again."""

    def __init__(self, gpu: GpuPicture, shaders: Shaders, picture: tuple[float, float, float, int],
                 min_seconds: float) -> None:
        self.gpu, self.shaders, self.picture, self.min_seconds = gpu, shaders, picture, min_seconds
        self.queued: list[tuple[Any, Any, int]] = []  # the batches sent: their fence's record, the fence, the pictures
        self.start_ms: float | None = None  # the end of the batch the time starts from
        self.last_ms = 0.0  # the end of the last batch done
        self.timed = 0  # the pictures since start_ms
        self.batches = 0
        self.seconds = 0.0  # the time of one picture, once done
        self.done = False
        for _ in range(FENCE_IN_FLIGHT):
            self.send()

    def send(self) -> None:
        gpu, gl, pictures = self.gpu, self.gpu.gl, self.shaders.pictures
        left, top, pixel_size, max_iter = self.picture
        per_draw = gpu.tiles * gpu.tiles
        for first in range(0, pictures, per_draw):
            gpu.draw_pictures(gpu.timing_framebuffer, gpu.tiles, min(per_draw, pictures - first), left, top,
                              pixel_size, max_iter, self.shaders.colors, wait=False)
        fence = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0)
        gl.flush()
        self.queued.append((WATCH_FENCE(gl, fence), fence, pictures))

    def advance(self) -> bool:
        """The batches done since the last call: True once the time is known (in self.seconds, and the official
        shader's in gpu.seconds)"""
        while not self.done and self.queued and (self.queued[0][0].at >= 0 or self.queued[0][0].failed):
            record, fence, pictures = self.queued.pop(0)
            self.gpu.gl.deleteSync(fence)
            self.batches += 1
            if record.failed:  # the GPU was lost: no time
                self.finish(float("inf"))
                break
            end = float(record.at)
            too_short = self.start_ms is not None and (end - self.last_ms) / 1000 < BATCH_SECONDS
            if self.start_ms is None or (too_short and self.shaders.pictures < FENCE_MAX_PICTURES):
                if too_short:
                    self.shaders.pictures = min(2 * self.shaders.pictures, FENCE_MAX_PICTURES)
                self.start_ms, self.timed = end, 0  # the time starts again, from this batch's end
            else:
                self.timed += pictures
            self.last_ms = end
            enough = self.timed and (end - self.start_ms) / 1000 >= self.min_seconds
            if enough or self.batches >= FENCE_MAX_BATCHES:
                self.finish((end - self.start_ms) / 1000 / self.timed if self.timed else float("inf"))
                break
            self.send()
        return self.done

    def finish(self, seconds: float) -> None:
        for _, fence, _ in self.queued:
            self.gpu.gl.deleteSync(fence)
        self.queued.clear()
        self.seconds, self.done = seconds, True
        if self.shaders is self.gpu.official:
            self.gpu.seconds = seconds

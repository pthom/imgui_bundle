"""The GPU for mandelbench.py, on the desktop: the same loop in an OpenGL fragment shader (bench_shader.py).

The GPU runs the shader once per pixel, on thousands of pixels at once, and writes the colors into a texture.
ImGui shows that texture as an image: the picture never comes back to Python.
Its twin in a browser: bench_webgl.py.

"Your turn" compiles a visitor's escape() beside the official one: it times it the same way, and reads its counts back.

It needs PyOpenGL (pip install PyOpenGL), and an app that draws with OpenGL: the default of Dear ImGui Bundle.
"""
import os
import time
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Iterator

import numpy as np

# Under Wayland, PyOpenGL would talk to Wayland while the app's window is an X11 one (as demo_custom_background.py)
if os.getenv("XDG_SESSION_TYPE") == "wayland" and not os.getenv("PYOPENGL_PLATFORM"):
    os.environ["PYOPENGL_PLATFORM"] = "x11"

import OpenGL.GL as GL  # noqa: E402

from bench_shader import ESCAPE_FUNCTION, OPENGL_HEADER, VERTEX_SHADER, fragment_shader  # noqa: E402


TILES = 8  # the timing draws up to TILES x TILES pictures side by side, into one large texture, then waits once
BATCH_SECONDS = 0.02  # and as many of them as last this long, where the texture has room: the wait is small beside
TIMING_MAX_BATCHES = 32  # and this many batches at most, whatever the clock says (a fast card needs about 16)


@dataclass
class Shaders:
    """An escape() function, compiled twice: the program that colors the pixels, and the one that writes their counts"""
    colors: int
    counts: int
    pictures: int = 1  # how many pictures its timing draws before it waits: it grows while they take too little


class GpuPicture:
    """A texture of width x height pixels, which the shader fills, and its ImGui id. To make inside a frame: the
    app's OpenGL context exists only once the app runs.

    The timing has a texture of its own, of TILES x TILES pictures. Waiting for the GPU costs about as much as one
    picture on a fast card: so the timing draws many pictures, each beside the others, and waits once."""

    def __init__(self, width: int, height: int, palette: list[tuple[float, tuple[int, int, int]]],
                 escape_radius: float, not_yet: tuple[int, int, int]) -> None:
        self.width, self.height = width, height
        self.palette, self.escape_radius, self.not_yet = palette, escape_radius, not_yet
        self.texture_id, self.framebuffer = self.new_picture()  # the picture that ImGui shows
        self.tiles = min(TILES, int(GL.glGetIntegerv(GL.GL_MAX_TEXTURE_SIZE)) // width)  # per side
        _, self.timing_framebuffer = self.new_target(self.tiles * width, self.tiles * height)
        self.counts_targets: dict[tuple[int, int], int] = {}  # by size: the framebuffers of the counts read back
        self.vertex_array = GL.glGenVertexArrays(1)  # empty: the shader needs no vertex data
        self.official = self.compile(ESCAPE_FUNCTION)
        self.seconds = 0.0  # the time of one official picture, at the last draw_timed()

    def new_picture(self) -> tuple[int, int]:
        """A texture of a picture's size, in the color of a picture not computed yet: its ImGui id (with OpenGL,
        OpenGL's own number), and its framebuffer"""
        texture, framebuffer = self.new_target(self.width, self.height)
        with self.into(framebuffer, self.width, self.height):
            red, green, blue = (channel / 255 for channel in self.not_yet)
            GL.glClearColor(red, green, blue, 1.0)
            GL.glClear(GL.GL_COLOR_BUFFER_BIT)
        return texture, framebuffer

    def new_target(self, width: int, height: int) -> tuple[int, int]:
        """A texture of this size, and the framebuffer that draws into it"""
        texture = GL.glGenTextures(1)
        GL.glBindTexture(GL.GL_TEXTURE_2D, texture)
        GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_RGBA, width, height, 0, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE, None)
        for parameter in (GL.GL_TEXTURE_MIN_FILTER, GL.GL_TEXTURE_MAG_FILTER):
            GL.glTexParameteri(GL.GL_TEXTURE_2D, parameter, GL.GL_LINEAR)
        GL.glBindTexture(GL.GL_TEXTURE_2D, 0)
        framebuffer = GL.glGenFramebuffers(1)
        with self.into(framebuffer, width, height):
            GL.glFramebufferTexture2D(GL.GL_FRAMEBUFFER, GL.GL_COLOR_ATTACHMENT0, GL.GL_TEXTURE_2D, texture, 0)
        return int(texture), int(framebuffer)

    def compile(self, escape_function: str) -> Shaders:
        """An escape() function's two programs. A shader that does not compile raises RuntimeError, with the
        compiler's log: its line numbers are escape_function's"""
        programs = []
        for counts in (False, True):
            program = GL.glCreateProgram()
            for kind, source in ((GL.GL_VERTEX_SHADER, VERTEX_SHADER),
                                 (GL.GL_FRAGMENT_SHADER, fragment_shader(escape_function, counts))):
                shader = GL.glCreateShader(kind)
                GL.glShaderSource(shader, OPENGL_HEADER + source)
                GL.glCompileShader(shader)
                if not GL.glGetShaderiv(shader, GL.GL_COMPILE_STATUS):
                    log = GL.glGetShaderInfoLog(shader).decode()
                    GL.glDeleteShader(shader)
                    raise RuntimeError(log)
                GL.glAttachShader(program, shader)
                GL.glDeleteShader(shader)  # it goes with the program
            GL.glLinkProgram(program)
            if not GL.glGetProgramiv(program, GL.GL_LINK_STATUS):
                raise RuntimeError(GL.glGetProgramInfoLog(program).decode())
            GL.glUseProgram(program)
            GL.glUniform1f(self.uniform(program, "u_escape_radius"), self.escape_radius)
            if not counts:
                for i, (stop, rgb) in enumerate(self.palette):
                    GL.glUniform1f(self.uniform(program, f"u_stops[{i}]"), stop)
                    GL.glUniform3f(self.uniform(program, f"u_colors[{i}]"), *rgb)
            GL.glUseProgram(0)
            programs.append(int(program))
        return Shaders(*programs)

    def delete(self, shaders: Shaders) -> None:
        """The programs of an escape() that is no longer needed"""
        GL.glDeleteProgram(shaders.colors)
        GL.glDeleteProgram(shaders.counts)

    @contextmanager
    def into(self, framebuffer: int, width: int, height: int) -> Iterator[None]:
        """Meanwhile, OpenGL draws into this framebuffer's texture, of this size. Then the app gets its own target
        back, and its viewport."""
        app_framebuffer, app_viewport = GL.glGetIntegerv(GL.GL_FRAMEBUFFER_BINDING), GL.glGetIntegerv(GL.GL_VIEWPORT)
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, framebuffer)
        GL.glViewport(0, 0, width, height)
        try:
            yield
        finally:
            GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, int(app_framebuffer))
            GL.glViewport(*(int(v) for v in app_viewport))

    def is_lost(self) -> bool:
        """The GPU was taken back (a browser does): never on the desktop"""
        return False

    @staticmethod
    def uniform(program: int, name: str) -> int:
        return int(GL.glGetUniformLocation(program, name))

    def renderer(self) -> str:
        """What OpenGL calls the GPU: its name"""
        return str(GL.glGetString(GL.GL_RENDERER).decode())

    def draw(self, left: float, top: float, pixel_size: float, max_iter: int, shaders: Shaders | None = None,
             framebuffer: int | None = None) -> None:
        """Computes the picture into a texture that ImGui shows (the official one's by default), and waits until the
        GPU is done"""
        self.draw_pictures(self.framebuffer if framebuffer is None else framebuffer, 1, 1, left, top, pixel_size,
                           max_iter, (shaders or self.official).colors)

    def draw_pictures(self, framebuffer: int, tiles: int, pictures: int, left: float, top: float,
                      pixel_size: float, max_iter: int, program: int, size: tuple[int, int] | None = None) -> None:
        """Computes the same picture `pictures` times, side by side in the framebuffer's texture (`tiles` per row),
        then waits once until the GPU is done. A picture's size: the benchmark's, unless given."""
        width, height = size or (self.width, self.height)
        with self.into(framebuffer, tiles * width, tiles * height):
            GL.glDisable(GL.GL_SCISSOR_TEST)
            GL.glDisable(GL.GL_BLEND)
            GL.glUseProgram(program)
            GL.glUniform1f(self.uniform(program, "u_left"), left)
            GL.glUniform1f(self.uniform(program, "u_top"), top)
            GL.glUniform1f(self.uniform(program, "u_pixel_size"), pixel_size)
            GL.glUniform1i(self.uniform(program, "u_max_iter"), max_iter)
            GL.glUniform1i(self.uniform(program, "u_tiles"), tiles)
            GL.glUniform2f(self.uniform(program, "u_picture_size"), width, height)
            GL.glUniform2f(self.uniform(program, "u_texture_size"), tiles * width, tiles * height)
            GL.glBindVertexArray(self.vertex_array)
            GL.glDrawArraysInstanced(GL.GL_TRIANGLES, 0, 6, pictures)  # a rectangle per picture: one call for all
            # OpenGL only queues the drawings. Reading a pixel back waits for them: the time then counts the
            # computation
            GL.glReadPixels(0, 0, 1, 1, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE)
            GL.glBindVertexArray(0)
            GL.glUseProgram(0)

    def draw_timed(self, left: float, top: float, pixel_size: float, max_iter: int, min_seconds: float,
                   shaders: Shaders | None = None, framebuffer: int | None = None) -> float:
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
                     shaders: Shaders | None = None, framebuffer: int | None = None) -> "DoneTiming":
        """As bench_webgl.py's: here the timing is done at once, by draw_timed()"""
        return DoneTiming(self.draw_timed(left, top, pixel_size, max_iter, min_seconds, shaders, framebuffer))

    def read_back(self, shaders: Shaders, left: float, top: float, pixel_size: float, max_iter: int, width: int,
                  height: int) -> tuple[np.ndarray, np.ndarray]:
        """Each pixel's count, as escape() gives it, and |z| then, for a picture of this size: two arrays, their first
        row the top"""
        if (width, height) not in self.counts_targets:
            self.counts_targets[(width, height)] = self.new_target(width, height)[1]
        framebuffer = self.counts_targets[(width, height)]
        self.draw_pictures(framebuffer, 1, 1, left, top, pixel_size, max_iter, shaders.counts, (width, height))
        with self.into(framebuffer, width, height):
            GL.glPixelStorei(GL.GL_PACK_ALIGNMENT, 1)
            data = GL.glReadPixels(0, 0, width, height, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE)
        rgba = np.frombuffer(bytes(data), np.uint8).reshape(height, width, 4).astype(np.int32)
        log_z = (rgba[:, :, 2] + 256 * rgba[:, :, 3]) / 65535 * 16
        return rgba[:, :, 0] + 256 * rgba[:, :, 1], np.exp2(log_z).astype(np.float32)


@dataclass
class DoneTiming:
    """A timing already done: OpenGL can wait for the GPU in the middle of a frame"""
    seconds: float

    def advance(self) -> bool:
        return True

"""The GPU for mandeltour.py, on the desktop: the same shader as in a browser (tour_shader.py), through
OpenGL, in the app's own context.

The shader computes each pixel's count and its color, into a texture that ImGui shows.
A small picture of counts (the probe), read back at each frame, tells where the palette starts.
Its twin in a browser: tour_webgl.py.

It needs PyOpenGL (pip install PyOpenGL), and an app that draws with OpenGL: the default of Dear ImGui Bundle.
"""
import os
from contextlib import contextmanager
from typing import Iterator

import numpy as np

# Under Wayland, PyOpenGL would talk to Wayland while the app's window is an X11 one (as speed_opengl.py)
if os.getenv("XDG_SESSION_TYPE") == "wayland" and not os.getenv("PYOPENGL_PLATFORM"):
    os.environ["PYOPENGL_PLATFORM"] = "x11"

import OpenGL.GL as GL  # noqa: E402

from tour_shader import (DESKTOP_MAX_ITER, FRAGMENT_SHADER, MAX_STOPS, NEVER, OPENGL_HEADER, REF_WIDTH,  # noqa: E402
                           VERTEX_SHADER)


@contextmanager
def into(framebuffer: int, width: int, height: int) -> Iterator[None]:
    """Meanwhile, OpenGL draws into this framebuffer. Then the app gets its own target back, and its viewport."""
    app_framebuffer, app_viewport = GL.glGetIntegerv(GL.GL_FRAMEBUFFER_BINDING), GL.glGetIntegerv(GL.GL_VIEWPORT)
    GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, framebuffer)
    GL.glViewport(0, 0, width, height)
    try:
        yield
    finally:
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, int(app_framebuffer))
        GL.glViewport(*(int(v) for v in app_viewport))


class Target:
    """A texture, and the framebuffer that draws into it"""

    def __init__(self) -> None:
        self.width = self.height = 0
        self.texture = int(GL.glGenTextures(1))
        self.framebuffer = int(GL.glGenFramebuffers(1))

    def resize(self, width: int, height: int) -> None:
        if (width, height) == (self.width, self.height):
            return
        self.width, self.height = width, height
        GL.glBindTexture(GL.GL_TEXTURE_2D, self.texture)
        GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_RGBA, width, height, 0, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE, None)
        for parameter in (GL.GL_TEXTURE_MIN_FILTER, GL.GL_TEXTURE_MAG_FILTER):
            GL.glTexParameteri(GL.GL_TEXTURE_2D, parameter, GL.GL_LINEAR)
        GL.glBindTexture(GL.GL_TEXTURE_2D, 0)
        with into(self.framebuffer, width, height):
            GL.glFramebufferTexture2D(GL.GL_FRAMEBUFFER, GL.GL_COLOR_ATTACHMENT0, GL.GL_TEXTURE_2D, self.texture, 0)


class GpuPicture:
    """The picture's texture and its ImGui id, the probe, and the reference orbit. To make inside a frame: on the
    desktop, the app's OpenGL context exists only once the app runs."""

    def __init__(self) -> None:
        self.picture, self.probe = Target(), Target()
        self.small = Target()  # a small picture to read back: a tour's, in the tours' list
        self.texture_id = self.picture.texture  # with OpenGL, ImGui names a texture by OpenGL's own number
        self.vertex_array = GL.glGenVertexArrays(1)
        self.program = GL.glCreateProgram()
        for kind, source in ((GL.GL_VERTEX_SHADER, VERTEX_SHADER), (GL.GL_FRAGMENT_SHADER, FRAGMENT_SHADER)):
            shader = GL.glCreateShader(kind)
            GL.glShaderSource(shader, OPENGL_HEADER + source)
            GL.glCompileShader(shader)
            if not GL.glGetShaderiv(shader, GL.GL_COMPILE_STATUS):
                raise RuntimeError(GL.glGetShaderInfoLog(shader).decode())
            GL.glAttachShader(self.program, shader)
        GL.glLinkProgram(self.program)
        if not GL.glGetProgramiv(self.program, GL.GL_LINK_STATUS):
            raise RuntimeError(GL.glGetProgramInfoLog(self.program).decode())
        self.locations: dict[str, int] = {}  # the uniforms, by name
        self.ref_texture = int(GL.glGenTextures(1))
        self.ref_count = 0
        self.set_reference(np.zeros((1, 2)))  # a texture the shader can sample: macOS warns of an empty one
        self.max_iter = DESKTOP_MAX_ITER  # the GPU draws up to these iterations
        self.touch = False  # a phone or a tablet: a weaker GPU, which moves fewer pixels a frame

    def device_text(self) -> str:
        """The device, as OpenGL sees it: for a debug"""
        return f"renderer={GL.glGetString(GL.GL_RENDERER).decode()} gpu_max_iter={self.max_iter}"

    def uniform(self, name: str) -> int:
        if name not in self.locations:
            self.locations[name] = int(GL.glGetUniformLocation(self.program, name))
        return self.locations[name]

    def set_reference(self, orbit: np.ndarray) -> None:
        """The reference orbit Z(0), Z(1)... as a float32 texture"""
        self.ref_count = len(orbit)
        data = np.zeros((-(-len(orbit) // REF_WIDTH) * REF_WIDTH, 2), np.float32)
        data[:len(orbit)] = orbit
        GL.glBindTexture(GL.GL_TEXTURE_2D, self.ref_texture)
        GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_RG32F, REF_WIDTH, len(data) // REF_WIDTH, 0, GL.GL_RG, GL.GL_FLOAT,
                        data)  # type: ignore[arg-type]  # numpy types an array as a Buffer from Python 3.12 only
        for parameter in (GL.GL_TEXTURE_MIN_FILTER, GL.GL_TEXTURE_MAG_FILTER):
            GL.glTexParameteri(GL.GL_TEXTURE_2D, parameter, GL.GL_NEAREST)
        GL.glBindTexture(GL.GL_TEXTURE_2D, 0)

    def draw(self, target: Target, width: int, height: int, center: tuple[float, float], pixel: float,
             max_iter: int, perturbation: bool, lowest: float = 0.0,
             palette: list[tuple[float, tuple[int, int, int]]] | None = None) -> None:
        """Queues the computation of a view into a target: a picture with a palette, or the probe's counts
        (no palette). With perturbation, the center is the view's, from the reference point."""
        target.resize(width, height)
        with into(target.framebuffer, width, height):
            GL.glDisable(GL.GL_SCISSOR_TEST)
            GL.glDisable(GL.GL_BLEND)
            GL.glUseProgram(self.program)
            GL.glUniform2f(self.uniform("u_center"), *center)
            GL.glUniform2f(self.uniform("u_size"), width, height)
            GL.glUniform1f(self.uniform("u_pixel"), pixel)
            GL.glUniform1i(self.uniform("u_max_iter"), max_iter)
            GL.glUniform1i(self.uniform("u_perturbation"), perturbation)
            GL.glActiveTexture(GL.GL_TEXTURE0)
            GL.glBindTexture(GL.GL_TEXTURE_2D, self.ref_texture)
            GL.glUniform1i(self.uniform("u_ref"), 0)
            GL.glUniform1i(self.uniform("u_ref_count"), self.ref_count)
            GL.glUniform1i(self.uniform("u_counts"), palette is None)
            GL.glUniform1f(self.uniform("u_lowest"), lowest)
            for i, (stop, rgb) in enumerate((palette or [])[:MAX_STOPS]):
                GL.glUniform1f(self.uniform(f"u_stops[{i}]"), stop)
                GL.glUniform3f(self.uniform(f"u_colors[{i}]"), *rgb)
            GL.glUniform1i(self.uniform("u_stop_count"), len(palette or []))
            GL.glBindVertexArray(self.vertex_array)
            GL.glDrawArrays(GL.GL_TRIANGLES, 0, 3)
            GL.glBindVertexArray(0)
            GL.glBindTexture(GL.GL_TEXTURE_2D, 0)
            GL.glUseProgram(0)

    def small_picture(self, width: int, height: int, center: tuple[float, float], pixel: float, max_iter: int,
                      perturbation: bool, lowest: float,
                      palette: list[tuple[float, tuple[int, int, int]]]) -> np.ndarray:
        """A small picture of a view, with a palette, read back (it waits for the GPU): RGB, its top row first"""
        self.draw(self.small, width, height, center, pixel, max_iter, perturbation, lowest, palette)
        with into(self.small.framebuffer, width, height):
            data = GL.glReadPixels(0, 0, width, height, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE)
        return np.frombuffer(data, np.uint8).reshape(height, width, 4)[:, :, :3].copy()

    def probe_counts(self, width: int, height: int, center: tuple[float, float], pixel: float, max_iter: int,
                     perturbation: bool) -> np.ndarray:
        """The smooth counts of a small picture of the view, read back (it waits for the GPU): NaN where a pixel
        never escaped"""
        self.draw(self.probe, width, height, center, pixel, max_iter, perturbation)
        with into(self.probe.framebuffer, width, height):
            data = GL.glReadPixels(0, 0, width, height, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE)
        rgba = np.frombuffer(data, np.uint8).reshape(-1, 4).astype(np.int64)
        value = rgba[:, 0] * 65536 + rgba[:, 1] * 256 + rgba[:, 2]
        return np.where(value == NEVER, np.nan, value / 64.0)

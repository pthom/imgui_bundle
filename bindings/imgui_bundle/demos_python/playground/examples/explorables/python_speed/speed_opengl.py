"""The GPU for python_speed.py, on the desktop: the same loop in an OpenGL fragment shader (speed_shader.py).

The GPU runs the shader once per pixel, on thousands of pixels at once, and writes the colors into a texture.
ImGui shows that texture as an image: the picture never comes back to Python.
Its twin in a browser: speed_webgl.py.

It needs PyOpenGL (pip install PyOpenGL), and an app that draws with OpenGL: the default of Dear ImGui Bundle.
"""
import os
import time
from contextlib import contextmanager
from typing import Iterator

# Under Wayland, PyOpenGL would talk to Wayland while the app's window is an X11 one (as demo_custom_background.py)
if os.getenv("XDG_SESSION_TYPE") == "wayland" and not os.getenv("PYOPENGL_PLATFORM"):
    os.environ["PYOPENGL_PLATFORM"] = "x11"

import OpenGL.GL as GL  # noqa: E402

from speed_shader import FRAGMENT_SHADER, OPENGL_HEADER, VERTEX_SHADER  # noqa: E402


class GpuPicture:
    """A texture of width x height pixels, which the shader fills, and its ImGui id. To make inside a frame: the
    app's OpenGL context exists only once the app runs."""

    def __init__(self, width: int, height: int, palette: list[tuple[float, tuple[int, int, int]]],
                 escape_radius: float, not_yet: tuple[int, int, int]) -> None:
        self.width, self.height = width, height
        self.texture = GL.glGenTextures(1)
        GL.glBindTexture(GL.GL_TEXTURE_2D, self.texture)
        GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_RGBA, width, height, 0, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE, None)
        for parameter in (GL.GL_TEXTURE_MIN_FILTER, GL.GL_TEXTURE_MAG_FILTER):
            GL.glTexParameteri(GL.GL_TEXTURE_2D, parameter, GL.GL_LINEAR)
        GL.glBindTexture(GL.GL_TEXTURE_2D, 0)
        self.texture_id = int(self.texture)  # with OpenGL, ImGui names a texture by OpenGL's own number
        self.framebuffer = GL.glGenFramebuffers(1)  # draws into the texture
        with self.into_texture():
            GL.glFramebufferTexture2D(GL.GL_FRAMEBUFFER, GL.GL_COLOR_ATTACHMENT0, GL.GL_TEXTURE_2D, self.texture, 0)
            GL.glClearColor(*(channel / 255 for channel in not_yet), 1.0)  # the color of a picture not computed yet
            GL.glClear(GL.GL_COLOR_BUFFER_BIT)
        self.vertex_array = GL.glGenVertexArrays(1)  # empty: the shader needs no vertex data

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
        GL.glUseProgram(self.program)
        GL.glUniform1f(self.uniform("u_escape_radius"), escape_radius)
        for i, (stop, rgb) in enumerate(palette):
            GL.glUniform1f(self.uniform(f"u_stops[{i}]"), stop)
            GL.glUniform3f(self.uniform(f"u_colors[{i}]"), *rgb)
        GL.glUseProgram(0)
        self.seconds = 0.0  # the time of one picture, at the last draw_timed()

    @contextmanager
    def into_texture(self) -> Iterator[None]:
        """Meanwhile, OpenGL draws into the texture. Then the app gets its own target back, and its viewport."""
        app_framebuffer, app_viewport = GL.glGetIntegerv(GL.GL_FRAMEBUFFER_BINDING), GL.glGetIntegerv(GL.GL_VIEWPORT)
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, self.framebuffer)
        GL.glViewport(0, 0, self.width, self.height)
        try:
            yield
        finally:
            GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, int(app_framebuffer))
            GL.glViewport(*(int(v) for v in app_viewport))

    def uniform(self, name: str) -> int:
        return int(GL.glGetUniformLocation(self.program, name))

    def renderer(self) -> str:
        """What OpenGL calls the GPU: its name"""
        return str(GL.glGetString(GL.GL_RENDERER).decode())

    def draw(self, left: float, top: float, pixel_size: float, max_iter: int) -> None:
        """Computes the picture into the texture, and waits until the GPU is done"""
        with self.into_texture():
            GL.glDisable(GL.GL_SCISSOR_TEST)
            GL.glDisable(GL.GL_BLEND)
            GL.glUseProgram(self.program)
            GL.glUniform1f(self.uniform("u_left"), left)
            GL.glUniform1f(self.uniform("u_top"), top)
            GL.glUniform1f(self.uniform("u_pixel_size"), pixel_size)
            GL.glUniform1i(self.uniform("u_max_iter"), max_iter)
            GL.glBindVertexArray(self.vertex_array)
            GL.glDrawArrays(GL.GL_TRIANGLES, 0, 3)
            # OpenGL only queues the drawing. Reading a pixel back waits for it: the time then counts the computation
            GL.glReadPixels(0, 0, 1, 1, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE)
            GL.glBindVertexArray(0)
            GL.glUseProgram(0)

    def draw_timed(self, left: float, top: float, pixel_size: float, max_iter: int, min_seconds: float) -> None:
        """Computes the picture again and again, for min_seconds at least, and keeps the time of one in
        self.seconds. One picture can take less than a millisecond."""
        start, count = time.perf_counter(), 0
        while time.perf_counter() - start < min_seconds:
            self.draw(left, top, pixel_size, max_iter)
            count += 1
        self.seconds = (time.perf_counter() - start) / count

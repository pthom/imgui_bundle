"""The GPU for python_speed.py, in a browser: the same loop in a WebGL2 fragment shader (speed_shader.py).

The GPU runs the shader once per pixel, on thousands of pixels at once, and writes the colors into a texture.
ImGui shows that texture as an image (imgui_bundle.webgl.register_texture): the picture never comes back to Python.
Its twin on the desktop: speed_opengl.py.
"""
import time

from imgui_bundle import webgl
from js import Uint8Array, document  # type: ignore

from speed_shader import FRAGMENT_SHADER, VERTEX_SHADER, WEBGL_HEADER


TILES = 8  # the timing draws up to TILES x TILES pictures side by side, into one large texture, then waits once
BATCH_SECONDS = 0.02  # and as many of them as last this long, where the texture has room: the wait is small beside
TIMING_MAX_BATCHES = 32  # and this many batches at most, whatever the clock says (a fast card needs about 16)


class GpuPicture:
    """A texture of width x height pixels, which the shader fills, and its ImGui id.

    The timing has a texture of its own, of TILES x TILES pictures. Waiting for the GPU costs about as much as one
    picture on a fast card: so the timing draws many pictures, each beside the others, and waits once."""

    def __init__(self, width: int, height: int, palette: list[tuple[float, tuple[int, int, int]]],
                 escape_radius: float, not_yet: tuple[int, int, int]) -> None:
        gl = self.gl = document.getElementById("canvas").getContext("webgl2")  # the context ImGui draws with
        self.width, self.height = width, height
        self.texture, self.framebuffer = self.new_target(width, height)  # the picture that ImGui shows
        self.texture_id = webgl.register_texture(self.texture)
        gl.bindFramebuffer(gl.FRAMEBUFFER, self.framebuffer)
        gl.clearColor(*(channel / 255 for channel in not_yet), 1.0)  # the color of a picture not computed yet
        gl.clear(gl.COLOR_BUFFER_BIT)
        gl.bindFramebuffer(gl.FRAMEBUFFER, None)
        self.tiles = min(TILES, int(gl.getParameter(gl.MAX_TEXTURE_SIZE)) // width)  # per side
        _, self.timing_framebuffer = self.new_target(self.tiles * width, self.tiles * height)
        self.pictures = 1  # how many pictures the timing draws before it waits: it grows while they take too little
        self.vertex_array = gl.createVertexArray()  # empty: the shader needs no vertex data

        self.program = gl.createProgram()
        for kind, source in ((gl.VERTEX_SHADER, VERTEX_SHADER), (gl.FRAGMENT_SHADER, FRAGMENT_SHADER)):
            shader = gl.createShader(kind)
            gl.shaderSource(shader, WEBGL_HEADER + source)
            gl.compileShader(shader)
            if not gl.getShaderParameter(shader, gl.COMPILE_STATUS):
                raise RuntimeError(gl.getShaderInfoLog(shader))
            gl.attachShader(self.program, shader)
        gl.linkProgram(self.program)
        if not gl.getProgramParameter(self.program, gl.LINK_STATUS):
            raise RuntimeError(gl.getProgramInfoLog(self.program))
        gl.useProgram(self.program)
        gl.uniform1f(self.uniform("u_escape_radius"), escape_radius)
        gl.uniform2f(self.uniform("u_picture_size"), width, height)
        for i, (stop, rgb) in enumerate(palette):
            gl.uniform1f(self.uniform(f"u_stops[{i}]"), stop)
            gl.uniform3f(self.uniform(f"u_colors[{i}]"), *rgb)
        gl.useProgram(None)
        self.pixel = Uint8Array.new(4)  # one pixel read back: it waits for the GPU to finish
        self.seconds = 0.0  # the time of one picture, at the last draw_timed()

    def new_target(self, width: int, height: int) -> tuple[object, object]:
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

    def uniform(self, name: str) -> object:
        return self.gl.getUniformLocation(self.program, name)

    def renderer(self) -> str:
        """What WebGL calls the GPU: its name, more or less wrapped (a browser may also hide it behind a family)"""
        gl = self.gl
        unmasked = gl.getExtension("WEBGL_debug_renderer_info")
        return str(gl.getParameter(unmasked.UNMASKED_RENDERER_WEBGL if unmasked else gl.RENDERER) or "")

    def draw(self, left: float, top: float, pixel_size: float, max_iter: int) -> None:
        """Computes the picture into the texture that ImGui shows, and waits until the GPU is done"""
        self.draw_pictures(self.framebuffer, 1, 1, left, top, pixel_size, max_iter)

    def draw_pictures(self, framebuffer: object, tiles: int, pictures: int, left: float, top: float,
                      pixel_size: float, max_iter: int) -> None:
        """Computes the same picture `pictures` times, side by side in the framebuffer's texture (`tiles` per row),
        then waits once until the GPU is done"""
        gl = self.gl
        gl.bindFramebuffer(gl.FRAMEBUFFER, framebuffer)
        gl.disable(gl.SCISSOR_TEST)
        gl.disable(gl.BLEND)
        gl.viewport(0, 0, tiles * self.width, tiles * self.height)
        gl.useProgram(self.program)
        gl.uniform1f(self.uniform("u_left"), left)
        gl.uniform1f(self.uniform("u_top"), top)
        gl.uniform1f(self.uniform("u_pixel_size"), pixel_size)
        gl.uniform1i(self.uniform("u_max_iter"), max_iter)
        gl.uniform1i(self.uniform("u_tiles"), tiles)
        gl.uniform2f(self.uniform("u_texture_size"), tiles * self.width, tiles * self.height)
        gl.bindVertexArray(self.vertex_array)
        gl.drawArraysInstanced(gl.TRIANGLES, 0, 6, pictures)  # a rectangle per picture: one call for them all
        # WebGL only queues the drawings. Reading a pixel back waits for them: the time then counts the computation
        gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, self.pixel)
        gl.bindVertexArray(None)
        gl.useProgram(None)
        gl.bindFramebuffer(gl.FRAMEBUFFER, None)

    def draw_timed(self, left: float, top: float, pixel_size: float, max_iter: int, min_seconds: float) -> None:
        """Computes the picture again and again, for min_seconds at least, and keeps the time of one in
        self.seconds: the whole time, divided by the pictures drawn. The whole time, not a batch's: a browser's
        clock may tick every millisecond only, and a fast card draws a full batch in a few of them.
        The pictures go by batches, with one wait per batch: a batch that lasts too little for its wait to be small
        makes the next one twice as large."""
        self.draw(left, top, pixel_size, max_iter)  # the picture that the card shows
        start, drawn = time.perf_counter(), 0
        for _ in range(TIMING_MAX_BATCHES):  # a count too: a clock that reads wrong must not hold the GPU
            batch_start = time.perf_counter()
            self.draw_pictures(self.timing_framebuffer, self.tiles, self.pictures, left, top, pixel_size, max_iter)
            drawn += self.pictures
            now = time.perf_counter()
            if now - batch_start < BATCH_SECONDS:
                self.pictures = min(2 * self.pictures, self.tiles * self.tiles)
            if now - start >= min_seconds:
                break
        self.seconds = (now - start) / drawn

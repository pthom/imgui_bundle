"""The GPU for python_speed.py, in a browser: the same loop in a WebGL2 fragment shader.

The GPU runs the shader once per pixel, on thousands of pixels at once, and writes the colors into a texture.
ImGui shows that texture as an image (imgui_bundle.webgl.register_texture): the picture never comes back to Python.
WebGL has no 64-bit floats: the shader computes in float32, which is enough for the whole set.
"""
import time

from imgui_bundle import webgl
from js import Uint8Array, document  # type: ignore

# A triangle that covers the whole texture: no vertex buffer, the corners come from the vertex's index
VERTEX_SHADER = """#version 300 es
void main() {
    vec2 corner = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
    gl_Position = vec4(corner * 2.0 - 1.0, 0.0, 1.0);
}
"""

# The same loop as the other steps, for one pixel, then its color from the palette
FRAGMENT_SHADER = """#version 300 es
precision highp float;
uniform float u_left, u_top, u_pixel_size;
uniform int u_max_iter;
uniform float u_escape_radius;
uniform float u_stops[6];  // the palette: positions from 0 to 1, and their colors
uniform vec3 u_colors[6];
out vec4 color;

void main() {
    // The texture's first row is the top of the picture
    vec2 c = vec2(u_left + (gl_FragCoord.x - 0.5) * u_pixel_size, u_top - (gl_FragCoord.y - 0.5) * u_pixel_size);
    vec2 z = vec2(0.0);
    int n = 0;
    while (n < u_max_iter && length(z) <= u_escape_radius) {
        z = vec2(z.x * z.x - z.y * z.y, 2.0 * z.x * z.y) + c;
        n++;
    }
    if (n >= u_max_iter) {  // the set itself, in black
        color = vec4(0.0, 0.0, 0.0, 1.0);
        return;
    }
    float smooth_n = float(n) + 1.0 - log2(log2(max(length(z), 2.0)));
    float t = fract(0.45 * log2(1.0 + max(smooth_n, 0.0) / 6.0));
    vec3 rgb = u_colors[0];
    for (int i = 1; i < 6; i++) {
        if (t <= u_stops[i]) {
            rgb = mix(u_colors[i - 1], u_colors[i], (t - u_stops[i - 1]) / (u_stops[i] - u_stops[i - 1]));
            break;
        }
    }
    color = vec4(rgb / 255.0, 1.0);
}
"""


class GpuPicture:
    """A texture of width x height pixels, which the shader fills, and its ImGui id"""

    def __init__(self, width: int, height: int, palette: list[tuple[float, tuple[int, int, int]]],
                 escape_radius: float, not_yet: tuple[int, int, int]) -> None:
        gl = self.gl = document.getElementById("canvas").getContext("webgl2")  # the context ImGui draws with
        self.width, self.height = width, height
        self.texture = gl.createTexture()
        gl.bindTexture(gl.TEXTURE_2D, self.texture)
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, width, height, 0, gl.RGBA, gl.UNSIGNED_BYTE, None)
        for parameter in (gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER):
            gl.texParameteri(gl.TEXTURE_2D, parameter, gl.LINEAR)
        gl.bindTexture(gl.TEXTURE_2D, None)
        self.framebuffer = gl.createFramebuffer()  # draws into the texture
        gl.bindFramebuffer(gl.FRAMEBUFFER, self.framebuffer)
        gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, self.texture, 0)
        gl.clearColor(*(channel / 255 for channel in not_yet), 1.0)  # the color of a picture not computed yet
        gl.clear(gl.COLOR_BUFFER_BIT)
        gl.bindFramebuffer(gl.FRAMEBUFFER, None)
        self.texture_id = webgl.register_texture(self.texture)
        self.vertex_array = gl.createVertexArray()  # empty: the shader needs no vertex data

        self.program = gl.createProgram()
        for kind, source in ((gl.VERTEX_SHADER, VERTEX_SHADER), (gl.FRAGMENT_SHADER, FRAGMENT_SHADER)):
            shader = gl.createShader(kind)
            gl.shaderSource(shader, source)
            gl.compileShader(shader)
            if not gl.getShaderParameter(shader, gl.COMPILE_STATUS):
                raise RuntimeError(gl.getShaderInfoLog(shader))
            gl.attachShader(self.program, shader)
        gl.linkProgram(self.program)
        if not gl.getProgramParameter(self.program, gl.LINK_STATUS):
            raise RuntimeError(gl.getProgramInfoLog(self.program))
        gl.useProgram(self.program)
        gl.uniform1f(self.uniform("u_escape_radius"), escape_radius)
        for i, (stop, rgb) in enumerate(palette):
            gl.uniform1f(self.uniform(f"u_stops[{i}]"), stop)
            gl.uniform3f(self.uniform(f"u_colors[{i}]"), *rgb)
        gl.useProgram(None)
        self.pixel = Uint8Array.new(4)  # one pixel read back: it waits for the GPU to finish
        self.seconds = 0.0  # the time of one picture, at the last draw_timed()

    def uniform(self, name: str) -> object:
        return self.gl.getUniformLocation(self.program, name)

    def renderer(self) -> str:
        """What WebGL calls the GPU: its name, more or less wrapped (a browser may also hide it behind a family)"""
        gl = self.gl
        unmasked = gl.getExtension("WEBGL_debug_renderer_info")
        return str(gl.getParameter(unmasked.UNMASKED_RENDERER_WEBGL if unmasked else gl.RENDERER) or "")

    def draw(self, left: float, top: float, pixel_size: float, max_iter: int) -> None:
        """Computes the picture into the texture, and waits until the GPU is done"""
        gl = self.gl
        gl.bindFramebuffer(gl.FRAMEBUFFER, self.framebuffer)
        gl.viewport(0, 0, self.width, self.height)
        gl.disable(gl.SCISSOR_TEST)
        gl.disable(gl.BLEND)
        gl.useProgram(self.program)
        gl.uniform1f(self.uniform("u_left"), left)
        gl.uniform1f(self.uniform("u_top"), top)
        gl.uniform1f(self.uniform("u_pixel_size"), pixel_size)
        gl.uniform1i(self.uniform("u_max_iter"), max_iter)
        gl.bindVertexArray(self.vertex_array)
        gl.drawArrays(gl.TRIANGLES, 0, 3)
        # WebGL only queues the drawing. Reading a pixel back waits for it: the time then counts the computation
        gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, self.pixel)
        gl.bindVertexArray(None)
        gl.useProgram(None)
        gl.bindFramebuffer(gl.FRAMEBUFFER, None)

    def draw_timed(self, left: float, top: float, pixel_size: float, max_iter: int, min_seconds: float) -> None:
        """Computes the picture again and again, for min_seconds at least, and keeps the time of one in
        self.seconds. A browser's clock may tick every millisecond only: a single picture can take less."""
        start, count = time.perf_counter(), 0
        while time.perf_counter() - start < min_seconds:
            self.draw(left, top, pixel_size, max_iter)
            count += 1
        self.seconds = (time.perf_counter() - start) / count

"""The GPU for mandelbrot_engines.py, in a browser: the whole picture in a WebGL2 fragment shader, at each frame.

The shader computes each pixel's count and its color, into a texture that ImGui shows. WebGL computes in float32:
- shallow views (pixels larger than about 1e-7): the plain loop, z <- z^2 + c;
- deeper: perturbation, as the C++ engine (see mandel_kernels.cpp): the pixels' small differences from a reference
  orbit, which Python computes with many digits. float32 holds tiny numbers down to 1e-38: about a zoom of 10^30.
A small picture of counts (the probe), read back at each frame, tells where the palette starts.
"""
from typing import Any

import numpy as np
from imgui_bundle import webgl
from js import Float32Array, Function, Uint8Array, document, window  # type: ignore

MAX_STOPS = 6  # the stops of a palette, at most
REF_WIDTH = 4096  # the reference orbit is a texture of this width: Z(m) at (m % REF_WIDTH, m / REF_WIDTH)
# The iterations of a pixel, at most, for the GPU. A phone's GPU loses the page on one pixel's long loop, not on a
# draw's total work: an iPhone lost it at 37 616 iterations on the few black pixels of a mini Mandelbrot, and drew
# 60 000 where every pixel escapes. Above this, the CPU draws.
PHONE_MAX_ITER = 16000  # a touch screen: a phone or a tablet (the tours go up to 15 187)
DESKTOP_MAX_ITER = 100000  # a mouse: against a weak GPU's watchdog (Windows stops a GPU busy for 2 s)
NEVER = 16777215  # a probe's pixel that never escaped (24 bits, all set)

VERTEX_SHADER = """#version 300 es
void main() {
    vec2 corner = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
    gl_Position = vec4(corner * 2.0 - 1.0, 0.0, 1.0);
}
"""

FRAGMENT_SHADER = """#version 300 es
precision highp float;
uniform vec2 u_center;  // perturbation: the view's center, from the reference point
uniform vec2 u_size;  // the picture, in pixels
uniform float u_pixel;
uniform int u_max_iter;
uniform bool u_perturbation;
uniform highp sampler2D u_ref;  // the reference orbit
uniform int u_ref_count;
uniform bool u_counts;  // the output: the smooth count on 24 bits (the probe), instead of a color
uniform float u_lowest;  // the palette starts at this count
uniform int u_stop_count;
uniform float u_stops[6];
uniform vec3 u_colors[6];
out vec4 color;

vec2 ref(int m) { return texelFetch(u_ref, ivec2(m % 4096, m / 4096), 0).xy; }

void main() {
    // The texture's first row is the top of the picture
    vec2 offset = vec2(gl_FragCoord.x - u_size.x / 2.0, u_size.y / 2.0 - gl_FragCoord.y) * u_pixel;
    vec2 c = u_center + offset;  // perturbation: dc, the pixel from the reference point
    vec2 z = vec2(0.0), d = vec2(0.0);
    int n = 0, m = 0;
    float size2 = 0.0;
    if (!u_perturbation) {
        for (; n < u_max_iter; n++) {
            size2 = dot(z, z);
            if (size2 > 256.0) break;
            z = vec2(z.x * z.x - z.y * z.y, 2.0 * z.x * z.y) + c;
        }
    } else {
        while (n < u_max_iter) {
            vec2 Z = ref(m);
            d = vec2(2.0 * (Z.x * d.x - Z.y * d.y) + d.x * d.x - d.y * d.y,
                     2.0 * (Z.x * d.y + Z.y * d.x) + 2.0 * d.x * d.y) + c;
            m++;
            n++;
            z = ref(m) + d;
            size2 = dot(z, z);
            if (size2 > 256.0) break;
            if (size2 < dot(d, d) || m == u_ref_count - 1) {  // rebasing, as in the C++
                d = z;
                m = 0;
            }
        }
    }
    if (n >= u_max_iter) {
        color = u_counts ? vec4(1.0) : vec4(0.0, 0.0, 0.0, 1.0);
        return;
    }
    float smooth_n = float(n) + 1.0 - log2(log2(max(size2, 4.0)) / 2.0);
    if (u_counts) {
        float v = clamp(floor(smooth_n * 64.0), 0.0, 16777214.0);
        color = vec4(floor(v / 65536.0), mod(floor(v / 256.0), 256.0), mod(v, 256.0), 255.0) / 255.0;
        return;
    }
    float t = fract(0.45 * log2(1.0 + max(smooth_n - u_lowest, 0.0) / 6.0));
    vec3 rgb = u_colors[0];
    for (int i = 1; i < u_stop_count; i++) {
        if (t <= u_stops[i]) {
            rgb = mix(u_colors[i - 1], u_colors[i], (t - u_stops[i - 1]) / (u_stops[i] - u_stops[i - 1]));
            break;
        }
    }
    color = vec4(rgb / 255.0, 1.0);
}
"""


# For a debug in the browser's console: the figures of JS, as a text (Safari can read JS's fractions wrong in Python)
DESCRIBE_DEVICE = Function.new("gl", """
    const info = gl.getExtension("WEBGL_debug_renderer_info");
    const renderer = info ? gl.getParameter(info.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER);
    return "dpr=" + devicePixelRatio + " canvas=" + gl.canvas.width + "x" + gl.canvas.height
        + " css=" + gl.canvas.clientWidth + "x" + gl.canvas.clientHeight + " renderer=" + renderer
        + " max_texture=" + gl.getParameter(gl.MAX_TEXTURE_SIZE) + " ua=" + navigator.userAgent;""")
MEMORY_TEXT = Function.new("""
    const wasm = globalThis.pyodide ? Math.round(pyodide._module.HEAP8.length / 1048576) + "MB" : "?";
    const js = performance.memory ? Math.round(performance.memory.usedJSHeapSize / 1048576) + "MB" : "n/a";
    return "wasm=" + wasm + " js_heap=" + js;""")
LOG_LOSS = Function.new("canvas", """
    canvas.addEventListener("webglcontextlost", () => console.log("[tour] CONTEXT LOST. Last line: " + globalThis.tourLastLine));""")


class Target:
    """A texture, and the framebuffer that draws into it"""

    def __init__(self, gl: Any) -> None:
        self.gl = gl
        self.width = self.height = 0
        self.texture = gl.createTexture()
        self.framebuffer = gl.createFramebuffer()

    def resize(self, width: int, height: int) -> None:
        gl = self.gl
        if (width, height) == (self.width, self.height):
            return
        self.width, self.height = width, height
        gl.bindTexture(gl.TEXTURE_2D, self.texture)
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, width, height, 0, gl.RGBA, gl.UNSIGNED_BYTE, None)
        for parameter in (gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER):
            gl.texParameteri(gl.TEXTURE_2D, parameter, gl.LINEAR)
        gl.bindTexture(gl.TEXTURE_2D, None)
        gl.bindFramebuffer(gl.FRAMEBUFFER, self.framebuffer)
        gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, self.texture, 0)
        gl.bindFramebuffer(gl.FRAMEBUFFER, None)


class GpuPicture:
    """The picture's texture and its ImGui id, the probe, and the reference orbit"""

    def __init__(self) -> None:
        gl = self.gl = document.getElementById("canvas").getContext("webgl2")  # the context ImGui draws with
        self.picture, self.probe = Target(gl), Target(gl)
        self.texture_id = webgl.register_texture(self.picture.texture)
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
        self.locations: dict[str, Any] = {}  # the uniforms, by name
        self.ref_texture = gl.createTexture()
        self.ref_count = 0
        touch = window.matchMedia("(pointer: coarse)").matches
        self.max_iter = PHONE_MAX_ITER if touch else DESKTOP_MAX_ITER  # the GPU draws up to these iterations
        LOG_LOSS(gl.canvas)

    def device_text(self) -> str:
        """The device, as the browser sees it: for a debug"""
        return f"{DESCRIBE_DEVICE(self.gl)} gpu_max_iter={self.max_iter}"

    def uniform(self, name: str) -> Any:
        if name not in self.locations:
            self.locations[name] = self.gl.getUniformLocation(self.program, name)
        return self.locations[name]

    def set_reference(self, orbit: np.ndarray) -> None:
        """The reference orbit Z(0), Z(1)... as a float32 texture"""
        gl = self.gl
        self.ref_count = len(orbit)
        data = np.zeros((-(-len(orbit) // REF_WIDTH) * REF_WIDTH, 2), np.float32)
        data[:len(orbit)] = orbit
        gl.bindTexture(gl.TEXTURE_2D, self.ref_texture)
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RG32F, REF_WIDTH, len(data) // REF_WIDTH, 0, gl.RG, gl.FLOAT,
                      Float32Array.new(data.ravel().tolist()))
        for parameter in (gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER):
            gl.texParameteri(gl.TEXTURE_2D, parameter, gl.NEAREST)
        gl.bindTexture(gl.TEXTURE_2D, None)

    def draw(self, target: Target, width: int, height: int, center: tuple[float, float], pixel: float,
             max_iter: int, perturbation: bool, lowest: float = 0.0,
             palette: list[tuple[float, tuple[int, int, int]]] | None = None) -> None:
        """Queues the computation of a view into a target: a picture with a palette, or the probe's counts
        (no palette). With perturbation, the center is the view's, from the reference point."""
        gl = self.gl
        target.resize(width, height)
        gl.bindFramebuffer(gl.FRAMEBUFFER, target.framebuffer)
        gl.viewport(0, 0, width, height)
        gl.disable(gl.SCISSOR_TEST)
        gl.disable(gl.BLEND)
        gl.useProgram(self.program)
        gl.uniform2f(self.uniform("u_center"), *center)
        gl.uniform2f(self.uniform("u_size"), width, height)
        gl.uniform1f(self.uniform("u_pixel"), pixel)
        gl.uniform1i(self.uniform("u_max_iter"), max_iter)
        gl.uniform1i(self.uniform("u_perturbation"), perturbation)
        gl.activeTexture(gl.TEXTURE0)
        gl.bindTexture(gl.TEXTURE_2D, self.ref_texture)
        gl.uniform1i(self.uniform("u_ref"), 0)
        gl.uniform1i(self.uniform("u_ref_count"), self.ref_count)
        gl.uniform1i(self.uniform("u_counts"), palette is None)
        gl.uniform1f(self.uniform("u_lowest"), lowest)
        for i, (stop, rgb) in enumerate((palette or [])[:MAX_STOPS]):
            gl.uniform1f(self.uniform(f"u_stops[{i}]"), stop)
            gl.uniform3f(self.uniform(f"u_colors[{i}]"), *rgb)
        gl.uniform1i(self.uniform("u_stop_count"), len(palette or []))
        gl.bindVertexArray(self.vertex_array)
        gl.drawArrays(gl.TRIANGLES, 0, 3)
        gl.bindVertexArray(None)
        gl.bindTexture(gl.TEXTURE_2D, None)
        gl.useProgram(None)
        gl.bindFramebuffer(gl.FRAMEBUFFER, None)

    def probe_counts(self, width: int, height: int, center: tuple[float, float], pixel: float, max_iter: int,
                     perturbation: bool) -> np.ndarray:
        """The smooth counts of a small picture of the view, read back (it waits for the GPU): NaN where a pixel
        never escaped"""
        gl = self.gl
        self.draw(self.probe, width, height, center, pixel, max_iter, perturbation)
        pixels = Uint8Array.new(width * height * 4)
        gl.bindFramebuffer(gl.FRAMEBUFFER, self.probe.framebuffer)
        gl.readPixels(0, 0, width, height, gl.RGBA, gl.UNSIGNED_BYTE, pixels)
        gl.bindFramebuffer(gl.FRAMEBUFFER, None)
        rgba = np.frombuffer(pixels.to_py(), np.uint8).reshape(-1, 4).astype(np.int64)
        value = rgba[:, 0] * 65536 + rgba[:, 1] * 256 + rgba[:, 2]
        return np.where(value == NEVER, np.nan, value / 64.0)

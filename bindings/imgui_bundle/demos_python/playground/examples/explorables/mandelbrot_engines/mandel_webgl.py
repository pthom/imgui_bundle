"""The GPU for mandelbrot_engines.py, in a browser: the whole picture in a WebGL2 fragment shader, at each frame.

The shader computes each pixel's count and its color, into a texture that ImGui shows. It computes in float32:
sharp down to a zoom of about 10^4. Deeper, the page goes back to the CPU engines.
"""
from imgui_bundle import webgl
from js import document  # type: ignore

MAX_STOPS = 6  # the stops of a palette, at most

VERTEX_SHADER = """#version 300 es
void main() {
    vec2 corner = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
    gl_Position = vec4(corner * 2.0 - 1.0, 0.0, 1.0);
}
"""

FRAGMENT_SHADER = """#version 300 es
precision highp float;
uniform vec2 u_center;
uniform vec2 u_size;  // the picture, in pixels
uniform float u_pixel;
uniform int u_max_iter;
uniform float u_lowest;  // the palette starts at this count
uniform int u_stop_count;
uniform float u_stops[6];
uniform vec3 u_colors[6];
out vec4 color;

void main() {
    // The texture's first row is the top of the picture
    vec2 offset = vec2(gl_FragCoord.x - u_size.x / 2.0, u_size.y / 2.0 - gl_FragCoord.y) * u_pixel;
    vec2 c = u_center + offset;
    vec2 z = vec2(0.0);
    int n = 0;
    float size2 = 0.0;
    for (; n < u_max_iter; n++) {
        size2 = dot(z, z);
        if (size2 > 256.0) break;
        z = vec2(z.x * z.x - z.y * z.y, 2.0 * z.x * z.y) + c;
    }
    if (n >= u_max_iter) {
        color = vec4(0.0, 0.0, 0.0, 1.0);
        return;
    }
    float smooth_n = float(n) + 1.0 - log2(log2(max(size2, 4.0)) / 2.0);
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


class GpuPicture:
    """A texture as large as the picture, which the shader fills at each frame, and its ImGui id"""

    def __init__(self) -> None:
        gl = self.gl = document.getElementById("canvas").getContext("webgl2")  # the context ImGui draws with
        self.width = self.height = 0
        self.texture = gl.createTexture()
        gl.bindTexture(gl.TEXTURE_2D, self.texture)
        for parameter in (gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER):
            gl.texParameteri(gl.TEXTURE_2D, parameter, gl.NEAREST)
        gl.bindTexture(gl.TEXTURE_2D, None)
        self.framebuffer = gl.createFramebuffer()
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
        self.locations: dict[str, object] = {}  # the uniforms, by name

    def uniform(self, name: str) -> object:
        if name not in self.locations:
            self.locations[name] = self.gl.getUniformLocation(self.program, name)
        return self.locations[name]

    def resize(self, width: int, height: int) -> None:
        gl = self.gl
        self.width, self.height = width, height
        gl.bindTexture(gl.TEXTURE_2D, self.texture)
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, width, height, 0, gl.RGBA, gl.UNSIGNED_BYTE, None)
        gl.bindTexture(gl.TEXTURE_2D, None)
        gl.bindFramebuffer(gl.FRAMEBUFFER, self.framebuffer)
        gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, self.texture, 0)
        gl.bindFramebuffer(gl.FRAMEBUFFER, None)

    def draw(self, center: tuple[float, float], pixel: float, width: int, height: int, max_iter: int,
             lowest: float, palette: list[tuple[float, tuple[int, int, int]]]) -> None:
        """Queues the picture's computation into the texture: ImGui shows it at the end of the frame"""
        gl = self.gl
        if (width, height) != (self.width, self.height):
            self.resize(width, height)
        gl.bindFramebuffer(gl.FRAMEBUFFER, self.framebuffer)
        gl.viewport(0, 0, width, height)
        gl.disable(gl.SCISSOR_TEST)
        gl.disable(gl.BLEND)
        gl.useProgram(self.program)
        gl.uniform2f(self.uniform("u_center"), *center)
        gl.uniform2f(self.uniform("u_size"), width, height)
        gl.uniform1f(self.uniform("u_pixel"), pixel)
        gl.uniform1i(self.uniform("u_max_iter"), max_iter)
        gl.uniform1f(self.uniform("u_lowest"), lowest)
        gl.uniform1i(self.uniform("u_stop_count"), len(palette))
        for i, (stop, rgb) in enumerate(palette[:MAX_STOPS]):
            gl.uniform1f(self.uniform(f"u_stops[{i}]"), stop)
            gl.uniform3f(self.uniform(f"u_colors[{i}]"), *rgb)
        gl.bindVertexArray(self.vertex_array)
        gl.drawArrays(gl.TRIANGLES, 0, 3)
        gl.bindVertexArray(None)
        gl.useProgram(None)
        gl.bindFramebuffer(gl.FRAMEBUFFER, None)

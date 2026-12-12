"""The GPU strategy's shader for mandelbench.py: the same loop as the other strategies, for one pixel. It checks the
escape once per 32 iterations, then finds the exact iteration of the escape.

WebGL in a browser (bench_webgl.py) and OpenGL on the desktop (bench_opengl.py) compile the same text: only its
first lines differ, which name the version of GLSL.
Neither has 64-bit floats here: the shader computes in float32, which is enough for the whole set.

The loop is a function of its own, escape(): "Your turn" compiles a visitor's escape() in its place. The rest of the
shader colors the pixel (FRAGMENT_SHADER), or writes its count, for the page to read back and check (COUNTS_SHADER).
"""

WEBGL_HEADER = "#version 300 es\nprecision highp float;\n"  # WebGL2
OPENGL_HEADER = "#version 330 core\n"  # OpenGL 3.3, as the desktop demos of Dear ImGui Bundle

# A rectangle per picture, drawn as two triangles. One draw call places all the pictures side by side in the texture:
# each copy of the rectangle (an instance) is a picture. No vertex buffer: the corners come from the vertex's index
VERTEX_SHADER = """uniform int u_tiles;  // pictures per row in the texture
uniform vec2 u_picture_size;  // a picture's size, in pixels
uniform vec2 u_texture_size;  // the texture's size, in pixels
flat out vec2 v_corner;  // the picture's corner in the texture, in pixels

const vec2 CORNERS[6] = vec2[6](vec2(0, 0), vec2(1, 0), vec2(0, 1), vec2(0, 1), vec2(1, 0), vec2(1, 1));

void main() {
    v_corner = vec2(gl_InstanceID % u_tiles, gl_InstanceID / u_tiles) * u_picture_size;
    vec2 pixel = v_corner + CORNERS[gl_VertexID] * u_picture_size;
    gl_Position = vec4(pixel / u_texture_size * 2.0 - 1.0, 0.0, 1.0);
}
"""

# Before escape(): what the page gives it
SHADER_INPUTS = """uniform float u_left, u_top, u_pixel_size;
uniform int u_max_iter;
uniform float u_escape_radius;
#define ESCAPE_RADIUS u_escape_radius
flat in vec2 v_corner;  // the picture's corner in the texture, in pixels
out vec4 color;

vec2 pixel_c() {  // the pixel's c, in its picture, whose first row is the top
    vec2 p = gl_FragCoord.xy - v_corner;
    return vec2(u_left + (p.x - 0.5) * u_pixel_size, u_top - (p.y - 0.5) * u_pixel_size);
}
"""

# The loop, for one pixel: the official one. "Your turn" shows it in its editor
ESCAPE_FUNCTION = """// For NVIDIA's OpenGL, which would not unroll the loops of next_z() by itself. The other compilers ignore it.
#pragma optionNV(unroll all)
const int BLOCK = 32;  // the escape is checked once per BLOCK iterations: the check costs more than an iteration

// z^2 + c, grouped so that each multiply and its add fuse into one instruction: 4 per step, not 6
vec2 next_z(vec2 z, vec2 c) {
    return vec2(z.x * z.x + (c.x - z.y * z.y), (z.x + z.x) * z.y + c.y);
}

// The iteration where |z| passes ESCAPE_RADIUS (max_iter: never), and z then
int escape(vec2 c, int max_iter, out vec2 z) {
    float r2 = ESCAPE_RADIUS * ESCAPE_RADIUS;  // |z| > r, compared as |z|^2 > r^2: no square root
    uint r2_bits = floatBitsToUint(r2);
    z = vec2(0.0);
    int n = 0;
    // BLOCK iterations at a time, with no check between them
    while (n + BLOCK <= max_iter) {
        vec2 z_before = z;
        for (int i = 0; i < BLOCK; i++) {
            z = next_z(z, c);
        }
        // After an escape, z keeps growing, up to inf or NaN. As bits, both are above r2's, and |z|^2 >= 0 orders
        // as its bits do. A float comparison could miss the NaN: a compiler may rewrite it.
        if (floatBitsToUint(dot(z, z)) > r2_bits) {
            z = z_before;  // it escaped in this block: back to its start, then one iteration at a time
            break;
        }
        n += BLOCK;
    }
    // One iteration at a time: the exact iteration of the escape, and the last ones before the limit
    while (n < max_iter && dot(z, z) <= r2) {
        z = next_z(z, c);
        n++;
    }
    return n;
}
"""

# After escape(): the pixel's color, from the palette
COLORS_MAIN = """
uniform float u_stops[6];  // the palette: positions from 0 to 1, and their colors
uniform vec3 u_colors[6];

void main() {
    vec2 z;
    int n = escape(pixel_c(), u_max_iter, z);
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

# Or the pixel's count, in two bytes (red: its low byte, green: its high one), and log2|z| (blue and alpha: its 16 bits,
# from 0 to 16), for the page to read back: the smooth colors depend on z
COUNTS_MAIN = """
void main() {
    vec2 z;
    int n = clamp(escape(pixel_c(), u_max_iter, z), 0, 32767);
    float log_z = clamp(log2(max(length(z), 1.0)) / 16.0, 0.0, 1.0) * 65535.0;
    float high = floor(log_z / 256.0);
    color = vec4(float(n & 255), float(n >> 8), floor(log_z - 256.0 * high), high) / 255.0;
}
"""


def fragment_shader(escape_function: str, counts: bool = False) -> str:
    """The fragment shader around an escape(): it colors the pixel, or writes its count. "#line 1" numbers escape()'s
    lines from 1: a compiler's error names the line of the editor."""
    return f"{SHADER_INPUTS}#line 1\n{escape_function}\n{COUNTS_MAIN if counts else COLORS_MAIN}"


FRAGMENT_SHADER = f"{SHADER_INPUTS}\n{ESCAPE_FUNCTION}{COLORS_MAIN}"  # the GPU strategy's, as its page shows it

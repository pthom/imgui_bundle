"""The tour's shader for mandeltour.py: each pixel's count and its color, computed on the GPU.

WebGL in a browser (tour_webgl.py) and OpenGL on the desktop (tour_opengl.py) compile the same text: only its
first line differs, which names the version of GLSL. Both compute in float32:
- shallow views (pixels larger than about 1e-7): the plain loop, z <- z^2 + c;
- deeper: perturbation, as the C++ strategy (see tour_kernels.cpp): the pixels' small differences from a reference
  orbit, which Python computes with many digits. float32 holds tiny numbers down to 1e-38: about a zoom of 10^30.
"""

WEBGL_HEADER = "#version 300 es\n"  # WebGL2
OPENGL_HEADER = "#version 330 core\n"  # OpenGL 3.3, as the desktop demos of Dear ImGui Bundle

MAX_STOPS = 12  # the stops of a palette, at most: a blend of two has those of both
REF_WIDTH = 4096  # the reference orbit is a texture of this width: Z(m) at (m % REF_WIDTH, m / REF_WIDTH)
# The iterations of a pixel, at most, for the GPU. A phone's GPU loses the page on one pixel's long loop, not on a
# draw's total work: an iPhone lost it at 37 616 iterations on the few black pixels of a mini Mandelbrot, and drew
# 60 000 where every pixel escapes. Above this, the CPU draws.
PHONE_MAX_ITER = 16000  # a touch screen: a phone or a tablet (the tours go up to 15 187)
DESKTOP_MAX_ITER = 100000  # a mouse, or the desktop: against a weak GPU's watchdog (Windows stops a GPU busy 2 s)
NEVER = 16777215  # a probe's pixel that never escaped (24 bits, all set)

# A triangle that covers the whole texture: no vertex buffer, the corners come from the vertex's index
VERTEX_SHADER = """void main() {
    vec2 corner = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
    gl_Position = vec4(corner * 2.0 - 1.0, 0.0, 1.0);
}
"""

# "precision highp float": WebGL needs it, and desktop GLSL ignores it
FRAGMENT_SHADER = """precision highp float;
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
uniform float u_stops[12];
uniform vec3 u_colors[12];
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

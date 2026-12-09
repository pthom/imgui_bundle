"""The GPU strategy's shader for python_speed.py: the same loop as the other strategies, for one pixel.

WebGL in a browser (speed_webgl.py) and OpenGL on the desktop (speed_opengl.py) compile the same text: only its
first lines differ, which name the version of GLSL.
Neither has 64-bit floats here: the shader computes in float32, which is enough for the whole set.
"""

WEBGL_HEADER = "#version 300 es\nprecision highp float;\n"  # WebGL2
OPENGL_HEADER = "#version 330 core\n"  # OpenGL 3.3, as the desktop demos of Dear ImGui Bundle

# A triangle that covers the whole texture: no vertex buffer, the corners come from the vertex's index
VERTEX_SHADER = """void main() {
    vec2 corner = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
    gl_Position = vec4(corner * 2.0 - 1.0, 0.0, 1.0);
}
"""

# The same loop as the other steps, for one pixel, then its color from the palette
FRAGMENT_SHADER = """uniform float u_left, u_top, u_pixel_size;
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

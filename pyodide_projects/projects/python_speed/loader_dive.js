// The loading screen's picture (index.html): a dive into the Seahorse Valley of the Mandelbrot set, computed live by
// the GPU while Python loads, under a count of the iterations done so far. It has a WebGL 2 context of its own, given
// back when the page starts (stop()): only the page's own context remains. demo_page.js calls it: window.loaderDive.
//
// Its elements in the page: #dive (a canvas), #dive-caption (the count), #python-line (a comparison with plain Python).
// Without WebGL 2, a still picture of the set, computed once on the CPU, and no count. With reduced motion, one still
// frame of the dive, and no count.
window.loaderDive = (() => {
    const DIVE = [-0.743643887037151, 0.131825904205330];  // where the dive goes: the Seahorse Valley
    const LOOP_MS = 5000;  // the dive, from the whole set to a width of about 1e-4, then again
    const PYTHON_SPEED = 8e6;  // plain Python in a browser, in iterations per second (a Mac, in Chrome)
    const PROBE = [32, 24];  // the probe's pixels: a frame's work is their mean count, times the frame's pixels
    const MAX_PIXEL_RATIO = 2;  // a phone's 3x screen draws at 2x: the dive stays light on the GPU
    const FADE_MS = 400;  // the loading screen's fade (demo_page.css), with a margin

    const VERTEX_SHADER = `#version 300 es
void main() { vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2); gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0); }`;
    // The picture's colors, or, for the probe, each pixel's count of iterations in its red and green bytes
    const FRAGMENT_SHADER = `#version 300 es
precision highp float;
uniform vec2 size; uniform vec2 center; uniform float span; uniform int maxIter; uniform bool countsOnly;
out vec4 color;
void main() {
  vec2 c = center + (gl_FragCoord.xy - size / 2.0) * span / size.x;
  vec2 z = vec2(0.0); int k = 0; float r2 = 0.0;
  for (int i = 0; i < 4000; i++) { if (i >= maxIter) break; z = vec2(z.x * z.x - z.y * z.y, 2.0 * z.x * z.y) + c; r2 = dot(z, z); if (r2 > 256.0) break; k++; }
  if (countsOnly) { color = vec4(float(k % 256) / 255.0, float(k / 256) / 255.0, 0.0, 1.0); return; }
  if (k >= maxIter) { color = vec4(0.0, 0.0, 0.0, 1.0); return; }
  float mu = float(k) + 1.0 - log2(log2(r2) / 2.0);
  float t = sqrt(mu / clamp(float(maxIter), 16.0, 600.0));
  vec3 p = 0.5 + 0.5 * cos(6.283 * (t * 1.1 + vec3(0.55, 0.68, 0.85)));
  float f = 0.15 + 0.85 * min(1.0, t * 1.8);
  color = vec4(vec3(p.r * 0.95, p.g * 0.85, 0.25 + 0.75 * p.b) * f, 1.0);
}`;

    let gl = null, uniforms = null, probe = null, frameRequest = 0, startMs = 0;
    let work = 0, lastFrameWork = 0;  // the iterations computed so far, and by the last frame

    // The view at a time of the dive: fast through the middle zooms, where the main cardioid's black would fill half
    // the view, slow in the deep part
    function view(ms) {
        const u = (ms % LOOP_MS) / LOOP_MS, e = 1 - Math.pow(1 - u, 2.2), span = 3.2 * Math.pow(1e-4 / 3.2, e);
        const m = Math.min(1, e * 4);
        return {cx: -0.6 + (DIVE[0] + 0.6) * m, cy: DIVE[1] * m, span,
                iters: Math.round(120 + 70 * Math.log10(3.2 / span))};
    }

    // A count in two or three digits, with its unit: 845 M, 1.23 G, 45.6 G
    function countText(n) {
        const [unit, size] = n >= 1e12 ? ['T', 1e12] : n >= 1e9 ? ['G', 1e9] : ['M', 1e6];
        const value = n / size;
        return `${value >= 100 ? Math.round(value) : value.toPrecision(3)} ${unit}`;
    }

    function makeGl(canvas) {
        const context = canvas.getContext('webgl2', {antialias: false});
        if (!context) return false;
        const compile = (type, source) => {
            const shader = context.createShader(type);
            context.shaderSource(shader, source);
            context.compileShader(shader);
            return shader;
        };
        const program = context.createProgram();
        context.attachShader(program, compile(context.VERTEX_SHADER, VERTEX_SHADER));
        context.attachShader(program, compile(context.FRAGMENT_SHADER, FRAGMENT_SHADER));
        context.linkProgram(program);
        if (!context.getProgramParameter(program, context.LINK_STATUS)) return false;
        context.useProgram(program);
        const at = name => context.getUniformLocation(program, name);
        uniforms = {size: at('size'), center: at('center'), span: at('span'), maxIter: at('maxIter'),
                    countsOnly: at('countsOnly')};
        const texture = context.createTexture();
        context.bindTexture(context.TEXTURE_2D, texture);
        context.texImage2D(context.TEXTURE_2D, 0, context.RGBA8, PROBE[0], PROBE[1], 0, context.RGBA,
                           context.UNSIGNED_BYTE, null);
        const framebuffer = context.createFramebuffer();
        context.bindFramebuffer(context.FRAMEBUFFER, framebuffer);
        context.framebufferTexture2D(context.FRAMEBUFFER, context.COLOR_ATTACHMENT0, context.TEXTURE_2D, texture, 0);
        context.bindFramebuffer(context.FRAMEBUFFER, null);
        probe = {framebuffer, counts: new Uint8Array(PROBE[0] * PROBE[1] * 4)};
        gl = context;
        return true;
    }

    // The picture, at the canvas's size on the screen
    function draw(canvas, v) {
        const ratio = Math.min(window.devicePixelRatio || 1, MAX_PIXEL_RATIO);
        const width = Math.round(canvas.clientWidth * ratio), height = Math.round(canvas.clientHeight * ratio);
        if (canvas.width !== width || canvas.height !== height) { canvas.width = width; canvas.height = height; }
        pass(null, width, height, v, false);
    }

    function pass(framebuffer, width, height, v, countsOnly) {
        gl.bindFramebuffer(gl.FRAMEBUFFER, framebuffer);
        gl.viewport(0, 0, width, height);
        gl.uniform2f(uniforms.size, width, height);
        gl.uniform2f(uniforms.center, v.cx, v.cy);
        gl.uniform1f(uniforms.span, v.span);
        gl.uniform1i(uniforms.maxIter, v.iters);
        gl.uniform1i(uniforms.countsOnly, countsOnly ? 1 : 0);
        gl.drawArrays(gl.TRIANGLES, 0, 3);
    }

    // A frame's work: the probe's mean count of iterations, times the frame's pixels. The probe covers the same view
    // as the picture, with as many pixels as PROBE: its counts are a sample of the picture's.
    function frameWork(canvas, v) {
        const [width, height] = PROBE;
        pass(probe.framebuffer, width, height, v, true);
        gl.readPixels(0, 0, width, height, gl.RGBA, gl.UNSIGNED_BYTE, probe.counts);
        gl.bindFramebuffer(gl.FRAMEBUFFER, null);
        let sum = 0;
        for (let i = 0; i < probe.counts.length; i += 4) sum += probe.counts[i] + 256 * probe.counts[i + 1];
        return sum / (width * height) * canvas.width * canvas.height;
    }

    function frame(now) {
        const canvas = document.getElementById('dive');
        const v = view(now - startMs);
        draw(canvas, v);
        lastFrameWork = frameWork(canvas, v);
        work += lastFrameWork;
        document.getElementById('dive-caption').innerHTML =
            `Computed live by your GPU: <b>${countText(work)} iterations</b> so far`;
        frameRequest = requestAnimationFrame(frame);
    }

    // Without WebGL 2: the whole set, computed once on the CPU, at a small size the canvas stretches
    function stillPicture(canvas) {
        const width = 240, height = 180;
        canvas.width = width;
        canvas.height = height;
        const context = canvas.getContext('2d'), image = context.createImageData(width, height);
        for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) {
            const cr = -0.6 + (x - width / 2) * 3.2 / width, ci = (y - height / 2) * 3.2 / width;
            let zr = 0, zi = 0, k = 0;
            while (k < 200 && zr * zr + zi * zi < 256) { const t = zr * zr - zi * zi + cr; zi = 2 * zr * zi + ci; zr = t; k++; }
            const o = 4 * (y * width + x);
            image.data[o + 3] = 255;
            if (k === 200) continue;
            const mu = k + 1 - Math.log2(Math.log2(zr * zr + zi * zi) / 2), t = Math.sqrt(mu / 200);
            const f = 0.15 + 0.85 * Math.min(1, t * 1.8);
            const p = [0.55, 0.68, 0.85].map(s => 0.5 + 0.5 * Math.cos(6.283 * (t * 1.1 + s)));
            image.data[o] = 255 * p[0] * 0.95 * f;
            image.data[o + 1] = 255 * p[1] * 0.85 * f;
            image.data[o + 2] = 255 * (0.25 + 0.75 * p[2]) * f;
        }
        context.putImageData(image, 0, 0);
    }

    // As soon as the page opens: the dive, or a still picture
    function start() {
        const canvas = document.getElementById('dive');
        if (!canvas) return;
        if (!makeGl(canvas)) {
            stillPicture(canvas);
            return;
        }
        if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
            draw(canvas, view(0.6 * LOOP_MS));  // one still frame, deep enough to show the valley
            return;
        }
        startMs = performance.now();
        frameRequest = requestAnimationFrame(frame);
    }

    // Once Python and its packages are in (demo_page.js): how long plain Python would take for the last frame
    function showPythonLine() {
        if (!frameRequest || !lastFrameWork) return;  // no dive: nothing to compare
        const seconds = Math.max(1, Math.round(lastFrameWork / PYTHON_SPEED));
        document.getElementById('python-line').textContent =
            `Plain Python would need about ${seconds} s for one frame of this.`;
    }

    // When the page starts, or fails: no more frames, then the context given back once the loading screen has faded
    // (demo_page.css, 0.35 s): meanwhile, the last frame stays on screen
    function stop() {
        cancelAnimationFrame(frameRequest);
        frameRequest = 0;
        const context = gl;
        gl = null;
        setTimeout(() => context?.getExtension('WEBGL_lose_context')?.loseContext(), FADE_MS);
    }

    start();
    return {showPythonLine, stop};
})();

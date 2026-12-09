// The loading screen's picture (index.html): a dive into the Seahorse Valley of the Mandelbrot set, computed live by
// the GPU while Python loads, with a count of the iterations done so far. It has a WebGL 2 context of its own, given
// back when the page starts (stop()): only the page's own context remains. demo_page.js calls it: window.loaderDive.
//
// It draws from a Web Worker: Pyodide blocks the page's thread for up to a second at a time (starting WebAssembly,
// unpacking its files, importing imgui_bundle), and a dive drawn there would freeze meanwhile. This file is also the
// worker's script. The count is drawn by the worker too, in a canvas of its own. Where a worker cannot draw WebGL 2
// (Safari before 17), the dive and its count are drawn by the page's thread.
//
// Its elements in the page: #dive (a canvas), #dive-count (a canvas: the count, drawn by the worker), #dive-caption
// (the count, drawn by the page's thread), #python-line (a comparison with plain Python). Without WebGL 2, a still
// picture of the set, computed once on the CPU, and no count. With reduced motion, one still frame of the dive, and
// no count.

const DIVE = [-0.743643887037151, 0.131825904205330];  // where the dive goes: the Seahorse Valley
const LOOP_MS = 5000;  // the dive, from the whole set to a width of about 1e-4, then again
const PYTHON_SPEED = 8e6;  // plain Python in a browser, in iterations per second (a Mac, in Chrome)
const PROBE = [32, 24];  // the probe's pixels: a frame's work is their mean count, times the frame's pixels
const PROBE_EVERY = 6;  // the probe is read back every this many frames: a read waits for the GPU
const MAX_PIXEL_RATIO = 2;  // a phone's 3x screen draws at 2x: the dive stays light on the GPU
const FADE_MS = 400;  // the loading screen's fade (demo_page.css), with a margin
// The count's font: as #loader .caption (0.9rem of 16 px), in pixels: a worker's canvas knows no rem
const COUNT_FONT = '14.4px system-ui, -apple-system, "Segoe UI", Roboto, sans-serif';
const COUNT_COLORS = ['#9a9a9a', '#e6e6e6'];  // the count's text, and its figure (bold)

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

// The view at a time of the dive: fast through the middle zooms, where the main cardioid's black would fill half the
// view, slow in the deep part
function diveView(ms) {
    const u = (ms % LOOP_MS) / LOOP_MS, e = 1 - Math.pow(1 - u, 2.2), span = 3.2 * Math.pow(1e-4 / 3.2, e);
    const m = Math.min(1, e * 4);
    return {cx: -0.6 + (DIVE[0] + 0.6) * m, cy: DIVE[1] * m, span, iters: Math.round(120 + 70 * Math.log10(3.2 / span))};
}

// A count in two or three digits, with its unit: 845 M, 1.23 G, 45.6 G
function countText(n) {
    const [unit, size] = n >= 1e12 ? ['T', 1e12] : n >= 1e9 ? ['G', 1e9] : ['M', 1e6];
    const value = n / size;
    return `${value >= 100 ? Math.round(value) : value.toPrecision(3)} ${unit}`;
}

// The dive's drawing, in a canvas of the page or an OffscreenCanvas of a worker: the picture, and the probe of its
// counts. null where the canvas gives no WebGL 2.
function makeDiveGl(canvas) {
    const gl = canvas.getContext('webgl2', {antialias: false});
    if (!gl) return null;
    const compile = (type, source) => {
        const shader = gl.createShader(type);
        gl.shaderSource(shader, source);
        gl.compileShader(shader);
        return shader;
    };
    const program = gl.createProgram();
    gl.attachShader(program, compile(gl.VERTEX_SHADER, VERTEX_SHADER));
    gl.attachShader(program, compile(gl.FRAGMENT_SHADER, FRAGMENT_SHADER));
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return null;
    gl.useProgram(program);
    const at = name => gl.getUniformLocation(program, name);
    const uniforms = {size: at('size'), center: at('center'), span: at('span'), maxIter: at('maxIter'),
                      countsOnly: at('countsOnly')};
    const texture = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, texture);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, PROBE[0], PROBE[1], 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
    const probeBuffer = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, probeBuffer);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, texture, 0);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    const counts = new Uint8Array(PROBE[0] * PROBE[1] * 4);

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
    return {
        draw: v => pass(null, canvas.width, canvas.height, v, false),
        // A frame's work: the probe's mean count of iterations, times the frame's pixels. The probe covers the same
        // view as the picture, with PROBE's pixels: its counts are a sample of the picture's.
        frameWork(v) {
            pass(probeBuffer, PROBE[0], PROBE[1], v, true);
            gl.readPixels(0, 0, PROBE[0], PROBE[1], gl.RGBA, gl.UNSIGNED_BYTE, counts);
            gl.bindFramebuffer(gl.FRAMEBUFFER, null);
            let sum = 0;
            for (let i = 0; i < counts.length; i += 4) sum += counts[i] + 256 * counts[i + 1];
            return sum / (PROBE[0] * PROBE[1]) * canvas.width * canvas.height;
        },
        release: () => gl.getExtension('WEBGL_lose_context')?.loseContext(),
    };
}

// The dive's frames, from the page's thread or from the worker: show(count) shows the count, report(work) gives the
// last frame's work. Returns stop(), which stops the frames.
function runDive(dive, show, report) {
    const start = performance.now();
    let work = 0, frameWork = 0, frames = 0, request = 0;
    const frame = now => {
        const v = diveView(now - start);
        dive.draw(v);
        if (frames % PROBE_EVERY === 0) {
            frameWork = dive.frameWork(v);
            report(frameWork);
        }
        frames++;
        work += frameWork;
        show(work);
        request = requestAnimationFrame(frame);
    };
    request = requestAnimationFrame(frame);
    return () => cancelAnimationFrame(request);
}

if (typeof window === 'undefined') {
    // =================================================================================================================
    // The worker: the dive and its count, each in an OffscreenCanvas of the page
    // =================================================================================================================
    let dive = null, stopFrames = null;
    const frameTimes = [];  // when each frame was drawn, on the page's clock: for the tests of a load (its gaps)
    self.onmessage = ({data}) => {
        if (data.start) {
            const {canvas, countCanvas, ratio} = data;
            dive = makeDiveGl(canvas);
            const context = countCanvas.getContext('2d');
            const show = work => {
                frameTimes.push(performance.timeOrigin + performance.now());
                const figure = `${countText(work)} iterations`, before = 'Computed live by your GPU: ';
                const after = ' so far';
                context.setTransform(1, 0, 0, 1, 0, 0);
                context.clearRect(0, 0, countCanvas.width, countCanvas.height);
                context.scale(ratio, ratio);
                const parts = [[before, 400, COUNT_COLORS[0]], [figure, 600, COUNT_COLORS[1]], [after, 400, COUNT_COLORS[0]]];
                const widths = parts.map(([text, weight]) => {
                    context.font = `${weight} ${COUNT_FONT}`;
                    return context.measureText(text).width;
                });
                let x = (countCanvas.width / ratio - widths.reduce((a, b) => a + b, 0)) / 2;
                context.textBaseline = 'middle';
                parts.forEach(([text, weight, color], k) => {
                    context.font = `${weight} ${COUNT_FONT}`;
                    context.fillStyle = color;
                    context.fillText(text, x, countCanvas.height / ratio / 2);
                    x += widths[k];
                });
            };
            if (dive) stopFrames = runDive(dive, show, work => self.postMessage({frameWork: work}));
        }
        if (data.stop) {
            stopFrames?.();
            self.postMessage({frameTimes});
            setTimeout(() => { dive?.release(); self.close(); }, FADE_MS);
        }
    };
} else {
    // =================================================================================================================
    // The page: a worker draws the dive where it can, else the page's thread
    // =================================================================================================================
    window.loaderDive = (() => {
        const script = document.currentScript.src;  // this file, as the worker's script: a relative path works too
        let lastFrameWork = 0, stopDive = null;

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

        // Can a worker draw WebGL 2? (Safari 17 and later, Chrome, Firefox)
        function workersDrawWebGL2() {
            if (!('transferControlToOffscreen' in HTMLCanvasElement.prototype) || typeof OffscreenCanvas === 'undefined') {
                return false;
            }
            const gl = new OffscreenCanvas(1, 1).getContext('webgl2');
            gl?.getExtension('WEBGL_lose_context')?.loseContext();
            return gl !== null;
        }

        function inWorker(canvas, countCanvas, ratio) {
            countCanvas.hidden = false;
            canvas.width = Math.round(canvas.clientWidth * ratio);  // its size, before it leaves for the worker
            canvas.height = Math.round(canvas.clientHeight * ratio);
            countCanvas.width = Math.round(countCanvas.clientWidth * ratio);
            countCanvas.height = Math.round(countCanvas.clientHeight * ratio);
            const offscreen = canvas.transferControlToOffscreen(), offscreenCount = countCanvas.transferControlToOffscreen();
            const worker = new Worker(script);
            worker.onmessage = ({data}) => {
                if ('frameWork' in data) lastFrameWork = data.frameWork;
                if (data.frameTimes) window.loaderDive.frameTimes = data.frameTimes.map(t => t - performance.timeOrigin);
            };
            worker.postMessage({start: true, canvas: offscreen, countCanvas: offscreenCount, ratio},
                               [offscreen, offscreenCount]);
            return () => worker.postMessage({stop: true});
        }

        function inPage(canvas, ratio) {
            canvas.width = Math.round(canvas.clientWidth * ratio);
            canvas.height = Math.round(canvas.clientHeight * ratio);
            const dive = makeDiveGl(canvas);
            const caption = document.getElementById('dive-caption');
            const show = work => {
                caption.innerHTML = `Computed live by your GPU: <b>${countText(work)} iterations</b> so far`;
            };
            const stopFrames = runDive(dive, show, work => { lastFrameWork = work; });
            return () => {
                stopFrames();
                setTimeout(() => dive.release(), FADE_MS);  // meanwhile, the last frame stays under the fade
            };
        }

        // As soon as the page opens: the dive, or a still picture
        function start() {
            const canvas = document.getElementById('dive');
            if (!canvas) return;
            const ratio = Math.min(window.devicePixelRatio || 1, MAX_PIXEL_RATIO);
            const probe = document.createElement('canvas').getContext('webgl2');  // does the page give WebGL 2?
            probe?.getExtension('WEBGL_lose_context')?.loseContext();
            if (!probe) {
                stillPicture(canvas);
            } else if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
                canvas.width = Math.round(canvas.clientWidth * ratio);
                canvas.height = Math.round(canvas.clientHeight * ratio);
                const dive = makeDiveGl(canvas);
                dive.draw(diveView(0.6 * LOOP_MS));  // one still frame, deep enough to show the valley
                stopDive = () => setTimeout(() => dive.release(), FADE_MS);
            } else if (workersDrawWebGL2()) {
                stopDive = inWorker(canvas, document.getElementById('dive-count'), ratio);
            } else {
                stopDive = inPage(canvas, ratio);
            }
        }

        // Once Python and its packages are in (demo_page.js): how long plain Python would take for the last frame
        function showPythonLine() {
            if (!lastFrameWork) return;  // no dive: nothing to compare
            const seconds = Math.max(1, Math.round(lastFrameWork / PYTHON_SPEED));
            document.getElementById('python-line').textContent =
                `Plain Python would need about ${seconds} s for one frame of this.`;
        }

        // When the page starts, or fails: no more frames, then the context given back once the loading screen has
        // faded (demo_page.css): meanwhile, the last frame stays on screen
        function stop() {
            stopDive?.();
            stopDive = null;
        }

        start();
        return {showPythonLine, stop, frameTimes: null};
    })();
}

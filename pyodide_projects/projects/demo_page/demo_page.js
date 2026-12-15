// The shell of a demo's own page (../mandelbench/): the demo runs in a canvas that takes the whole window, with a
// loading screen meanwhile. Nothing of the playground shows, but the page reuses its loader (the wheel's name is
// there only) and the demo's files, where the playground serves them.
//
// A page declares its demo, then includes the playground's loader, its canvas setup, and this file:
//     <script>const DEMO = {folder: 'explorables/mandelbench', file: 'mandelbench.py', firstVisitBytes: 14.8e6};</script>
//     <script src="../playground/js/pyodide_loader.js"></script>
//     <script src="../playground/js/emscripten_canvas.js"></script>
//     <script src="../demo_page/demo_page.js"></script>
// and holds these elements: #loader (the loading screen), #bar-fill, #percent, #status, #error, and the #canvas.
// Optional fields of DEMO:
//     alone: true                  a demo of one file, in a folder of other demos: no manifest.json to fetch
//     packages: ['opencv-python']  Pyodide packages beyond NumPy, as examples.json lists them for the playground
//     waitFirstFrame: true         the loading screen stays until Dear ImGui has drawn (a slow first frame)

const DEMO_FILES = '../playground/examples';  // where the playground serves the demos' folders
var pyodide;  // set by the playground's loader. A var: also window.pyodide, for the console and the test tools

// =====================================================================================================================
// The progress: the bytes as they arrive (Pyodide fetches its files through fetch() too), against what a first visit
// downloads before the demo starts (DEMO.firstVisitBytes: the console prints the count at the end of each load).
// The method is the Minard page's.
// =====================================================================================================================
const DOWNLOAD_SHARE = 0.9;  // the downloads fill the bar up to here: the rest is the demo's start
const WASM_WEIGHT = 0.36;  // a .wasm file travels compressed about three to one: counted as on the wire
// A file fetched with an integrity check (Pyodide's packages) comes in one piece, once checked: meanwhile, it is
// credited by time, at the pace measured when it started
const CHECKED_SIZES = {'numpy-': 2.91e6, 'micropip-': 0.12e6};
const pending = new Map();  // url -> [start (s), bytes expected, pace at the start]
const paces = [];  // [seconds, bytes]: the last 15 seconds
let countedBytes = 0, pace = 0, started = false;

const realFetch = window.fetch.bind(window);
window.fetch = async (...args) => {
    const url = String(args[0]?.url ?? args[0]);
    if (args[1]?.integrity) {
        const name = url.split('/').pop();
        const size = Object.entries(CHECKED_SIZES).find(([start]) => name.startsWith(start))?.[1] ?? 0;
        pending.set(url, [performance.now() / 1000, size, pace]);
    }
    const response = await realFetch(...args).catch(e => { pending.delete(url); throw e; });
    if (!response.body) { pending.delete(url); return response; }
    const weight = response.url.endsWith('.wasm') ? WASM_WEIGHT : 1.0;
    const counted = response.body.pipeThrough(new TransformStream({
        transform(chunk, controller) { countedBytes += chunk.byteLength * weight; controller.enqueue(chunk); },
        flush() { pending.delete(url); },
    }));
    return new Response(counted, {status: response.status, statusText: response.statusText, headers: response.headers});
};

function showProgress() {
    const now = performance.now() / 1000;
    let credited = 0;
    for (const [start, size, startPace] of pending.values()) credited += Math.min(0.95 * size, (now - start) * startPace);
    const bytes = countedBytes + credited;
    paces.push([now, bytes]);
    while (paces.length > 2 && now - paces[0][0] > 15) paces.shift();
    pace = (bytes - paces[0][1]) / Math.max(now - paces[0][0], 1e-3);
    const percent = started ? 100 : 100 * DOWNLOAD_SHARE * Math.min(1, bytes / DEMO.firstVisitBytes);
    document.getElementById('bar-fill').style.width = `${percent}%`;
    document.getElementById('percent').textContent = `${Math.round(percent)}%`;
}
const progressTimer = setInterval(showProgress, 200);

// =====================================================================================================================
// What the playground's loader calls (its page has a banner and an error window: here, the loading screen)
// =====================================================================================================================
function showLoadingModal() {}
function hideLoadingModal() {}
function updateProgress(percent, text) {  // the loader's own percentage is an estimate: only its text is shown
    document.getElementById('status').textContent = text;
}
function displayError(message) {
    window.loaderDive?.stop();
    const error = document.getElementById('error');
    error.textContent += message + '\n';
    error.hidden = false;
}

// =====================================================================================================================
// The demo: its folder into Pyodide's file system, at the place the playground gives it, then its file runs as
// `python file.py` would (its folder first on sys.path, __main__.__file__ its path)
// =====================================================================================================================
async function installDemoFolder() {
    const url = `${DEMO_FILES}/${DEMO.folder}`;
    const files = DEMO.alone ? [] : await (await fetch(`${url}/manifest.json`)).json();
    await Promise.all([...files, DEMO.file].map(async (file) => {
        const response = await fetch(`${url}/${file}`);
        if (!response.ok) throw new Error(`${file}: HTTP ${response.status}`);
        const path = `/home/pyodide/${DEMO.folder}/${file}`;
        pyodide.FS.mkdirTree(path.substring(0, path.lastIndexOf('/')));
        pyodide.FS.writeFile(path, new Uint8Array(await response.arrayBuffer()));
    }));
}

async function installDemoPackages() {
    const micropip = pyodide.pyimport('micropip');
    for (const name of DEMO.packages ?? []) {
        updateProgress(0, `Installing ${name}…`);
        await micropip.install(name);
    }
}

async function runDemo() {
    const folder = `/home/pyodide/${DEMO.folder}`;
    const path = `${folder}/${DEMO.file}`;
    pyodide.setStdout({batched: (line) => console.log(line)});
    pyodide.setStderr({batched: (line) => { console.error(line); displayError(line); }});
    pyodide.runPython(`import sys\nsys.path.insert(0, ${JSON.stringify(folder)})\n` +
                      `sys.modules['__main__'].__file__ = ${JSON.stringify(path)}`);
    await pyodide.runPythonAsync(pyodide.FS.readFile(path, {encoding: 'utf8'}), {filename: path});
}

const nextFrame = () => new Promise(resolve => requestAnimationFrame(resolve));

// A demo whose first frame is slow (rich_md with LaTeX) keeps the loading screen until Dear ImGui has drawn one
// (DEMO.waitFirstFrame), FIRST_FRAME_WAIT_MS at most
const FIRST_FRAME_WAIT_MS = 15000;
const FRAMES_DRAWN = 'from imgui_bundle import imgui\nimgui.get_frame_count() if imgui.get_current_context() else 0';
async function waitForFirstFrame() {
    const end = performance.now() + FIRST_FRAME_WAIT_MS;
    while (pyodide.runPython(FRAMES_DRAWN) < 2 && performance.now() < end) await nextFrame();
}

// Dear ImGui draws with WebGL 2 in a browser. A few browsers give no such context: an old one, or one that does not
// trust the machine's graphics driver (in a virtual machine, for instance). The demo could not show anything there.
const NO_WEBGL2 = 'This page draws with WebGL 2, and this browser gives none on this machine. Another browser may.';
function hasWebGL2() {
    const gl = document.createElement('canvas').getContext('webgl2');  // not the page's canvas: it keeps its context
    gl?.getExtension('WEBGL_lose_context')?.loseContext();  // the test's context is given back at once
    return gl !== null;
}

async function startDemoPage() {
    try {
        if (!hasWebGL2()) {  // said before anything is downloaded
            clearInterval(progressTimer);
            document.getElementById('percent').textContent = '';
            document.querySelector('#loader .hint').hidden = true;
            updateProgress(0, NO_WEBGL2);
            return;
        }
        await window.loaderBeforeDownloads?.();  // a loading screen whose first picture comes first (../mandeltour/)
        await loadPyodideAndPackages();  // the playground's loader (../playground/js/pyodide_loader.js)
        if (!pyodide) return;  // it failed, and said why (displayError)
        await passCanvasToPyodide();  // ../playground/js/emscripten_canvas.js
        await installDemoPackages();
        updateProgress(0, 'Loading the demo…');
        window.loaderDive?.showPythonLine();  // a page with a dive on its loading screen (../mandelbench/)
        await installDemoFolder();
        console.log(`Bytes counted before the demo starts: ${Math.round(countedBytes)} (DEMO.firstVisitBytes, on a first visit)`);
        await window.loaderHold?.();  // a loading screen that the visitor may hold, to read (../mandeltour/)
        updateProgress(0, 'Starting…');
        await runDemo();
        for (let i = 0; i < 3; i++) await nextFrame();  // the demo has drawn: the loading screen leaves
        if (DEMO.waitFirstFrame) await waitForFirstFrame();
        started = true;
        showProgress();
        clearInterval(progressTimer);
        const loader = document.getElementById('loader');
        window.loaderDive?.stop();
        loader.classList.add('leaving');  // a short fade (demo_page.css)
        setTimeout(() => loader.remove(), 400);
    } catch (error) {
        console.error(error);
        displayError(String(error));
    }
}

startDemoPage();

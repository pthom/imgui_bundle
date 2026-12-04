// A Web Worker of python_speed.py, in a browser: it runs the C++ of mandel_kernel.cpp, compiled as a standalone
// WebAssembly module (mandel_kernel_standalone.wasm), on its own core.
//
// Messages it receives:
//   {wasm}                                                  the module, once
//   {job, left, top, pixelSize, width, height, maxIter, bands, lanes}  bands of rows of a picture to compute
//                                                           lanes: with the kernel that computes 8 pixels together
// Messages it sends, for each band, as soon as it is done:
//   {job, row0, row1, iterations, lastAbsZ, end}   end: when the band was done, in ms since 1970 (as the page's clock)

let kernel = null;  // the module's exports, once compiled
const waiting = [];  // the jobs received before
let picture = null;  // the arrays the C++ fills, in the module's memory, for a whole picture

onmessage = async (event) => {
    const message = event.data;
    if (message.wasm) {
        const imports = {env: {emscripten_notify_memory_growth: () => {}}};
        kernel = (await WebAssembly.instantiate(message.wasm, imports)).instance.exports;
        kernel._initialize();
        waiting.splice(0).forEach(run);
    } else if (kernel === null) {
        waiting.push(message);
    } else {
        run(message);
    }
};

function run(job) {
    const k = kernel, bytes = job.width * job.height * 4;  // 4 bytes per pixel: an int, or a float
    if (picture === null || picture.bytes !== bytes) {
        if (picture !== null) {
            k.free(picture.iterations);
            k.free(picture.lastAbsZ);
        }
        picture = {bytes, iterations: k.malloc(bytes), lastAbsZ: k.malloc(bytes)};
    }
    const fill = job.lanes ? k.mandelbrot_lanes : k.mandelbrot;
    for (const [row0, row1] of job.bands) {
        fill(job.left, job.top, job.pixelSize, job.width, row0, row1, job.maxIter, picture.iterations,
             picture.lastAbsZ);
        const start = row0 * job.width * 4, end = row1 * job.width * 4;  // the band, in bytes
        // When it was done: microseconds since 1970, as a string (Safari can corrupt a fractional number in Python)
        const done = String(Math.round((performance.timeOrigin + performance.now()) * 1000));
        const result = {
            job: job.job, row0, row1, end: done,
            iterations: new Int32Array(k.memory.buffer.slice(picture.iterations + start, picture.iterations + end)),
            lastAbsZ: new Float32Array(k.memory.buffer.slice(picture.lastAbsZ + start, picture.lastAbsZ + end)),
        };
        postMessage(result, [result.iterations.buffer, result.lastAbsZ.buffer]);
    }
}

// A Web Worker of Your turn's C++ track, in a browser: it runs the visitor's mandelbrot() and the official one, on
// its own core. As bench_worker.js does for the benchmark, with three more things:
//   - two modules at once, by name: "official" (bench_kernel_standalone.wasm) and "yours" (the visitor's, compiled
//     by bench_cpp_compiler.js). The page times them in turn, on the same workers;
//   - what the visitor's code prints (printf, std::cout), collected per band;
//   - a crash (out of bounds, abort()) sent back as an error, instead of a silent worker.
//
// Messages it receives:
//   {module, wasm}                                         a module, under its name ("official", "yours")
//   {job, module, function, left, top, pixelSize, width, height, maxIter, bands, repeat}  bands of rows to compute,
//          with a function of the module: "mandelbrot", "mandelbrot_lanes"... repeat: a timed sample computes its
//          bands this many times, and sends the last
// Messages it sends, for each band, as soon as it is done:
//   {job, kind: "band", row0, row1, iterations, lastAbsZ, end, printed, lines}
//                                         printed: its text (PRINTED_MAX_CHARS at most), lines: how many it printed
//   {job, kind: "error", error, printed}  the band crashed: the worker computes no more of this job
//   {kind: "load error", error}           a module could not start: its jobs will never come

const PRINTED_MAX_CHARS = 20000;  // per band: the page shows 200 lines at most
const kernels = {};  // by module name: the module's exports, once compiled
const waiting = [];  // the jobs received while their module compiles
const pictures = {};  // by module name: the arrays the C++ fills, in the module's memory, for a whole picture
let printed = "", lines = 0;  // what the band being computed printed so far
const decoder = new TextDecoder();

onmessage = async (event) => {
    const message = event.data;
    if (message.wasm) {
        delete kernels[message.module];  // the jobs sent from now on wait for the new module
        delete pictures[message.module];  // the arrays lived in the old module's memory
        try {
            const module = await WebAssembly.compile(message.wasm);
            const host = new Host(module);
            const instance = await WebAssembly.instantiate(module, host.imports);
            host.memory = instance.exports.memory;
            instance.exports._initialize();
            kernels[message.module] = instance.exports;
        } catch (error) {
            postMessage({kind: "load error", error: String(error)});
            return;
        }
        waiting.splice(0).forEach(safely);
    } else {
        safely(message);
    }
};

// Any error while a job runs comes back as the job's error: a job never stays silent
function safely(job) {
    try {
        received(job);
    } catch (error) {
        postMessage({job: job.job, kind: "error", error: `In the worker: ${error}`, printed});
    }
}

function received(job) {
    if (kernels[job.module] === undefined)
        waiting.push(job);
    else
        run(job);
}

function run(job) {
    const k = kernels[job.module], bytes = job.width * job.height * 4;  // 4 bytes per pixel: an int, or a float
    let picture = pictures[job.module];
    if (picture === undefined || picture.bytes !== bytes) {
        if (picture !== undefined) {
            k.free(picture.iterations);
            k.free(picture.lastAbsZ);
        }
        picture = pictures[job.module] = {bytes, iterations: k.malloc(bytes), lastAbsZ: k.malloc(bytes)};
    }
    const fill = k[job.function];
    try {
        for (let again = 1; again < (job.repeat || 1); again++)
            for (const [row0, row1] of job.bands)
                fill(job.left, job.top, job.pixelSize, job.width, row0, row1, job.maxIter, picture.iterations,
                     picture.lastAbsZ);
    } catch (error) {
        postMessage({job: job.job, kind: "error", error: String(error), printed});
        delete pictures[job.module];
        return;
    }
    for (const [row0, row1] of job.bands) {
        printed = "";
        lines = 0;
        try {
            fill(job.left, job.top, job.pixelSize, job.width, row0, row1, job.maxIter, picture.iterations,
                 picture.lastAbsZ);
        } catch (error) {
            postMessage({job: job.job, kind: "error", error: String(error), printed});
            delete pictures[job.module];  // a crash may have left the module's memory in any state
            return;
        }
        const start = row0 * job.width * 4, end = row1 * job.width * 4;  // the band, in bytes
        // When it was done: microseconds since 1970, as a string (Safari can corrupt a fractional number in Python)
        const done = String(Math.round((performance.timeOrigin + performance.now()) * 1000));
        const result = {
            job: job.job, kind: "band", row0, row1, end: done, printed, lines,
            iterations: new Int32Array(k.memory.buffer.slice(picture.iterations + start, picture.iterations + end)),
            lastAbsZ: new Float32Array(k.memory.buffer.slice(picture.lastAbsZ + start, picture.lastAbsZ + end)),
        };
        postMessage(result, [result.iterations.buffer, result.lastAbsZ.buffer]);
    }
}

// The functions a module asks of its host. The official module asks none. The visitor's asks a few of WASI's when it
// prints: printing works, and the rest (files, the clock...) is refused
class Host {
    constructor(module) {
        this.memory = null;  // the instance's, once made
        const wasi = {
            fd_write: (fd, iovs, count, written) => this.write(iovs, count, written),  // printf, std::cout
            fd_fdstat_get: (fd, stat) => this.terminal(stat),
            proc_exit: (code) => { throw new Error(`exit(${code}) was called`); },
        };
        const ENOSYS = 52;  // WASI's "not supported"
        this.imports = {};
        for (const {module: from, name, kind} of WebAssembly.Module.imports(module)) {
            if (kind !== "function")
                continue;
            this.imports[from] ??= {};
            this.imports[from][name] = (from === "wasi_snapshot_preview1" && wasi[name]) || (() => ENOSYS);
        }
    }

    view() { return new DataView(this.memory.buffer); }

    // The text, in pieces: appended to the band's
    write(iovs, count, written) {
        let total = 0;
        for (let i = 0; i < count; i++) {
            const pointer = this.view().getUint32(iovs + 8 * i, true);
            const length = this.view().getUint32(iovs + 8 * i + 4, true);
            const text = decoder.decode(new Uint8Array(this.memory.buffer, pointer, length), {stream: true});
            lines += text.split("\n").length - 1;
            if (printed.length < PRINTED_MAX_CHARS)
                printed += text.slice(0, PRINTED_MAX_CHARS - printed.length);
            total += length;
        }
        this.view().setUint32(written, total, true);
        return 0;
    }

    // stdout is a terminal: the C library then sends each line as it ends
    terminal(stat) {
        this.view().setUint8(stat, 2);  // a character device
        this.view().setUint16(stat + 2, 0, true);  // its flags
        this.view().setBigUint64(stat + 8, 0xffffffffffffffffn, true);  // its rights: all
        this.view().setBigUint64(stat + 16, 0xffffffffffffffffn, true);
        return 0;
    }
}

// A module Worker of mandelbench.py, in a browser: it compiles the visitor's C++ (Your turn) to WebAssembly.
// The compiler is clang, built for WebAssembly by YoWASP (https://yowasp.org). It is fetched at the first compile,
// 17.5 MB from jsDelivr, then kept in the browser's cache. While it is loaded, it takes several hundred MB: the page
// ends this worker when it is idle.
//
// Messages it receives:
//   {compile, compilerUrl, source, args, output}  compile: an id; compilerUrl: the compiler's bundle.js;
//                                                 source: the file your_code.cpp; output: the module's file name
// Messages it sends:
//   {compile, kind: "progress", done, total}  the download's progress, in bytes
//   {compile, kind: "done", wasm, log}        the module (null: it did not compile), and clang's messages
//   {compile, kind: "error", error}           the compiler could not be loaded

let compiler = null;  // the compiler's module, once loaded and its files fetched

onmessage = async ({data: job}) => {
    const progress = ({doneLength, totalLength}) =>
        postMessage({compile: job.compile, kind: "progress", done: doneLength, total: totalLength});
    try {
        if (compiler === null) {
            const loaded = await import(job.compilerUrl);
            // Its files fetched first, by a run that reports their bytes (runClang does not pass fetchProgress on)
            const quiet = () => {};
            await loaded.runLLVM(["clang", "--version"], {}, {stdout: quiet, stderr: quiet, fetchProgress: progress});
            compiler = loaded;
        }
    } catch (error) {
        postMessage({compile: job.compile, kind: "error", error: String(error)});
        return;
    }
    let log = "";
    const decoder = new TextDecoder();
    const collect = (bytes) => { if (bytes) log += decoder.decode(bytes, {stream: true}); };
    let files = null;
    try {
        files = await compiler.runClang(job.args, {"your_code.cpp": job.source}, {stdout: collect, stderr: collect});
    } catch (error) {  // a compile error: clang exits with a code, its messages are in the log
        if (!log && error.code === undefined) {  // not clang's exit: its download, or its start, failed
            postMessage({compile: job.compile, kind: "error", error: String(error)});
            return;
        }
    }
    const wasm = files?.[job.output] ?? null;
    postMessage({compile: job.compile, kind: "done", wasm, log}, wasm ? [wasm.buffer] : []);
};

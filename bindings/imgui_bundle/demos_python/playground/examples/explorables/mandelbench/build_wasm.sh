#!/usr/bin/env bash
# Compiles bench_kernel.cpp to WebAssembly, for mandelbench.py in a browser. Run it after a change to the C++,
# and keep the two .wasm files beside the demo:
#   bench_kernel.wasm             a side module, loaded by ctypes in Pyodide (the C++ strategy)
#   bench_kernel_standalone.wasm  a standalone module, for the Web Workers (the C++ on all the cores, bench_worker.js)
# -msimd128: WebAssembly SIMD (2 doubles at once), which mandelbrot_lanes() uses. Every current browser has it.
# Needs Emscripten (emsdk 5.0.4 for Pyodide 314), in $EMSDK or ~/emsdk.
set -euo pipefail
cd "$(dirname "$0")"
source "${EMSDK:-$HOME/emsdk}/emsdk_env.sh" > /dev/null 2>&1
em++ -O3 -msimd128 -sSIDE_MODULE=1 -fPIC bench_kernel.cpp -o bench_kernel.wasm
em++ -O3 -msimd128 bench_kernel.cpp -o bench_kernel_standalone.wasm --no-entry -sSTANDALONE_WASM \
    -sALLOW_MEMORY_GROWTH -sEXPORTED_FUNCTIONS=_mandelbrot,_mandelbrot_lanes,_malloc,_free
chmod 644 bench_kernel.wasm bench_kernel_standalone.wasm
ls -l bench_kernel.wasm bench_kernel_standalone.wasm

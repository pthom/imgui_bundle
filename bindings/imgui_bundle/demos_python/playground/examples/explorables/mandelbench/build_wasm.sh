#!/usr/bin/env bash
# Compiles mandel_kernel.cpp to WebAssembly, for mandelbench.py in a browser. Run it after a change to the C++,
# and keep the two .wasm files beside the demo:
#   mandel_kernel.wasm             a side module, loaded by ctypes in Pyodide (the C++ strategy)
#   mandel_kernel_standalone.wasm  a standalone module, for the Web Workers (the C++ on all the cores, mandel_worker.js)
# -msimd128: WebAssembly SIMD (2 doubles at once), which mandelbrot_lanes() uses. Every current browser has it.
# Needs Emscripten (emsdk 5.0.4 for Pyodide 314), in $EMSDK or ~/emsdk.
set -euo pipefail
cd "$(dirname "$0")"
source "${EMSDK:-$HOME/emsdk}/emsdk_env.sh" > /dev/null 2>&1
em++ -O3 -msimd128 -sSIDE_MODULE=1 -fPIC mandel_kernel.cpp -o mandel_kernel.wasm
em++ -O3 -msimd128 mandel_kernel.cpp -o mandel_kernel_standalone.wasm --no-entry -sSTANDALONE_WASM \
    -sALLOW_MEMORY_GROWTH -sEXPORTED_FUNCTIONS=_mandelbrot,_mandelbrot_lanes,_malloc,_free
chmod 644 mandel_kernel.wasm mandel_kernel_standalone.wasm
ls -l mandel_kernel.wasm mandel_kernel_standalone.wasm

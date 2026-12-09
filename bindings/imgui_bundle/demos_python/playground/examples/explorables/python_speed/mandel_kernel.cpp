// mandel_kernel.cpp: the C++ strategies of python_speed.py. Two versions of the Mandelbrot loop:
// - mandelbrot(): one pixel at a time, the same loops as plain Python. Used by "C++" and "C++ N threads".
// - mandelbrot_lanes(): 4 or 8 pixels together, with no branch inside the loop. Used by "C++ tuned".
//
// Both fill two NumPy arrays, through pointers. They are plain C++: no library, no Dear ImGui.
// On the desktop, python_speed.py compiles this file into a small library at its first run (mandelbench ships it
// prebuilt), and calls it with ctypes.
// In a browser, build_wasm.sh compiles it to WebAssembly beforehand.
#include <cmath>

#ifdef _WIN32
#define EXPORT extern "C" __declspec(dllexport)
#else
#define EXPORT extern "C"
#endif

// ::code One pixel at a time
// Fills the rows [row0, row1) of two images of `width` pixels per row:
//   iterations[i]: the number of iterations before |z| > 16 (max_iter when the pixel never escapes)
//   last_abs_z[i]: |z| at the last iteration (Python uses it to smooth the colors)
// (left, top) is the top left pixel in the plane, and pixel_size the size of a pixel.
// Threads can fill different rows at once.
EXPORT void mandelbrot(double left, double top, double pixel_size, int width, int row0, int row1, int max_iter,
                       int* iterations, float* last_abs_z)
{
    for (int row = row0; row < row1; ++row)
        for (int col = 0; col < width; ++col)
        {
            double cx = left + col * pixel_size, cy = top - row * pixel_size;  // c = cx + i cy
            double x = 0, y = 0, x2 = 0, y2 = 0;  // z = x + i y, and x^2, y^2
            int n = 0;
            while (n < max_iter && x2 + y2 <= 256.0)  // |z| <= 16, without a square root
            {
                y = 2 * x * y + cy;
                x = x2 - y2 + cx;
                x2 = x * x;
                y2 = y * y;
                ++n;
            }
            iterations[row * width + col] = n;
            last_abs_z[row * width + col] = (float)std::sqrt(x2 + y2);
        }
}
// ::endcode

// ::code Several pixels at once
// The same pixels, written for the CPU: same arguments, same results as mandelbrot().
// It computes 4 or 8 neighbor pixels together, with no branch inside the loop. The compiler can then use SIMD
// instructions, which compute several numbers at once (2 doubles with NEON or WebAssembly, 4 with AVX2).
// A pixel that escaped stops changing, and the others go on until all of them escaped. The width: 8 pixels or more.
EXPORT void mandelbrot_lanes(double left, double top, double pixel_size, int width, int row0, int row1,
                             int max_iter, int* iterations, float* last_abs_z)
{
    // The pixels computed together. Their values must fit in the processor's vector registers: 8 pixels fit on ARM
    // (32 registers) and with AVX2 (4 doubles per register). WebAssembly and x86 without AVX2 have 16 registers of
    // 2 doubles: 4 pixels fit. MSVC does not vectorize this loop at all, and 4 pixels already keep a core busy.
    // On x86, only clang with AVX2 gains from 8 pixels: gcc does better with 4 (measured).
#if defined(__wasm__) || (defined(_MSC_VER) && !defined(__clang__)) || \
    (defined(__x86_64__) && !(defined(__clang__) && defined(__AVX2__)))
    const int N = 4;
#else
    const int N = 8;
#endif
    for (int row = row0; row < row1; ++row)
        for (int col0 = 0; col0 < width; col0 += N)
        {
            if (col0 + N > width)  // the last pixels of a row are fewer than N: shift the block left onto them
                col0 = width - N;
            double cx[N], cy[N], x[N] = {}, y[N] = {}, x2[N] = {}, y2[N] = {};
            long long n[N] = {};  // 64 bits, like a double: the compiler packs both kinds into the same registers
            for (int k = 0; k < N; ++k)
            {
                cx[k] = left + (col0 + k) * pixel_size;
                cy[k] = top - row * pixel_size;
            }
            for (int i = 0; i < max_iter; ++i)
            {
                long long any_active = 0;
                for (int k = 0; k < N; ++k)
                {
                    long long active = x2[k] + y2[k] <= 256.0;  // 1 or 0: |z| <= 16
                    double new_y = 2 * x[k] * y[k] + cy[k];
                    double new_x = x2[k] - y2[k] + cx[k];
                    x[k] = active ? new_x : x[k];  // a choice, not a branch: both values are computed
                    y[k] = active ? new_y : y[k];
                    x2[k] = x[k] * x[k];
                    y2[k] = y[k] * y[k];
                    n[k] += active;
                    any_active |= active;
                }
                if (!any_active)
                    break;
            }
            for (int k = 0; k < N; ++k)
            {
                iterations[row * width + col0 + k] = (int)n[k];
                last_abs_z[row * width + col0 + k] = (float)std::sqrt(x2[k] + y2[k]);
            }
        }
}
// ::endcode

// The C++ steps of python_speed.py: the same loops as its Python step, compiled into a small library.
// Plain C++: no library, no Dear ImGui. Python calls it through ctypes, with pointers to two numpy arrays to fill.
#include <cmath>

#ifdef _WIN32
#define EXPORT extern "C" __declspec(dllexport)
#else
#define EXPORT extern "C"
#endif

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

// The JavaScript strategy of python_speed.py: the same two loops as mandel_kernel.cpp, in plain JavaScript.
// No WebAssembly, no library: the browser compiles this function while it runs (its JIT).
// It fills two typed arrays of width x height:
//   iterations[i]: the number of iterations before |z| > 16 (maxIter when the pixel never escapes)
//   lastAbsZ[i]: |z| at the last iteration (Python uses it to smooth the colors)
// (left, top) is the top left pixel in the plane, and pixelSize the size of a pixel.
function mandelbrot(left, top, pixelSize, width, height, maxIter, iterations, lastAbsZ) {
    for (let row = 0; row < height; row++)
        for (let col = 0; col < width; col++) {
            const cx = left + col * pixelSize, cy = top - row * pixelSize;  // c = cx + i cy
            let x = 0, y = 0, x2 = 0, y2 = 0;  // z = x + i y, and x^2, y^2
            let n = 0;
            while (n < maxIter && x2 + y2 <= 256.0) {  // |z| <= 16, without a square root
                y = 2 * x * y + cy;
                x = x2 - y2 + cx;
                x2 = x * x;
                y2 = y * y;
                n++;
            }
            iterations[row * width + col] = n;
            lastAbsZ[row * width + col] = Math.sqrt(x2 + y2);
        }
}

// A slideshow of the app on a demo page's loading screen (../rotor-dashboard/): a few captures, one after the other,
// while Python downloads. The pictures come before Pyodide's files (window.loaderBeforeDownloads, awaited by
// demo_page.js), so that they show at once.
//
// The page includes this file in its <head>, holds a #slides element in its #loader, and calls
//     startSlides(['slides/1.jpg', 'slides/2.jpg', 'slides/3.jpg']);
// once that element exists.

const SLIDE_MS = 3000;  // each picture stays this long
const SLIDES_WAIT_MS = 6000;  // Pyodide's downloads wait for the pictures this long at most (a slow network)

function startSlides(files) {
    const box = document.getElementById('slides');
    const dots = document.createElement('div');
    dots.id = 'slide-dots';
    box.after(dots);
    const images = files.map((file, i) => {
        const img = document.createElement('img');
        img.src = file;
        img.alt = '';
        img.classList.toggle('on', i === 0);
        box.append(img);
        dots.append(document.createElement('span'));
        return img;
    });
    dots.firstChild.classList.add('on');

    let shown = 0;
    setInterval(() => {
        shown = (shown + 1) % images.length;
        images.forEach((img, i) => img.classList.toggle('on', i === shown));
        [...dots.children].forEach((dot, i) => dot.classList.toggle('on', i === shown));
    }, SLIDE_MS);

    const loaded = Promise.all(images.map(img => img.decode().catch(() => {})));  // a missing picture: no wait
    window.loaderBeforeDownloads = () => Promise.race([loaded, new Promise(r => setTimeout(r, SLIDES_WAIT_MS))]);
}

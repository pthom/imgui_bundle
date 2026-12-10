// The tour's loading screen: a fact about the Mandelbrot set, with a picture, while Python loads.
// The facts and their sources: _plans/python_speed/mandeltour_loading__findings.md (the top 10, in its ranking).
// The pictures of our own views are renders of the tour (pics/), the photos are free ones, credited under each fact.
//
// A load starts on a random fact, not the last visit's. Each fact stays as long as it takes to read, then the next
// comes. A tap on the fact skips it. "Pause" holds it, with arrows for the others: when Python is ready
// meanwhile, the loader stays, and its button becomes "Start the tour" (window.loaderHold, called by
// ../demo_page/demo_page.js before the tour starts).

const TS = ' ';  // a thin space, in large figures
const WORDS_PER_SECOND = 4.5;  // a fact stays this long to read, MIN_FACT_MS at least
const MIN_FACT_MS = 3000;
const LAST_FACT_KEY = 'mandeltour_last_fact';  // localStorage: the fact a visit started with
const HOLD_LABEL = 'Pause';  // the button that holds the fact, and the loader (after a pause glyph, drawn in CSS)

const PICTURES = {
    whole: {src: 'pics/whole.webp', credit: 'Picture: our tour, the whole set'},
    neck: {src: 'pics/neck.webp', credit: 'Picture: our tour, the neck at c = -0.75', counts: true},
    king: {src: 'pics/king.webp', credit: 'Picture: our tour, The Sun King, zoom 10^28'},
    doublesEnd: {src: 'pics/doubles_end.webp', credit: 'Picture: our tour, around i, zoom 3×10^13'},
    seahorse: {src: 'pics/seahorse.webp', credit: 'Picture: our tour, Seahorse valley, zoom 10^9'},
    fibonacci: {src: 'pics/fibonacci.webp', credit: 'Picture: our tour, bulbs along the heart\'s edge'},
    fabric: {src: 'pics/fabric.webp', credit: 'Picture: our tour, The Sun King, zoom 10^24'},
    printout: {printout: 'pics/printout.txt', credit: 'Picture: a 1980-style printout of the set, drawn by our tour\'s rule'},
    brooksMatelski: {src: 'pics/brooks_matelski.webp', fit: 'contain', background: '#fff',
                     credit: 'A recreation of the 1978 printout, public domain (Elphaba, Wikimedia Commons)'},
    mandelbrotPhoto: {src: 'pics/mandelbrot_photo.webp', position: '50% 22%', credit: 'Photo: Steve Jurvetson, CC BY 2.0'},
};

// The top 10 of the findings, in their ranking
const FACTS = [
    {tag: 'Surprise', picture: 'neck', head: 'π is hidden in the neck.',
     text: `At c = -0.75 + ε·i, the number of steps before z escapes gives a good approximation of π. For ε = 0.00001, we have 314${TS}160 steps. As ε gets smaller, we get more digits of π!`,
     source: 'Klebanoff, Fractals 9(4), 2001', url: 'https://doi.org/10.1142/S0218348X01000828'},
    {tag: 'History', picture: 'printout', head: '"Do not clean off the dust specks, they are real."',
     text: 'Mandelbrot\'s first prints, in 1980, were full of specks. Staff kept cleaning them, so he posted that note.',
     source: 'Nina Samuel, The Visibility of Islands',
     url: 'http://www.bgc.bard.edu/research-forum/articles/214/the-visibility-of-islands'},
    {tag: 'The set', picture: 'whole', head: 'Nobody knows its area.',
     text: 'Counting pixels gives 1.50659. As of 10 December 2026, the best proven upper bound is 1.68.',
     source: 'Bittner et al., Involve, 2017', url: 'https://msp.org/involve/2017/10-4/p02.xhtml'},
    {tag: 'The set', picture: 'king', head: 'Copies of itself, everywhere.',
     text: 'Next to every point of its edge, there is a tiny copy of the whole set (often called a mini Mandelbrot). The Sun King tour ends in one.',
     source: 'McMullen, The Mandelbrot set is universal',
     url: 'https://people.math.harvard.edu/~ctm/papers/home/text/papers/muniv/muniv.pdf'},
    {tag: 'Computing', picture: 'doublesEnd', head: 'Ordinary numbers run out at a zoom of 10^13.',
     text: 'A double holds about 16 digits. Deeper, a standard algorithm renders blocky pictures, since neighboring pixels point to the same complex value.',
     source: 'IEEE 754 double precision', url: 'https://en.wikipedia.org/wiki/Double-precision_floating-point_format'},
    {tag: 'History', picture: 'brooksMatelski', head: 'The first picture was made of asterisks.',
     text: 'Robert Brooks and Peter Matelski printed it in 1978. Who saw the set first is still disputed.',
     source: 'Munafo, Mu-Ency', url: 'https://mrob.com/pub/muency/brooksandmatelski.html'},
    {tag: 'The set', picture: 'seahorse', head: 'Its edge is as rough as a line can be.',
     text: 'The boundary has dimension 2, like a surface (Shishikura, 1998). Whether it has an area of its own is still open.',
     source: 'Shishikura, Annals of Mathematics, 1998', url: 'https://annals.math.princeton.edu/articles/12909'},
    {tag: 'Mandelbrot', picture: 'mandelbrotPhoto', head: 'He invented the word "fractal".',
     text: 'Benoit Mandelbrot coined it in 1975, from the Latin fractus, "broken".',
     source: 'IBM, fractal geometry', url: 'https://www.ibm.com/history/fractal-geometry'},
    {tag: 'Surprise', picture: 'fibonacci', head: 'The bulbs count like Fibonacci.',
     text: 'The bulb with 3 spokes has period 3. Between two bulbs sits one whose period is their sum: 2, 3, 5, 8, 13...',
     source: 'Devaney, Amer. Math. Monthly, 1999', url: 'https://portal.mardi4nfdi.de/wiki/Item:Q2757360'},
    {tag: 'History', picture: 'fabric', head: '"The most complicated object in mathematics."',
     text: 'John Hubbard said it. A. K. Dewdney quoted him in Scientific American in 1985, with a program to draw it at home.',
     source: 'Dewdney, Scientific American, August 1985',
     url: 'https://www.scientificamerican.com/article/computer-recreations-1985-08/'},
];
// The π fact's picture counts the steps as ε shrinks
const NECK_COUNTS = [['0.01', '315'], ['0.001', `3${TS}143`], ['0.0001', `31${TS}417`], ['0.00001', `314${TS}160`]];

const facts = {
    current: 0,
    timer: 0,
    countTimer: 0,
    held: false,  // "Pause": the fact stays, and so does the loader once Python is ready
    pythonReady: false,
    starting: false,  // the tour starts: no more holding
    startTour: null,  // resolves window.loaderHold's promise
    printout: '',
};

function readMs(fact) {
    return Math.max(MIN_FACT_MS, (fact.head + ' ' + fact.text).split(/\s+/).length / WORDS_PER_SECOND * 1000);
}

function escapeHtml(text) {
    return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

function pictureLayer(picture) {
    const layer = document.createElement('div');
    layer.className = 'layer';
    if (picture.printout) {
        const pre = document.createElement('pre');
        pre.textContent = facts.printout;
        layer.appendChild(pre);
        return layer;
    }
    const img = document.createElement('img');
    img.src = picture.src;
    img.alt = '';
    img.style.objectFit = picture.fit || 'cover';
    img.style.objectPosition = picture.position || '50% 50%';
    if (picture.background) layer.style.background = picture.background;
    layer.appendChild(img);
    if (picture.counts) {
        const box = document.createElement('div');
        box.className = 'count';
        layer.appendChild(box);
        let k = 0;
        const show = () => { box.innerHTML = `${NECK_COUNTS[k][1]} steps<small>ε = ${NECK_COUNTS[k][0]}</small>`; };
        show();
        clearInterval(facts.countTimer);
        facts.countTimer = setInterval(() => { if (k < NECK_COUNTS.length - 1) { k++; show(); } }, 1100);
    }
    return layer;
}

function factHtml(fact) {
    return `<div class="tag">${fact.tag}</div><div class="head">${escapeHtml(fact.head)}</div>` +
           `<div class="text">${escapeHtml(fact.text)}</div>` +
           `<div class="credit">${escapeHtml(PICTURES[fact.picture].credit)}. Source: ` +
           `<a href="${fact.url}" target="_blank" rel="noopener">${escapeHtml(fact.source)}</a></div>`;
}

function keepFactHeight() {
    // The fact's box takes the tallest fact's height at this width: the column stays still from a fact to the next
    const box = document.getElementById('fact');
    const shown = box.innerHTML;
    box.style.minHeight = '';
    let tallest = 0;
    for (const fact of FACTS) {
        box.innerHTML = factHtml(fact);
        tallest = Math.max(tallest, box.offsetHeight);
    }
    box.innerHTML = shown;
    box.style.minHeight = `${tallest}px`;
}

function preload(index) {
    const picture = PICTURES[FACTS[index % FACTS.length].picture];
    if (picture.src) new Image().src = picture.src;
}

function showFact(index) {
    if (!document.getElementById('loader')) return stopFacts();  // the tour started
    facts.current = (index + FACTS.length) % FACTS.length;
    const fact = FACTS[facts.current];
    const picture = PICTURES[fact.picture];
    const frame = document.getElementById('fact-picture');
    const layer = pictureLayer(picture);
    frame.appendChild(layer);
    requestAnimationFrame(() => requestAnimationFrame(() => {
        frame.querySelectorAll('.layer.on').forEach(old => { old.classList.remove('on'); setTimeout(() => old.remove(), 600); });
        layer.classList.add('on');
    }));
    document.getElementById('fact').innerHTML = factHtml(fact);
    document.getElementById('fact-dots').innerHTML =
        FACTS.map((_, k) => `<i class="${k === facts.current ? 'on' : ''}"></i>`).join('');
    preload(facts.current + 1);
    clearTimeout(facts.timer);
    if (!facts.held) facts.timer = setTimeout(() => showFact(facts.current + 1), readMs(fact));
}

function stopFacts() {
    clearTimeout(facts.timer);
    clearInterval(facts.countTimer);
}

function showReadBar() {
    const bar = document.getElementById('read-bar');
    if (facts.starting) { bar.innerHTML = ''; return; }
    if (!facts.held) {
        bar.innerHTML = `<button data-action="hold"><span class="pause-glyph" aria-hidden="true"></span>${HOLD_LABEL}</button>`;
        return;
    }
    const middle = facts.pythonReady ? '<button class="go" data-action="start">Start the tour</button>'
                                     : '<button data-action="resume">Resume</button>';
    bar.innerHTML = '<button class="arrow" data-action="previous" aria-label="Previous fact">‹</button>' + middle +
                    '<button class="arrow" data-action="next" aria-label="Next fact">›</button>';
}

function onReadBar(event) {
    const action = event.target.closest('button')?.dataset.action;
    if (action === 'hold' || action === 'resume') {
        facts.held = action === 'hold';
        showReadBar();
        showFact(facts.current);  // its timer starts again, or stops
    } else if (action === 'previous' || action === 'next') {
        showFact(facts.current + (action === 'next' ? 1 : -1));
    } else if (action === 'start') {
        facts.starting = true;
        showReadBar();
        facts.startTour();
    }
}

// Called by demo_page.js once Python and the tour's files are loaded, before the tour starts: resolves at once,
// unless the visitor holds a fact. Then the loader stays until "Start the tour".
window.loaderHold = () => new Promise(resolve => {
    facts.pythonReady = true;
    facts.startTour = resolve;
    if (!facts.held) {
        facts.starting = true;
        resolve();
    } else {
        document.getElementById('status').textContent = 'Ready: start when you like';
    }
    showReadBar();
});

function firstFact() {
    let last = -1;
    try { last = Number(localStorage.getItem(LAST_FACT_KEY) ?? -1); } catch (error) { /* no storage: any fact */ }
    const known = last >= 0 && last < FACTS.length;
    let first = Math.floor(Math.random() * (FACTS.length - (known ? 1 : 0)));
    if (known && first >= last) first++;  // any fact but the last visit's
    try { localStorage.setItem(LAST_FACT_KEY, String(first)); } catch (error) { /* no storage */ }
    return first;
}

async function startFacts() {
    document.getElementById('read-bar').addEventListener('click', onReadBar);
    document.getElementById('fact').addEventListener('click', event => {
        if (!event.target.closest('a')) showFact(facts.current + 1);  // a tap skips the fact, not on its source link
    });
    try {  // 1.6 KB: fetched before the first fact, whichever it is
        facts.printout = (await (await fetch(PICTURES.printout.printout)).text()).replace(/^\s*\n+|\n+\s*$/g, '');
    } catch (error) { facts.printout = ''; }
    showReadBar();
    keepFactHeight();
    window.addEventListener('resize', keepFactHeight);
    showFact(firstFact());
}

startFacts();

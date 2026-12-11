// The tour's loading screen: a fact about the Mandelbrot set, with a picture, while Python loads.
// The facts, their sources and the pictures' credits come from the tour's own table (tour_facts.py, beside
// mandeltour.py), through facts.js (make_facts_json.py): the app's Facts page shows the same ones.
// The loader shows the ranked facts (the top 10), with its own sharper copies of the pictures (pics/, WebP).
//
// It loads in the page's head, after facts.js: the first fact is picked at once, and its picture is fetched before
// Pyodide's files (window.loaderBeforeDownloads, awaited by demo_page.js), so that it shows within a second or two
// on a slow network. The page calls startFacts() once the loader's elements exist.
//
// A load starts on a random fact, not the last visit's. Each fact stays as long as it takes to read, then the next
// comes. A tap on the fact skips it. "Pause" holds it, with arrows for the others: when Python is ready
// meanwhile, the loader stays, and its button becomes "Start the tour" (window.loaderHold, called by
// ../demo_page/demo_page.js before the tour starts).

const TS = ' ';  // a thin space, in large figures
const WORDS_PER_SECOND = 4.5;  // a fact stays this long to read, MIN_FACT_MS at least
const MIN_FACT_MS = 3000;
const LAST_FACT_KEY = 'mandeltour_last_fact';  // localStorage: the id of the fact a visit started with
const HOLD_LABEL = 'Pause';  // the button that holds the fact, and the loader (after a pause glyph, drawn in CSS)
const TOUR_FILES = '../playground/examples/explorables/mandeltour';  // the app's pictures: the fallback
const FIRST_PICTURE_WAIT_MS = 8000;  // Pyodide's downloads wait for the first picture this long at most (slow 3G)

// How the loader frames a picture, beyond its file and credit (keyed by the table's picture ids)
const PICTURE_LOOKS = {
    V2: {counts: true},  // the π fact: the steps, counted as ε shrinks
    P1: {position: '50% 22%'},  // a portrait: the face
    P3: {fit: 'contain', background: '#fff'},  // a printout: all of it
};
// The tag above a fact: its group, in short
const SHORT_GROUPS = {'The set itself': 'The set', 'Its history': 'History', 'Surprises': 'Surprise'};
const NECK_COUNTS = [['0.01', '315'], ['0.001', `3${TS}143`], ['0.0001', `31${TS}417`], ['0.00001', `314${TS}160`]];

let FACTS = [];  // facts.js's ranked facts, one per rank (B1 and B8 share a rank: one of them, at random)
let PICTURES = {};  // facts.js's pictures: {file, credit}, by id
let FIRST = 0;  // the fact a load starts with

const facts = {
    current: 0,
    timer: 0,
    countTimer: 0,
    held: false,  // "Pause": the fact stays, and so does the loader once Python is ready
    pythonReady: false,
    starting: false,  // the tour starts: no more holding
    startTour: null,  // resolves window.loaderHold's promise
    printout: '',
    printoutLoaded: Promise.resolve(),  // the printout's text, fetched with the first picture
};

function readMs(fact) {
    return Math.max(MIN_FACT_MS, (fact.title + ' ' + fact.text).split(/\s+/).length / WORDS_PER_SECOND * 1000);
}

function escapeHtml(text) {
    return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

function loaderCopy(file) {
    // The loader's copy of the app's picture: fact_whole.jpg is pics/whole.webp
    return `pics/${file.replace(/^fact_/, '').replace(/\.jpg$/, '.webp')}`;
}

function pictureLayer(pictureId) {
    const picture = {...PICTURES[pictureId], ...PICTURE_LOOKS[pictureId]};
    const layer = document.createElement('div');
    layer.className = 'layer';
    if (picture.file.endsWith('.txt')) {
        const pre = document.createElement('pre');
        pre.textContent = facts.printout;
        layer.appendChild(pre);
        return layer;
    }
    const img = document.createElement('img');
    img.src = loaderCopy(picture.file);
    img.onerror = () => { img.onerror = null; img.src = `${TOUR_FILES}/${picture.file}`; };  // no copy: the app's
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
    // The title and the text are HTML already (make_facts_json.py). The first source with a link: the app lists all
    const tag = SHORT_GROUPS[fact.group] ?? (fact.group.startsWith('Benoit Mandelbrot') ? 'Mandelbrot' : fact.group);
    const source = fact.sources.find(s => s.url) ?? fact.sources[0];
    const credit = PICTURES[fact.picture] ? `${escapeHtml(PICTURES[fact.picture].credit)}. ` : '';
    const link = !source ? '' : source.url
        ? `Source: <a href="${source.url}" target="_blank" rel="noopener">${escapeHtml(source.label)}</a>`
        : `Source: ${escapeHtml(source.label)}`;
    return `<div class="tag">${escapeHtml(tag)}</div><div class="head">${fact.title}</div>` +
           `<div class="text">${fact.text}</div><div class="credit">${credit}${link}</div>`;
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
    if (picture && !picture.file.endsWith('.txt')) new Image().src = loaderCopy(picture.file);
}

function showFact(index) {
    if (!document.getElementById('loader') || !FACTS.length) return stopFacts();  // the tour started, or no facts
    facts.current = (index + FACTS.length) % FACTS.length;
    const fact = FACTS[facts.current];
    const frame = document.getElementById('fact-picture');
    const layer = pictureLayer(fact.picture);
    frame.appendChild(layer);
    requestAnimationFrame(() => requestAnimationFrame(() => {
        frame.querySelectorAll('.layer.on').forEach(old => {
            old.classList.remove('on');
            setTimeout(() => old.remove(), 600);
        });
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
        const glyph = '<span class="pause-glyph" aria-hidden="true"></span>';
        bar.innerHTML = `<button data-action="hold">${glyph}${HOLD_LABEL}</button>`;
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
    let lastId = '';
    try { lastId = localStorage.getItem(LAST_FACT_KEY) ?? ''; } catch (error) { /* no storage: any fact */ }
    const choices = FACTS.map((_, k) => k).filter(k => FACTS[k].id !== lastId);  // any fact but the last visit's
    const first = choices[Math.floor(Math.random() * choices.length)];
    try { localStorage.setItem(LAST_FACT_KEY, FACTS[first].id); } catch (error) { /* no storage */ }
    return first;
}

function onePerRank(facts) {
    const byRank = new Map();
    for (const fact of facts) byRank.set(fact.rank, [...(byRank.get(fact.rank) ?? []), fact]);
    return [...byRank.values()].map(same => same[Math.floor(Math.random() * same.length)]);
}

function fetchFirstPicture() {
    // The first fact's picture (with a high priority), and the printout's text. Resolves once both are in.
    const printout = Object.values(PICTURES).find(picture => picture.file.endsWith('.txt'));
    facts.printoutLoaded = !printout ? Promise.resolve() : fetch(loaderCopy(printout.file))
        .then(response => response.text())
        .then(text => { facts.printout = text.replace(/^\s*\n+|\n+\s*$/g, ''); })  // the blank lines around it
        .catch(() => { facts.printout = ''; });
    const picture = PICTURES[FACTS[FIRST].picture];
    const imageLoaded = !picture || picture.file.endsWith('.txt') ? Promise.resolve() : new Promise(resolve => {
        const image = new Image();
        image.fetchPriority = 'high';
        image.onload = image.onerror = resolve;
        image.src = loaderCopy(picture.file);
    });
    return Promise.all([imageLoaded, facts.printoutLoaded]);
}

// Called by demo_page.js before it starts Pyodide's downloads: they wait for the first picture, a few seconds at most
let firstPictureLoaded = Promise.resolve();
window.loaderBeforeDownloads = () => Promise.race([
    firstPictureLoaded, new Promise(resolve => setTimeout(resolve, FIRST_PICTURE_WAIT_MS))]);

// Called by the page once the loader's elements exist
async function startFacts() {
    document.getElementById('read-bar').addEventListener('click', onReadBar);
    document.getElementById('fact').addEventListener('click', event => {
        if (!event.target.closest('a')) showFact(facts.current + 1);  // a tap skips the fact, not on its source link
    });
    showReadBar();
    if (!FACTS.length) {  // no facts: the loader shows its title and its progress only
        for (const id of ['fact-picture', 'read-bar']) document.getElementById(id).hidden = true;
        return;
    }
    await facts.printoutLoaded;
    keepFactHeight();
    window.addEventListener('resize', keepFactHeight);
    showFact(FIRST);
}

// In the head: the facts, the first pick, and its picture's download, before anything else
if (window.TOUR_FACTS) {
    FACTS = onePerRank(window.TOUR_FACTS.facts);
    PICTURES = window.TOUR_FACTS.pictures;
    FIRST = firstFact();
    firstPictureLoaded = fetchFirstPicture();
} else {
    console.error('The facts did not load (facts.js)');
}

// The words that a shared text may not hold: a short list of slurs and strong insults, in a few languages.
// It stops the obvious. The admin hides the rest (the "status" routes).
// Left out on purpose: the mild words, and the words that honest words hold ("computer" holds a French one).

// In ROT13, so that this file does not come up in a search for these words
const REFUSED_ROT13 = [
  "avttre", "avttn", "snttbg", "puvax", "tbbx", "jrgonpx", "genaal", "ergneq", "phag", "shpx", "ovgpu", "juber",
  "fyhg", "chffl", "anmv", "uvgyre", "xxx", "cbea", "cravf", "intvan", "qvyqb", "nffubyr", "nefrubyr", "arter",
  "obhtabhy", "lbhcva", "fnybcr", "raphyr", "pbaaneq", "pbaanffr", "gneybhmr", "uherafbua", "sbgmr", "fpuynzcr",
  "xnanxr", "jvpufre", "nefpuybpu", "fpujhpugry", "znevpba", "craqrwb", "sebpvb", "fgebamb", "inssnaphyb", "pnenyub",
  "ivnqb", "ohprgn", "cvqbe", "cvqne", "oylng", "oylnq",
];
const rot13 = (word: string) => word.replace(/[a-z]/g, (c) => String.fromCharCode((c.charCodeAt(0) - 97 + 13) % 26 + 97));
const REFUSED = REFUSED_ROT13.map(rot13);

// How a text is read: the letters that digits and signs stand for ("n4z1"), no accents, the letters only ("f.u.c.k")
const STANDS_FOR: Record<string, string> = { "0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s", "!": "i" };

export function holdsRefusedWord(text: string): boolean {
  const unaccented = text.toLowerCase().normalize("NFD");
  const letters = [...unaccented].map((c) => STANDS_FOR[c] ?? c).join("").replace(/[^a-z]/g, "");
  return REFUSED.some((word) => letters.includes(word));
}

"""Facts about the Mandelbrot set, for the tour's "Facts" page and for the loading page of mandeltour.

Each fact was checked against its sources (_plans/python_speed/mandeltour_loading__findings.md, Thu 10 Dec 2026).
A fact's text is markdown: *italic*, and nothing else. Its view, when it has one, is a place of the tour and the
short name of one of its views: "Go there" flies to it. The facts about the whole set have none (Pascal).
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Source:
    label: str  # the link's text
    url: str = ""  # empty: a reference with no link


@dataclass(frozen=True)
class Fact:
    id: str  # as in the findings: S for the set, H history, B Benoit Mandelbrot, U surprises, C computing
    group: str  # one of GROUPS
    title: str
    text: str  # markdown: *italic* only
    sources: tuple[Source, ...]
    view: tuple[str, str] | None = None  # a place of the tour and its view's short name: "Go there"
    picture: str = ""  # the findings' picture: V... a view of the tour, P... a free picture (the loader's)
    rank: int = 0  # 1 to 10: the loader shows a random pick among these. 0: not in the top 10.


GROUPS = ("The set itself", "Its history", "Benoit Mandelbrot (Warsaw 1924, Cambridge MA 2010)", "Surprises",
          "Computing")

FACTS = (
    # The set itself
    Fact("S1", GROUPS[0], "Nobody knows its area.",
         "Counting pixels gives 1.50659 (Förstemann, 2012). As of 10 December 2026, the best proven upper bound is "
         "1.68.",
         (Source("Munafo, pixel counting", "https://mrob.com/pub/muency/pixelcounting.html"),
          Source("Bittner, Cheong, Gates, Nguyen, Involve 10(4), 2017",
                 "https://msp.org/involve/2017/10-4/p02.xhtml")),
         None, "V1", rank=3),
    Fact("S2", GROUPS[0], "Its edge is as rough as a line can be.",
         "The boundary has Hausdorff dimension 2, like a surface (Shishikura, 1998). Whether it has an area of its "
         "own is still open.",
         (Source("Shishikura, Annals of Mathematics 147(2), 1998", "https://annals.math.princeton.edu/articles/12909"),),
         ("Seahorse valley", "spirals"), "V10", rank=7),
    Fact("S3", GROUPS[0], "It is all in one piece.",
         "Douady and Hubbard proved it in 1982. The specks around it are tied to it by threads too thin for a "
         "computer to see.",
         (Source("Douady and Hubbard, C. R. Acad. Sci. Paris 294, 1982 (cited in this proof)",
                 "https://www.math.brown.edu/jk17/mconn.pdf"),
          Source("Nina Samuel, The Visibility of Islands",
                 "http://www.bgc.bard.edu/research-forum/articles/214/the-visibility-of-islands")),
         None, "V13"),
    Fact("S4", GROUPS[0], "A famous open problem.",
         "Is the set \"locally connected\" (MLC)? Yoccoz proved it at all points but a special kind, part of his "
         "1994 Fields Medal work. Dudko and Lyubich proved it at the Feigenbaum point in 2023.",
         (Source("Heidelberg Laureate Forum on Yoccoz",
                 "https://heidelberg-laureate-forum.org/laureate/jean-christophe-yoccoz"),
          Source("Dudko and Lyubich, arXiv 2309.02107", "https://arxiv.org/abs/2309.02107")),
         ("Feigenbaum point", "bulbs"), "V5"),
    Fact("S5", GROUPS[0], "Copies of itself, everywhere.",
         "Next to every point of its edge, there is a tiny copy of the whole set (often called a mini Mandelbrot). "
         "The Sun King tour ends in one.",
         (Source("McMullen, The Mandelbrot set is universal, 2000",
                 "https://people.math.harvard.edu/~ctm/papers/home/text/papers/muniv/muniv.pdf"),),
         ("The Sun King", "The king and his court"), "V6", rank=4),
    Fact("S6", GROUPS[0], "A simple rule, infinite complexity.",
         "Start at z = 0 and repeat z = z^2 + c. If |z| ever gets greater than 2, it escapes forever, and c is "
         "considered outside of the set. This simple rule leads to an extraordinarily complex set.",
         (Source("Wikipedia, Mandelbrot set", "https://en.wikipedia.org/wiki/Mandelbrot_set"),),
         None, "V1"),
    Fact("S7", GROUPS[0], "Two shapes make 91% of it.",
         "The heart (a cardioid, area 3π/8) and the big disk (area π/16). All the rest, the hairs, bulbs and "
         "copies, is the other 9%.",
         (Source("Bittner et al., 2017 (the formulas)", "https://msp.org/involve/2017/10-4/p02.xhtml"),
          Source("the ratio 1.374 / 1.507: our own check")),
         None, "V1"),
    # Its history
    Fact("H1", GROUPS[1], "The theory is from 1918.",
         "Pierre Fatou and Gaston Julia studied these iterations by hand. Julia's memoir won the Grand Prix of the "
         "French Academy of Sciences.",
         (Source("MacTutor, Julia", "https://mathshistory.st-andrews.ac.uk/Biographies/Julia/"),
          Source("MacTutor, Fatou", "https://mathshistory.st-andrews.ac.uk/Biographies/Fatou/")),
         None, "P6"),
    Fact("H2", GROUPS[1], "Julia wrote it wounded.",
         "Shot in the face in 1915, he lost his nose. He wore a leather strap across his face for the rest of his "
         "life.",
         (Source("MacTutor, Julia", "https://mathshistory.st-andrews.ac.uk/Biographies/Julia/"),),
         None, "P6"),
    Fact("H3", GROUPS[1], "The first picture was made of asterisks.",
         "Robert Brooks and Peter Matelski printed it in 1978, in a paper on Kleinian groups. Who saw the set first "
         "is still disputed.",
         (Source("Munafo, Brooks and Matelski", "https://mrob.com/pub/muency/brooksandmatelski.html"),
          Source("Horgan, Scientific American, 1990",
                 "https://www.scientificamerican.com/article/mandelbrot-set-1990-horgan/")),
         None, "P3", rank=6),
    Fact("H4", GROUPS[1], "\"Do not clean off the dust specks, they are real.\"",
         "Mandelbrot's first prints (Harvard and IBM, 1980) were full of specks. Staff kept cleaning them, so he "
         "posted that note. The journal's printers removed them anyway.",
         (Source("Nina Samuel, The Visibility of Islands",
                 "http://www.bgc.bard.edu/research-forum/articles/214/the-visibility-of-islands"),
          Source("Mandelbrot, Annals NYAS 357, 1980",
                 "https://people.ucsc.edu/~rmont/classes/chao/2013/Orig_Papers/Mandelbrot.pdf")),
         None, "V13", rank=2),
    Fact("H5", GROUPS[1], "Mandelbrot thought it was in pieces.",
         "His 1980 paper calls the specks \"islands\". Douady and Hubbard proved them connected, and Douady proposed "
         "the name \"Mandelbrot set\".",
         (Source("Mandelbrot, 1980", "https://people.ucsc.edu/~rmont/classes/chao/2013/Orig_Papers/Mandelbrot.pdf"),
          Source("Nina Samuel, The Visibility of Islands",
                 "http://www.bgc.bard.edu/research-forum/articles/214/the-visibility-of-islands")),
         None, "V13"),
    Fact("H6", GROUPS[1], "\"The most complicated object in mathematics.\"",
         "John Hubbard said it. A. K. Dewdney quoted him in *Scientific American* in August 1985, with a program to "
         "draw the set at home.",
         (Source("Dewdney, Scientific American, August 1985",
                 "https://www.scientificamerican.com/article/computer-recreations-1985-08/"),),
         ("The Sun King", "The fabric of galaxies"), "V12", rank=10),
    # Benoit Mandelbrot
    Fact("B1", GROUPS[2], "He invented the word \"fractal\".",
         "In 1975, from the Latin *fractus*, \"broken\".",
         (Source("IBM, fractal geometry", "https://www.ibm.com/history/fractal-geometry"),),
         None, "P1", rank=8),
    Fact("B2", GROUPS[2], "\"Clouds are not spheres, mountains are not cones, coastlines are not circles.\"",
         "The opening of *The Fractal Geometry of Nature* (1982).",
         (Source("The book's introduction", "https://www.cut-the-knot.org/books/mandelbrot/intro.shtml"),),
         None, "P8"),
    Fact("B3", GROUPS[2], "How long is the coast of Britain?",
         "It depends on your ruler: the shorter it is, the longer the coast. His 1967 paper in *Science*.",
         (Source("Science 156, 1967", "https://ui.adsabs.harvard.edu/abs/1967Sci...156..636M/abstract"),),
         ("Seahorse valley", "spirals"), "V10"),
    Fact("B4", GROUPS[2], "A summer job that lasted 35 years.",
         "He came to IBM Research in 1958 for the summer, and stayed until 1993.",
         (Source("IBM, Benoit Mandelbrot", "https://www.ibm.com/history/benoit-mandelbrot"),
          Source("Frame, NAS memoir", "https://www.nasonline.org/wp-content/uploads/2024/06/mandelbrot-benoit.pdf")),
         None, "P1"),
    Fact("B6", GROUPS[2], "Julia was his teacher.",
         "His uncle showed him Julia's 1918 memoir around 1945. He disliked it, then came back to it 30 years later. "
         "At the École Polytechnique, one of his teachers was Gaston Julia himself.",
         (Source("MacTutor, Mandelbrot", "https://mathshistory.st-andrews.ac.uk/Biographies/Mandelbrot/"),
          Source("Frame, NAS memoir", "https://www.nasonline.org/wp-content/uploads/2024/06/mandelbrot-benoit.pdf")),
         None, "P6"),
    Fact("B7", GROUPS[2], "He survived the war in hiding.",
         "A Jewish family from Poland, they fled Paris for Tulle in 1939. He credited Tulle's people with saving his "
         "life.",
         (Source("Frame, NAS memoir", "https://www.nasonline.org/wp-content/uploads/2024/06/mandelbrot-benoit.pdf"),
          Source("Tablet", "https://www.tabletmag.com/jewish-arts-and-culture/books/114766/a-math-genius-sad-calculus")),
         None, "P1"),
    Fact("B8", GROUPS[2], "The \"B.\" stands for nothing.",
         "He added the middle initial himself.",
         (Source("The Guardian's obituary, on MacTutor",
                 "https://mathshistory.st-andrews.ac.uk/Obituaries/Mandelbrot_Guardian"),),
         None, "P1", rank=8),
    # Surprises
    Fact("U1", GROUPS[3], "π is hidden in the neck.",
         "At c = -0.75 + ε·i, the number of steps before z escapes gives a good approximation of π. For "
         "ε = 0.00001, we have 314 160 steps. As ε gets smaller, we get more digits of π!",
         (Source("Found by Dave Boll in 1991. Klebanoff, π in the Mandelbrot set, Fractals 9(4), 2001",
                 "https://doi.org/10.1142/S0218348X01000828"),
          Source("the counts: our own check")),
         ("The neck where π hides", ""), "V2", rank=1),
    Fact("U3", GROUPS[3], "The bulbs count like Fibonacci.",
         "The bulb with 3 spokes has period 3. Between two bulbs sits a bulb whose period is their sum: 2, 3, 5, 8, "
         "13...",
         (Source("Devaney, The Mandelbrot set, the Farey tree, and the Fibonacci sequence, Amer. Math. Monthly "
                 "106(4), 1999", "https://portal.mardi4nfdi.de/wiki/Item:Q2757360"),),
         ("The Fibonacci bulbs", "The Fibonacci bulbs"), "V3", rank=9),
    Fact("U4", GROUPS[3], "The road to chaos.",
         "On the left, each bulb is about 4.669 times smaller than the last: Feigenbaum's constant. They pile up at "
         "-1.4011551890..., found by Myrberg in 1962.",
         (Source("OEIS A218453", "https://oeis.org/A218453"), Source("OEIS A006890", "https://oeis.org/A006890")),
         ("Feigenbaum point", "bulbs"), "V5"),
    Fact("U5", GROUPS[3], "523 770 bulbs of period 20.",
         "The count of bulbs (and mini copies) of period n roughly doubles with each n. Period 25: 16 777 200.",
         (Source("OEIS A000740", "https://oeis.org/A000740"),),
         ("The Sun King", "The king and his court"), "V6"),
    Fact("U6", GROUPS[3], "A map of other fractals.",
         "Each point c has its own Julia set. Inside the set, it is in one piece. Outside, it is dust. Near some "
         "edge points, the set looks like that point's Julia set (Tan Lei, 1990).",
         (Source("A formal statement of Fatou and Julia's dichotomy",
                 "https://lean-lang.org/eval/problems/fatou_julia_dichotomy/"),
          Source("Tan Lei, 1990", "https://math.univ-angers.fr/~tanlei/papers/similarityMJ.pdf")),
         None, "V14"),
    Fact("U7", GROUPS[3], "The Buddhabrot.",
         "Plot where the escaping points travel, not where they start, and a seated Buddha appears. Melinda Green "
         "found it in 1993.",
         (Source("Melinda Green's page", "https://superliminal.com/fractals/bbrot/"),),
         None, "P7"),
    # Computing
    Fact("C1", GROUPS[4], "Ordinary numbers run out at a zoom of 10^13.",
         "A double holds about 16 digits. Deeper, a standard algorithm renders blocky pictures, since neighboring "
         "pixels point to the same complex value.",
         (Source("IEEE 754 double", "https://en.wikipedia.org/wiki/Double-precision_floating-point_format"),),
         ("A deep zoom around i", "The end of doubles"), "V8", rank=5),
    Fact("C2", GROUPS[4], "The trick for deep zooms: one exact point.",
         "Compute one point with hundreds of digits. Every other pixel only follows its small difference from it, "
         "in ordinary numbers. Popularized by K. I. Martin in 2013.",
         (Source("Heiland-Allen, deep zoom theory",
                 "https://mathr.co.uk/blog/2021-05-14_deep_zoom_theory_and_practice.html"),
          Source("Munafo, perturbation methods", "https://www.mrob.com/pub/muency/perturbationmethods.html")),
         ("Seahorse valley", "spirals"), "V10"),
    Fact("C3", GROUPS[4], "This page stops at 10^287.",
         "Even the small differences fall below the smallest double, about 10^-308. Deeper programs switch to "
         "numbers with a separate exponent.",
         (Source("Heiland-Allen, deep zoom theory",
                 "https://mathr.co.uk/blog/2021-05-14_deep_zoom_theory_and_practice.html"),),
         ("A deep zoom around i", "The end of the road"), "V9"),
    Fact("C4", GROUPS[4], "Zooms to 10^1000 are now common.",
         "Hobbyists post videos that deep. A proton next to the observable universe is only about 10^42.",
         (Source("Munafo, deepest zooms, 2023", "https://mrob.com/pub/muency/deepest.html"),),
         ("A deep zoom around i", "The end of the road"), "V9"),
)


@dataclass(frozen=True)
class Picture:
    file: str  # beside this file: a JPEG, or a text drawn as a printout
    credit: str


# The facts' pictures, by the findings' ids: renders of the tour's views, and free pictures, credited
PICTURES = {
    "V1": Picture("fact_whole.jpg", "Picture: our tour, the whole set"),
    "V2": Picture("fact_neck.jpg", "Picture: our tour, the neck at c = -0.75"),
    "V3": Picture("fact_fibonacci.jpg", "Picture: our tour, bulbs along the heart's edge"),
    "V5": Picture("fact_feigenbaum.jpg", "Picture: our tour, the Feigenbaum point"),
    "V6": Picture("fact_king.jpg", "Picture: our tour, The Sun King, zoom 10^28"),
    "V8": Picture("fact_doubles_end.jpg", "Picture: our tour, around i, zoom 3×10^13"),
    "V9": Picture("fact_end_of_road.jpg", "Picture: our tour, around i, zoom 10^287"),
    "V10": Picture("fact_seahorse.jpg", "Picture: our tour, Seahorse valley, zoom 10^9"),
    "V12": Picture("fact_fabric.jpg", "Picture: our tour, The Sun King, zoom 10^24"),
    "V13": Picture("fact_printout.txt", "Picture: a 1980-style printout of the set, drawn by our tour's rule"),
    "P1": Picture("fact_mandelbrot_photo.jpg", "Photo: Steve Jurvetson, CC BY 2.0"),
    "P3": Picture("fact_brooks_matelski.jpg",
                  "A recreation of the 1978 printout, public domain (Elphaba, Wikimedia Commons)"),
    "P6": Picture("fact_julia.jpg", "Gustav Herglotz and Gaston Julia. Photo: Konrad Jacobs, Erlangen, CC BY-SA 2.0 de "
                                    "(Oberwolfach Photo Collection)"),
    "P7": Picture("fact_buddhabrot.jpg", "A Buddhabrot. Picture: Johann Korndörfer, CC BY 3.0 de"),
    "P8": Picture("fact_romanesco.jpg", "Romanesco broccoli, a fractal in nature. Photo: Ivar Leidus, CC BY-SA 4.0"),
    "V14": Picture("fact_rabbit.jpg", "The rabbit, a Julia set. Picture: the Julia map explorable of this playground"),
}

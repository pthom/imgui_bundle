"""Writes facts.js, the loader's facts, from the tour's own table (tour_facts.py): the app and the loader show the
same texts, sources and credits.

    python pyodide_projects/projects/mandeltour/make_facts_json.py

Run it after each change to tour_facts.py, and commit facts.js: the page's deploy copies it from git. The loader
shows the ranked facts (the top 10) only.
"""
import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
TOUR = HERE.parents[2] / "bindings/imgui_bundle/demos_python/playground/examples/explorables/mandeltour"
sys.path.insert(0, str(TOUR))
import tour_facts  # noqa: E402


def as_html(markdown: str) -> str:
    """The facts' markdown has *italic* only"""
    return re.sub(r"\*([^*]+)\*", r"<i>\1</i>", html.escape(markdown, quote=False))


def main() -> None:
    ranked = sorted((fact for fact in tour_facts.FACTS if fact.rank), key=lambda fact: fact.rank)
    facts = [{"id": fact.id, "group": fact.group, "rank": fact.rank, "title": as_html(fact.title),
              "text": as_html(fact.text), "picture": fact.picture,
              "sources": [{"label": source.label, "url": source.url} for source in fact.sources]}
             for fact in ranked]
    pictures = {picture_id: {"file": picture.file, "credit": picture.credit}
                for picture_id, picture in tour_facts.PICTURES.items()}
    table = json.dumps({"facts": facts, "pictures": pictures}, ensure_ascii=False, indent=1)
    # A script, not a JSON file: the page loads it in its head, so the first fact is known before anything else loads
    text = f"// Made by make_facts_json.py from tour_facts.py: do not edit\nwindow.TOUR_FACTS = {table};\n"
    (HERE / "facts.js").write_text(text, encoding="utf-8")
    print(f"Wrote {HERE / 'facts.js'}: {len(facts)} facts, {len(pictures)} pictures")


if __name__ == "__main__":
    main()

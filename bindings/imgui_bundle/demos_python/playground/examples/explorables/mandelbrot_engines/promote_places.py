"""Makes the tours of my places built-in: moves their views from my_places.json to tours.json, beside this file.

The author builds a tour on the desktop with "Build a tour" (the tour writes my_places.json), then:
    python promote_places.py                 # all the tours of my places
    python promote_places.py "My new tour"   # only this one (a name of my places)
tours.json is tracked by git: the promoted tours ship with the tour.

A tour of the page edited with "Edit an existing tour" replaces its views in tours.json. Some tours also have zooms in
mandelbrot_engines.py (BUILT_IN_PLACES): a zoom whose texts were edited is replaced at load time, but a zoom that was
moved or removed comes back, and is to be removed there by hand.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
MY_PLACES_FILE = HERE / "my_places.json"
TOURS_FILE = HERE / "tours.json"


def main() -> None:
    mine = json.loads(MY_PLACES_FILE.read_text(encoding="utf-8")) if MY_PLACES_FILE.exists() else []
    names = sys.argv[1:] or list(dict.fromkeys(view["name"] for view in mine))
    promoted = [view for view in mine if view["name"] in names]
    if not promoted:
        print(f"No view of {names} in {MY_PLACES_FILE.name}: nothing to promote.")
        return
    tours = [view for view in json.loads(TOURS_FILE.read_text(encoding="utf-8")) if view["name"] not in names]
    TOURS_FILE.write_text(json.dumps(tours + promoted, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    kept = [view for view in mine if view["name"] not in names]
    MY_PLACES_FILE.write_text(json.dumps(kept, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for name in dict.fromkeys(view["name"] for view in promoted):
        count = sum(view["name"] == name for view in promoted)
        print(f"{name}: {count} view{'' if count == 1 else 's'} moved to {TOURS_FILE.name}")


if __name__ == "__main__":
    main()

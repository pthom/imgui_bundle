"""Makes the tours and places of my places built-in: moves them from my_places.json to tours.json, beside this file.

The author builds a tour on the desktop with "Build a tour" (it writes my_places.json), then:
    python promote_places.py                 # all my tours and places
    python promote_places.py "My new tour"   # only this one (a tour's or a place's name)
tours.json is tracked by git: the promoted tours ship with the tour. A tour or a place already in tours.json (a tour
edited with "Edit an existing tour") is replaced where it is, and a tour keeps its author when the new one names none.
Then the facts whose "Go there" view no longer exists are listed: their tour or their view was renamed.
"""
import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent
MY_PLACES_FILE = HERE / "my_places.json"
TOURS_FILE = HERE / "tours.json"


def promote(entries: list[dict[str, Any]], into: list[dict[str, Any]], kind: str) -> None:
    """Moves these entries (tours, or places) into that list of tours.json: in place of the entries of their names"""
    for entry in entries:
        entry = {key: value for key, value in entry.items() if key not in ("picture", "picture_of")}  # drawn again
        name = entry["name"]
        old = next((i for i, here in enumerate(into) if here["name"] == name), None)
        if old is None:
            into.append(entry)
            print(f"{name}: a new {kind} in {TOURS_FILE.name}")
        else:
            if kind == "tour" and not entry.get("author"):
                entry = {**entry, "author": into[old].get("author", "")}
            into[old] = entry
            print(f"{name}: replaces the {kind} of that name in {TOURS_FILE.name}, where it was")


def check_facts(tours: dict[str, Any]) -> None:
    """Prints the facts whose "Go there" view is not in tours.json (the whole set is in the code)"""
    sys.path.insert(0, str(HERE))
    from tour_facts import FACTS  # noqa: PLC0415  # only for this check
    views = {(entry["name"], view["title"]) for entry in tours["tours"] for view in entry["views"]}
    views |= {(entry["name"], entry["title"]) for entry in tours["places"]}
    for fact in FACTS:
        if fact.view is not None and fact.view[0] != "The whole set" and fact.view not in views \
                and not any(name == fact.view[0] for name, _title in views):
            print(f"fact {fact.id}: \"Go there\" finds no {fact.view[0]!r}")


def main() -> None:
    mine = json.loads(MY_PLACES_FILE.read_text(encoding="utf-8")) if MY_PLACES_FILE.exists() else {}
    tours = json.loads(TOURS_FILE.read_text(encoding="utf-8"))
    if mine.get("version") != tours["version"]:
        print(f"{MY_PLACES_FILE.name} is not of version {tours['version']}: nothing to promote.")
        return
    names = sys.argv[1:] or [entry["name"] for entry in (*mine["tours"], *mine["places"])]
    moved = [(entry, kind) for kind in ("tours", "places") for entry in mine[kind] if entry["name"] in names]
    if not moved:
        print(f"Nothing named {names} in {MY_PLACES_FILE.name}: nothing to promote.")
        return
    for kind in ("tours", "places"):
        promote([entry for entry, entry_kind in moved if entry_kind == kind], tours[kind], kind[:-1])
        mine[kind] = [entry for entry in mine[kind] if entry["name"] not in names]
    TOURS_FILE.write_text(json.dumps(tours, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    MY_PLACES_FILE.write_text(json.dumps(mine, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    check_facts(tours)


if __name__ == "__main__":
    main()

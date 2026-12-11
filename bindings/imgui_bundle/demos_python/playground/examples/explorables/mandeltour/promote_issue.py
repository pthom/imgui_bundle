"""Makes a tour proposed in an issue of pthom/mandeltour ("Propose this tour") built-in: its entry goes to tours.json.

    python promote_issue.py 1                                    # the tour of issue #1
    python promote_issue.py 1 --name "The heart of the oceans"   # under another name (else: the issue's title)
    python promote_issue.py 1 --author "Pascal Thomet"           # credited to another author

It reads the issue with the GitHub CLI (gh), takes the tour's entry from its JSON block, and adds it to tours.json, or
replaces the tour of that name where it is. The tour's name comes from the issue's title ("Tour proposal: <name>"),
which the proposer may have edited. Then it lists the views beyond the phones' 16 000 iterations (a phone draws them
on the CPU, slowly). tours.json is tracked by git: review the diff, then commit.
"""
import argparse
import json
import re
import subprocess
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent
TOURS_FILE = HERE / "tours.json"
REPOSITORY = "pthom/mandeltour"
PHONE_MAX_ITER = 16000  # as in tour_shader.py


def issue_tour(number: int) -> tuple[str, dict[str, Any]]:
    """The issue's title, and the tour's entry from its JSON block"""
    issue = json.loads(subprocess.run(["gh", "issue", "view", str(number), "-R", REPOSITORY, "--json", "title,body"],
                                      check=True, capture_output=True, text=True).stdout)
    block = re.search(r"```json\s*\n(.*?)\n```", issue["body"], re.DOTALL)
    if block is None:
        raise SystemExit(f"Issue #{number} has no JSON block: its tour's entry is not in it.")
    data = json.loads(block.group(1))
    if isinstance(data, list):  # the first proposals (Thu 10): a list of views, each with the tour's name
        data = {"name": data[0]["name"], "author": data[0].get("author", ""), "description": "",
                "views": [{"re": view["re"], "im": view["im"], "width": view["width"],
                           "iterations": view["iterations"], "title": view["short"], "text": view["sentence"]}
                          for view in data]}
    return issue["title"], data


def main() -> None:
    parser = argparse.ArgumentParser(description="Makes a tour proposed in an issue of pthom/mandeltour built-in")
    parser.add_argument("number", type=int, help="the issue's number")
    parser.add_argument("--name", help="the tour's name (else: the issue's title, after \"Tour proposal: \")")
    parser.add_argument("--author", help="the tour's author (else: the proposal's)")
    args = parser.parse_args()
    title, tour = issue_tour(args.number)
    tour["name"] = args.name or title.removeprefix("Tour proposal:").strip() or tour["name"]
    if args.author:
        tour["author"] = args.author
    tours = json.loads(TOURS_FILE.read_text(encoding="utf-8"))
    old = next((i for i, entry in enumerate(tours["tours"]) if entry["name"] == tour["name"]), None)
    if old is None:
        tours["tours"].append(tour)
    else:
        tours["tours"][old] = tour
    TOURS_FILE.write_text(json.dumps(tours, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    action = "added to" if old is None else "replaces the tour of that name in"
    print(f"{tour['name']}, a tour by {tour.get('author') or 'an anonymous explorer'}: {len(tour['views'])} views, "
          f"{action} {TOURS_FILE.name}")
    for view in tour["views"]:
        if view["iterations"] > PHONE_MAX_ITER:
            print(f"  {view['title']}: {view['iterations']} iterations, beyond the phones' {PHONE_MAX_ITER}")


if __name__ == "__main__":
    main()

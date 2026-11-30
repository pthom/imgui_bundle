"""The wheels of a CI run against those of a published version (check A7 of devel_docs/release_validation.md).

Usage (from the repository root, through `just wheel_diff`):
    wheel_diff.py <old_version> <run_id> [--python 3.14]

For each platform of the run (one Python version), the wheel is compared with PyPI's wheel of <old_version> for the
same platform: the files added and removed (by folder), and the size changes over 20% and 50 KB. A removed file is
the thing to look at: a stub, an asset or a demo the new wheel lost. The report goes to
`builds/release_checks/<run_id>/wheel_diff_<old_version>.txt`.
"""

import argparse
import json
import re
import subprocess
import sys
import urllib.request
import zipfile
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
GH_REPO = "pthom/imgui_bundle"
# The CI artifacts of wheels.yml that hold the platform wheels
ARTIFACTS = ("dist-macos-latest", "dist-ubuntu-latest", "dist-ubuntu-24.04-arm", "dist-windows-latest",
             "dist-windows-11-arm")
MIN_SIZE_CHANGE = 50_000  # bytes: a smaller size change is not shown
MIN_SIZE_RATIO = 0.2  # nor a change under 20%
NB_NAMES_SHOWN = 6  # file names shown per folder


def files(path: Path) -> dict[str, int]:
    with zipfile.ZipFile(path) as z:
        # the dist-info folder carries the version in its name: compare without it
        return {re.sub(r"imgui_bundle-[^/]+\.dist-info", "DIST-INFO", i.filename): i.file_size
                for i in z.infolist() if not i.is_dir()}


def compare(old_path: Path, new_path: Path) -> list[str]:
    old, new = files(old_path), files(new_path)
    lines = [f"{new_path.name}, against {old_path.name}",
             f"  files: {len(old)} -> {len(new)}, unpacked: {sum(old.values()) / 1e6:.1f} MB -> "
             f"{sum(new.values()) / 1e6:.1f} MB"]
    for title, names in (("REMOVED", sorted(set(old) - set(new))), ("ADDED", sorted(set(new) - set(old)))):
        by_folder: dict[str, list[str]] = defaultdict(list)
        for name in names:
            folder, _, base = name.rpartition("/")
            by_folder[folder or "."].append(base)
        lines.append(f"  {title}: {len(names)} files")
        for folder, bases in sorted(by_folder.items()):
            more = f", ... (+{len(bases) - NB_NAMES_SHOWN})" if len(bases) > NB_NAMES_SHOWN else ""
            lines.append(f"    {folder}/ ({len(bases)}): {', '.join(bases[:NB_NAMES_SHOWN])}{more}")
    lines.append(f"  SIZE CHANGES (over {MIN_SIZE_RATIO:.0%} and {MIN_SIZE_CHANGE // 1000} KB):")
    for name in sorted(set(old) & set(new)):
        a, b = old[name], new[name]
        if abs(b - a) > MIN_SIZE_CHANGE and abs(b - a) > MIN_SIZE_RATIO * max(a, 1):
            lines.append(f"    {name}: {a / 1e3:.0f} KB -> {b / 1e3:.0f} KB")
    return lines


def platform_tag(wheel_name: str) -> str:
    """e.g. "macosx_14_0_arm64" (the last part of the name, before .whl)"""
    return wheel_name.removesuffix(".whl").split("-")[-1]


def same_platform(tag_a: str, tag_b: str) -> bool:
    """The same OS and CPU: the version numbers of the tag (macosx_14_0, manylinux_2_28) may change"""
    return re.sub(r"_\d+", "", tag_a) == re.sub(r"_\d+", "", tag_b)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("old_version", help="a version published on PyPI, e.g. 1.93.0")
    parser.add_argument("run_id", help="a run of the CI workflow Wheels (wheels.yml)")
    parser.add_argument("--python", default="3.14", help="the Python version of the wheels compared (default: 3.14)")
    args = parser.parse_args()
    cp_tag = "cp" + args.python.replace(".", "")

    out = REPO / "builds" / "release_checks" / args.run_id
    old_dir = REPO / "builds" / "release_checks" / f"pypi_{args.old_version}" / "wheels"
    old_dir.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(f"https://pypi.org/pypi/imgui-bundle/{args.old_version}/json") as response:
        old_files = [(f["filename"], f["url"]) for f in json.load(response)["urls"]
                     if f["filename"].endswith(f"-{cp_tag}-{cp_tag}-" + platform_tag(f["filename"]) + ".whl")]

    lines: list[str] = []
    nb_removed = 0
    for artifact in ARTIFACTS:
        dest = out / "wheels" / artifact
        if not any(dest.glob("*.whl")):
            subprocess.run(["gh", "run", "download", args.run_id, "-R", GH_REPO, "-n", artifact, "-D", str(dest)],
                           check=True)
        for new_wheel in sorted(dest.glob(f"*-{cp_tag}-{cp_tag}-*.whl")):
            tag = platform_tag(new_wheel.name)
            old = [(name, url) for name, url in old_files if same_platform(platform_tag(name), tag)]
            if not old:
                lines += [f"{new_wheel.name}: no {args.old_version} wheel for this platform on PyPI", ""]
                continue
            old_wheel = old_dir / old[0][0]
            if not old_wheel.exists():
                urllib.request.urlretrieve(old[0][1], old_wheel)
            result = compare(old_wheel, new_wheel)
            nb_removed += int(re.findall(r"REMOVED: (\d+)", "\n".join(result))[0])
            lines += result + [""]
    lines.append(f"WHEEL DIFF: {nb_removed} files removed in all")
    report = out / f"wheel_diff_{args.old_version}.txt"
    report.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"(report in {report})")
    sys.exit(0)


if __name__ == "__main__":
    main()

"""The Python API of imgui_bundle against a published version (check E1 of devel_docs/release_validation.md).

Usage (from the repository root, through `just api_compare`):
    api_compare.py <old_version>                  the imgui_bundle of the current Python against PyPI's <old_version>
    api_compare.py <old_version> --wheel <file>   a wheel against it
    api_compare.py --dump <out.json>              (internal) the API of the imgui_bundle importable here

The API: every public function, class and member of the native modules (imgui, implot, hello_imgui, the node editor,
the text editor...), with the signatures nanobind reports (all overloads, in their order). The old version, and the
wheel, are installed in fresh venvs (uv) of the current Python's version: the signatures' spelling depends on it.

It prints the names removed and added, the kinds changed, the overloads reordered, the signatures changed. The
report goes to `builds/release_checks/api_compare_<old>_vs_<new>.txt`.
"""

import argparse
import inspect
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from types import ModuleType
from typing import Any

REPO = Path(__file__).resolve().parent.parent.parent
# Members kept although they start with "_"
DUNDERS = ("__init__", "__getitem__", "__setitem__", "__len__", "__iter__")


def signatures(obj: Any) -> list[str]:
    """The overloads' signatures, as nanobind prints them at the top of the docstring"""
    doc = getattr(obj, "__doc__", None) or ""
    name = getattr(obj, "__name__", "")
    if not name:
        return []
    pattern = rf"^(\d+\.\s*``?)?{re.escape(name)}\("
    lines = [line.strip() for line in doc.splitlines()]
    found = [re.sub(r"^\d+\.\s*``?|``?$", "", line) for line in lines if re.match(pattern, line)]
    return [s.replace("imgui_bundle._imgui_bundle.", "") for s in found]


def native_modules() -> dict[str, ModuleType]:
    """The native submodules, by their name under imgui_bundle (e.g. "imgui.internal")"""
    from imgui_bundle import _imgui_bundle

    modules: dict[str, ModuleType] = {}

    def visit(prefix: str, module: ModuleType) -> None:
        for name, obj in sorted(vars(module).items()):
            if inspect.ismodule(obj) and not name.startswith("_") and obj.__name__.startswith("imgui_bundle._imgui"):
                full = f"{prefix}.{name}" if prefix else name
                if full not in modules:
                    modules[full] = obj
                    visit(full, obj)

    visit("", _imgui_bundle)
    return modules


def dump(out: Path) -> None:
    api: dict[str, dict[str, Any]] = {}
    for module_name, module in native_modules().items():
        for name, obj in sorted(vars(module).items()):
            if name.startswith("_") or inspect.ismodule(obj):
                continue
            qualified = f"{module_name}.{name}"
            if inspect.isclass(obj):
                api[qualified] = {"kind": "class"}
                for member_name, member in sorted(vars(obj).items()):
                    if member_name.startswith("_") and member_name not in DUNDERS:  # an enum's _member_map_...
                        continue
                    api[f"{qualified}.{member_name}"] = {"kind": type(member).__name__, "sigs": signatures(member)}
            elif callable(obj):
                api[qualified] = {"kind": "function", "sigs": signatures(obj)}
            else:
                api[qualified] = {"kind": type(obj).__name__}
    out.write_text(json.dumps(api, indent=1, sort_keys=True))


def normalized(signature: str) -> str:
    return signature.replace("std::__1::", "std::")  # libc++'s spelling, not an API change


def diff(old: dict[str, Any], new: dict[str, Any]) -> list[str]:
    lines: list[str] = []
    removed, added = sorted(set(old) - set(new)), sorted(set(new) - set(old))
    lines.append(f"entries: old {len(old)}, new {len(new)} | removed {len(removed)} | added {len(added)}")
    lines += [f"  REMOVED {k} {old[k].get('kind')}" for k in removed]
    lines += [f"  ADDED   {k} {new[k].get('kind')} {(new[k].get('sigs') or [''])[0][:150]}" for k in added]
    kind_changed: list[str] = []
    reordered: list[str] = []
    changed: list[str] = []
    for k in sorted(set(old) & set(new)):
        if old[k].get("kind") != new[k].get("kind"):
            kind_changed.append(k)
            continue
        a = [normalized(s) for s in old[k].get("sigs", [])]
        b = [normalized(s) for s in new[k].get("sigs", [])]
        if a != b:
            (reordered if sorted(a) == sorted(b) else changed).append(k)
    lines.append(f"\nkind changed: {len(kind_changed)}")
    lines += [f"   {k} {old[k]['kind']} -> {new[k]['kind']}" for k in kind_changed]
    lines.append(f"\noverloads reordered only: {len(reordered)}")
    lines += [f"   {k}" for k in reordered]
    lines.append(f"\nsignatures changed: {len(changed)}")
    for k in changed:
        lines.append(f"   {k}")
        a = [normalized(s) for s in old[k].get("sigs", [])]
        b = [normalized(s) for s in new[k].get("sigs", [])]
        lines += [f"      - {s[:230]}" for s in a if s not in b]
        lines += [f"      + {s[:230]}" for s in b if s not in a]
    return lines


def dump_in_venv(venv: Path, requirement: str, out: Path) -> str:
    """Installs the requirement in a fresh venv, dumps its API; returns its version"""
    python_version = f"{sys.version_info.major}.{sys.version_info.minor}"
    subprocess.run(["uv", "venv", "-q", "--python", python_version, str(venv)], check=True)
    python = str(venv / "bin" / "python")
    subprocess.run(["uv", "pip", "install", "-q", "--python", python, requirement], check=True)
    # From a temporary folder: the checkout's bindings/ must not shadow the installed package
    subprocess.run([python, str(Path(__file__).resolve()), "--dump", str(out)], check=True, cwd=venv)
    version = subprocess.run([python, "-c", "import imgui_bundle; print(imgui_bundle.__version__)"],
                             check=True, capture_output=True, text=True, cwd=venv).stdout.strip()
    return version


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("old_version", nargs="?", help="a version published on PyPI, e.g. 1.93.0")
    parser.add_argument("--wheel", help="compare this wheel, instead of the imgui_bundle of the current Python")
    parser.add_argument("--dump", metavar="OUT_JSON", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.dump:
        dump(Path(args.dump))
        return
    if not args.old_version:
        parser.error("give the old version")

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        old_version = dump_in_venv(work / "venv_old", f"imgui-bundle=={args.old_version}", work / "old.json")
        if args.wheel:
            new_version = dump_in_venv(work / "venv_new", str(Path(args.wheel).resolve()), work / "new.json")
        else:
            import imgui_bundle
            new_version = imgui_bundle.__version__ + " (current)"
            print(f"The new API: {imgui_bundle.__file__}")
            dump(work / "new.json")
        old = json.loads((work / "old.json").read_text())
        new = json.loads((work / "new.json").read_text())

    lines = [f"API of imgui_bundle {old_version} against {new_version}, Python {sys.version.split()[0]}", ""]
    lines += diff(old, new)
    report = REPO / "builds" / "release_checks" / f"api_compare_{old_version}_vs_{new_version.split()[0]}.txt"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\n(report in {report})")


if __name__ == "__main__":
    main()

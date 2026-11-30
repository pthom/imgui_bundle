"""The smoke test of a release's wheels (checks A1, A2, A4 and G2 of docs/book/devel_docs/release_validation.md).

Usage (from the repository root, through `just release_smoke`):
    release_smoke.py <run_id> [--python 3.14] [--vms]     the wheels of a CI "Wheels" run
    release_smoke.py --from-pypi <version> [--python 3.14]  the wheels published on PyPI

What it does:
- On this Mac: a fresh venv (uv) with the wheel and numpy, then `smoke.py` with hidden windows: the imports, a new API,
  one frame of RichMd, ImPlot, immvision and the node editor, the Explorer in the dark and light themes, captured.
- With a run id: two folders to serve, `x86_64/` and `arm64/`, each with `smoke.py`, the Windows and Linux wheels and
  their runner scripts. The x86_64 one is for a PC on the local network: the script prints the commands to paste there.
- With `--vms`: runs the arm64 folder in the Parallels VMs (Windows 11 ARM64, Ubuntu ARM64 under Xvfb).

The results go to `builds/release_checks/<run_id or pypi_version>/`: the wheels, the logs, the captures.
Exit code 0 when every smoke test passed.
"""

import argparse
import http.server
import os
import shutil
import subprocess
import sys
import threading
from functools import partial
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
GH_REPO = "pthom/imgui_bundle"
# The CI artifacts of wheels.yml, by platform
ARTIFACT_MACOS = "dist-macos-latest"
ARTIFACTS_X86_64 = {"windows": ("dist-windows-latest", "win_amd64"), "linux": ("dist-ubuntu-latest", "manylinux")}
ARTIFACTS_ARM64 = {"windows": ("dist-windows-11-arm", "win_arm64"), "linux": ("dist-ubuntu-24.04-arm", "manylinux")}
PORT_X86_64 = 8792  # the web server for a PC on the local network
PORT_ARM64 = 8791  # the web server for the VMs
PARALLELS_HOST = "10.211.55.2"  # the Mac, as seen from the Parallels VMs (shared network)
VM_WINDOWS = "Windows 11"
VM_UBUNTU = "Ubuntu 24.04.3 ARM64"
VM_UBUNTU_USER = "parallels"
NB_VM_TRIES = 3  # `prlctl exec` fails now and then ("PrlJob_GetRetCode: Invalid argument")


def run(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, check=False, text=True, **kwargs)


def download_artifact(run_id: str, artifact: str, dest: Path) -> None:
    if any(dest.glob("*.whl")):
        return
    r = run(["gh", "run", "download", run_id, "-R", GH_REPO, "-n", artifact, "-D", str(dest)], capture_output=True)
    if r.returncode != 0:
        sys.exit(f"Cannot download the artifact {artifact} of run {run_id} (is the run finished?): {r.stderr.strip()}")


def find_wheel(folder: Path, cp_tag: str, platform_part: str) -> Path:
    wheels = sorted(folder.glob(f"*-{cp_tag}-{cp_tag}-*{platform_part}*.whl"))
    if not wheels:
        sys.exit(f"No {cp_tag} wheel for {platform_part} in {folder}")
    return wheels[0]


def smoke_on_this_mac(out: Path, python: str, install: list[str]) -> bool:
    """A fresh venv with `install` (a wheel, or a pip requirement) and numpy, then smoke.py"""
    venv = out / f"venv_mac_py{python}"
    shutil.rmtree(venv, ignore_errors=True)
    if run(["uv", "venv", "-q", "--python", python, str(venv)]).returncode != 0:
        return False
    py = str(venv / "bin" / "python")
    if run(["uv", "pip", "install", "-q", "--python", py, *install, "numpy"]).returncode != 0:
        return False
    smoke_out = out / f"mac_py{python}"
    shutil.rmtree(smoke_out, ignore_errors=True)
    smoke_out.mkdir(parents=True)
    log_path = out / f"mac_py{python}.log"
    with open(log_path, "w") as log:
        env = {**os.environ, "HELLOIMGUI_TEST_HIDDEN_WINDOWS": "1"}
        r = run([py, "-u", str(HERE / "smoke.py"), str(smoke_out)], stdout=log, stderr=subprocess.STDOUT, env=env)
    print((smoke_out / "summary.txt").read_text() if (smoke_out / "summary.txt").exists() else
          f"SMOKE FAILED: no summary, see {log_path}")
    return r.returncode == 0


def fill_serve_folder(folder: Path, base_url: str, python: str, wheels: dict[str, Path]) -> None:
    """smoke.py, the wheels, and the runner scripts with their base url, wheel and Python filled in"""
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    shutil.copy(HERE / "smoke.py", folder)
    for os_name, wheel in wheels.items():
        shutil.copy(wheel, folder)
        template = "run_windows.ps1.in" if os_name == "windows" else "run_linux.sh.in"
        text = (HERE / template).read_text()
        text = text.replace("__BASE__", base_url).replace("__PYTHON__", python)
        text = text.replace("__WHEEL_WIN__" if os_name == "windows" else "__WHEEL_LINUX__", wheel.name)
        (folder / template.removesuffix(".in")).write_text(text)


def lan_ip() -> str:
    r = run(["ipconfig", "getifaddr", "en0"], capture_output=True)
    return r.stdout.strip() or "<this Mac's address>"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002 (the base class's name)
        pass


def start_server(folder: Path, host: str, port: int) -> http.server.ThreadingHTTPServer:
    handler = partial(QuietHandler, directory=str(folder))
    server = http.server.ThreadingHTTPServer((host, port), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def run_in_vm(name: str, cmd: list[str], log_path: Path) -> bool:
    """Runs cmd in a VM, retried, and prints the part of its output after the "=====" line"""
    output = ""
    for _ in range(NB_VM_TRIES):
        output = run(cmd, capture_output=True).stdout
        if "=====" in output:
            break
    log_path.write_text(output)
    summary = output[output.find("====="):] if "=====" in output else f"{name}: no summary, see {log_path}\n"
    print(summary)
    return "SMOKE PASSED" in summary


def smoke_in_vms(folder: Path, out: Path) -> bool:
    server = start_server(folder, PARALLELS_HOST, PORT_ARM64)
    base = f"http://{PARALLELS_HOST}:{PORT_ARM64}"
    try:
        ok_windows = run_in_vm(VM_WINDOWS, ["prlctl", "exec", VM_WINDOWS, "--current-user", "powershell",
                                            "-ExecutionPolicy", "Bypass", "-c", f"irm {base}/run_windows.ps1 | iex"],
                               out / "windows_arm64.log")
        linux_cmd = (f"runuser -u {VM_UBUNTU_USER} -- xvfb-run -a -s '-screen 0 1600x1200x24' "
                     f"bash -c 'curl -fsS {base}/run_linux.sh | bash'")
        ok_linux = run_in_vm(VM_UBUNTU, ["prlctl", "exec", VM_UBUNTU, linux_cmd], out / "linux_arm64.log")
    finally:
        server.shutdown()
    return ok_windows and ok_linux


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("run_id", nargs="?", help="a run of the CI workflow Wheels (wheels.yml)")
    parser.add_argument("--from-pypi", metavar="VERSION", help="test the wheel published on PyPI instead")
    parser.add_argument("--python", default="3.14", help="the Python version of the venvs (default: 3.14)")
    parser.add_argument("--vms", action="store_true", help="also run in the Parallels VMs (Windows, Ubuntu ARM64)")
    args = parser.parse_args()
    if bool(args.run_id) == bool(args.from_pypi):
        parser.error("give either a run id, or --from-pypi <version>")
    cp_tag = "cp" + args.python.replace(".", "")

    if args.from_pypi:
        out = REPO / "builds" / "release_checks" / f"pypi_{args.from_pypi}"
        out.mkdir(parents=True, exist_ok=True)
        print(f"== macOS, Python {args.python}, imgui-bundle=={args.from_pypi} from PyPI")
        ok = smoke_on_this_mac(out, args.python, ["--no-cache", f"imgui-bundle=={args.from_pypi}"])
        sys.exit(0 if ok else 1)

    out = REPO / "builds" / "release_checks" / args.run_id
    wheels_dir = out / "wheels"
    download_artifact(args.run_id, ARTIFACT_MACOS, wheels_dir / ARTIFACT_MACOS)
    mac_wheel = find_wheel(wheels_dir / ARTIFACT_MACOS, cp_tag, "arm64")
    print(f"== macOS, Python {args.python}: {mac_wheel.name}")
    ok = smoke_on_this_mac(out, args.python, [str(mac_wheel)])

    serve: dict[str, Path] = {}
    for arch, artifacts, base in (("x86_64", ARTIFACTS_X86_64, f"http://{lan_ip()}:{PORT_X86_64}"),
                                  ("arm64", ARTIFACTS_ARM64, f"http://{PARALLELS_HOST}:{PORT_ARM64}")):
        wheels = {}
        for os_name, (artifact, platform_part) in artifacts.items():
            download_artifact(args.run_id, artifact, wheels_dir / artifact)
            wheels[os_name] = find_wheel(wheels_dir / artifact, cp_tag, platform_part)
        serve[arch] = out / f"serve_{arch}"
        fill_serve_folder(serve[arch], base, args.python, wheels)

    if args.vms:
        print("== The VMs: Windows 11 ARM64, Ubuntu ARM64")
        ok = smoke_in_vms(serve["arm64"], out) and ok

    print(f"""== For a PC on x86_64 (Windows, Linux): serve the folder from this Mac
    python3 -m http.server {PORT_X86_64} --bind {lan_ip()} --directory {serve['x86_64']}
then paste, on Windows (PowerShell):
    irm http://{lan_ip()}:{PORT_X86_64}/run_windows.ps1 | iex
on Linux (a terminal of the desktop session):
    curl -fsS http://{lan_ip()}:{PORT_X86_64}/run_linux.sh | bash""")
    print(f"RELEASE SMOKE {'PASSED' if ok else 'FAILED'} (results in {out})")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

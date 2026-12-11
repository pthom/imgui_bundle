"""The runs that visitors share from the speed benchmark: what a run holds, how it is sent, how the runs are listed

They live on a server: a Cloudflare Worker with a database (cloudflare/demos_api in the repository of Dear ImGui
Bundle: src/speed_runs.ts). Its requests run in the background (immapp.start_download): the GUI looks at their
answers at each frame.

A run is the benchmark's speeds, what the page can tell of the machine, and a tag if the visitor types one. Nothing
else is sent, and nothing before the visitor asks for it. In the list, a machine is named from its hardware.

A script can drive the page in a browser, to run the benchmark on a fleet of machines: see Automation.
"""
import json
import os
import platform
import re
import subprocess
import sys
import uuid
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

from imgui_bundle import __bundle_pyodide__, hello_imgui, immapp

# The server. For local tests (just demos_api_dev): http://localhost:8787/speed_runs
RUNS_API = "https://imgui-bundle-api.pthomet.workers.dev/speed_runs"
AUTHOR_TAG = "pthom"  # the tag of the page's author's runs: the list names them "author's run"
SPEEDS = ["python_speed", "numpy_speed", "javascript_speed", "cpp_speed", "threads_speed", "cpp_max_speed",
          "gpu_speed"]  # of a run
MAX_NAME, MAX_PROCESSOR, MAX_GPU = 40, 80, 120  # the server's limits, in characters
MAX_TYPED_NAME = 24  # a machine's name, as a visitor types it: the list's column is narrow
MAX_TAG = 10  # a tag: a short word that tells one's runs apart ("pthom", "lab-3")
TAG_CHARACTER = r"[A-Za-z0-9._-]"  # what a tag may hold
SOFTWARE_RENDERERS = ("SwiftShader", "llvmpipe", "softpipe")  # they draw a "GPU" strategy on the processor


# ======================================================================================================================
#    What the page can tell of the machine
# ======================================================================================================================
def browser_name(user_agent: str) -> str:
    """A browser's name and version, from its user agent: "Chrome 143". The order matters: Edge also says "Chrome",
    and all but Firefox say "Safari"."""
    marks = (("Edge", "Edg/"), ("Edge", "EdgiOS/"), ("Opera", "OPR/"), ("Samsung Internet", "SamsungBrowser/"),
             ("Firefox", "Firefox/"), ("Firefox", "FxiOS/"), ("Chrome", "CriOS/"), ("Chrome", "Chrome/"),
             ("Safari", "Version/"))
    for name, mark in marks:
        found = re.search(re.escape(mark) + r"(\d+)", user_agent)
        if found:
            if name == "Safari" and "Linux" in user_agent and "Android" not in user_agent:
                # Safari does not exist there: a browser built on WebKitGTK copies its user agent
                name = "GNOME Web" if "Epiphany" in user_agent else "WebKitGTK"
            return f"{name} {found.group(1)}"
    return ""


def brand_name(brands: list[tuple[str, str]]) -> str:
    """A Chrome cousin's own name and version, from the brands that it publishes beside its user agent, each with
    its version: "Brave 158". Its user agent is Chrome's, word for word. "" for Chrome itself, and for a browser
    that publishes no brand (Firefox, Safari).
    The list also holds the engine ("Chromium"), and a made-up brand that changes ("Not A;Brand")."""
    shorter = {"Microsoft Edge": "Edge"}  # as browser_name() calls it
    for brand, version in brands:
        is_made_up = re.search(r"not.*brand", brand, re.IGNORECASE) is not None
        if brand not in ("Chromium", "Google Chrome") and not is_made_up:
            return f"{shorter.get(brand, brand)} {version}"
    return ""


def system_and_device(user_agent: str, touch_points: int) -> tuple[str, str]:
    """The system, and the kind of device (phone, tablet or computer), from a browser's user agent. An iPad says it
    is a Mac: its touch screen tells it apart."""
    if "iPhone" in user_agent or "iPod" in user_agent:
        return "iOS", "phone"
    if "iPad" in user_agent or ("Macintosh" in user_agent and touch_points > 1):
        return "iOS", "tablet"
    if "Android" in user_agent:
        return "Android", "phone" if "Mobile" in user_agent else "tablet"
    if "Windows" in user_agent:
        return "Windows", "computer"
    if "Macintosh" in user_agent:
        return "macOS", "computer"
    if "Linux" in user_agent or "X11" in user_agent:
        return "Linux", "computer"
    return "other", "computer"


def gpu_name(renderer: str) -> str:
    """A GPU's name, from what WebGL calls its renderer. Chrome wraps it, with the maker before and the driver
    after: "ANGLE (Apple, ANGLE Metal Renderer: Apple M4 Max, Unspecified Version)" is "Apple M4 Max". Firefox names
    a family of GPUs, and says so after the name: "..., or similar"."""
    renderer = re.sub(r", or similar$", "", renderer.strip())
    wrapped = re.match(r"ANGLE \([^,]*, (.*?)(?:, [^,()]*)?\)$", renderer)  # the driver is not always there
    name = wrapped.group(1) if wrapped else renderer
    name = re.sub(r"^ANGLE Metal Renderer: ", "", name)
    name = re.sub(r" \(0x[0-9A-Fa-f]+\)| Direct3D.*$", "", name)  # a device's id, a driver's version
    return name.strip()[:MAX_GPU]


def processor_name() -> str:
    """The processor's name, on the desktop: each system keeps it in its own place"""
    try:
        if sys.platform == "darwin":
            command = ["sysctl", "-n", "machdep.cpu.brand_string"]
            return subprocess.run(command, capture_output=True, text=True).stdout.strip()
        if sys.platform == "win32":
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
                return str(winreg.QueryValueEx(key, "ProcessorNameString")[0]).strip()
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor()


def short_processor(name: str) -> str:
    """A processor's name without its maker's wrapping: "13th Gen Intel(R) Core(TM) i5-13400F" is "i5-13400F",
    "AMD Ryzen 7 5800X 8-Core Processor" is "Ryzen 7 5800X". "" for what only names a family of processors
    ("aarch64", "Intel64 Family 6 Model 183..."): some systems tell no more."""
    if re.fullmatch(r"aarch64|arm\w*|x86_64|amd64|i\d86|", name.strip(), re.IGNORECASE) or " Family " in name:
        return ""
    name = re.sub(r"\((?:R|TM)\)", "", name, flags=re.IGNORECASE)
    name = re.sub(r"\s*@.*$", "", name)  # its clock: "@ 2.60GHz"
    name = re.sub(r"\b(?:\d+(?:st|nd|rd|th) Gen|CPU|Processor|\d+-Core)\b", "", name)
    name = " ".join(name.split())
    return re.sub(r"^(?:Intel Core (?=i\d)|Intel (?=Core|Xeon|Pentium|Celeron|Atom)|AMD )", "", name)


def short_gpu(name: str) -> str:
    """A GPU's name without its maker's wrapping: "NVIDIA GeForce RTX 4090/PCIe/SSE2" is "RTX 4090", "Adreno (TM)
    750" is "Adreno 750". A software renderer keeps its own name: "llvmpipe (LLVM 20.1.2, 128 bits)" is "llvmpipe"."""
    software = re.search("|".join(SOFTWARE_RENDERERS), name)  # no card computes
    if software:
        return software.group(0)
    name = re.sub(r"\s*\((?:R|TM)\)", "", name, flags=re.IGNORECASE)
    name = re.sub(r"/.*$", "", name)  # the card's bus and the processor's instructions: "/PCIe/SSE2"
    name = re.sub(r"\s*\((?:WDDM|Compat|[^()]*(?:LLVM|DRM)[^()]*)\)", "", name)  # a driver's notes
    name = " ".join(name.split())
    return re.sub(r"^(?:Mesa )?(?:NVIDIA GeForce |NVIDIA |GeForce |AMD )?", "", name)


def python_text() -> str:
    """Python's version, and how it runs: "3.15.0", "3.15.0 JIT", "3.15.0t" (a free-threaded build, its GIL off),
    "3.15.0t JIT" """
    text = platform.python_version()
    if sys.version_info >= (3, 13) and not sys._is_gil_enabled():  # 3.13 introduced the free-threaded builds
        text += "t"
    if sys.version_info >= (3, 14) and sys._jit.is_enabled():  # 3.14 introduced sys._jit
        text += " JIT"
    return text


def machine(threads: int, gpu_renderer: str) -> dict[str, Any]:
    """What the page can tell of this machine: the columns of a run, but its name, its tag and its speeds.
    threads: those of the strategy on all the cores. gpu_renderer: what WebGL, or OpenGL, calls the GPU ("": none)."""
    if __bundle_pyodide__:
        from js import navigator  # type: ignore[import-not-found]
        user_agent = str(navigator.userAgent)
        system, device = system_and_device(user_agent, int(navigator.maxTouchPoints or 0))
        brands_holder = getattr(navigator, "userAgentData", None)  # only Chrome and its cousins have one
        brands = [(str(b.brand), str(b.version)) for b in brands_holder.brands] if brands_holder else []
        browser = brand_name(brands) or browser_name(user_agent)
        return {"device": device, "system": system, "runs_in": "browser", "browser": browser,
                "python": python_text(), "processor": "",  # a browser hides the processor
                "cores": int(navigator.hardwareConcurrency or 1), "threads": threads, "gpu": gpu_name(gpu_renderer)}
    system = {"Darwin": "macOS", "Windows": "Windows", "Linux": "Linux"}.get(platform.system(), "other")
    return {"device": "computer", "system": system, "runs_in": "desktop", "browser": "",
            "python": python_text(), "processor": processor_name()[:MAX_PROCESSOR],
            "cores": os.cpu_count() or 1, "threads": threads, "gpu": gpu_name(gpu_renderer)}


def machine_text(run: dict[str, Any]) -> str:
    """A machine in a sentence: "macOS, Chrome 143, a computer with 14 cores. GPU: Apple M4 Max." """
    where = run["browser"] or f"Python {run['python']}"
    text = f"{run['system']}, {where}, a {run['device']} with {run['cores']} cores."
    return text + "".join(f" {label}: {run[field]}." for label, field in (("Processor", "processor"), ("GPU", "gpu"))
                          if run[field])


# ======================================================================================================================
#    The shared runs: this machine's, sent on request, and the list of all
# ======================================================================================================================
@dataclass
class Run:
    """A run of the list, as the server tells it"""
    id: int
    name: str  # the machine, as its sender named it. "": the list shows its hardware, as the page read it
    tag: str  # a short word that tells a sender's runs apart ("": none)
    device: str
    system: str
    runs_in: str
    browser: str
    python: str
    processor: str
    cores: int
    threads: int
    gpu: str
    speeds: list[float | None]  # in iterations per second, in the order of SPEEDS (None: a strategy that did not run)
    created: str  # ISO 8601: the date, then the time

    def hardware_name(self) -> str:
        """The machine, from what the page read of its hardware. On the desktop, its processor and its GPU:
        "i5-13400F, RTX 4090". In a browser, which hides the processor, its GPU and its cores: "RTX 4090, 16 cores".
        Where the processor is also the GPU, it is named once: "Apple M4 Max".
        Two browsers blur what they tell. Firefox names a family of GPUs, "GTX 980" for an RTX 4090: "or similar"
        says so. Brave gives a number of cores drawn at random: it is left out."""
        return hardware_name(self.processor, self.gpu, self.browser, self.device, self.cores)

    def shown_name(self) -> str:
        """The machine, then the run's tag: "i5-13400F, RTX 4090 · lab-3". The machine is the name that its sender
        gave ("iPhone 17 Pro": a browser tells little of some machines), else its hardware."""
        machine = self.name or self.hardware_name()
        tag = "author's run" if self.tag == AUTHOR_TAG else self.tag
        return f"{machine} · {tag}" if tag else machine

    def speeds_to_rank(self) -> list[float | None]:
        """Its speeds, to rank it among the other runs: a GPU strategy that the processor computed (a software renderer)
        is left out, since it says nothing of a GPU"""
        speeds = list(self.speeds)
        if short_gpu(self.gpu) in SOFTWARE_RENDERERS:
            speeds[SPEEDS.index("gpu_speed")] = None
        return speeds

    def runs_in_family(self) -> str:
        """Where it ran, without a version: "Chrome", or "Desktop Python" for a run of the desktop"""
        return (self.browser.rsplit(" ", 1)[0] or "Other") if self.runs_in == "browser" else "Desktop Python"


@cache
def hardware_name(processor: str, gpu: str, browser: str, device: str, cores: int) -> str:
    """Run.hardware_name(), once per hardware: the page shows the runs' names at each frame"""
    processor, gpu = short_processor(processor), short_gpu(gpu)
    if gpu and browser.startswith("Firefox"):
        gpu += " or similar"
    parts = [part for part in dict.fromkeys((processor, gpu)) if part] or [f"a {device}"]
    if not processor and not browser.startswith("Brave"):
        parts.append(f"{cores} cores")
    return ", ".join(parts)


def run_from_json(d: dict[str, Any]) -> Run:
    # "tag": a list built by the server before it knew of tags has none
    return Run(d["id"], d["name"], d.get("tag", ""), d["device"], d["system"], d["runs_in"], d["browser"],
               d["python"], d["processor"], d["cores"], d["threads"], d["gpu"], [d.get(speed) for speed in SPEEDS],
               d["created"])  # a run sent before a strategy existed has no speed for it


def clean_tag(text: str) -> str:
    """A tag, from what was typed or asked: its characters that a tag may hold, MAX_TAG at most"""
    return "".join(re.findall(TAG_CHARACTER, text))[:MAX_TAG]


def error_text(download: immapp.Download) -> str:
    """The server's explanation ({"error": ...}), else the failure of the request"""
    try:
        return str(json.loads(download.data)["error"])
    except (ValueError, KeyError, TypeError):
        return download.error


def load_pref(key: str) -> str:
    """A value that this page keeps across runs: in the browser's storage, or in the ini file of the app"""
    if __bundle_pyodide__:
        from js import localStorage  # type: ignore[import-not-found]
        return str(localStorage.getItem(key) or "")
    return hello_imgui.load_user_pref(key).strip()  # it comes back from the ini file with a newline


def save_pref(key: str, value: str) -> None:
    if __bundle_pyodide__:
        from js import localStorage  # type: ignore[import-not-found]
        localStorage.setItem(key, value)
    else:
        hello_imgui.save_user_pref(key, value)


class SharedRuns:
    """The runs that were shared, for one version of the benchmark, and this machine's own: sent on request. A browser
    has one run in the list: its next one replaces it."""

    def __init__(self, version: int) -> None:
        self.version = version
        self.owner = ""  # a random key that tells this browser's run apart, kept across runs. Loaded by start()
        self.own_id: int | None = None  # this browser's run in the list, once sent
        self.tag = ""  # typed by the visitor, optional: a short word that tells one's runs apart
        self.name = ""  # this machine's name, when the visitor typed one in place of the page's guess ("": the guess)
        self.runs: list[Run] = []
        self.loading: immapp.Download | None = None
        self.load_error = ""
        self.sending: immapp.Download | None = None
        self.send_error = ""

    def start(self) -> None:
        """At the first display (the ini file is known once the app runs): this browser's key, and the list"""
        self.owner = load_pref("speed_runs_owner")
        if not self.owner:
            self.owner = str(uuid.uuid4())
            save_pref("speed_runs_owner", self.owner)
        own_id = load_pref(f"speed_runs_id_{self.version}")
        self.own_id = int(own_id) if own_id.isdigit() else None
        self.tag = clean_tag(load_pref("speed_runs_tag"))
        self.name = load_pref("speed_runs_machine")[:MAX_TYPED_NAME]
        self.load()

    def load(self) -> None:
        self.loading, self.load_error = immapp.start_download(f"{RUNS_API}?version={self.version}"), ""

    def send(self, run: dict[str, Any]) -> None:
        """Sends this machine's run: what machine() tells and the speeds, with the name and the tag that were typed"""
        save_pref("speed_runs_tag", self.tag)
        save_pref("speed_runs_machine", self.name)
        body = run | {"name": self.name, "tag": self.tag, "version": self.version, "owner": self.owner}
        self.sending, self.send_error = immapp.start_download(RUNS_API, "POST", body), ""

    def poll(self) -> None:
        """At each frame: the answers that arrived"""
        if self.loading is not None and self.loading.done:
            if self.loading.error:
                self.load_error = error_text(self.loading)
            else:
                self.runs = [run_from_json(d) for d in json.loads(self.loading.data)]
            self.loading = None
        if self.sending is not None and self.sending.done:
            if self.sending.error:
                self.send_error = error_text(self.sending)
            else:
                self.own_id = json.loads(self.sending.data)["id"]
                save_pref(f"speed_runs_id_{self.version}", str(self.own_id))
            self.sending = None


class Automation:
    """For a script that drives the page in a browser (WebDriver), to run the benchmark on many machines.

    The page tells it where things stand, in `window.speedBenchmark`: {state, run, id, error}. state: "running",
    then "done" (run: this machine's run, as it is sent). Its address may ask the page to send the run by itself:
    `?auto=1&tag=lab-3&machine=i5-13400F, RTX 4090`. The state then goes on to "sent" (id: the run's row in the
    list) or to "error" (error: the server's message). machine: the machine's name in the list. A browser tells
    its hardware only in part (no processor, a GPU's family), and the script knows it.

    Only a driven browser is served: a link must not make a visitor's browser send anything by itself."""

    def __init__(self) -> None:
        self.drives = False  # a script drives this browser
        self.sends = False  # and its address asks for the run to be sent
        self.machine, self.tag = "", ""  # of the run it sends, as its address gives them
        self.is_sent = False
        self.told = ""  # the state that the script was last told
        if __bundle_pyodide__:
            from js import URLSearchParams, navigator, window  # type: ignore[import-not-found]
            asked = URLSearchParams.new(window.location.search)
            self.drives = bool(getattr(navigator, "webdriver", False))
            self.sends = self.drives and str(asked.get("auto") or "") == "1"
            self.machine = str(asked.get("machine") or "").strip()[:MAX_NAME]
            self.tag = clean_tag(str(asked.get("tag") or ""))

    def follow(self, runs: "SharedRuns", run: dict[str, Any] | None) -> None:
        """At each frame. run: this machine's run, once the benchmark is done. Sends it, once, when the address
        asks so, and tells the script each new state."""
        if not __bundle_pyodide__:
            return
        state = "running" if run is None else "done"
        if run is not None and self.sends:
            if not self.is_sent:
                runs.name, runs.tag, self.is_sent = self.machine, self.tag, True
                runs.send(run)
            elif runs.sending is None:
                state = "error" if runs.send_error else "sent"
        if state != self.told:
            from js import JSON, window  # type: ignore[import-not-found]
            told = {"state": state, "run": run, "id": runs.own_id if state == "sent" else None,
                    "error": runs.send_error if state == "error" else ""}
            window.speedBenchmark = JSON.parse(json.dumps(told))
            self.told = state

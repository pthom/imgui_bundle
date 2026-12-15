"""mandelbench's "Your turn" in C++ (bench_challenge_cpp.py), on the desktop: the visitor's code compiled with the
machine's c++, checked and timed against the official C++. No GUI."""
import ctypes
import shutil
import subprocess
import sys
from pathlib import Path

import imgui_bundle
import pytest

if not imgui_bundle.has_submodule("immapp_cpp"):  # bench_runs, which bench_challenge imports, needs immapp
    pytest.skip("immapp not available in this build (the minimal wheel)", allow_module_level=True)
if sys.platform == "win32" or shutil.which("c++") is None:
    pytest.skip("needs c++ (MSVC is not driven by these tests)", allow_module_level=True)

PAGE = (Path(__file__).parent.parent / "bindings/imgui_bundle/demos_python/playground/examples/explorables/"
        "mandelbench")
sys.path.insert(0, str(PAGE))
import bench_challenge  # noqa: E402
import bench_challenge_cpp as cpp  # noqa: E402

KERNEL_SOURCE = (PAGE / "bench_kernel.cpp").read_text(encoding="utf-8")
STARTING_CODE = cpp.starting_code(KERNEL_SOURCE)


def command(source: Path, library: Path) -> str:
    return f'c++ -O3 -shared -fPIC "{source}" -o "{library}"'


@pytest.fixture(scope="module")
def workers(tmp_path_factory: pytest.TempPathFactory) -> cpp.DesktopWorkers:
    library = tmp_path_factory.mktemp("official") / "bench_kernel.so"
    subprocess.run(command(PAGE / "bench_kernel.cpp", library), shell=True, check=True)
    official = ctypes.CDLL(str(library))
    for function in (official.mandelbrot, official.mandelbrot_lanes):
        function.argtypes = [ctypes.c_double] * 3 + [ctypes.c_int] * 4 + [ctypes.c_void_p] * 2
    return cpp.DesktopWorkers(official, 4)


OFFICIAL_READINGS: dict[bench_challenge.View, bench_challenge.Reading] = {}


def run(code: str, workers: cpp.DesktopWorkers) -> cpp.CppRun:
    one = cpp.CppRun(code, cpp.DesktopCompiler(command), workers, OFFICIAL_READINGS)
    while not one.outcome.done:
        one.advance()
    return one


def test_starting_code_is_the_official_function() -> None:
    assert STARTING_CODE.startswith(bench_challenge.ai_note("//") + "#include <cmath>\n")
    signature = "\nvoid mandelbrot(double left, double top, double pixel_size, int width, int row0, int row1, "
    assert signature in STARTING_CODE
    assert "EXPORT" not in STARTING_CODE and "::code" not in STARTING_CODE


def test_the_official_code_passes(workers: cpp.DesktopWorkers) -> None:
    one = run(STARTING_CODE, workers)
    assert one.outcome.failure is None, one.outcome.failure
    assert one.outcome.verified
    assert [check.share for check in one.outcome.checks] == [0.0] * len(bench_challenge.CHECK_VIEWS)
    assert one.outcome.runs == cpp.ROUNDS and one.outcome.official_best and one.tuned_best
    assert one.outcome.best and 0.5 < one.outcome.best / one.outcome.official_best < 2  # the same code: about as fast


def test_the_tuned_code_passes_and_is_faster(workers: cpp.DesktopWorkers) -> None:
    lanes = KERNEL_SOURCE.split("// ::code Several pixels at once\n", 1)[1].split("// ::endcode", 1)[0]
    code = "#include <cmath>\n" + lanes.replace("EXPORT void mandelbrot_lanes(", "void mandelbrot(")
    one = run(code, workers)
    assert one.outcome.verified, one.outcome.failure or one.outcome.failed_check
    assert one.outcome.best and one.outcome.official_best and one.outcome.best < one.outcome.official_best


def test_a_wrong_radius_fails_the_check(workers: cpp.DesktopWorkers) -> None:
    one = run(STARTING_CODE.replace("x2 + y2 <= 256.0", "x2 + y2 <= 4.0"), workers)
    assert one.outcome.done and one.outcome.failure is None and not one.outcome.verified
    assert one.outcome.failed_check is not None and one.outcome.failed_check.share > 0.5


def test_a_compile_error_at_its_line(workers: cpp.DesktopWorkers) -> None:
    lines = STARTING_CODE.splitlines()
    broken = next(k for k, line in enumerate(lines) if "++n;" in line)
    lines[broken] = lines[broken].replace("++n;", "++n")
    one = run("\n".join(lines) + "\n", workers)
    failure = one.outcome.failure
    assert failure is not None and failure.title == "Your code did not compile"
    assert failure.line in (broken + 1, broken + 2), (failure, broken + 1)  # clang points at the next token's line
    assert one.errors and one.errors[0][0] == failure.line


def test_a_changed_signature_is_named(workers: cpp.DesktopWorkers) -> None:
    one = run(STARTING_CODE.replace("int max_iter,", "long max_iter,"), workers)
    assert one.outcome.failure is not None and one.outcome.failure.text == cpp.SIGNATURE
    assert one.outcome.failure.line == 0


def test_a_slow_version_stops(workers: cpp.DesktopWorkers, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cpp, "PICTURE_MAX_SECONDS", 0.001)
    one = run(STARTING_CODE, workers)
    assert one.outcome.failure is not None and one.outcome.failure.kind == bench_challenge.TOO_SLOW


def test_compile_failure_reads_msvc() -> None:
    log = "your_code.cpp(12): error C2143: syntax error: missing ';' before '}'"
    failure = cpp.compile_failure(log, "x\n" * 20)
    assert failure.line == 12 and failure.text == "Line 12: syntax error: missing ';' before '}'"


CPP_FILE = (PAGE / "mandelbench_challenge.cpp").read_text(encoding="utf-8")


def between(text: str, start: str, end: str) -> str:
    return text.split(start + "\n", 1)[1].split(end + "\n", 1)[0]


def function_code(text: str) -> str:
    """A C++ function from its signature on, its spaces collapsed (the file aligns its parameters differently)"""
    return " ".join(text[text.index("void "):].split())


def test_cpp_file_is_the_page() -> None:
    assert CPP_FILE.startswith(bench_challenge.ai_note("//"))
    your_code = between(CPP_FILE, "// ---- Your code: from here", "// ---- Your code: to here")
    assert your_code == bench_challenge.without_ai_note(STARTING_CODE)
    for name, start, end in [("One pixel at a time", "// ---- The official C++: from here",
                              "// ---- The official C++: to here"),
                             ("Several pixels at once", "// ---- The official C++ tuned: from here",
                              "// ---- The official C++ tuned: to here")]:
        kernel = between(KERNEL_SOURCE, f"// ::code {name}", "// ::endcode").replace("EXPORT void ", "void ")
        assert function_code(between(CPP_FILE, start, end)) == function_code(kernel)


def test_cpp_file_compiles_and_passes(tmp_path: Path) -> None:
    program = tmp_path / "challenge"
    # -pthread: std::thread needs it to link with a glibc before 2.34 (manylinux_2_28)
    subprocess.run(["c++", "-O3", "-std=c++17", "-pthread", "-Wall", "-Werror", str(PAGE / "mandelbench_challenge.cpp"),
                    "-o", str(program)], check=True)
    output = subprocess.run([str(program)], capture_output=True, text=True, check=True).stdout
    assert output.count("0.00% of pixels differ: same picture") == len(bench_challenge.CHECK_VIEWS)
    assert "Official C++ tuned" in output and "NOT the same picture" not in output


def test_one_thread(workers: cpp.DesktopWorkers) -> None:
    one = cpp.CppRun(STARTING_CODE, cpp.DesktopCompiler(command), workers, OFFICIAL_READINGS, threads=1)
    while not one.outcome.done:
        one.advance()
    assert one.outcome.verified and one.threads == 1
    assert one.outcome.best and one.outcome.official_best and one.tuned_best and one.tuned_best < one.outcome.best


def test_the_download_has_the_visitors_code() -> None:
    code = STARTING_CODE.replace("int n = 0;", "int n = 0;  // mine")
    text = bench_challenge.script_with_code(bench_challenge.CPP_TRACK, code, bench_challenge.MINI_BROT)
    assert "int n = 0;  // mine" in text and 'const std::string PICTURE = "mini-brot";' in text
    assert text.startswith(bench_challenge.ai_note("//")) and text.count(bench_challenge.ai_note("//")) == 1
    assert bench_challenge.official_code_in_script(bench_challenge.CPP_TRACK) == \
        bench_challenge.without_ai_note(STARTING_CODE)


def test_the_remarks_in_one_line() -> None:
    def remark(vectorized: bool) -> cpp.Remark:
        return cpp.Remark(1, vectorized, "")
    assert cpp.remarks_summary([remark(True), remark(True), remark(False)]) == "clang: 2 loops vectorized, 1 not"
    assert cpp.remarks_summary([remark(True)]) == "clang: 1 loop vectorized"
    assert cpp.remarks_summary([remark(False), remark(False)]) == "clang: 2 loops not vectorized"


def test_often_expected_under_a_sequential_loops_refusal() -> None:
    assert cpp.often_expected(cpp.Remark(3, False, f"not vectorized: {cpp.UNCOUNTABLE}"))
    assert cpp.often_expected(cpp.Remark(3, False, f"not vectorized: {cpp.USED_AFTER}"))
    assert not cpp.often_expected(cpp.Remark(3, False, "not vectorized: clang judged it slower vectorized"))
    assert not cpp.often_expected(cpp.Remark(3, True, "vectorized, 2 at a time"))

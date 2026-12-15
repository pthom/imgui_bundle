"""mandelbench's "Your turn" (bench_challenge.py): the check of a visitor's Python, and the two scripts kept equal to the
page (their official code, their views, their shader). No GUI, no GPU."""
import ast
import re
import sys
from pathlib import Path

import imgui_bundle
import numpy as np
import pytest

if not imgui_bundle.has_submodule("immapp_cpp"):  # bench_runs, which bench_challenge imports, needs immapp
    pytest.skip("immapp not available in this build (the minimal wheel)", allow_module_level=True)

PAGE = (Path(__file__).parent.parent / "bindings/imgui_bundle/demos_python/playground/examples/explorables/"
        "mandelbench")
sys.path.insert(0, str(PAGE))
import bench_challenge  # noqa: E402
import bench_shader  # noqa: E402


def official_function(name: str) -> str:
    """A strategy's function in mandelbench.py, as its text (importing the page would compile its C++)"""
    text = (PAGE / "mandelbench.py").read_text(encoding="utf-8")
    start = text.index(f"def {name}(")
    return text[start:text.index("# ::endcode\n", start)]


NUMPY_CODE = bench_challenge.starting_code(official_function("numpy_strategy"))
PLAIN_CODE = bench_challenge.starting_code(official_function("python_strategy"))
NOQA = re.compile(r"  # noqa: [A-Z0-9, ]+$", re.M)


def official_counts(view: bench_challenge.View) -> bench_challenge.Reading:
    run = bench_challenge.PythonRun(NUMPY_CODE, official_counts, 256, view, checked=False)
    run.start_pass(view)
    assert run.run is not None
    for _ in run.run:
        pass
    return bench_challenge.Reading(run.iterations, run.last_abs_z)


def run_to_end(code: str, picture: bench_challenge.View = bench_challenge.BENCHMARK_VIEW) -> bench_challenge.Outcome:
    run = bench_challenge.PythonRun(code, official_counts, 256, picture)
    while not run.outcome.done:
        run.advance(0.05)
    return run.outcome


def test_the_official_numpy_passes() -> None:
    outcome = run_to_end(NUMPY_CODE)
    assert outcome.verified and outcome.worst_share() == 0


def test_a_wrong_radius_fails_with_its_time() -> None:
    outcome = run_to_end(NUMPY_CODE.replace("abs_z > ESCAPE_RADIUS", "abs_z > 2"))
    assert not outcome.verified and outcome.failed_check is not None and outcome.best is not None


def test_a_mirrored_picture_fails_on_a_hidden_view() -> None:
    """The benchmark's picture is symmetric (row r and row HEIGHT - r): half of it, mirrored, passes there, and not
    on the hidden views"""
    mirrored = NUMPY_CODE.replace("        yield n / max_iter\n", "        yield n / max_iter\n"
                                  "    iterations[HEIGHT // 2 + 1:] = iterations[HEIGHT // 2 - 1:0:-1]\n")
    outcome = run_to_end(mirrored)
    assert outcome.failed_check is not None and outcome.failed_check.view > 0


def line_of(text: str) -> int:
    """The line of the NumPy start where a text is, from 1"""
    return next(k + 1 for k, line in enumerate(NUMPY_CODE.splitlines()) if text in line)


@pytest.mark.parametrize("code, title, line", [
    (NUMPY_CODE.replace("        yield n / max_iter\n", ""), "my_strategy() must yield", line_of("def my_strategy(")),
    (NUMPY_CODE.replace("z = z * z + c", "z = z * zz + c"), "Your code stopped on an error", line_of("z = z * z + c")),
    (NUMPY_CODE.replace("z = z * z + c", "z = z * z + c +"), "Your code did not run", line_of("z = z * z + c")),
])
def test_errors_at_their_line(code: str, title: str, line: int) -> None:
    failure = run_to_end(code).failure
    assert failure is not None and (failure.title, failure.line) == (title, line)


def test_a_slow_pace_stops() -> None:
    slow = PLAIN_CODE.replace("n += 1", "n += 1\n                sum(range(3000))")
    failure = run_to_end(slow).failure
    assert failure is not None and "too slow" in failure.title


def test_compiler_logs() -> None:
    assert bench_challenge.compiler_failure("ERROR: 0:12: 'zz' : undeclared identifier").line == 12
    assert bench_challenge.compiler_failure('0(7) : error C1008: undefined variable "zz"').line == 7


def test_the_python_script_holds_the_page_code() -> None:
    """Its default code is the page's NumPy start, its official versions the page's, its views the page's"""
    script = (PAGE / "mandelbench_challenge.py").read_text(encoding="utf-8")
    assert NOQA.sub("", bench_challenge.official_code_in_script(bench_challenge.PYTHON_TRACK)) == \
        bench_challenge.without_ai_note(NUMPY_CODE)
    assert script.startswith(bench_challenge.ai_note("#"))
    for code in (NUMPY_CODE, PLAIN_CODE):
        body = code.split('    """Each pixel: the iteration where it escaped (max_iter: never), and |z| then"""\n')[1]
        assert body in script
    constants = {node.targets[0].id: ast.literal_eval(node.value) for node in ast.parse(script).body
                 if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
                 and node.targets[0].id in ("PICTURES", "HIDDEN_VIEWS")}
    assert constants["PICTURES"] == {name: (view.center, view.width, view.pixels)
                                     for name, view in bench_challenge.PICTURES.items()}
    assert constants["HIDDEN_VIEWS"] == [(view.center, view.width, view.pixels) for view in bench_challenge.HIDDEN_VIEWS]
    assert script.count("TOLERANCE = (0.001, 1)") == 1


def test_the_gpu_script_holds_the_page_shader() -> None:
    script = (PAGE / "mandelbench_challenge_gpu.py").read_text(encoding="utf-8")
    assert script.startswith(bench_challenge.ai_note("#"))
    assert bench_challenge.official_code_in_script(bench_challenge.GLSL_TRACK) == \
        f'ESCAPE_FUNCTION = r"""{bench_shader.ESCAPE_FUNCTION}"""\n'
    for part in (bench_shader.VERTEX_SHADER, bench_shader.SHADER_INPUTS, bench_shader.COLORS_MAIN,
                 bench_shader.COUNTS_MAIN):
        assert part in script


@pytest.mark.parametrize("track", [bench_challenge.PYTHON_TRACK, bench_challenge.GLSL_TRACK])
def test_a_filled_script_compiles(track: str) -> None:
    code = "def my_strategy(a, b, c):\n    yield 1.0\n" if track == bench_challenge.PYTHON_TRACK else "int escape() {}"
    text = bench_challenge.script_with_code(track, code)
    compile(text, bench_challenge.SCRIPTS[track], "exec")
    assert code.rstrip() in text


def test_the_ai_note_tops_every_starting_code() -> None:
    assert NUMPY_CODE.startswith(bench_challenge.ai_note("#")) and PLAIN_CODE.startswith(bench_challenge.ai_note("#"))
    assert bench_challenge.glsl_starting_code(bench_shader.ESCAPE_FUNCTION).startswith(bench_challenge.ai_note("//"))
    filled = bench_challenge.script_with_code(bench_challenge.PYTHON_TRACK, NUMPY_CODE)
    assert filled.count(bench_challenge.AI_NOTE[0]) == 1  # once, at the top of the file


def test_the_mini_brot_races_too() -> None:
    """The hard picture: the official code passes there, and a wrong radius fails"""
    assert run_to_end(NUMPY_CODE, bench_challenge.MINI_BROT_VIEW).verified
    wrong = run_to_end(NUMPY_CODE.replace("abs_z > ESCAPE_RADIUS", "abs_z > 2"), bench_challenge.MINI_BROT_VIEW)
    assert wrong.failed_check is not None and wrong.failed_check.view == 0


def test_a_script_races_on_a_picture() -> None:
    text = bench_challenge.script_with_code(bench_challenge.PYTHON_TRACK, NUMPY_CODE, "mini-brot")
    assert 'PICTURE = "mini-brot"' in text


def test_the_tutor_message_holds_the_code() -> None:
    message = bench_challenge.tutor_message(bench_challenge.GLSL_TRACK, "int escape() {}")
    assert "coach me step by step" in message and "```glsl\nint escape() {}\n```" in message


def test_the_post_asks_for_the_visitors_parts_and_folds_the_code() -> None:
    code = bench_challenge.glsl_starting_code("int escape() {\n    return 0;\n}")
    rows = [bench_challenge.PostRow("Against GPU (start)", [7.5, 2.13])]
    environment = {"Runs in": "browser", "Browser": "Firefox 162", "Computer": "<!-- yours -->", "Threads": "3"}
    text = bench_challenge.post_text(bench_challenge.GLSL_TRACK, rows, "same counts.", environment, code)
    assert text.index("### Result") < text.index("### Environment") < text.index("### My path") < \
        text.index("**AI usage**") < text.index("### The code") and text.count("### ") == 4
    assert "| Against GPU (start) |      7.5x |     2.13x |" in text and "|---------------------|----------:|" in text
    assert "| browser | Firefox 162 | <!-- yours --> |       3 |" in text
    assert "<details><summary>My code (3 lines)</summary>\n\n```glsl\nint escape() {" in text
    assert text.endswith("}\n```\n\n</details>\n") and bench_challenge.ai_note("//") not in text
    assert bench_challenge.post_title(35.0, 6.6) == "Whole set: 35x, Mini-brot: 6.6x - [Your idea in a few words]"


def test_glsl_refuses_a_version_that_stops_early() -> None:
    """Few flips between "in the set" and "escaped" pass; a version that marks late escapes "in the set" fails"""
    official_counts_ = np.full((80, 120), 100)
    official_counts_[:, :10] = 4096  # in the set
    official_counts_[0, 10:20] = 3000  # 10 late escapes
    abs_z = np.full((80, 120), 20.0, np.float32)
    official = bench_challenge.Reading(official_counts_, abs_z)
    honest = official_counts_.copy()
    honest[0, 10] = 4096  # one flip: 0.01%
    glsl = bench_challenge.TOLERANCES[bench_challenge.GLSL_TRACK]
    assert bench_challenge.check(bench_challenge.Reading(honest, abs_z), official, glsl, 0, 4096).passed
    stops_early = np.where(official_counts_ > 256, 4096, official_counts_)
    early = bench_challenge.check(bench_challenge.Reading(stops_early, abs_z), official, glsl, 0, 4096)
    assert early.share < 0.03 and early.too_many_flips and not early.passed


def test_a_wrong_abs_z_fails() -> None:
    """The smooth colors come from |z|: the official NumPy writing 0 there is not the same picture"""
    outcome = run_to_end(NUMPY_CODE.replace("flat_last_abs_z[escaped_places] = abs_z[escaped]",
                                            "flat_last_abs_z[escaped_places] = 0.0"))
    assert outcome.failed_check is not None


def test_a_best_per_starting_version(monkeypatch: pytest.MonkeyPatch) -> None:
    """A best from plain Python never replaces one from NumPy; a best kept alone (the first format) is read back"""
    kept: dict[str, str] = {"your_turn_best_python": '{"score": 1.5, "against": "NumPy", "when": "", "code": "a"}'}
    monkeypatch.setattr(bench_challenge, "load_pref", lambda key: kept.get(key, ""))
    monkeypatch.setattr(bench_challenge, "save_pref", kept.__setitem__)
    bests = bench_challenge.load_bests(bench_challenge.PYTHON_TRACK, bench_challenge.WHOLE_SET)
    assert bests["NumPy"].score == 1.5
    bests["plain Python"] = bench_challenge.Best(2.0, "plain Python", "", "b")
    bench_challenge.save_bests(bench_challenge.PYTHON_TRACK, bench_challenge.WHOLE_SET, bests)
    again = bench_challenge.load_bests(bench_challenge.PYTHON_TRACK, bench_challenge.WHOLE_SET)
    assert again["NumPy"].code == "a" and again["plain Python"].code == "b"


@pytest.mark.parametrize("change, verified", [
    ("        yield n / max_iter\n", "        yield\n"),  # a bare yield: no progress, the run goes on
    ("        yield n / max_iter\n", "        yield np.float32(n / max_iter)\n"),
])
def test_progress_of_any_kind(change: str, verified: str) -> None:
    assert run_to_end(NUMPY_CODE.replace(change, verified)).verified


def test_exit_is_an_error_at_its_line() -> None:
    failure = run_to_end(NUMPY_CODE.replace("        z = z * z + c\n", "        exit()\n")).failure
    assert failure is not None and failure.title == "Your code stopped on an error" and \
        failure.line == line_of("z = z * z + c")


def run_kept(code: str) -> bench_challenge.PythonRun:
    run = bench_challenge.PythonRun(code, official_counts, 256)
    while not run.outcome.done:
        run.advance(0.05)
    return run


def test_prints_of_the_first_pass_only() -> None:
    """A print per iteration: 256 lines from the first pass (the others run and are dropped), the run verified"""
    run = run_kept(NUMPY_CODE.replace("        yield n / max_iter\n", "        print(n)\n        yield n / max_iter\n"))
    assert run.outcome.verified and run.output.printed() == 256 and run.output.lines[:2] == ["1", "2"]


def test_a_flood_of_prints_is_cut() -> None:
    run = run_kept(NUMPY_CODE.replace("        yield n / max_iter\n",
                                      "        for k in range(3):\n            print(n, k)\n        yield n / max_iter\n"))
    assert len(run.output.lines) == bench_challenge.OUTPUT_MAX_LINES and run.output.printed() == 768
    assert "568 more lines not shown" in run.output.text()


def test_a_slow_stop_names_the_prints() -> None:
    slow = PLAIN_CODE.replace("n += 1", "n += 1\n                print(n)\n                sum(range(3000))")
    failure = run_kept(slow).outcome.failure
    assert failure is not None and failure.kind == bench_challenge.TOO_SLOW and "printing is slow" in failure.text


def test_checkpoints_keep_one_per_code_the_starred_and_the_bests() -> None:
    checkpoints: list[bench_challenge.Checkpoint] = []
    for k in range(bench_challenge.CHECKPOINTS_MAX + 5):
        new = bench_challenge.Checkpoint(f"code {k}", 1000.0 + k, f"{k}x", bench_challenge.OK_RESULT, starred=k == 3)
        checkpoints = bench_challenge.add_checkpoint(checkpoints, new, kept_codes={"code 4"})
    codes = [one.code for one in checkpoints]
    assert len(checkpoints) == bench_challenge.CHECKPOINTS_MAX
    assert codes[0] == f"code {bench_challenge.CHECKPOINTS_MAX + 4}" and "code 3" in codes and "code 4" in codes
    assert "code 0" not in codes
    again = bench_challenge.Checkpoint("code 3", 5000.0, "", bench_challenge.NOT_RUN)  # a restore's "not run"
    checkpoints = bench_challenge.add_checkpoint(checkpoints, again, kept_codes=set())
    assert checkpoints[0].code == "code 3" and checkpoints[0].result == "3x" and checkpoints[0].starred
    assert [one.code for one in checkpoints].count("code 3") == 1


def test_checkpoint_diffs() -> None:
    assert bench_challenge.changed_lines("a\nb\nc", "a\nx\nc\nd") == (2, 1)
    assert bench_challenge.diff_lines("a\nb\nc", "a\nx\nc") == ["@@ line 1", " a", "-b", "+x", " c"]

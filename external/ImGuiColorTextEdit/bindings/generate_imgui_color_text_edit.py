# Part of ImGui Bundle - MIT License - Copyright (c) 2022-2026 Pascal Thomet - https://github.com/pthom/imgui_bundle
import os

import litgen
from srcmlcpp.scrml_warning_settings import WarningType


THIS_DIR = os.path.dirname(__file__)
PYDEF_DIR = THIS_DIR
STUB_DIR = THIS_DIR + "/../../../bindings/imgui_bundle/"

MAIN_DIR = THIS_DIR + "/../"



# ---------------------------------------------------------------------------
# Source preprocess (runs before litgen sees the headers)
#
# Used instead of #ifdef IMGUI_BUNDLE_PYTHON_UNSUPPORTED_API blocks in the
# upstream header, so we don't carry rebase friction every time we sync.
#
# Each cut uses sentinel comments as boundaries and raises RuntimeError if
# a sentinel disappears in a future update — silent breakage becomes a loud
# regeneration failure with a clear pointer to the helper that needs review.
# ---------------------------------------------------------------------------


def _replace_color_count(code: str) -> str:
    # srcML bug: parentheses inside template arguments break the parser.
    # Use C-style cast instead. See https://github.com/srcML/srcML/issues/2327
    return code.replace("static_cast<size_t>(Color::count)", "(size_t)(Color::count)")


def _strip_language_internals(code: str) -> str:
    """Reduce `struct Language { ... };` to its name.

    The Language struct exposes std::function<Iterator(...)> tokenizer
    callbacks and std::unordered_set<std::string> keyword/identifier sets
    that are not usefully bindable in Python (Iterator wraps a glyph
    pointer; writing a tokenizer from Python is impractical). Python gets a
    language from the registry (TextEditor.lookup_language("Python")), and
    reads its name.

    The cut runs from `struct Language {` to the struct's closing `};`
    (a tab, then `};`). If either marker disappears in a future upstream
    update, this function raises so regeneration fails loudly rather than
    silently producing broken bindings.
    """
    open_marker = "struct Language {"
    close_marker = "\n\t};"

    # litgen calls the preprocess on every snippet it round-trips through
    # srcML (constructor wrapper signatures, etc.), not only on whole files.
    # We tell "full file pass" from "small snippet" by looking for a stable
    # landmark that's only in the full TextEditor.h: the main class line.
    file_landmark = "class TEXTEDITOR_API TextEditor"
    is_full_file = file_landmark in code

    start = code.find(open_marker)
    end = code.find(close_marker, start) if start >= 0 else -1
    if start < 0 or end < 0:
        if is_full_file:
            raise RuntimeError(
                "ImGuiColorTextEdit preprocess: could not find `struct Language { ... };` "
                "while processing the full TextEditor.h. The Language struct may have been "
                "renamed or moved; review _strip_language_internals() in "
                "generate_imgui_color_text_edit.py."
            )
        # Small snippet that doesn't contain the struct: nothing to strip.
        return code

    body_start = start + len(open_marker)
    return code[:body_start] + "\n\t\t// name of the language\n\t\tstd::string name;" + code[end:]


def preprocess(code: str) -> str:
    # srcML cannot parse a brace-initialized default value in a function with a body (srcML#1833)
    code = code.replace("labels={}", "labels=std::vector<std::string>()")
    code = _replace_color_count(code)
    code = _strip_language_internals(code)
    return code


def main() -> None:
    print("autogenerate_imgui_color_text_edit")
    output_cpp_pydef_file = PYDEF_DIR + "/pybind_imgui_color_text_edit.cpp"
    output_stub_pyi_file = STUB_DIR + "/imgui_color_text_edit.pyi"

    # Configure options
    options = litgen.LitgenOptions()
    options.original_signature_flag_show = True
    options.use_nanobind()
    # In the comments' backticks, C++ names become Python names: `ImGui::Text()` -> `imgui.text()`
    options.comments_python_names_in_backticks = True
    options.comments_python_modules = {"ImGui": "imgui"}
    options.comments_python_names_of_other_modules = {
        "imgui": litgen.python_names_in_stub(STUB_DIR + "/imgui/__init__.pyi")
    }
    options.fn_params_type_replacements.add_replacements([(r"\bImVec2\b", "ImVec2Like"), (r"\bImVec4\b", "ImVec4Like")])
    options.srcmlcpp_options.ignored_warnings = [
        WarningType.LitgenClassMemberSkipBitfield
    ]
    options.fn_return_force_policy_reference_for_references__regex = r".*"
    options.fn_return_force_policy_reference_for_pointers__regex = r".*"

    # Exclude void* userData fields from Decorator / PopupData / AutoComplete*
    # (opaque pointers carry no Python lifetime info).
    options.member_exclude_by_name__regex = r"^userData$"

    # These types exist only to support writing custom language tokenizers,
    # which is impractical from Python (Iterator wraps a Glyph*; the tokenizer
    # callbacks live on the (already-stripped) Language struct).
    options.class_exclude_by_name__regex = r"^(Glyph|Iterator|CodePoint|AutoCompleteConfig|AutoCompleteState)$"
    options.enum_exclude_by_name__regex = r"^BreakOption$"

    # Some structs contain a private member named main, which confuses srcML.
    # Inline class-member declarations (`} cursors;` etc.) are not supported by srcML.
    # Iterator operators are not bindable in Python.
    options.srcmlcpp_options.ignored_warning_parts += [
        "main =", "operator*", "operator->", "operator++",
        "} cursors;", "} document;", "} transactions;",
        "} colorizer;", "} bracketeer;", "} autocomplete;",
        "} config;", "} typeSetter;", "} miniMap;",  "} lineFold;",
        "} diff;", "} integratedView;", "} sideBySideView;"
    ]

    # Exclude void* per-line state APIs entirely. Python users who need
    # per-line state should drive their own dict from the change callback;
    # demo_text_edit.py's breakpoint tab already does this.
    options.fn_exclude_by_name__regex = (
        r"^(SetInsertor|ClearInsertor|HasInsertor"
        r"|SetDeletor|ClearDeletor|HasDeletor"
        r"|SetUserData|GetUserData|IterateUserData"
        # SetImGuiContext takes a forward-declared ImGuiContext*; only useful
        # for DLL builds (not recommended by upstream).
        r"|SetImGuiContext"
        # Autocomplete API depends on AutoCompleteConfig/State which we don't
        # currently bind (callback + chrono + Language* tangle). Revisit later.
        r"|SetAutoCompleteConfig|SetAutoCompleteSuggestions"
        # Unicode text getters: Python str already covers every case via the
        # UTF-8 API (GetText), and nanobind has no caster for std::u16string.
        r"|GetTextAsU8String|GetTextAsWstring|GetTextAsU16String|GetTextAsU32String"
        r")$"
    )

    # Unicode text setters (SetText overloads taking wstring_view/u16string_view):
    # same rationale as the getters above, and nanobind has no caster for those types.
    options.fn_exclude_by_param_type__regex = r"wstring_view|u8string_view|u16string_view|u32string_view"

    # The language may be None (nullptr, the default: no syntax highlighting)
    options.fn_params_pointer_accept_none__regex = r"^SetLanguage$"
    options.fn_return_pointer_optional__regex = r"^GetLanguage$|^LookupLanguage$|^LookupLanguageByExtension$"

    options.srcmlcpp_options.code_preprocess_function = preprocess

    generator = litgen.LitgenGenerator(options)
    generator.process_cpp_file(MAIN_DIR + "/ImGuiColorTextEdit/TextEditor.h")
    generator.process_cpp_file(MAIN_DIR + "/ImGuiColorTextEdit/TextDiff.h")

    generator.write_generated_code(
        output_cpp_pydef_file=output_cpp_pydef_file,
        output_stub_pyi_file=output_stub_pyi_file,
    )


if __name__ == "__main__":
    main()

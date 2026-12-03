# Part of ImGui Bundle - MIT License - Copyright (c) 2022-2026 Pascal Thomet - https://github.com/pthom/imgui_bundle
import os

import litgen
from codemanip import code_utils


THIS_DIR = os.path.dirname(__file__)
PYDEF_DIR = THIS_DIR
STUB_DIR = THIS_DIR + "/../../../bindings/imgui_bundle/"

CPP_HEADERS_DIR = THIS_DIR + "/../immapp"


def main() -> None:
    print("autogenerate_immapp")
    output_cpp_pydef_file = PYDEF_DIR + "/pybind_immapp_cpp.cpp"
    output_stub_pyi_file = STUB_DIR + "/immapp/immapp_cpp.pyi"

    # Configure options
    options = litgen.LitgenOptions()
    # the narrative programming directives (::md, ::code, ::endcode, ::endmd, also after a "/*") and the lone "*/"
    options.comments_exclude_lines_regex = r"^\s*(/\*)?::(md|code|endcode|endmd)(\s|$)|^\s*\*/\s*$"
    options.use_nanobind()
    options.fn_params_type_replacements.add_replacements([(r"\bImVec2\b", "ImVec2Like"), (r"\bImVec4\b", "ImVec4Like")])
    options.var_names_replacements.add_last_replacement(r"^java_script$", "javascript")  # SnippetLanguage::JavaScript

    options.namespaces_root = ["ImmApp"]
    # In the comments' backticks, C++ names become Python names: `ImGui::Text()` -> `imgui.text()`
    options.comments_python_names_in_backticks = True
    options.comments_python_modules = {"ImmApp": "immapp", "ImGui": "imgui"}
    options.comments_python_names_of_other_modules = {
        "imgui": litgen.python_names_in_stub(STUB_DIR + "/imgui/__init__.pyi")
    }
    options.original_signature_flag_show = True
    options.python_run_black_formatter = True
    options.srcmlcpp_options.ignored_warning_parts.append(
        "Block elements of type decl_stmt are not supported in python conversion"
    )
    options.srcmlcpp_options.header_filter_acceptable__regex = code_utils.append_regex(options.srcmlcpp_options.header_filter_acceptable__regex, "IMGUI_BUNDLE_WITH_IMGUI_NODE_EDITOR|IMGUI_BUNDLE_WITH_IMPLOT_AND_IMGUI_NODE_EDITOR")
    options.srcmlcpp_options.ignored_warning_parts += ["unhandled tag endif", "unhandled tag ifdef"]

    options.fn_return_force_policy_reference_for_references__regex = r".*"
    options.fn_return_force_policy_reference_for_pointers__regex = r".*"

    generator = litgen.LitgenGenerator(options)
    generator.process_cpp_file(CPP_HEADERS_DIR + "/immapp.h")
    generator.process_cpp_file(CPP_HEADERS_DIR + "/runner.h")  # the main API first: the stub's order is the API pages'
    generator.process_cpp_file(CPP_HEADERS_DIR + "/immapp_widgets.h")
    generator.process_cpp_file(CPP_HEADERS_DIR + "/clock.h")
    generator.process_cpp_file(CPP_HEADERS_DIR + "/code_utils.h")
    generator.process_cpp_file(CPP_HEADERS_DIR + "/../../imgui_rich_md/imgui_rich_md/imgui_rich_md/backends/code_editor/snippets.h")

    generator.write_generated_code(
        output_cpp_pydef_file=output_cpp_pydef_file,
        output_stub_pyi_file=output_stub_pyi_file,
    )


if __name__ == "__main__":
    main()

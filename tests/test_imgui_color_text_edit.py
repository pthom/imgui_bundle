# Part of ImGui Bundle - MIT License - Copyright (c) 2022-2026 Pascal Thomet - https://github.com/pthom/imgui_bundle
"""The text editor's language may be None: no language, the default (issue #512). No GUI needed."""
import sys


def test_set_language_none() -> None:
    # We skip windows, see note at the top of lg_imgui_bundle_test.py
    if sys.platform == "win32":
        return

    from imgui_bundle.imgui_color_text_edit import TextEditor, TextDiff

    editor = TextEditor()
    assert editor.get_language() is None
    editor.set_language(TextEditor.lookup_language("Python"))
    assert editor.get_language_name() == "Python"
    editor.set_language(None)
    assert not editor.has_language()
    assert editor.get_language() is None

    diff = TextDiff()
    diff.set_language(TextEditor.lookup_language("C++"))
    assert diff.get_language() is not None
    diff.set_language(None)
    assert diff.get_language() is None


def test_javascript_and_shell() -> None:
    if sys.platform == "win32":
        return

    from imgui_bundle.imgui_color_text_edit import TextEditor

    for name, extension in (("JavaScript", ".mjs"), ("Shell", ".bash")):
        language = TextEditor.lookup_language_by_extension(extension)
        assert language is not None and language.name == name


def test_changes_and_key_mappings_are_lists() -> None:
    """TextEditor.Changes and TextEditor.KeyMappings derive from std::vector in C++: len(), [] and for work in Python"""
    if sys.platform == "win32":
        return

    from imgui_bundle import imgui
    from imgui_bundle.imgui_color_text_edit import TextEditor

    editor = TextEditor()
    editor.set_text("hello\nworld")
    reported: list[tuple[bool, str]] = []
    editor.set_transaction_callback(lambda changes: reported.extend((c.insert, c.text) for c in changes))

    changes = TextEditor.Changes()
    changes.insert_text(TextEditor.DocPos(1, 0), "big ")
    changes.insert_text(TextEditor.DocPos(0, 5), "!")
    assert len(changes) == 2 and changes[0].text == "big "
    editor.apply_changes(changes)
    assert editor.get_text().splitlines() == ["hello!", "big world"]
    assert sorted(reported) == [(True, "!"), (True, "big ")]

    find_key = imgui.Key.mod_ctrl | imgui.Key.f
    mappings = editor.get_key_mappings()
    assert any(m.keychord == find_key and m.function == TextEditor.Function.open_find_replace for m in mappings)
    mappings.delete_mapping(find_key)
    editor.set_key_mappings(mappings)
    assert all(m.keychord != find_key for m in editor.get_key_mappings())

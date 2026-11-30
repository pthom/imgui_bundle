#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Dear ImGui in a pygame window, with a pure Python backend.

Add ImGui to your own [pygame](https://www.pygame.org) game: you write the game loop, and a Python backend does the
rest. The backend passes pygame's events to ImGui and draws it with PyOpenGL. Shows a window with markdown, a formula
and a few widgets. Needs `pip install imgui-bundle[opengl] pygame-ce` (or `pygame`, up to Python 3.13: not both).

See [Pure Python backends](https://imgui-bundle.pages.dev/doc/python/pure-python-backend/). Unlike `immapp.run()`,
there is no Hello ImGui here: no DPI handling, themes or assets. All the backends:
[python_backends](https://github.com/pthom/imgui_bundle/tree/main/bindings/imgui_bundle/python_backends).
"""

from __future__ import absolute_import

from imgui_bundle import imgui, rich_md
from imgui_bundle.python_backends.pygame_backend import PygameRenderer
import OpenGL.GL as gl  # pip install PyOpenGL
import pygame
import sys


class AppState:
    text: str = """Hello, World\nLorem ipsum, etc.\netc."""
    text2: str = "Ahh"


app_state = AppState()


def main():
    pygame.init()
    size = 800, 600

    # --- request an OpenGL 3.3 core (forward-compatible) context ---
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION, 3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION, 3)
    pygame.display.gl_set_attribute(
        pygame.GL_CONTEXT_PROFILE_MASK, pygame.GL_CONTEXT_PROFILE_CORE
    )
    # macOS needs the forward-compatible flag too
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_FORWARD_COMPATIBLE_FLAG, 1)
    pygame.display.set_mode(size, pygame.DOUBLEBUF | pygame.OPENGL | pygame.RESIZABLE)

    imgui.create_context()
    impl = PygameRenderer()
    md_options = rich_md.MarkdownOptions()
    md_options.with_latex = True  # LaTeX formulas ($...$ and $$...$$)
    rich_md.create_context(md_options)  # the markdown fonts load at the first render

    io = imgui.get_io()
    io.display_size = size

    show_custom_window = True

    while 1:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                sys.exit(0)
            impl.process_event(event)
        impl.process_inputs()

        imgui.new_frame()

        if imgui.begin_main_menu_bar():
            if imgui.begin_menu("File", True):

                clicked_quit, selected_quit = imgui.menu_item(
                    "Quit", "Cmd+Q", False, True
                )

                if clicked_quit:
                    sys.exit(0)

                imgui.end_menu()
            imgui.end_main_menu_bar()

        if show_custom_window:
            imgui.set_next_window_size((400, 400))
            is_expand, show_custom_window = imgui.begin("Custom window", True)
            if is_expand:
                rich_md.render(r"""
                # Hello, World
                Here is some *markdown* text, and a formula: $e^{i\pi} + 1 = 0$

                ![](images/world.png)

                ```python
                print("code blocks too")
                ```
                """)

                imgui.text("Example Text")
                if imgui.button("Hello"):
                    print("World")
                _, app_state.text = imgui.input_text_multiline(
                    "Edit", app_state.text, imgui.ImVec2(200, 200)
                )
                _, app_state.text2 = imgui.input_text("Text2", app_state.text2)

                io = imgui.get_io()
                imgui.text(f"""
                Keyboard modifiers:
                    {io.key_ctrl=}
                    {io.key_alt=}
                    {io.key_shift=}
                    {io.key_super=}""")
            imgui.end()

        # note: cannot use screen.fill((1, 1, 1)) because pygame's screen
        #       does not support fill() on OpenGL sufraces
        gl.glClearColor(1, 1, 1, 1)
        gl.glClear(gl.GL_COLOR_BUFFER_BIT)
        imgui.render()
        impl.render(imgui.get_draw_data())

        pygame.display.flip()


if __name__ == "__main__":
    main()

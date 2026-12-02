# imgui_explorer: interactive explorer for ImGui, ImPlot, ImPlot3D, ImAnim
#
# Included from ./CMakeLists.txt, which calls iex_main().
#
# Structure (top to bottom):
#   _iex_copy / _iex_copy_as        low-level file-copy helpers
#   iex_setup_demo_code_dir          populate binary demo_code/ at configure time
#   iex_add_imgui_explorer_lib         build imgui_explorer_lib static library
#   iex_link_imgui_bundle_to_imgui_explorer  plug into imgui_bundle INTERFACE
#   iex_add_imgui_explorer_app         build standalone exe (optional)
#   iex_main                         entry point


# ---------------------------------------------------------------------------
# Low-level copy helpers (private)
# ---------------------------------------------------------------------------

# Copy src → dest/<original-filename>  (keeps the name)
function(_iex_copy src dest)
    get_filename_component(filename ${src} NAME)
    configure_file(${src} ${dest}/${filename} COPYONLY)
endfunction()

# Copy src → dest/<name>  (renames on arrival)
function(_iex_copy_as src name dest)
    configure_file(${src} ${dest}/${name} COPYONLY)
endfunction()


# ---------------------------------------------------------------------------
# Demo code folder
#
# Files are copied to ${CMAKE_BINARY_DIR}/bin/demo_code/ at CMake configure
# time with their natural extensions (.cpp / .py / .h / .pyi).
# They are never placed in assets/ so they are never preloaded/bundled.
#
# Desktop  : read lazily via std::ifstream(IEX_DEMO_CODE_DIR + "/" + filename)
# Emscripten: served alongside the app, fetched lazily via emscripten_async_wget()
# ---------------------------------------------------------------------------
function(iex_setup_demo_code_dir)
    set(b    ${IMGUI_BUNDLE_PATH})
    set(dest ${CMAKE_BINARY_DIR}/bin/demo_code)
    file(MAKE_DIRECTORY ${dest})

    # C++ demo files
    _iex_copy(${b}/external/ImAnim/ImAnim/im_anim_demo_basics.cpp    ${dest})
    _iex_copy(${b}/external/imgui_kit/imgui_kit/imgui_kit_demo.cpp    ${dest})
    _iex_copy(${b}/external/imgui_touch/imgui_touch/imgui_touch_demo.cpp ${dest})
    if(IMGUI_BUNDLE_WITH_IMANIM_FULL_DEMOS)
        _iex_copy(${b}/external/ImAnim/ImAnim/im_anim_demo.cpp           ${dest})
        _iex_copy(${b}/external/ImAnim/ImAnim/im_anim_doc.cpp            ${dest})
        _iex_copy(${b}/external/ImAnim/ImAnim/im_anim_usecase.cpp        ${dest})
    endif()
    _iex_copy(${b}/external/imgui/imgui/imgui_demo.cpp               ${dest})
    _iex_copy(${b}/external/implot/implot/implot_demo.cpp            ${dest})
    _iex_copy(${b}/external/implot3d/implot3d/implot3d_demo.cpp      ${dest})

    # Python demo files
    set(pydemos ${b}/bindings/imgui_bundle/demos_python/demos_imgui_explorer)
    _iex_copy(${pydemos}/im_anim_demo_basics.py ${dest})
    _iex_copy(${pydemos}/imgui_demo.py          ${dest})
    _iex_copy(${pydemos}/implot_demo.py         ${dest})
    _iex_copy(${pydemos}/implot3d_demo.py       ${dest})
    _iex_copy(${pydemos}/imgui_kit_demo.py      ${dest})
    _iex_copy(${pydemos}/imgui_touch_demo.py    ${dest})

    # C++ API headers
    _iex_copy(${b}/external/imgui/imgui/imgui.h                      ${dest})
    _iex_copy(${b}/external/imgui/imgui/imgui_internal.h             ${dest})
    _iex_copy(${b}/external/implot/implot/implot.h                   ${dest})
    _iex_copy(${b}/external/implot/implot/implot_internal.h          ${dest})
    _iex_copy(${b}/external/implot3d/implot3d/implot3d.h             ${dest})
    _iex_copy(${b}/external/implot3d/implot3d/implot3d_internal.h    ${dest})
    _iex_copy(${b}/external/ImAnim/ImAnim/im_anim.h                  ${dest})
    _iex_copy(${b}/external/imgui_kit/imgui_kit/imgui_kit.h            ${dest})
    _iex_copy(${b}/external/imgui_touch/imgui_touch/imgui_touch.h      ${dest})

    # Python stubs (renamed: subdir/__init__.pyi → flat name)
    set(stubs ${b}/bindings/imgui_bundle)
    _iex_copy_as(${stubs}/imgui/__init__.pyi     imgui.pyi             ${dest})
    _iex_copy_as(${stubs}/imgui/internal.pyi     imgui_internal.pyi    ${dest})
    _iex_copy_as(${stubs}/implot/__init__.pyi    implot.pyi            ${dest})
    _iex_copy_as(${stubs}/implot/internal.pyi    implot_internal.pyi   ${dest})
    _iex_copy_as(${stubs}/implot3d/__init__.pyi  implot3d.pyi          ${dest})
    _iex_copy_as(${stubs}/implot3d/internal.pyi  implot3d_internal.pyi ${dest})
    _iex_copy_as(${stubs}/im_anim.pyi            im_anim.pyi           ${dest})
    _iex_copy_as(${stubs}/imgui_kit.pyi          imgui_kit.pyi         ${dest})
    _iex_copy_as(${stubs}/imgui_touch.pyi        imgui_touch.pyi       ${dest})

    # The API index (one JSON per module, read by the code viewer's API tab), written by `just api_pages`
    # into docs/book/api/json/ (ignored by git): copied when present
    set(api_json ${b}/docs/book/api/json)
    set(api_modules imgui imgui.internal implot implot.internal implot3d implot3d.internal im_anim imgui_kit imgui_touch)
    set(api_missing "")
    foreach(module ${api_modules})
        if(EXISTS ${api_json}/${module}.json)
            _iex_copy(${api_json}/${module}.json ${dest}/api_index)
        else()
            list(APPEND api_missing ${module})
        endif()
    endforeach()
    if(api_missing)
        message(STATUS "imgui_explorer: no API index for ${api_missing} (run `just api_pages`, then configure again)")
    endif()
endfunction()



# ---------------------------------------------------------------------------
# imgui_explorer_lib: the library exposing ShowImGuiExplorerGui_Cpp/Python()
# ---------------------------------------------------------------------------
function(iex_add_imgui_explorer_lib)
    set(src ${CMAKE_CURRENT_FUNCTION_LIST_DIR})
    add_library(imgui_explorer_lib STATIC
        ${src}/src/imgui_explorer.cpp
        ${src}/src/library_config.cpp
        ${src}/src/library_config.h
        ${src}/src/demo_code_viewer.cpp
        ${src}/src/demo_code_viewer.h
        ${src}/src/api_index.cpp
        ${src}/src/api_index.h
        ${src}/imgui_explorer.h
    )
    target_link_libraries(imgui_explorer_lib PUBLIC
        imgui implot implot3d hello_imgui immapp imgui_color_text_edit imgui_rich_md imgui_kit imgui_touch)
    if(IMGUI_BUNDLE_WITH_IMANIM)
        target_link_libraries(imgui_explorer_lib PUBLIC imanim)
        if(IMGUI_BUNDLE_WITH_IMANIM_FULL_DEMOS)
            target_compile_definitions(imgui_explorer_lib PRIVATE IMGUI_BUNDLE_WITH_IMANIM_FULL_DEMOS)
        endif()
    endif()

    target_include_directories(imgui_explorer_lib
        PUBLIC  $<BUILD_INTERFACE:${src}/..>     # for imgui_explorer/imgui_explorer.h, the path of an install
        PUBLIC  $<BUILD_INTERFACE:${src}>        # for imgui_explorer.h (the library's own sources)
        PRIVATE $<BUILD_INTERFACE:${src}/src>    # for internal headers
    )
    # Desktop: demo code is read via std::ifstream from the binary-dir demo_code/ folder.
    # IEX_DEMO_CODE_DIR is baked in at compile time (Emscripten uses a relative URL instead).
    if(NOT EMSCRIPTEN)
        target_compile_definitions(imgui_explorer_lib PRIVATE
            IEX_DEMO_CODE_DIR="${CMAKE_BINARY_DIR}/bin/demo_code"
        )
    endif()
endfunction()


# ---------------------------------------------------------------------------
# Bundle integration: plug into imgui_bundle INTERFACE and install machinery
# ---------------------------------------------------------------------------
function(iex_link_imgui_bundle_to_imgui_explorer)
    target_link_libraries(imgui_bundle INTERFACE imgui_explorer_lib)
    target_compile_definitions(imgui_bundle INTERFACE IMGUI_BUNDLE_WITH_IMGUI_EXPLORER_LIB)
    if(COMMAND ibd_add_installable_dependency AND IMGUI_BUNDLE_INSTALL_CPP)
        install(FILES ${CMAKE_CURRENT_FUNCTION_LIST_DIR}/imgui_explorer.h DESTINATION include/imgui_explorer)
        ibd_add_installable_dependency(imgui_explorer_lib)
    endif()
endfunction()


# ---------------------------------------------------------------------------
# Standalone exe (optional)
# ---------------------------------------------------------------------------
function(iex_add_imgui_explorer_app)
    # The output folder, set before the target is created: hello_imgui places the web favicon there at configure time
    set(CMAKE_RUNTIME_OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR}/bin)
    # The web page's title, description and loading text: what search engines and AI assistants read, since they
    # fetch the page without running it. Then its card when a link to it is shared (LinkedIn, X, Discord...).
    # All are slots of hello_imgui's shell.
    if(EMSCRIPTEN)
        set(HELLO_IMGUI_ICON_DISPLAY_NAME "Dear ImGui Explorer")
    endif()
    set(HELLO_IMGUI_SHELL_LOADING_TEXT [=[<p><b>Dear ImGui Explorer</b>: the demos of Dear ImGui, ImPlot, ImPlot3D, ImGuiTouch and ImGuiKit, live, each beside its code, in C++ and Python.</p>
    <p>Part of <a href="https://imgui-bundle.pages.dev/">Dear ImGui Bundle</a></p>
    <p>For AI assistants: <a href="https://imgui-bundle.pages.dev/llms/explorers.txt">imgui-bundle.pages.dev/llms/explorers.txt</a></p>]=])
    set(HELLO_IMGUI_SHELL_HEAD [=[<meta name="description" content="The demos of Dear ImGui, ImPlot, ImPlot3D, ImGuiTouch and ImGuiKit, live in your browser, each beside its code, in C++ and Python, with the API at hand.">
    <meta property="og:type" content="website">
    <meta property="og:title" content="Dear ImGui Explorer">
    <meta property="og:description" content="The demos of Dear ImGui, ImPlot, ImPlot3D, ImGuiTouch and ImGuiKit, live in your browser, each beside its code, in C++ and Python, with the API at hand.">
    <meta property="og:url" content="https://pthom.github.io/imgui_explorer/">
    <meta property="og:image" content="https://imgui-bundle.pages.dev/resources/og/imgui_explorer.jpg">
    <meta property="og:image:width" content="1200">
    <meta property="og:image:height" content="630">
    <meta name="twitter:card" content="summary_large_image">]=])
    imgui_bundle_add_app(imgui_explorer ${CMAKE_CURRENT_FUNCTION_LIST_DIR}/imgui_explorer.main.cpp)
    if(EMSCRIPTEN)
        set_target_properties(imgui_explorer PROPERTIES OUTPUT_NAME index)
    endif()
endfunction()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------
function(iex_main)
    # If the app is requested, the lib is required
    if(IMGUI_BUNDLE_BUILD_IMGUI_EXPLORER_APP)
        set(IMGUI_BUNDLE_WITH_IMGUI_EXPLORER_LIB ON CACHE BOOL "" FORCE)
    endif()
    # Bail out if any required dependency is missing
    if(NOT IMGUI_BUNDLE_WITH_IMMAPP OR NOT IMGUI_BUNDLE_WITH_IMPLOT OR NOT IMGUI_BUNDLE_WITH_IMPLOT3D)
        message(WARNING "Not building imgui_explorer_lib (missing dependencies: imanim, immapp, implot, implot3d)")
        set(IMGUI_BUNDLE_WITH_IMGUI_EXPLORER_LIB OFF CACHE INTERNAL "" FORCE)
        return()
    endif()
    if(NOT IMGUI_BUNDLE_WITH_IMGUI_EXPLORER_LIB)
        return()
    endif()

    iex_add_imgui_explorer_lib()
    iex_link_imgui_bundle_to_imgui_explorer()
    iex_setup_demo_code_dir()   # populate bin/demo_code/ from source files

    if(IMGUI_BUNDLE_BUILD_IMGUI_EXPLORER_APP)
        iex_add_imgui_explorer_app()
    endif()

    # Note: lazy loading for Python bundle demos is a separate effort.
    # When implemented, it should also use the binary-dir demo_code/ approach.
endfunction()

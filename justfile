# ImGui Bundle development utilities

# Use bash for all recipes (default on Linux is dash via /bin/sh, which lacks `source`).
set shell := ["bash", "-cu"]

_pycmd := "PYTHONPATH=external/bindings_generation python -c"

# List all the targets in the justfile
default:
    @just --list


# ==============================================================
# External libraries management
# ==============================================================

# Show all external libraries with their remotes and branches
[group('libs')]
libs_info:
    @{{ _pycmd }} "from bundle_libs_tooling.all_external_libraries import show_libs_info; show_libs_info()"

# Reattach all submodules to branches and remotes (fork + official)
[group('libs')]
libs_reattach:
    {{ _pycmd }} "from bundle_libs_tooling.all_external_libraries import reattach_all_submodules; reattach_all_submodules()"

# Fetch all remotes for all submodules
[group('libs')]
libs_fetch:
    {{ _pycmd }} "from bundle_libs_tooling.all_external_libraries import fetch_all_submodules; fetch_all_submodules()"

# Pull all submodules
[group('libs')]
libs_pull:
    {{ _pycmd }} "from bundle_libs_tooling.all_external_libraries import pull_all_submodules; pull_all_submodules()"

# Check which fork libraries have new upstream changes
[group('libs')]
libs_check_upstream:
    {{ _pycmd }} "from bundle_libs_tooling.all_external_libraries import check_new_changes_in_official; check_new_changes_in_official()"

# Show new upstream commits not yet in a fork library (usage: just libs_log <name>)
[group('libs')]
libs_log lib:
    @{{ _pycmd }} "from bundle_libs_tooling.all_external_libraries import show_lib_upstream_log; show_lib_upstream_log('{{ lib }}')"

# Tag and rebase a fork library on its official upstream (usage: just libs_rebase <name>)
[group('libs')]
libs_rebase lib:
    {{ _pycmd }} "from bundle_libs_tooling.all_external_libraries import rebase_lib; rebase_lib('{{ lib }}')"

# Push a date tag to a fork library (usage: just libs_tag <name>)
[group('libs')]
libs_tag lib:
    {{ _pycmd }} "from bundle_libs_tooling.all_external_libraries import tag_lib; tag_lib('{{ lib }}')"

# Check that every submodule commit the bundle points to is on a remote branch (run before pushing the bundle)
[group('libs')]
libs_check_pushed:
    #!/usr/bin/env bash
    set -euo pipefail
    unpushed=$(git submodule foreach --quiet --recursive \
        'git branch -r --contains "$sha1" 2>/dev/null | grep -q . || echo "  $displaypath $sha1"')
    if [ -n "$unpushed" ]; then
        echo "Submodule commits on no remote branch (push them before the bundle):" >&2
        echo "$unpushed" >&2
        exit 1
    fi
    echo "All submodule commits are on a remote branch."

# Push the bundle, once libs_check_pushed passes (the only way to push the bundle)
[group('libs')]
bundle_push: libs_check_pushed
    git push

# Regenerate Python bindings for a single library (usage: just libs_bindings <name>)
[group('libs')]
libs_bindings lib:
    {{ _pycmd }} "from autogenerate_all import autogenerate_by_name; autogenerate_by_name('{{ lib }}')"

# Regenerate Python bindings for all libraries
[group('libs')]
libs_bindings_all:
    {{ _pycmd }} "from autogenerate_all import main; main()"


# ==============================================================
# ImGui Bundle Explorer (emscripten, with OpenCV)
# ==============================================================

# Build imgui bundle explorer emscripten (with OpenCV for demos)
[group('ibex')]
ibex_build:
    mkdir -p build_ibex_ems && \
    cd build_ibex_ems && \
    if [ -f ~/emsdk/emsdk_env.sh ]; then source ~/emsdk/emsdk_env.sh; fi && \
    emcmake cmake .. -DCMAKE_BUILD_TYPE=Release -DIMMVISION_FETCH_OPENCV=ON -DIMGUI_BUNDLE_DEMOS_WITH_OPENCV=ON \
        -DIMGUI_RICHMD_WITH_DOWNLOAD_IMAGES=ON && \
    make -j 4

# Clean imgui bundle explorer emscripten build
[group('ibex')]
ibex_clean:
    rm -rf build_ibex_ems

# Serve emscripten with CORS
[group('ibex')]
ibex_serve:
    rm -f build_ibex_ems/bin/*.gz && \
    cd build_ibex_ems/bin && \
    python ../../ci_scripts/webserver_multithread_policy.py -p 8642


# ==============================================================
# ImGui Explorer (emscripten, lightweight)
# ==============================================================

# Build imgui explorer emscripten
[group('imex')]
imex_ems_build:
    mkdir -p build_imex_ems && \
    cd build_imex_ems && \
    if [ -f ~/emsdk/emsdk_env.sh ]; then source ~/emsdk/emsdk_env.sh; fi && \
    emcmake cmake .. -DCMAKE_BUILD_TYPE=Release \
                     -DIMGUI_BUNDLE_BUILD_IMGUI_EXPLORER_APP=ON -DIMGUI_BUNDLE_WITH_IMANIM=ON -DIMGUI_BUNDLE_BUILD_DEMOS=OFF -DIMGUI_BUNDLE_WITH_IMMVISION=OFF && \
    cmake --build . -j 8

# Serve imgui explorer
[group('imex')]
imex_ems_serve: imex_ems_build
    echo "add ?lib=imgui, ?lib=implot, ?lib=implot3d or ?lib=imanim to the URL to load the corresponding manual page"
    rm -f build_imex_ems/bin/demo_code/*.gz
    cd build_imex_ems/bin && python ../../ci_scripts/webserver_multithread_policy.py -p 7006

# Clean imgui explorer emscripten build
[group('imex')]
imex_ems_clean:
    rm -rf build_imex_ems

# Deploy imgui explorer to https://pthom.github.io/imgui_explorer/ (copies build into github pages repo, commits, pushes)
[group('imex')]
imex_ems_deploy: imex_ems_build
    ./ci_scripts/imex_ems_deploy.sh


# ==============================================================
# C++ package (cmake --install) and _example_integration
# ==============================================================
# The package is configured with the "cpp_package" preset (CMakePresets.json), which sets the
# build and install dirs below, and CMAKE_FIND_NO_INSTALL_PREFIX (so that a previous install is
# never mistaken for system libraries).
# The installed package is verified by building _example_integration against it.
# _example_integration can get imgui_bundle in three ways (see its Readme):
# an installed package, a copy in external/imgui_bundle, or FetchContent.
# Notes:
# - "--config Release" is needed by multi-config generators (Visual Studio), harmless elsewhere
# - on Windows (Git Bash), external/imgui_bundle is a junction (ln -s would copy the repo)

_cpp_pkg_build := "builds/cpp_package/build"
_cpp_pkg_install := justfile_directory() + "/builds/cpp_package/install"
_example_dir := justfile_directory() + "/_example_integration"
_example_app := "imgui_bundle_example_integration"
# Conan 2, run through uv: nothing to install
_conan := "uvx --from conan conan"

# Build imgui_bundle (C++ only, no demos) and install it into builds/cpp_package/install
[group('cpp_package')]
cpp_package_install:
    rm -rf "{{ _cpp_pkg_install }}"
    cmake --preset cpp_package
    cmake --build {{ _cpp_pkg_build }} --config Release -j
    cmake --install {{ _cpp_pkg_build }} --config Release

# Clean the C++ package build and install, and the _example_integration builds
[group('cpp_package')]
cpp_package_clean:
    rm -rf {{ _cpp_pkg_build }} "{{ _cpp_pkg_install }}" "{{ _example_dir }}"/build_* "{{ _example_dir }}"/external

# Build _example_integration against the installed package (run cpp_package_install first)
[group('cpp_package')]
example_integration_installed:
    @test -d "{{ _cpp_pkg_install }}" || { echo "{{ _cpp_pkg_install }} not found: run 'just cpp_package_install' first"; exit 1; }
    cmake -S "{{ _example_dir }}" -B "{{ _example_dir }}/build_installed" -DCMAKE_BUILD_TYPE=Release -DCMAKE_PREFIX_PATH="{{ _cpp_pkg_install }}" | tee /tmp/example_integration_configure.log
    grep -q "Using installed imgui_bundle" /tmp/example_integration_configure.log
    cmake --build "{{ _example_dir }}/build_installed" --config Release -j

# Run the _example_integration app built against the installed package
[group('cpp_package')]
example_integration_run:
    cd "{{ _example_dir }}/build_installed" && if [ -d {{ _example_app }}.app ]; then open ./{{ _example_app }}.app; elif [ -f Release/{{ _example_app }}.exe ]; then ./Release/{{ _example_app }}.exe; else ./{{ _example_app }}; fi

# Build _example_integration with imgui_bundle in external/imgui_bundle (a link to this repo)
[group('cpp_package')]
example_integration_subdir:
    mkdir -p "{{ _example_dir }}/external"
    {{ if os() == "windows" { 'cmd //c "mklink /J \"$(cygpath -w "' + _example_dir + '/external/imgui_bundle")\" \"$(cygpath -w "' + justfile_directory() + '")\""' } else { 'ln -sfn "' + justfile_directory() + '" "' + _example_dir + '/external/imgui_bundle"' } }}
    cmake -S "{{ _example_dir }}" -B "{{ _example_dir }}/build_subdir" -DCMAKE_BUILD_TYPE=Release -DIMGUI_BUNDLE_BUILD_DEMOS=OFF
    cmake --build "{{ _example_dir }}/build_subdir" --config Release -j --target {{ _example_app }}

# Build _example_integration with FetchContent (source redirected to this repo, no download)
[group('cpp_package')]
example_integration_fetch:
    {{ if os() == "windows" { 'cmd //c "rmdir \"$(cygpath -w "' + _example_dir + '/external/imgui_bundle")\"" 2>/dev/null || true' } else { 'rm -f "' + _example_dir + '/external/imgui_bundle"' } }}
    cmake -S "{{ _example_dir }}" -B "{{ _example_dir }}/build_fetch" -DCMAKE_BUILD_TYPE=Release -DIMGUI_BUNDLE_BUILD_DEMOS=OFF -DFETCHCONTENT_SOURCE_DIR_IMGUI_BUNDLE="{{ justfile_directory() }}"
    cmake --build "{{ _example_dir }}/build_fetch" --config Release -j --target {{ _example_app }}

# Test the three ways to integrate imgui_bundle (installed package, subfolder, FetchContent)
[group('cpp_package')]
example_integration_all: cpp_package_install example_integration_installed example_integration_subdir example_integration_fetch
    @echo "example_integration: the three integration modes build"

# Check that the markdown API of v1.92.900 (imgui_md_wrapper.h, ImGuiMd) compiles and links against the installed package
[group('cpp_package')]
test_cpp_compat:
    @test -d "{{ _cpp_pkg_install }}" || { echo "{{ _cpp_pkg_install }} not found: run 'just cpp_package_install' first"; exit 1; }
    cmake -S tests/cpp_compat -B builds/cpp_package/cpp_compat -DCMAKE_BUILD_TYPE=Release -DCMAKE_PREFIX_PATH="{{ _cpp_pkg_install }}"
    cmake --build builds/cpp_package/cpp_compat --config Release -j

# Check that the installed package holds every library: each one's main header compiles, and one function of each links
[group('cpp_package')]
test_cpp_install_headers:
    @test -d "{{ _cpp_pkg_install }}" || { echo "{{ _cpp_pkg_install }} not found: run 'just cpp_package_install' first"; exit 1; }
    cmake -S tests/cpp_install_headers -B builds/cpp_package/cpp_install_headers -DCMAKE_BUILD_TYPE=Release -DCMAKE_PREFIX_PATH="{{ _cpp_pkg_install }}"
    cmake --build builds/cpp_package/cpp_install_headers --config Release -j

# Create the Conan package from this checkout (conan/conanfile.py), and build its test_package
[group('cpp_package')]
conan_create *ARGS:
    {{ _conan }} create conan -c user.imgui_bundle:source_dir="{{ justfile_directory() }}" --build=missing {{ ARGS }}

# Remove the imgui_bundle packages from the local Conan cache
[group('cpp_package')]
conan_clean:
    {{ _conan }} remove "imgui_bundle/*" -c


# ==============================================================
# CI / Docker
# ==============================================================

# Run a musllinux docker container with the repo mounted. Sources will be in /work inside the container.
[group('ci')]
cibuild_docker_musllinux:
    docker run -it --rm -v {{justfile_directory()}}:/work -w /work quay.io/pypa/musllinux_1_1_x86_64 bash

# Run a manylinux docker container with the repo mounted. Sources will be in /work inside the container.
[group('ci')]
cibuild_docker_manylinux:
    docker run -it --rm -v {{justfile_directory()}}:/work -w /work quay.io/pypa/manylinux2014_x86_64 bash


# ==============================================================
# Release checks (docs/book/devel_docs/release_validation.md)
# ==============================================================

# The recent Wheels runs of the CI: the run id for `release_smoke` and `wheel_diff` (only a finished `success` has wheels)
[group('release')]
release_runs limit="8":
    @gh run list -R pthom/imgui_bundle --workflow Wheels --limit {{limit}} \
        --json databaseId,status,conclusion,createdAt,headSha,displayTitle \
        --jq '.[] | [.databaseId, (if .status == "completed" then .conclusion else .status end), (.createdAt | fromdateiso8601 | strflocaltime("%a %d %H:%M")), .headSha[0:8], .displayTitle[0:60]] | @tsv'

# The smoke test of a Wheels run's wheels on this Mac (`--python 3.11`, `--vms`), or of PyPI's (`--from-pypi <version>`)
[group('release')]
[positional-arguments]
release_smoke *args:
    python -u ci_scripts/release_checks/release_smoke.py "$@"

# The Python API against a version on PyPI: the current Python's imgui_bundle, or a wheel (`--wheel <file>`)
[group('release')]
[positional-arguments]
api_compare old_version *args:
    python -u ci_scripts/release_checks/api_compare.py "$@"

# The wheels of a CI Wheels run against those of a version on PyPI: the files added and removed, the sizes
[group('release')]
wheel_diff old_version run_id:
    python -u ci_scripts/release_checks/wheel_diff.py {{old_version}} {{run_id}}


# ==============================================================
# Documentation
# ==============================================================

# Build the doc in interactive mode (for dev — serves at port-root, BASE_URL not needed)
[group('docs')]
doc_serve: playground_examples_docs api_pages
    cd docs/book && jupyter-book start

# Build HTML + PDF for Cloudflare deploy
[group('docs')]
doc_build_cf: playground_examples_docs api_pages
    #!/usr/bin/env bash
    set -euo pipefail
    PDF=docs/book/_build/exports/imgui_bundle_book.pdf
    # A clean build: the build never removes its hashed files, and the site would carry every past PDF (the
    # downloaded theme template stays)
    (cd docs/book && jupyter-book clean --site --html --temp --exports --yes)
    (cd docs/book && BASE_URL=/doc jupyter-book build --html)
    python ci_scripts/book_postprocess.py  # a script in each page: the URL's hash re-applied after hydration (Firefox)
    # jupyter-book exits 0 even when the typst compilation fails, so remove the
    # previous export and check that a new one was really produced: otherwise a
    # months-old PDF would be silently copied to the site.
    rm -f "$PDF"
    (cd docs/book && jupyter-book build --pdf)
    if [ ! -f "$PDF" ]; then
        echo "ERROR: the PDF export failed (see the typst errors above)." >&2
        exit 1
    fi
    mkdir -p docs/book/_build/html/assets
    cp "$PDF" docs/book/_build/html/assets/imgui_bundle_book.pdf


# ==============================================================
# Pyodide
# ==============================================================
# Note: see ci_scripts/pyodide_local_build/Readme.md
# for more info about the local pyodide build setup

# Build pyodide wheel (slim: excludes demos and LaTeX fonts to reduce size)
# Note: the `*pyemscripten*` glob matches the wheel platform tag
# `pyemscripten_YYYY_M_wasm32` produced by pyodide-build 0.34.1+ (PEP 783).
# If pyodide-build renames the tag again, update this glob and pyodide_clean's
# glob accordingly. See the UPGRADE RUNBOOK at the top of
# ci_scripts/pyodide_local_build/config_versions_pyodide.sh.
[group('pyodide')]
pyodide_build: pyodide_clean
    source ci_scripts/pyodide_local_build/venv_pyo/bin/activate && source ci_scripts/pyodide_local_build/emsdk/emsdk_env.sh && IMGUI_BUNDLE_SLIM_PYODIDE_WHEEL=1 pyodide build
    cp dist/imgui_bundle*pyemscripten*.whl pyodide_projects/_pyodide_resources/local_wheels/
    cp dist/imgui_bundle*pyemscripten*.whl pyodide_projects/projects/local_wheels/

# Start browser test server (serves test HTML pages)
[group('pyodide')]
pyodide_serve_projects:
    cd pyodide_projects/projects && python ../serve_cors.py --port 6456

# Run any Python demo in Pyodide (browse http://localhost:6789/)
[group('pyodide')]
pyodide_demo_runner:
    python pyodide_projects/pyodide_demo_runner/serve.py --port 6789

# Playground: the examples menu's descriptions (from the docstrings), the bundle folders' manifests, and the book's Demos & Tutorials page
[group('pyodide')]
playground_examples_docs:
    python ci_scripts/playground_examples_docs.py

# The book's API pages (docs/book/api), from the Python stubs: see the docstring of ci_scripts/api_pages.py
[group('docs')]
api_pages:
    python ci_scripts/api_pages.py

# The API pages' pictures of the explorer's demo sections (website resources), from its web build: see the docstring
# of ci_scripts/api_pictures.py (`just api_pictures --stale` at each release)
[group('docs')]
[positional-arguments]
api_pictures *args:
    uv run --no-project --with playwright --with pillow python ci_scripts/api_pictures.py "$@"

# The pictures go to the website resources; the browser-only examples: see ci_scripts/playground_screenshots.py
# Playground: retake the examples' pictures (all, or some: `just playground_screenshots julia_map boids`)
[group('pyodide')]
playground_screenshots *names:
    python ci_scripts/playground_screenshots.py {{names}}

# Playground: a Python demo in a window of a phone's size, its phone layout on the desktop
# (`just phone_size bindings/.../python_speed.py 322x571`; default 402x714)
[group('pyodide')]
phone_size demo size="402x714":
    python ci_scripts/run_at_phone_size.py {{demo}} {{size}}

# Playground: the C++ loops of the "Mandelbrot engines" example, compiled to the WebAssembly modules of the browser:
# one loaded with ctypes, one for its Web Workers (commit both with mandel_kernels.cpp). It needs emsdk (~/emsdk), in
# the version of the Pyodide build
[group('pyodide')]
playground_mandelbrot_wasm:
    #!/usr/bin/env bash
    set -euo pipefail
    source ~/emsdk/emsdk_env.sh > /dev/null
    cd bindings/imgui_bundle/demos_python/playground/examples/explorables/mandelbrot_engines
    em++ -O3 -std=c++20 -sSIDE_MODULE=1 -fPIC mandel_kernels.cpp -o mandel_kernels.wasm
    # The same, standalone: for the Web Workers (mandel_workers.js)
    em++ -O3 -std=c++20 mandel_kernels.cpp -o mandel_kernels_standalone.wasm --no-entry -sSTANDALONE_WASM \
        -sALLOW_MEMORY_GROWTH -sEXPORTED_FUNCTIONS=_mandel_double,_mandel_perturbation,_malloc,_free
    chmod 644 mandel_kernels.wasm mandel_kernels_standalone.wasm
    ls -l mandel_kernels.wasm mandel_kernels_standalone.wasm

# The narration clips of an explorable (`just narrator_audio rich_md_tour`): synthesized beside its scenario (git ignores
# them), then copied into the website resources, where the site serves them (commit them there)
[group('pyodide')]
narrator_audio lesson:
    #!/usr/bin/env bash
    set -euo pipefail
    lesson_dir=bindings/imgui_bundle/demos_python/playground/examples/explorables/{{lesson}}
    clips_dir=docs/clone_website_resources/imgui-bundle.pages.dev/resources/explorables/{{lesson}}/scenario_audio
    (cd "$lesson_dir" && python ../grokking/narrator.py build scenario.md)
    mkdir -p "$clips_dir"
    rsync -a --delete --include='*.mp3' --exclude='*' "$lesson_dir/scenario_audio/" "$clips_dir/"  # stale clips go

# Clean pyodide build artifacts
[group('pyodide')]
pyodide_clean:
    rm -rf .pyodide_build
    rm -f pyodide_projects/_pyodide_resources/local_wheels/imgui_bundle*pyemscripten*.whl
    rm -f dist/imgui_bundle*pyemscripten*.whl

# Install the tools to build pyodide wheels locally (pyodide-build, emsdk, etc.)
[group('pyodide')]
pyodide_setup_local_build:
    ./ci_scripts/pyodide_local_build/setup_pyodide_local_build.sh

# Pyodide deep clean (removes also the local build setup)
[group('pyodide')]
pyodide_deep_clean: pyodide_clean
    rm -rf ci_scripts/pyodide_local_build/venv_pyo
    rm -rf ci_scripts/pyodide_local_build/emsdk

# Clone pyodide-recipes repo and add fork remote
[group('pyodide')]
pyodide_setup_recipe_clone:
    git clone https://github.com/pyodide/pyodide-recipes.git ci_scripts/pyodide_local_build/pyodide_recipes
    cd ci_scripts/pyodide_local_build/pyodide_recipes && git remote add fork https://github.com/pthom/pyodide-recipes.git


# ==============================================================
# Cloudflare Pages deploy (to https://imgui-bundle.pages.dev/)
# ==============================================================
# See docs/book/devel_docs/cloudflare_deploy.md for the full workflow.
#
#   imgui-bundle.pages.dev/                      landing page (links)
#   imgui-bundle.pages.dev/playground/           pyodide playground
#   imgui-bundle.pages.dev/python_speed/         a demo on its own page (with ../demo_page/, their shell)
#   imgui-bundle.pages.dev/mandeltour/           the Mandelbrot tour on its own page (same shell)
#   imgui-bundle.pages.dev/min_pyodide_app/      minimal pyodide sample
#   imgui-bundle.pages.dev/local_wheels/         shared wheel (referenced as ../local_wheels/)
#   imgui-bundle.pages.dev/explorer/             ibex
#
# Requires: wrangler (`npm i -g wrangler`) and either
#   - env vars CLOUDFLARE_API_TOKEN + CLOUDFLARE_ACCOUNT_ID, or
#   - `wrangler login` / `wrangler whoami` auth
_CF_STAGING := "_cf_staging"
_CF_PROJECT := "imgui-bundle"

# Refresh the prebaked stock-data snapshots used by the Pyodide playground stock demo.
# Writes JSON files into docs/clone_website_resources/imgui-bundle.pages.dev/stock_data/.
# That directory belongs to a separate repo: after running this, cd there and commit + push by hand.
[group('cloudflare')]
cf_fetch_stock_data:
    python ci_scripts/cf_fetch_stock_data.py

# Clone or update docs/clone_website_resources/ from origin/main.
# This folder used to be a git submodule; now it is fetched on demand
# so it does not pollute regular contributors' checkouts.
[group('cloudflare')]
cf_resources_sync:
    #!/usr/bin/env bash
    set -euo pipefail
    DEST=docs/clone_website_resources
    URL=https://github.com/pthom/imgui_bundle_website_resources.git
    if [ ! -d "$DEST/.git" ]; then
        git clone --depth 1 "$URL" "$DEST"
        exit 0
    fi
    # Refuse to sync if the user has uncommitted changes
    if [ -n "$(git -C "$DEST" status --porcelain)" ]; then
        echo "ERROR: $DEST has uncommitted changes. Commit/push them first." >&2
        git -C "$DEST" status --short >&2
        exit 1
    fi
    git -C "$DEST" fetch origin main
    # Refuse to sync if local main has commits not on origin/main
    AHEAD=$(git -C "$DEST" rev-list --count origin/main..main 2>/dev/null || echo 0)
    if [ "$AHEAD" != "0" ]; then
        echo "ERROR: $DEST has $AHEAD local commit(s) not pushed to origin/main." >&2
        echo "       Push them first; cf_deploy_from_github would otherwise deploy a stale snapshot." >&2
        exit 1
    fi
    git -C "$DEST" checkout main
    git -C "$DEST" pull --ff-only origin main

# builds all the elements required by cf_stage (doc, explorer, pyodide wheel, etc)
[group('cloudflare')]
cf_stage_prepare: cf_resources_sync doc_build_cf ibex_build pyodide_setup_local_build pyodide_build

# populates _cf_staging which is what will be uploaded to imgui-bundle.pages.dev/
[group('cloudflare')]
cf_stage:
    # 0. Make dir _cf_staging (gitignored), after checking the python of the steps below
    @python -c "import imgui_bundle" 2>/dev/null || { echo "cf_stage: activate the venv first: python must import imgui_bundle" >&2; exit 1; }
    rm -rf {{_CF_STAGING}}
    mkdir -p {{_CF_STAGING}}
    #
    # 1. Copy resources + _headers & robots.txt
    # ------------------------------------------------------------
    rsync -a docs/clone_website_resources/imgui-bundle.pages.dev/ {{_CF_STAGING}}/
    #
    # 2. Copy min_pyodide_app
    # ------------------------------------------------------------
    rm -rf {{_CF_STAGING}}/min_pyodide_app
    cd pyodide_projects/projects/min_pyodide_app && cp -f demo_heart.html demo_heart.source.txt
    rsync -a pyodide_projects/projects/min_pyodide_app/ {{_CF_STAGING}}/min_pyodide_app/
    #
    # 3. Copy python playground
    # ------------------------------------------------------------
    # --copy-unsafe-links resolves the examples/ symlink (points outside the tree)
    # demos_python/: only its top-level files are examples (its folders are other sources, or not examples).
    # demo_code/ links to the web explorer's (the manuals fetch their code there)
    # The .ini files are the window settings of local runs (git-ignored), except Fiatlight's tracked settings
    # (examples/fiat_settings, which its examples read). my_places.json: the places a user saved in the Mandelbrot
    # example (git-ignored, personal)
    python ci_scripts/playground_examples_docs.py
    rm -rf {{_CF_STAGING}}/playground {{_CF_STAGING}}/local_wheels
    rsync -a --copy-unsafe-links --exclude='/demos_python/*/' \
        --include='/examples/fiat_settings/*.ini' --exclude='*.ini' \
        --exclude='my_places.json' pyodide_projects/projects/playground/ {{_CF_STAGING}}/playground/
    # projects/local_wheels/ ships both the wheel (gitignored) and a tracked
    # index.html landing page served at imgui-bundle.pages.dev/local_wheels/.
    rsync -a pyodide_projects/projects/local_wheels/ {{_CF_STAGING}}/local_wheels/
    # The demos with a page of their own (python_speed/, mandeltour/), and their shell (demo_page/). They load the
    # playground's loader, the wheel of local_wheels/ and the demo's files from the playground: they hold no copy
    # of them.
    rm -rf {{_CF_STAGING}}/demo_page {{_CF_STAGING}}/python_speed {{_CF_STAGING}}/mandeltour
    rsync -a pyodide_projects/projects/demo_page/ {{_CF_STAGING}}/demo_page/
    rsync -a pyodide_projects/projects/python_speed/ {{_CF_STAGING}}/python_speed/
    python pyodide_projects/projects/mandeltour/make_facts_json.py  # the loader's facts, from the tour's table
    rsync -a --exclude='make_facts_json.py' pyodide_projects/projects/mandeltour/ {{_CF_STAGING}}/mandeltour/
    #
    # 4. Copy imgui bundle explorer (ibex)
    # ------------------------------------------------------------
    rm -rf {{_CF_STAGING}}/explorer
    rsync -a --exclude='*.gz' build_ibex_ems/bin/ {{_CF_STAGING}}/explorer/
    cp build_ibex_ems/bin/demo_imgui_bundle.html {{_CF_STAGING}}/explorer/index.html
    # Note: .data files are served as-is; the _headers rule /explorer/*.data
    # overrides their Content-Type to application/wasm so CF auto-compresses
    # them at the edge (application/octet-stream is not in CF's compressible
    # MIME list, and CF strips user-set Content-Encoding from _headers).
    #
    # 5. Copy jupyter-book documentation to the staging ROOT/doc
    # Run `just doc_build_cf` first.
    # ------------------------------------------------------------
    rm -rf {{_CF_STAGING}}/doc
    rsync -a docs/book/_build/html/ {{_CF_STAGING}}/doc/
    cp docs/book/intro/ai_guide.md {{_CF_STAGING}}/llms.txt  # the guide for AI assistants (llmstxt.org convention)
    mkdir -p {{_CF_STAGING}}/llms/api
    cp docs/book/intro/demos.txt {{_CF_STAGING}}/llms/demos.txt  # the demos in plain text (written by playground_examples_docs)
    rsync -a --delete docs/book/api/llms/ {{_CF_STAGING}}/llms/api/  # the API in plain text (written by api_pages)
    cp docs/book/api/explorers.txt {{_CF_STAGING}}/llms/explorers.txt  # the explorers in plain text (written by api_pages)
    python ci_scripts/llms_book.py {{_CF_STAGING}}/llms-full.txt  # the book's pages for users, in plain text (llmstxt.org's name for the whole doc)
    #
    # 6. Place an up to date assets.zip
    # ------------------------------------------------------------
    cd bindings/imgui_bundle && zip -r assets.zip assets/ && cd -
    mv  bindings/imgui_bundle/assets.zip {{_CF_STAGING}}/resources/assets.zip
    #
    # 7. Copy landing page
    # ------------------------------------------------------------
    rm -rf {{_CF_STAGING}}/assets {{_CF_STAGING}}/index.html
    rsync -a docs/clone_website_resources/imgui_bundle_pages_landing/final/assets/ {{_CF_STAGING}}/assets/
    cp docs/clone_website_resources/imgui_bundle_pages_landing/final/index.html {{_CF_STAGING}}/index.html
    #
    # 8. generate sitemap.xml, then give each of its pages a canonical link to its sitemap URL
    # ------------------------------------------------------------
    python docs/clone_website_resources/tools/generate_sitemap.py
    python docs/clone_website_resources/tools/add_canonicals.py
    #
    # 9. Put back the unlisted previews (after the sitemap, which must not list them)
    # ------------------------------------------------------------
    # _cf_previews/ (gitignored) mirrors the site's tree: _cf_previews/explorer/<name>/ is served at /explorer/<name>/
    if [ -d _cf_previews ]; then rsync -a _cf_previews/ {{_CF_STAGING}}/; fi


# A finger in the playground (headless Chrome): a drag scrolls by its length, a pinch zooms; target: a folder or a URL
[group('cloudflare')]
cf_touch_check target=_CF_STAGING:
    uv run --no-project --with playwright python ci_scripts/playground_touch_check.py {{target}}

# Upload the current staging dir to Cloudflare Pages, after the touch check (build the elements before: not done here)
[group('cloudflare')]
cf_deploy: cf_touch_check
    wrangler pages deploy {{_CF_STAGING}} --project-name={{_CF_PROJECT}} --commit-dirty=true
    echo "Deployed to https://imgui-bundle.pages.dev/"

# Upload the current staging dir as a preview, at https://<branch>.imgui-bundle.pages.dev/: the site stays as it is
[group('cloudflare')]
cf_deploy_preview branch:
    wrangler pages deploy {{_CF_STAGING}} --project-name={{_CF_PROJECT}} --branch={{branch}} --commit-dirty=true
    echo "Deployed to https://{{branch}}.imgui-bundle.pages.dev/"

# Update Cloudflare Pages from GitHub (same result as cf_deploy_all_in_one, but runs on GH)
[group('cloudflare')]
cf_deploy_from_github:
    gh workflow run cf_pages_deploy.yml


# Deploy to cloudflare, after having built all the required elements before
[group('cloudflare')]
cf_deploy_all_in_one: cf_stage_prepare cf_stage cf_deploy

# Serves locally the current staging dir (add coi headers for the explorer,
# and Content-Encoding: gzip for the pre-gzipped .data files — mirrors the CF _headers rules).
[group('cloudflare')]
cf_serve_local:
    cd {{_CF_STAGING}} && python ../ci_scripts/webserver_multithread_policy.py -p 8764 --coi-prefix=/explorer/

# Serve imgui bundle landing page during dev
[group('cloudflare')]
cf_serve_imgui_bundle_pages_landing:
    echo "http://localhost:8333"
    cd docs/clone_website_resources/imgui_bundle_pages_landing/final && python3 -m http.server 8333 --bind 127.0.0.1

# The IndexNow key: its file is at the root of imgui-bundle.pages.dev (in the website resources), and in the ImGui
# Explorer's site (website/ of pthom/imgui_explorer, kept by imex_ems_deploy.sh)
_INDEXNOW_KEY := "4a5941b545eb53e6d66dc55845681b0a"

# Ask Bing and DuckDuckGo (which uses Bing's index) to recrawl pages whose title or text changed, through IndexNow
[group('cloudflare')]
site_recrawl +urls:
    #!/usr/bin/env bash
    set -euo pipefail
    key={{_INDEXNOW_KEY}}
    for url in {{urls}}; do
        case "$url" in
            https://imgui-bundle.pages.dev/*) loc="https://imgui-bundle.pages.dev/$key.txt" ;;
            https://pthom.github.io/imgui_explorer/*) loc="https://pthom.github.io/imgui_explorer/$key.txt" ;;
            *) echo "ERROR: no IndexNow key for $url" >&2; exit 1 ;;
        esac
        code=$(curl -s -o /dev/null -w '%{http_code}' -G https://api.indexnow.org/indexnow \
            --data-urlencode "url=$url" --data-urlencode "key=$key" --data-urlencode "keyLocation=$loc")
        echo "$code $url"  # 200 or 202: accepted
    done


# ==============================================================
# The demos' API: the points shared by the users of the Julia map, the runs shared from the speed benchmark
# ==============================================================
# A Cloudflare Worker (cloudflare/demos_api), deployed on its own: the site's deploy does not touch it.
# The Julia points' curation is done in the demo, in admin mode (see the top of julia_points.py).
_DEMOS_API_DIR := "cloudflare/demos_api"
_DEMOS_API_DB := "imgui_bundle_api"

# Type checks the Worker
[group('demos')]
demos_api_check:
    cd {{_DEMOS_API_DIR}} && wrangler types >/dev/null && npx -y -p typescript tsc --noEmit -p .

# Runs the Worker locally (http://localhost:8787), with a local database
[group('demos')]
demos_api_dev:
    cd {{_DEMOS_API_DIR}} && wrangler d1 execute {{_DEMOS_API_DB}} --local --file=schema.sql \
        && wrangler d1 execute {{_DEMOS_API_DB}} --local --file=seed.sql && wrangler dev

# Applies schema.sql to the production database: before a deploy that needs a new table (a second run changes nothing)
[group('demos')]
demos_api_schema:
    cd {{_DEMOS_API_DIR}} && wrangler d1 execute {{_DEMOS_API_DB}} --remote --file=schema.sql

# Deploys the Worker (only when it changes)
[group('demos')]
demos_api_deploy: demos_api_check
    cd {{_DEMOS_API_DIR}} && wrangler deploy



# ==============================================================
# Tests
# ==============================================================

# Run pytest. On macOS, the GUI tests' windows stay hidden (HELLOIMGUI_TEST_HIDDEN_WINDOWS=0 shows them)
[group('test')]
test_pytest:
    #!/usr/bin/env bash
    if [ "$(uname)" = "Darwin" ]; then export HELLOIMGUI_TEST_HIDDEN_WINDOWS="${HELLOIMGUI_TEST_HIDDEN_WINDOWS:-1}"; fi
    pytest


# ==============================================================
# mypy
# ==============================================================

# Run mypy on the bindings
[group('mypy')]
mypy:
    mypy

# Run mypy on the bindings (exclude errors in the stubs)
[group('mypy')]
mypy_no_stubs:
    mypy imgui_bundle | grep -v "\.pyi"

# Run mypy on the bindings generator scripts (external/*/bindings/*.py and external/bindings_generation)
[group('mypy')]
mypy_bindings_scripts:
    MYPYPATH=external/imgui/bindings:external/implot/bindings:external/implot3d/bindings:external/bindings_generation \
        mypy --explicit-package-bases \
        external/*/bindings/litgen_options_*.py external/*/bindings/generate_*.py \
        external/bindings_generation/*.py external/bindings_generation/bundle_libs_tooling/*.py


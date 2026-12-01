# PyPI package distribution

## Release process

1. Update the version number in `pyproject.toml` and `CMakeLists.txt` (they must match).
   Version scheme: `ImGui patch × 100 + bundle release` (e.g. `1.92.601` = ImGui 1.92.6, bundle release 1).
   Also update Pyodide wheel filenames hardcoded in demos / docs — see
   [cloudflare_deploy.md → wheel filename references](cloudflare_deploy.md#when-to-update-wheel-filename-references).
2. Validate the release: see [Release validation](release_validation.md) (the wheels, C++, the web, phones, third parties, docs).
   Retake the API pages' pictures of the demo sections whose code changed: `just imex_ems_build`, then `just api_pictures --stale`, and review them (`--sheet`, see the docstring of `ci_scripts/api_pictures.py`).
3. Create a GitHub release with a new tag (e.g. `v1.92.601`).
   The `wheels.yml` CI workflow builds the wheels (macOS arm64 and the Pyodide wheel included) and the sdist, then uploads them all to PyPI in one job, after Pascal's approval (the `pypi` environment).
   It also attaches the Pyodide wheel to the GitHub release.
   Keep `wheels.yml` the only workflow that publishes: PyPI shows "Inconsistent provenance" when the files of a release come from several workflow files, and "Change of provenance" when the publishing workflow differs from the previous release's (within 14 days).
4. Pin the C++ template to the new tag: `GIT_TAG` in `_example_integration/CMakeLists.txt` (the submodule `pthom/imgui_bundle_template`). Push the template, then commit the submodule's new pointer in the bundle.


## About cibuildwheel

[cibuildwheel](https://cibuildwheel.pypa.io/) is a tool that builds Python wheels for multiple platforms and Python versions in a consistent, reproducible way. It:

- Runs your build inside isolated environments (Docker on Linux, native on macOS/Windows)
- Builds wheels for all supported Python versions (3.8–3.13+)
- Handles platform-specific quirks (manylinux, musllinux, macOS universal2, etc.)
- Is used both in CI (`wheels.yml`) and for manual local builds

The project's cibuildwheel configuration is in `pyproject.toml` under `[tool.cibuildwheel]`.


## Manual build using cibuildwheel

To target specific Python versions:
```bash
CIBW_ARCHS_MACOS="arm64" CIBW_BUILD="cp311-* cp312-*" uv tool run cibuildwheel --platform=macos
```

To build for macOS 11 (disables FreeType): in `pyproject.toml`, change `MACOSX_DEPLOYMENT_TARGET="14.0"` to `"11.0"`.

Upload wheels to PyPI:
```bash
uv tool run twine upload wheelhouse/*
```


## Pyodide release

Since Pyodide 314 / pyodide-build 0.35, Pyodide wheels (platform tag
`pyemscripten_YYYY_P_wasm32`, cf [PEP 783](https://peps.python.org/pep-0783/))
can be published on PyPI alongside the desktop wheels. micropip then installs
them directly: `micropip.install("imgui-bundle")`.

At a release, the `build_pyodide` job of `wheels.yml` builds the Pyodide wheel, which is uploaded to PyPI with the other wheels, and attached to the GitHub release:
nothing to do by hand. Before the release, check it locally:

1. Build locally: `just pyodide_setup_local_build` (once), then `just pyodide_build`.
2. Test in a browser: `just pyodide_serve_projects`, then open
   http://localhost:6456/pyodide_test_bundle/test_cdn_pyodide_local_wheel.html

Avoid uploading a wheel by hand: its file then has no provenance, unlike the others of the release. If the CI's Pyodide build failed, re-run the failed job before approving the upload.

See the [Pyodide build guide](Readme_pyodide_bundle.md) for details on the
build environment. Note: the legacy distribution channel (pyodide-recipes
repository) is deprecated for imgui-bundle; the recipe there is disabled, so
micropip falls through to PyPI.


## Deploy

After the release: `just cf_deploy_all_in_one`, see [Cloudflare deploy](cloudflare_deploy.md).

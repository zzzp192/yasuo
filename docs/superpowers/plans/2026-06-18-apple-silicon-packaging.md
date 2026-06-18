# Apple Silicon Packaging Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build and publish an unsigned native `arm64` macOS application, DMG, zipped app bundle, and checksums from GitHub Actions.

**Architecture:** Keep the Python application cross-platform and add a dedicated macOS packaging boundary under `packaging/macos`. A public-repository GitHub Actions job runs on `macos-14` (Apple Silicon), tests the compression core, builds the PySide6 app with PyInstaller, verifies Mach-O architectures, creates and mounts a DMG, then uploads the distributables.

**Tech Stack:** Python 3.11, PySide6, Pillow, NumPy, OpenCV headless, pytest, PyInstaller, GitHub Actions, macOS `hdiutil`, `ditto`, `lipo`, and `shasum`.

---

## File Structure

- `requirements-macos.txt`: pinned runtime and packaging dependencies for reproducible Apple Silicon builds.
- `requirements-dev.txt`: local test dependencies.
- `tests/test_compressor_smoke.py`: platform-independent image compression acceptance test.
- `src/utils/platform_ui.py`: small platform presentation boundary for native font and platform-neutral subtitle text.
- `tests/test_platform_ui.py`: verifies macOS and Windows font fallback behavior.
- `packaging/macos/create_icns.py`: generates a complete macOS iconset from the existing ICO asset.
- `packaging/macos/育材堂电镜助手.spec`: macOS-only PyInstaller app-bundle definition.
- `packaging/macos/build_dmg.sh`: validates the bundle, packages it, mounts the DMG for inspection, and creates checksums.
- `.github/workflows/build-macos-arm64.yml`: authoritative arm64 CI build and artifact upload.
- `docs/macos安装说明.md`: Chinese installation and first-launch instructions.
- `README.md`: links users to the macOS build and install documentation.

### Task 1: Establish Compression Smoke Coverage

**Files:**
- Create: `requirements-dev.txt`
- Create: `tests/test_compressor_smoke.py`

- [ ] **Step 1: Write the failing smoke test**

```python
from pathlib import Path

from PIL import Image

from src.core.compressor import CompressionOptions, ImageCompressor


def test_tiff_can_be_compressed_to_jpeg(tmp_path: Path) -> None:
    source = tmp_path / "source.tiff"
    target = tmp_path / "target.jpg"
    Image.new("L", (64, 64), color=128).save(source, format="TIFF")

    original, compressed = ImageCompressor.compress_image(
        str(source),
        str(target),
        options=CompressionOptions(
            output_format="JPEG",
            quality=82,
            denoise_mode="关闭",
            preserve_metadata=False,
        ),
    )

    assert original > 0
    assert compressed > 0
    assert target.read_bytes().startswith(b"\xff\xd8")
```

- [ ] **Step 2: Add the test dependency**

```text
pytest==8.4.1
```

- [ ] **Step 3: Run the test and confirm the current compressor behavior**

Run: `python -m pytest tests/test_compressor_smoke.py -v`

Expected: `1 passed`. If the current source encoding or behavior prevents collection, fix only the concrete collection defect and rerun until the baseline test passes.

- [ ] **Step 4: Commit the smoke coverage**

```bash
git add requirements-dev.txt tests/test_compressor_smoke.py
git commit -m "test: cover TIFF compression smoke path"
```

### Task 2: Isolate Cross-Platform UI Presentation

**Files:**
- Create: `src/utils/platform_ui.py`
- Create: `tests/test_platform_ui.py`
- Modify: `src/gui/main_window.py`

- [ ] **Step 1: Write failing platform presentation tests**

```python
from src.utils.platform_ui import font_family_for, platform_subtitle


def test_macos_font_family_starts_with_native_font() -> None:
    assert font_family_for("darwin").startswith('"PingFang SC"')


def test_windows_font_family_retains_existing_font() -> None:
    assert font_family_for("win32").startswith('"Microsoft YaHei UI"')


def test_subtitle_is_platform_neutral() -> None:
    assert "Windows" not in platform_subtitle()
    assert "TIFF/JPG" in platform_subtitle()
```

- [ ] **Step 2: Run tests to verify the module is missing**

Run: `python -m pytest tests/test_platform_ui.py -v`

Expected: FAIL during collection with `ModuleNotFoundError: src.utils.platform_ui`.

- [ ] **Step 3: Implement the presentation boundary**

```python
"""Small platform-specific presentation choices for the desktop UI."""

from __future__ import annotations

import sys


def font_family_for(platform: str) -> str:
    if platform == "darwin":
        return '"PingFang SC", "Helvetica Neue", sans-serif'
    return '"Microsoft YaHei UI", "Segoe UI", sans-serif'


def platform_subtitle() -> str:
    return "TIFF/JPG 批量压缩，默认优先保护图像与文字清晰度"


FONT_FAMILY = font_family_for(sys.platform)
```

Import `FONT_FAMILY` and `platform_subtitle` in `src/gui/main_window.py`, replace the Windows-specific subtitle with `platform_subtitle()`, and interpolate `FONT_FAMILY` into the root `QWidget` stylesheet.

- [ ] **Step 4: Run focused tests**

Run: `python -m pytest tests/test_platform_ui.py -v`

Expected: `3 passed`.

- [ ] **Step 5: Commit the UI compatibility change**

```bash
git add src/utils/platform_ui.py src/gui/main_window.py tests/test_platform_ui.py
git commit -m "feat: adapt desktop presentation for macOS"
```

### Task 3: Add Reproducible macOS App Packaging

**Files:**
- Create: `requirements-macos.txt`
- Create: `packaging/macos/create_icns.py`
- Create: `packaging/macos/育材堂电镜助手.spec`
- Create: `tests/test_macos_packaging_config.py`

- [ ] **Step 1: Write failing packaging configuration tests**

```python
from pathlib import Path


ROOT = Path(__file__).parents[1]


def test_spec_builds_arm64_app_bundle() -> None:
    spec = (ROOT / "packaging/macos/育材堂电镜助手.spec").read_text(encoding="utf-8")
    assert "target_arch='arm64'" in spec
    assert "BUNDLE(" in spec
    assert "icon.icns" in spec
    assert "console=False" in spec


def test_macos_dependencies_use_headless_opencv() -> None:
    requirements = (ROOT / "requirements-macos.txt").read_text(encoding="utf-8")
    assert "opencv-python-headless==" in requirements
    assert "opencv-python==" not in requirements
    assert "pyinstaller==" in requirements
```

- [ ] **Step 2: Run tests to verify packaging files are missing**

Run: `python -m pytest tests/test_macos_packaging_config.py -v`

Expected: FAIL with `FileNotFoundError`.

- [ ] **Step 3: Pin the macOS build environment**

```text
Pillow==11.2.1
numpy==2.2.6
opencv-python-headless==4.11.0.86
PySide6==6.9.1
pyinstaller==6.14.2
pytest==8.4.1
```

- [ ] **Step 4: Implement icon generation**

`create_icns.py` must open `icon.ico`, render 16, 32, 128, 256, 512, and 1024 pixel PNGs into `build/macos/AppIcon.iconset`, name both 1x and 2x variants according to Apple's iconset convention, and invoke `iconutil --convert icns --output build/macos/icon.icns build/macos/AppIcon.iconset`. It must exit non-zero if `iconutil` fails or the output is absent.

- [ ] **Step 5: Implement the macOS PyInstaller spec**

The spec must analyze `main.py`, collect PySide6/OpenCV/Pillow dependencies with PyInstaller hooks, build a windowed `EXE` using `target_arch='arm64'`, and wrap it in `BUNDLE` with `bundle_identifier='com.yucaitang.emassistant'`, `icon='build/macos/icon.icns'`, and display name `育材堂电镜助手`.

- [ ] **Step 6: Run focused and syntax tests**

Run: `python -m pytest tests/test_macos_packaging_config.py -v`

Expected: `2 passed`.

Run: `python -m py_compile packaging/macos/create_icns.py`

Expected: exit code 0.

- [ ] **Step 7: Commit macOS app packaging**

```bash
git add requirements-macos.txt packaging/macos tests/test_macos_packaging_config.py
git commit -m "build: add Apple Silicon app packaging"
```

### Task 4: Package and Validate the DMG

**Files:**
- Create: `packaging/macos/build_dmg.sh`
- Modify: `tests/test_macos_packaging_config.py`

- [ ] **Step 1: Extend the failing packaging tests**

```python
def test_dmg_script_validates_architecture_and_mounts_image() -> None:
    script = (ROOT / "packaging/macos/build_dmg.sh").read_text(encoding="utf-8")
    assert "lipo -archs" in script
    assert 'EXPECTED_ARCH="arm64"' in script
    assert "hdiutil create" in script
    assert "hdiutil attach" in script
    assert "hdiutil detach" in script
    assert "ditto -c -k --sequesterRsrc --keepParent" in script
    assert "shasum -a 256" in script
```

- [ ] **Step 2: Run the focused test and verify failure**

Run: `python -m pytest tests/test_macos_packaging_config.py::test_dmg_script_validates_architecture_and_mounts_image -v`

Expected: FAIL with `FileNotFoundError`.

- [ ] **Step 3: Implement the strict packaging script**

The Bash script must use `set -euo pipefail`; verify `dist/育材堂电镜助手.app/Contents/MacOS/育材堂电镜助手` reports exactly `arm64`; scan bundled `.dylib` and `.so` files and fail only when a file lacks an arm64 slice; zip the app with `ditto`; create a read-only compressed DMG with `hdiutil`; mount it at a temporary directory; assert the app is present; detach it in a trap; and write SHA-256 files beside both distributables.

- [ ] **Step 4: Run packaging configuration tests**

Run: `python -m pytest tests/test_macos_packaging_config.py -v`

Expected: `3 passed`.

Run: `bash -n packaging/macos/build_dmg.sh`

Expected: exit code 0 when Bash is available; CI repeats this check on macOS.

- [ ] **Step 5: Commit DMG packaging and validation**

```bash
git add packaging/macos/build_dmg.sh tests/test_macos_packaging_config.py
git commit -m "build: validate and package macOS DMG"
```

### Task 5: Automate the Native Apple Silicon Build

**Files:**
- Create: `.github/workflows/build-macos-arm64.yml`
- Modify: `tests/test_macos_packaging_config.py`

- [ ] **Step 1: Add a failing workflow contract test**

```python
def test_workflow_uses_native_apple_silicon_runner() -> None:
    workflow = (ROOT / ".github/workflows/build-macos-arm64.yml").read_text(encoding="utf-8")
    assert "runs-on: macos-14" in workflow
    assert "python-version: '3.11'" in workflow
    assert "uname -m" in workflow
    assert "arm64" in workflow
    assert "actions/upload-artifact@v4" in workflow
    assert "if-no-files-found: error" in workflow
```

- [ ] **Step 2: Run the contract test and verify failure**

Run: `python -m pytest tests/test_macos_packaging_config.py::test_workflow_uses_native_apple_silicon_runner -v`

Expected: FAIL with `FileNotFoundError`.

- [ ] **Step 3: Implement the GitHub Actions workflow**

Configure triggers for `workflow_dispatch`, pushes to `main`, and tags matching `v*`. Use `runs-on: macos-14`, `actions/checkout@v4`, and `actions/setup-python@v5` with Python 3.11 and pip caching. Fail immediately unless `uname -m` equals `arm64`; install `requirements-macos.txt`; run all pytest tests and source compilation; generate the ICNS; run PyInstaller with the macOS spec; execute `build_dmg.sh`; then upload the DMG, zipped app, and checksum files with `actions/upload-artifact@v4`, retention of 30 days, and `if-no-files-found: error`.

- [ ] **Step 4: Run all local contract and unit tests**

Run: `python -m pytest -v`

Expected: all tests pass.

- [ ] **Step 5: Commit CI automation**

```bash
git add .github/workflows/build-macos-arm64.yml tests/test_macos_packaging_config.py
git commit -m "ci: build native Apple Silicon artifacts"
```

### Task 6: Document, Publish, and Verify the Cloud Artifact

**Files:**
- Create: `docs/macos安装说明.md`
- Modify: `README.md`

- [ ] **Step 1: Document installation and Gatekeeper behavior**

Explain how to download the Actions artifact, verify the SHA-256 checksum with `shasum -a 256 -c`, mount the DMG, drag the app to Applications, and launch once via Finder's right-click **Open** command. Include the fallback command `xattr -dr com.apple.quarantine "/Applications/育材堂电镜助手.app"` with a warning to use it only for an artifact downloaded from this repository.

- [ ] **Step 2: Add build instructions and status link to README**

Document the Apple Silicon target, unsigned status, artifact names, workflow location, and link to `docs/macos安装说明.md`.

- [ ] **Step 3: Run final local verification**

Run: `python -m pytest -v`

Expected: all tests pass.

Run: `python -m py_compile main.py src/gui/main_window.py src/core/compressor.py src/core/file_handler.py src/utils/config.py src/utils/platform_ui.py packaging/macos/create_icns.py`

Expected: exit code 0.

Run: `git status --short`

Expected: only intentional files are staged or modified; generated `build/`, `dist/`, and caches are ignored.

- [ ] **Step 4: Commit documentation**

```bash
git add README.md docs/macos安装说明.md
git commit -m "docs: add unsigned macOS installation guide"
```

- [ ] **Step 5: Push the complete main branch**

Run: `git push -u origin main`

Expected: push succeeds and the `Build Apple Silicon` workflow starts on `zzzp192/yasuo`.

- [ ] **Step 6: Verify the GitHub Actions run**

Inspect the workflow run until completion. Confirm every test, architecture check, PyInstaller build, DMG mount check, and artifact upload step succeeds. If a check fails, inspect its log, reproduce the smallest applicable failure locally, add or update a test, fix it, and push a focused follow-up commit.

- [ ] **Step 7: Verify the final artifact manifest**

Confirm the successful run exposes one artifact containing:

```text
育材堂电镜助手-apple-silicon.dmg
育材堂电镜助手-apple-silicon.dmg.sha256
育材堂电镜助手-apple-silicon.zip
育材堂电镜助手-apple-silicon.zip.sha256
```

Record the successful workflow URL and artifact name in the handoff.

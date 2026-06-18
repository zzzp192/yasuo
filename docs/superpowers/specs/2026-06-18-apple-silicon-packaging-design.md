# Apple Silicon Packaging Design

## Goal

Produce an unsigned, native Apple Silicon release of the TIFF compressor from the public GitHub repository `zzzp192/yasuo`. Each successful build must provide a macOS `.app`, an installable `.dmg`, and SHA-256 checksums without requiring access to a local Mac.

## Supported Platform

- macOS on Apple M-series processors (`arm64`)
- Native execution; Rosetta is not required
- Unsigned and unnotarized distribution
- First launch uses Finder's **Open** context-menu action because Gatekeeper may block a normal double-click

The existing Windows build remains supported. macOS-specific packaging is additive and must not replace the Windows PyInstaller configuration.

## Build Architecture

GitHub Actions is the authoritative macOS build environment. The workflow runs on a GitHub-hosted Apple Silicon runner, installs an arm64 Python runtime and locked application dependencies, then packages the application with PyInstaller.

The macOS PyInstaller specification will:

- create a windowed `.app` bundle;
- use an `.icns` application icon;
- include the Qt platform and image-format plugins required by PySide6;
- include Pillow, NumPy, and OpenCV native libraries;
- identify the bundle with a stable reverse-DNS bundle identifier;
- explicitly target `arm64` and omit Windows-only binary filtering and UPX behavior.

## Artifact Flow

1. A manual workflow dispatch or version tag starts the build.
2. The runner installs dependencies and runs automated tests.
3. PyInstaller creates `育材堂电镜助手.app`.
4. Validation checks that the executable and bundled native libraries do not contain Intel-only binaries.
5. A smoke test imports the compression stack and compresses a generated TIFF fixture without launching the GUI.
6. The workflow creates `育材堂电镜助手-apple-silicon.dmg` using macOS system tooling.
7. SHA-256 checksum files are generated for the distributable archives.
8. GitHub Actions uploads the `.dmg`, a zipped `.app`, and checksums as build artifacts.

## Application Compatibility Changes

The current interface contains Windows-specific presentation details. Platform adaptation is limited to changes needed for correct macOS behavior:

- use cross-platform font fallbacks while retaining the existing visual style;
- update Windows-only interface wording to platform-neutral text;
- add a macOS icon asset derived from the existing application icon;
- keep drag-and-drop, batch compression, output naming, threading, and metadata behavior unchanged.

No new compression features or unrelated interface redesign is included.

## Error Handling

The workflow fails before artifact upload when:

- tests or the compression smoke test fail;
- PyInstaller does not produce the expected `.app` bundle;
- the main executable is not `arm64`;
- an Intel-only native dependency is detected;
- DMG creation or checksum generation fails.

The workflow log must identify the failing stage. Failed builds must not be presented as releases.

## Verification and Acceptance

A build is accepted when all of the following are true:

- Python source compilation succeeds;
- automated unit tests pass;
- a generated TIFF can be compressed to JPEG in the packaged dependency environment;
- the `.app` main executable reports Apple Silicon architecture;
- the `.app` is zipped without losing bundle metadata;
- the DMG mounts successfully during CI validation and contains the application;
- SHA-256 checksums match the uploaded files.

Because no physical M-series Mac is available, CI architecture checks and packaging smoke tests are the automated acceptance boundary. A short Chinese installation note will explain the unsigned first-launch procedure.

## Repository and Release Layout

- `.github/workflows/build-macos-arm64.yml`: reproducible cloud build
- `packaging/macos/`: PyInstaller spec, DMG assets, and packaging helpers
- `assets/`: macOS application icon source/output
- `tests/`: platform-independent compression tests
- `docs/`: build and unsigned-install instructions

The initial delivery is an Actions artifact. Publishing a permanent GitHub Release may be added after the first artifact is validated, without changing the application binary.

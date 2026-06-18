"""Create a macOS ICNS application icon from the existing Windows ICO."""

from __future__ import annotations

from pathlib import Path
import shutil
import subprocess

from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
SOURCE_ICON = ROOT / "icon.ico"
BUILD_DIR = ROOT / "build" / "macos"
ICONSET_DIR = BUILD_DIR / "AppIcon.iconset"
OUTPUT_ICON = BUILD_DIR / "icon.icns"

ICON_SIZES = {
    "icon_16x16.png": 16,
    "icon_16x16@2x.png": 32,
    "icon_32x32.png": 32,
    "icon_32x32@2x.png": 64,
    "icon_128x128.png": 128,
    "icon_128x128@2x.png": 256,
    "icon_256x256.png": 256,
    "icon_256x256@2x.png": 512,
    "icon_512x512.png": 512,
    "icon_512x512@2x.png": 1024,
}


def _largest_icon_frame(source: Path) -> Image.Image:
    with Image.open(source) as icon:
        frames: list[Image.Image] = []
        for index in range(getattr(icon, "n_frames", 1)):
            icon.seek(index)
            frames.append(icon.convert("RGBA").copy())
    return max(frames, key=lambda frame: frame.width * frame.height)


def create_icns() -> Path:
    if not SOURCE_ICON.is_file():
        raise FileNotFoundError(f"Missing source icon: {SOURCE_ICON}")

    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    if ICONSET_DIR.exists():
        shutil.rmtree(ICONSET_DIR)
    ICONSET_DIR.mkdir()

    source = _largest_icon_frame(SOURCE_ICON)
    for filename, size in ICON_SIZES.items():
        resized = source.resize((size, size), Image.Resampling.LANCZOS)
        resized.save(ICONSET_DIR / filename, format="PNG")

    subprocess.run(
        [
            "iconutil",
            "--convert",
            "icns",
            "--output",
            str(OUTPUT_ICON),
            str(ICONSET_DIR),
        ],
        check=True,
    )
    if not OUTPUT_ICON.is_file():
        raise RuntimeError(f"iconutil did not create {OUTPUT_ICON}")
    return OUTPUT_ICON


if __name__ == "__main__":
    print(create_icns())

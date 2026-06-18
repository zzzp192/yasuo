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

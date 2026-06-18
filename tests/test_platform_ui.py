from src.utils.platform_ui import font_family_for, platform_subtitle


def test_macos_font_family_starts_with_native_font() -> None:
    assert font_family_for("darwin").startswith('"PingFang SC"')


def test_windows_font_family_retains_existing_font() -> None:
    assert font_family_for("win32").startswith('"Microsoft YaHei UI"')


def test_subtitle_is_platform_neutral() -> None:
    assert "Windows" not in platform_subtitle()
    assert "TIFF/JPG" in platform_subtitle()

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

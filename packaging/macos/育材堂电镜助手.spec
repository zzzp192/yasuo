# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path

from PyInstaller.utils.hooks import collect_all


cv2_datas, cv2_binaries, cv2_hiddenimports = collect_all('cv2')
PROJECT_ROOT = Path(SPECPATH).parents[1]
ICON_PATH = PROJECT_ROOT / 'build' / 'macos' / 'icon.icns'

a = Analysis(
    [str(PROJECT_ROOT / 'main.py')],
    pathex=[str(PROJECT_ROOT)],
    binaries=cv2_binaries,
    datas=cv2_datas,
    hiddenimports=cv2_hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='育材堂电镜助手',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch='arm64',
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ICON_PATH),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name='育材堂电镜助手',
)

app = BUNDLE(
    coll,
    name='育材堂电镜助手.app',
    icon=str(ICON_PATH),
    bundle_identifier='com.yucaitang.emassistant',
    info_plist={
        'CFBundleDisplayName': '育材堂电镜助手',
        'CFBundleName': '育材堂电镜助手',
        'CFBundleShortVersionString': '2.0.0',
        'NSHighResolutionCapable': True,
    },
)

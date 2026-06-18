# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

excluded_binary_fragments = (
    # OpenCV video backends are not needed; this app only reads still images.
    'cv2\\opencv_videoio_ffmpeg',
    # Unused Qt modules pulled in by generic PySide6 hooks/plugins.
    'PySide6\\Qt6Pdf.dll',
    'PySide6\\Qt6Qml',
    'PySide6\\Qt6Quick',
    'PySide6\\Qt6VirtualKeyboard.dll',
    'PySide6\\Qt6OpenGL.dll',
    'PySide6\\opengl32sw.dll',
    'PySide6\\plugins\\imageformats\\qpdf.dll',
    'PySide6\\plugins\\platforminputcontexts\\qtvirtualkeyboardplugin.dll',
    # Only qwindows is required for the packaged Windows desktop app.
    'PySide6\\plugins\\platforms\\qdirect2d.dll',
    'PySide6\\plugins\\platforms\\qminimal.dll',
    'PySide6\\plugins\\platforms\\qoffscreen.dll',
    # Network/TLS plugins are unused by this offline desktop utility.
    'PySide6\\plugins\\networkinformation\\',
    'PySide6\\plugins\\tls\\',
)

a.binaries = [
    item for item in a.binaries
    if not any(fragment in item[0].replace('/', '\\') for fragment in excluded_binary_fragments)
]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='育材堂电镜助手',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['icon.ico'],
)

# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for the portable Windows build of Multi-Stream-Recorder.

Usage (from the repository root, Windows):

    pyinstaller packaging/multi_stream_recorder.spec

Produces dist/Multi-Stream-Recorder/ (onedir): Multi-Stream-Recorder.exe with
its libraries in _internal/.  The companion tools (yt-dlp.exe, streamlink.exe,
ffmpeg.exe, ffprobe.exe) are added next to the exe by CI after this build —
msr/deps.py already looks for them in the exe's own directory.
"""
import os

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))

a = Analysis(
    [os.path.join(ROOT, "Multi-Stream-Recorder.py")],
    pathex=[ROOT],
    binaries=[],
    # msr/appicon.py resolves assets/ as the parent of the msr/ package
    # directory, which in onedir mode is _internal/ — hence this destination.
    datas=[(os.path.join(ROOT, "assets"), "assets")],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Multi-Stream-Recorder",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    runtime_tmpdir=None,
    # GUI app: no console window (same rationale as running it via pythonw).
    # CLI output (--version/--json) still works through exit codes/pipes.
    console=False,
    icon=os.path.join(ROOT, "assets", "icon.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="Multi-Stream-Recorder",
)

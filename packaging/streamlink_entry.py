"""PyInstaller entry point for the bundled streamlink CLI.

The streamlink project ships no Windows executable (source tarball only),
so CI freezes one from this script.  msr/deps.py then finds it because it
prepends the directory of sys.executable to PATH at import time — the same
trick that picks up yt-dlp.exe and ffmpeg.exe dropped next to the app.
"""
from streamlink_cli.main import main

if __name__ == "__main__":
    raise SystemExit(main())

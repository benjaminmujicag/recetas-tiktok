"""Shared helpers: find ffmpeg (system one, or the one bundled with the imageio-ffmpeg package)."""
import re
import shutil
import subprocess


def ffmpeg():
    path = shutil.which("ffmpeg")
    if path:
        return path
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def duration(video):
    """Video length in seconds, read from ffmpeg's header output (no ffprobe needed)."""
    err = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(video)], capture_output=True, text=True,
                         encoding="utf-8", errors="replace").stderr
    m = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", err)
    if not m:
        raise SystemExit(f"No pude leer la duración del video: {video}")
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)

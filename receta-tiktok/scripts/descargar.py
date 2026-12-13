"""Download a recipe video from its link (TikTok, Instagram, YouTube...) in the best available quality,
with its description, author, date and top comments.

Usage: python descargar.py LINK --out FOLDER [--sin-comentarios]
Writes FOLDER/video.mp4, FOLDER/descripcion.txt, FOLDER/comentarios.txt and FOLDER/info.json.
"""
import argparse
import json
import sys
from pathlib import Path

import yt_dlp
from yt_dlp.utils import DownloadError

from comun import ffmpeg


def fecha(d):
    return f"{d[6:8]}-{d[4:6]}-{d[:4]}" if d and len(d) == 8 else ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("link")
    ap.add_argument("--out", required=True)
    ap.add_argument("--sin-comentarios", action="store_true")
    a = ap.parse_args()

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    opts = {
        "format": "bestvideo*+bestaudio/best",
        "merge_output_format": "mp4",
        "ffmpeg_location": ffmpeg(),
        "outtmpl": str(out / "video.%(ext)s"),
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "getcomments": not a.sin_comentarios,
    }
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(a.link, download=True)
    except DownloadError as e:
        if a.sin_comentarios:
            sys.exit(f"No se pudo descargar: {e}")
        opts["getcomments"] = False  # comments sometimes break the download: retry without them
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(a.link, download=True)

    video = next(out.glob("video.*"), None)
    if not video:
        sys.exit("No se pudo descargar el video.")

    desc = info.get("description") or ""
    (out / "descripcion.txt").write_text(desc or "(sin descripción)", encoding="utf-8")

    comments = info.get("comments") or []
    comments.sort(key=lambda c: (not c.get("author_is_uploader"), -(c.get("like_count") or 0)))
    lines = [f"[{'AUTORA/AUTOR' if c.get('author_is_uploader') else c.get('author', '?')} · {c.get('like_count') or 0} likes] "
             f"{(c.get('text') or '').strip()}" for c in comments[:60]]
    (out / "comentarios.txt").write_text("\n".join(lines) or "(sin comentarios descargados)", encoding="utf-8")

    data = {
        "video": str(video.resolve()),
        "link": (info.get("webpage_url") or a.link).split("?")[0],  # drop tracking params
        "autor": info.get("uploader") or info.get("channel") or "",
        "usuario": info.get("uploader_id") or "",
        "fecha": fecha(info.get("upload_date")),
        "resolucion": f"{info.get('width')}x{info.get('height')}",
        "comentarios_descargados": len(comments),
        "descripcion": str(out / "descripcion.txt"),
        "comentarios": str(out / "comentarios.txt"),
    }
    (out / "info.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

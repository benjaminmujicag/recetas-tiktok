"""Prepare a recipe video for reading: transcript of the audio + contact sheets of frames.

Usage: python preparar.py VIDEO --out FOLDER [--modelo small] [--cuadros 36]
Writes FOLDER/transcripcion.txt, FOLDER/hojas/hoja_XX.jpg and FOLDER/info.json.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from comun import duration, ffmpeg


def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def mmss(t):
    return f"{int(t // 60):02d}:{t % 60:04.1f}"


def transcribe(video, out, modelo):
    wav = out / "audio.wav"
    run([ffmpeg(), "-y", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000", str(wav)])
    import wave

    import numpy as np
    from faster_whisper import WhisperModel

    with wave.open(str(wav)) as w:  # pass samples directly: avoids PyAV version issues
        audio = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    model = WhisperModel(modelo, device="cpu", compute_type="int8")
    segments, info = model.transcribe(audio, vad_filter=True)
    segments = list(segments)
    lines = [f"[{mmss(s.start)}] {s.text.strip()}" for s in segments]
    wav.unlink()
    text = "\n".join(lines) if lines else "(sin voz detectada: solo musica o silencio)"
    (out / "transcripcion.txt").write_text(text, encoding="utf-8")
    return info.language, len(lines)


def frames(video, out, dur, n):
    tmp = out / "cuadros"
    tmp.mkdir(exist_ok=True)
    step = dur / n
    times = [round(step * (i + 0.5), 2) for i in range(n)]
    paths = []
    for i, t in enumerate(times):
        p = tmp / f"c_{i:03d}.jpg"
        run([ffmpeg(), "-y", "-ss", str(t), "-i", str(video), "-frames:v", "1",
             "-vf", "scale=300:-2", "-q:v", "4", str(p)])
        if p.exists():
            paths.append((t, p))
    return paths


def sheets(paths, out, cols=4, rows=3):
    hojas = out / "hojas"
    hojas.mkdir(exist_ok=True)
    font = ImageFont.load_default(size=22)
    per = cols * rows
    names = []
    for k in range(0, len(paths), per):
        chunk = paths[k:k + per]
        ims = [Image.open(p) for _, p in chunk]
        w, h = ims[0].size
        sheet = Image.new("RGB", (cols * w, rows * h), "white")
        draw = ImageDraw.Draw(sheet)
        for j, ((t, _), im) in enumerate(zip(chunk, ims)):
            x, y = (j % cols) * w, (j // cols) * h
            sheet.paste(im.resize((w, h)), (x, y))
            draw.rectangle([x, y, x + 110, y + 30], fill="black")
            draw.text((x + 6, y + 3), f"{t:.1f}s", fill="yellow", font=font)
        name = hojas / f"hoja_{k // per + 1:02d}.jpg"
        sheet.save(name, quality=85)
        names.append(str(name))
    for _, p in paths:
        p.unlink()
    (out / "cuadros").rmdir()
    return names


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--out", required=True)
    ap.add_argument("--modelo", default="small")
    ap.add_argument("--cuadros", type=int, default=36)
    a = ap.parse_args()

    video = Path(a.video)
    if not video.exists():
        sys.exit(f"No existe el video: {video}")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    dur = duration(video)
    lang, nseg = transcribe(video, out, a.modelo)
    hojas = sheets(frames(video, out, dur, a.cuadros), out)
    info = {"video": str(video.resolve()), "duracion_s": round(dur, 1), "idioma_audio": lang,
            "segmentos_voz": nseg, "transcripcion": str(out / "transcripcion.txt"), "hojas": hojas}
    (out / "info.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(info, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

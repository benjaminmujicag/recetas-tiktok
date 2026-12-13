"""Extract one full-resolution frame from a video, cropped to 16:9 (the card's photo box).

Usage: python foto.py VIDEO --t SECONDS --out foto.jpg [--centro 0.5]
--centro: vertical position of the crop, 0 = top of the frame, 1 = bottom.
"""
import argparse
import subprocess
import sys
from pathlib import Path

from comun import ffmpeg

ap = argparse.ArgumentParser()
ap.add_argument("video")
ap.add_argument("--t", type=float, required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--centro", type=float, default=0.5)
a = ap.parse_args()

c = min(max(a.centro, 0.0), 1.0)
crop = f"crop=w='min(iw,ih*16/9)':h='min(ih,iw*9/16)':x='(iw-ow)/2':y='(ih-oh)*{c}'"
Path(a.out).parent.mkdir(parents=True, exist_ok=True)
subprocess.run([ffmpeg(), "-y", "-ss", str(a.t), "-i", a.video, "-frames:v", "1", "-vf", crop, "-q:v", "2", a.out],
               check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
if not Path(a.out).exists():
    sys.exit("No se pudo sacar el cuadro (revisa el segundo indicado).")
print(a.out)

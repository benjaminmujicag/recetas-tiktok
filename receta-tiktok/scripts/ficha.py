"""Render a recipe JSON as a PDF card: one US Letter landscape sheet split in two half pages
(left: photo + ingredients, right: steps + notes), to print, fold or cut in half (HTML printed with
Edge or Chrome, no extra packages).

Usage: python ficha.py receta.json --out receta.pdf
JSON fields: titulo, descripcion, porciones, tiempo, ingredientes (list of strings, or list of
{"seccion": str, "items": [str]}), pasos [str], notas [str], fuente, link, foto (path relative to the JSON).
"""
import argparse
import base64
import html
import json
import re
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

BROWSERS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
]

CSS = """
@page { size: 11in 8.5in; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; }
body { font-family: 'Sitka Text', Constantia, Georgia, serif; color: #2a2420; font-size: 10.5pt; line-height: 1.42;
  font-variant-numeric: lining-nums;
  display: flex; width: 11in; height: 8.5in; overflow: hidden; }
.mitad { width: 5.5in; height: 8.5in; padding: 10mm 11mm; overflow: hidden; }
.mitad + .mitad { border-left: 0.3pt dashed #e2d9cf; }
.contenido { transform-origin: top left; }
.foto { width: 100%; aspect-ratio: 16 / 9; object-fit: cover; border-radius: 1.5mm; display: block; margin-bottom: 6mm; }
h1 { font-family: 'Sitka Heading', 'Sitka Text', Constantia, Georgia, serif; font-weight: 600; font-size: 22pt;
  line-height: 1.05; margin: 0; color: #2a2420; letter-spacing: -0.01em; }
.regla { width: 14mm; height: 1.2pt; background: #b5532f; margin: 3.5mm 0 3mm; }
.desc { font-style: italic; margin: 0 0 4mm; color: #6b615a; }
.meta { display: flex; margin-bottom: 6mm; font-family: Corbel, 'Segoe UI', sans-serif; font-size: 9.5pt; }
.meta span { padding-right: 5mm; margin-right: 5mm; border-right: 0.5pt solid #e2d9cf; }
.meta span:last-child { border-right: 0; }
.meta b { display: block; font-size: 7.5pt; font-weight: 700; text-transform: uppercase; letter-spacing: .16em; color: #b5532f; }
h2 { display: flex; align-items: center; gap: 3mm; font-family: Corbel, 'Segoe UI', sans-serif; font-weight: 700;
  font-size: 8.5pt; text-transform: uppercase; letter-spacing: .2em; color: #b5532f; margin: 0 0 3mm; }
h2::after { content: ""; flex: 1; height: 0.5pt; background: #e2d9cf; }
h3 { font-family: Corbel, 'Segoe UI', sans-serif; font-size: 8.5pt; font-weight: 700; color: #5f7150;
  text-transform: uppercase; letter-spacing: .1em; margin: 3.5mm 0 1mm; break-after: avoid; }
.ing h3:first-child { margin-top: 0; }
.ing ul { list-style: none; margin: 0; padding: 0; }
.ing li { padding: 1.1mm 0; border-bottom: 0.4pt dotted #d9cec2; break-inside: avoid; }
.ing .q { color: #b5532f; font-weight: 600; }
.ing.dos-col { columns: 2; column-gap: 7mm; }
ol { margin: 0; padding: 0; list-style: none; }
ol li { display: flex; gap: 4mm; padding: 1.7mm 0; border-bottom: 0.4pt solid #efe8e0; break-inside: avoid; }
ol li:last-child { border-bottom: 0; }
ol .n { font-family: 'Sitka Heading', Constantia, Georgia, serif; font-size: 15pt; line-height: 1; color: #b5532f;
  min-width: 7mm; padding-top: 0.6mm; }
.notas { margin-top: 5mm; padding: 0 0 0 4mm; border-left: 1.5pt solid #5f7150; font-size: 9.5pt; color: #4a423c; }
.notas h2 { color: #5f7150; }
.notas h2::after { display: none; }
.notas ul { margin: 0; padding-left: 4mm; }
.notas li { margin-bottom: 1.2mm; }
.fuente { margin-top: 6mm; font-family: Corbel, 'Segoe UI', sans-serif; font-size: 8pt; color: #6b615a;
  word-break: break-all; }
.fuente a { color: #b5532f; text-decoration: none; }
"""

# Fit each half to its half page: first make the photo smaller keeping 16:9 (down to 60 % width), only then shrink the text.
# The applied scale is written to <body data-escala> so main() can warn about it.
FIT = """<script>
const mm = 96 / 25.4, escalas = [];
for (const m of document.querySelectorAll('.mitad')) {
  const c = m.querySelector('.contenido'), cs = getComputedStyle(m), foto = c.querySelector('.foto');
  const avail = m.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom);
  const w = m.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
  if (foto && c.scrollHeight > avail) {
    let fw = 100;
    while (c.scrollHeight > avail && fw > 60) { fw -= 2; foto.style.width = fw + '%'; }
  }
  let k = 1;
  if (c.scrollHeight > avail) { k = avail / c.scrollHeight * 0.98; c.style.width = (w / k) + 'px'; c.style.transform = 'scale(' + k + ')'; }
  escalas.push(Math.round(k * 100));
}
document.body.dataset.escala = escalas.join(',');
</script>"""


def esc(s):
    return html.escape(str(s))


QTY = re.compile(r"^([\d½¼¾⅓⅔][\d\s/.,½¼¾⅓⅔]*(?:\s?(?:g|gr|grs|kg|ml|cc|l|cdas?|cdtas?|tazas?)\b)?)")


def item(i):
    m = QTY.match(str(i))
    if not m:
        return f"<li>{esc(i)}</li>"
    return f'<li><span class="q">{esc(m.group(1).strip())}</span> {esc(str(i)[m.end():].strip())}</li>'


def ingredientes_html(ing):
    groups = ing if ing and isinstance(ing[0], dict) else [{"items": ing}]
    total = sum(len(g["items"]) for g in groups)
    parts = []
    for g in groups:
        if g.get("seccion"):
            parts.append(f"<h3>{esc(g['seccion'])}</h3>")
        parts.append("<ul>" + "".join(item(i) for i in g["items"]) + "</ul>")
    cls = "ing dos-col" if total > 12 else "ing"
    return f'<div class="{cls}">' + "".join(parts) + "</div>"


def build_html(r, base):
    foto = ""
    if r.get("foto"):
        p = (base / r["foto"]).resolve()
        data = base64.b64encode(p.read_bytes()).decode()
        foto = f'<img class="foto" src="data:image/jpeg;base64,{data}">'
    meta = "".join(
        f"<span><b>{lbl}</b>{esc(r[k])}</span>"
        for k, lbl in [("porciones", "Porciones"), ("tiempo", "Tiempo")] if r.get(k)
    )
    meta = f'<div class="meta">{meta}</div>' if meta else ""
    notas = ""
    if r.get("notas"):
        notas = '<div class="notas"><h2>Notas</h2><ul>' + "".join(f"<li>{esc(n)}</li>" for n in r["notas"]) + "</ul></div>"
    desc = f'<p class="desc">{esc(r["descripcion"])}</p>' if r.get("descripcion") else ""
    fuente = []
    if r.get("fuente"):
        fuente.append(f"Fuente: {esc(r['fuente'])}")
    if r.get("link"):
        fuente.append(f'Video: <a href="{esc(r["link"])}">{esc(r["link"])}</a>')
    fuente = f'<div class="fuente">{"<br>".join(fuente)}</div>' if fuente else ""
    pasos = "".join(f'<li><span class="n">{k:02d}</span><span>{esc(p)}</span></li>' for k, p in enumerate(r["pasos"], 1))
    return f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>{esc(r['titulo'])}</title>
<style>{CSS}</style></head><body>
<section class="mitad"><div class="contenido">{foto}<h1>{esc(r['titulo'])}</h1><div class="regla"></div>{desc}{meta}
<h2>Ingredientes</h2>{ingredientes_html(r['ingredientes'])}</div></section>
<section class="mitad"><div class="contenido"><h2>Preparación</h2><ol>{pasos}</ol>{notas}{fuente}</div></section>
{FIT}</body></html>"""


def find_browser():
    for b in BROWSERS:
        if os.path.exists(b):
            return b
    for name in ("msedge", "google-chrome", "chromium", "chrome"):
        path = shutil.which(name)
        if path:
            return path
    sys.exit("No encontré Edge ni Chrome para generar el PDF.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("receta")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    src = Path(a.receta)
    r = json.loads(src.read_text(encoding="utf-8"))
    out = Path(a.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "ficha.html"
        page.write_text(build_html(r, src.parent), encoding="utf-8")
        subprocess.run([find_browser(), "--headless", "--disable-gpu", "--no-pdf-header-footer",
                        "--print-to-pdf-no-header", f"--user-data-dir={Path(tmp) / 'perfil'}",
                        f"--print-to-pdf={out}", page.as_uri()],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
        dom = subprocess.run([find_browser(), "--headless", "--disable-gpu", f"--user-data-dir={Path(tmp) / 'perfil'}",
                              "--dump-dom", page.as_uri()], capture_output=True, text=True, encoding="utf-8", timeout=120).stdout
    if not out.exists():
        sys.exit("El navegador no generó el PDF.")
    print(out)
    m = re.search(r'data-escala="(\d+),(\d+)"', dom)
    if m and min(map(int, m.groups())) < 100:
        print(f"AVISO: texto achicado para caber (izquierda {m.group(1)} %, derecha {m.group(2)} %). "
              "Acorta notas o pasos sin perder información y vuelve a generar.")


if __name__ == "__main__":
    main()

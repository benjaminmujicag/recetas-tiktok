# Instalación (Windows)

Instrucciones para Claude Code. Quien instala no es técnica:
- Antes de cada paso, dile en una línea qué vas a hacer y cuánto tarda.
- Hazlo tú. No le pidas comandos ni que abra la Terminal.
- Si algo falla, explícale el problema en simple y pregúntale antes de probar otra cosa.

`<repo>` es la carpeta donde descomprimiste el zip (la que tiene este archivo). Nada de esto pide contraseñas. Ocupa unos 1,5 GB (Python, paquetes y el modelo que transcribe la voz).

## 1. Python
```bash
python --version || py --version
```
Si ninguno responde con "Python 3.10" o más nuevo (o abre la Microsoft Store), instálalo. Tarda unos 2 minutos:
```bash
winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
```
Esta terminal no ve el Python nuevo hasta reiniciar: usa la ruta completa `"$LOCALAPPDATA/Programs/Python/Python312/python.exe"` en lugar de `python` en el resto de los pasos. Cuando termines, dile que cierre y abra Claude Code una vez.

## 2. Paquetes
Tarda unos 5 minutos según la conexión:
```bash
python -m pip install --user --upgrade faster-whisper pillow "yt-dlp[default,curl-cffi]" imageio-ffmpeg
```
- `faster-whisper` transcribe la voz del video.
- `yt-dlp` baja el video desde el link.
- `imageio-ffmpeg` trae ffmpeg, que saca los cuadros y el audio del video.
- `pillow` arma las imágenes.

## 3. La skill
```bash
mkdir -p "$HOME/.claude/skills"
rm -rf "$HOME/.claude/skills/receta-tiktok"
cp -r "<repo>/receta-tiktok" "$HOME/.claude/skills/receta-tiktok"
mkdir -p "$HOME/Documents/Recetario"
```

## 4. Prueba
La primera vez baja el modelo de voz (unos 500 MB, 2 a 5 minutos). Usa una carpeta temporal:
```bash
S="$HOME/.claude/skills/receta-tiktok/scripts"
T=$(mktemp -d)
python "$S/preparar.py" "<repo>/ejemplo/panqueques.mp4" --out "$T/prep"
python "$S/foto.py" "<repo>/ejemplo/panqueques.mp4" --t 18 --out "$T/ficha/foto.jpg"
cp "<repo>/ejemplo/receta.json" "$T/ficha/"
python "$S/ficha.py" "$T/ficha/receta.json" --out "$HOME/Documents/Recetario/prueba-instalacion.pdf"
cat "$T/prep/transcripcion.txt"
```
- Funciona si los cuatro comandos terminan sin error, la transcripción dice "Hoy hacemos panqueques…" y existe `Documentos\Recetario\prueba-instalacion.pdf`.
- Ábrele el PDF (`start "" "<ruta del pdf>"`) para que vea cómo quedan las fichas. Luego bórralo, junto con `$T` y la carpeta temporal del zip.

## 5. Listo
Dile que quedó instalado y explícale cómo se usa, en simple:
- En TikTok: Compartir → Copiar enlace. En Claude Code: "Sácame la receta de este TikTok:" y pega el link.
- Si la receta está en un comentario, que adjunte el pantallazo.
- Las fichas quedan en `Documentos\Recetario`, listas para imprimir en hoja carta horizontal y doblar o cortar al medio.
- Para bajar mejoras: "Actualiza la skill de recetas".

---
name: receta-tiktok
description: Convierte un video de receta (TikTok, Reels, Shorts) en una ficha PDF ordenada con foto del plato para el recetario impreso (hoja carta horizontal: mitad ingredientes, mitad preparación). Transcribe el audio, lee lo escrito en pantalla y los pantallazos de comentarios con la receta, une todo y saca la foto del plato terminado del mismo video. Úsala cuando pasen un link o un video de receta, digan "sácame la receta de este video", "agrega esta receta al recetario", "pasa este TikTok a receta" o adjunten pantallazos de comentarios con una receta.
---

# Receta desde video → ficha PDF

Los scripts están en la carpeta `scripts/` de esta skill (la ruta base aparece al cargarla); córrelos con la ruta completa. Requieren Python y los paquetes de `INSTALAR.md` del repo (`faster-whisper`, `pillow`, `yt-dlp`, `imageio-ffmpeg`); el PDF se imprime con Edge. Si `python` no responde, usa `py`. La persona que la usa no es técnica: hazlo todo tú, sin pedirle comandos, y explícale en simple si algo falla.

## Entrada

- **Lo mejor: el link** del video (TikTok, Instagram, YouTube). Con él se baja el video en la mejor calidad (foto nítida), la descripción completa (donde suele estar la receta), la autora, la fecha y el link para la ficha.
- O el archivo de video ya descargado (ruta; si solo dan el nombre, búscalo en Descargas). Si dan ambos, usa el link.
- Opcional: pantallazos de los comentarios con la receta (adjuntos en el chat o rutas). TikTok casi nunca deja bajar los comentarios, así que los pantallazos siguen sirviendo.
- Sin link no inventes ni busques uno: la ficha sale sin link.
- Si son varios videos, procesa uno por uno y entrega cada ficha.

## Pasos

0. **Descargar (si hay link).** Corre:
   `python scripts/descargar.py "<link>" --out "<recetario>/_trabajo/<id>"`
   Deja `video.mp4`, `descripcion.txt`, `comentarios.txt` e `info.json` (autor, fecha, link limpio, resolución). Usa ese `video.mp4` en los pasos siguientes. Si falla, prueba `pip install -U "yt-dlp[default,curl-cffi]"` (TikTok cambia seguido) y reintenta una vez; si sigue fallando, pide el archivo de video descargado.
1. **Preparar el video.** Corre:
   `python scripts/preparar.py "<video>" --out "<recetario>/_trabajo/<nombre-video>"`
   Deja `transcripcion.txt` (lo que se dice, con tiempos) y `hojas/hoja_XX.jpg` (cuadros del video en grilla, cada uno con su segundo en amarillo). La primera vez descarga el modelo de Whisper (unos minutos).
2. **Leer todo.**
   - `transcripcion.txt` completo.
   - Todas las hojas con Read: ingredientes que se ven, texto en pantalla, cantidades en envases, técnica, punto de cocción.
   - `descripcion.txt` y `comentarios.txt`, si se descargó con link.
   - Los pantallazos de comentarios, si hay.
3. **Unir en una receta.** Prioridad cuando hay conflicto: comentario o descripción del autor con cantidades > texto en pantalla > voz > lo que se ve. Reglas:
   - **No inventar.** Si una cantidad no aparece en ninguna fuente, escribe el ingrediente con "(cantidad no indicada)". Si a toda una sección le faltan cantidades, ponlo una sola vez en el título de la sección ("Frosting (sin cantidades)") y deja los ingredientes sin la marca. Si el video dice "a gusto", pon "a gusto". Si algo se deduce solo de la imagen, márcalo con "aprox.".
   - Todo en español de Chile, aunque el video esté en otro idioma (palta, porotos, zapallo italiano, crema, maicena, etc.).
   - Unidades: g, kg, ml, l, tazas, cucharadas (cda), cucharaditas (cdta). Si viene en oz, °F o "cups", agrega la conversión métrica.
   - Pasos numerados, cortos, uno por acción, en imperativo ("Mezcla…", "Hornea 25 min a 180 °C"). Incluye tiempos y temperaturas cuando se mencionen.
   - Ingredientes en orden de uso; si hay partes (masa, relleno, salsa), sepáralos por sección.
   - En "notas": lo que faltó o fue dudoso, consejos que da el autor y conflictos entre fuentes. Una línea corta por nota, máximo 4.
   - Si el pantallazo de la descripción o del comentario se corta a mitad de la lista, dilo en notas y nombra lo que falta.
4. **Elegir la foto.** En las hojas, busca el cuadro del plato terminado: completo, bien iluminado, sin manos tapándolo, ojalá sin texto encima. Suele estar al final o en los primeros segundos (el "gancho"). La ficha usa la foto horizontal (16:9), así que el script recorta una franja del cuadro vertical; `--centro` dice qué altura (0 = arriba, 0.5 = centro, 1 = abajo). Apunta al plato y deja fuera títulos y subtítulos:
   `python scripts/foto.py "<video>" --t <segundo> --centro <0-1> --out "<recetario>/<titulo-sin-tildes>/foto.jpg"`
   Mira la foto con Read. Si el plato queda cortado o se ve texto, ajusta `--centro`. Si sale borrosa o en medio de una transición, prueba ±0.5 s o el siguiente mejor cuadro.
5. **Armar la ficha.** Escribe `<recetario>/<titulo-sin-tildes>/receta.json`:
   ```json
   {
     "titulo": "Queque de plátano",
     "descripcion": "Una línea que diga qué es y por qué vale la pena.",
     "porciones": "8",
     "tiempo": "15 min + 50 min de horno",
     "ingredientes": [
       {"seccion": "Masa", "items": ["3 plátanos maduros", "200 g de harina"]},
       {"seccion": "Cobertura", "items": ["50 g de chocolate (cantidad aprox.)"]}
     ],
     "pasos": ["Precalienta el horno a 180 °C.", "Mezcla..."],
     "notas": ["El video no dice el tamaño del molde; se ve de unos 20 cm."],
     "fuente": "@autor en TikTok (fecha del video)",
     "link": "https://www.tiktok.com/@autor/video/...",
     "foto": "foto.jpg"
   }
   ```
   Con link, `fuente` y `link` salen de `info.json`. Omite `porciones`, `tiempo` o `link` si no aparecen (no los inventes). `ingredientes` también puede ser una lista simple si no hay secciones. Luego:
   `python scripts/ficha.py "<recetario>/<titulo-sin-tildes>/receta.json" --out "<recetario>/<titulo-sin-tildes>/<titulo-sin-tildes>.pdf"`
   Si `ficha.py` imprime `AVISO: texto achicado`, acorta notas o la redacción de pasos sin perder datos (cantidades, tiempos, temperaturas) y vuelve a generar. Si aun así no cabe, entrégala igual y dilo.
6. **Revisar y entregar.** Borra `<recetario>/_trabajo/<nombre-video>`. Muestra en el chat la receta en texto (título, ingredientes, pasos), la ruta del PDF y lo que quedó dudoso. Si faltan datos importantes (por ejemplo, ninguna cantidad), dilo y sugiere adjuntar el pantallazo de los comentarios.

## Recetario

- Carpeta por defecto: `Documentos/Recetario` del usuario (`%USERPROFILE%\Documents\Recetario`). Si la persona pide otra, úsala.
- Formato: una hoja carta horizontal partida en dos mitades (la izquierda con foto e ingredientes, la derecha con la preparación y las notas), para imprimir y doblar o cortar al medio. Si una mitad no cabe, el script primero acorta la foto y solo después achica la letra (y avisa).
- Una subcarpeta por receta con `foto.jpg`, `receta.json` y el PDF. Si ya existe una receta con el mismo título, pregunta si reemplazar o guardar como versión nueva.
- Para corregir una receta ya hecha (o agregarle el link después), edita su `receta.json` y vuelve a correr `ficha.py`. No hace falta procesar el video otra vez.

## Actualizar ("actualiza la skill de recetas")
La skill vive en https://github.com/benjaminmujicag/recetas-tiktok. Para bajar la versión nueva (las recetas de `Documentos/Recetario` no se tocan):
```bash
set -e
tmp=$(mktemp -d)
curl -fsSL -o "$tmp/r.zip" https://github.com/benjaminmujicag/recetas-tiktok/archive/refs/heads/main.zip
unzip -q "$tmp/r.zip" -d "$tmp"
rm -rf "$HOME/.claude/skills/receta-tiktok"
cp -r "$tmp/recetas-tiktok-main/receta-tiktok" "$HOME/.claude/skills/receta-tiktok"
head -40 "$tmp/recetas-tiktok-main/CAMBIOS.md"
rm -rf "$tmp"
```
Con lo que muestra `CAMBIOS.md`, cuéntale en simple qué cambió y si hay que instalar algo. Que abra una conversación nueva para usar la versión nueva.

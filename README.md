# Recetas de TikTok → recetario

Pasa videos de recetas (TikTok, Instagram, YouTube) a fichas en PDF listas para imprimir, con foto del plato, ingredientes y preparación, usando Claude Code.

## Instalar (una sola vez)
Abre Claude Code (en cualquier carpeta) y pega este mensaje:

> Quiero instalar la skill de recetas de TikTok. Descarga https://github.com/benjaminmujicag/recetas-tiktok/archive/refs/heads/main.zip, descomprímelo en una carpeta temporal, lee el archivo INSTALAR.md que trae y sigue sus pasos. No sé de computación: hazlo todo tú y explícame en simple lo que vas haciendo.

Tarda unos 10 minutos y no pide contraseñas. Al final te muestra una ficha de prueba.

**Permisos:** a veces Claude muestra un aviso pidiendo permiso para hacer algo (descargar, instalar, crear una carpeta). Es normal: aprieta **Permitir**. Si el aviso habla de borrar cosas o de algo que no entiendes, pregúntale antes qué es.

## Usar
- **Receta nueva:** en TikTok, Compartir → Copiar enlace, y en Claude Code escribe: *"Sácame la receta de este TikTok: (pega el link)"*.
- **Receta en los comentarios:** adjunta también el pantallazo del comentario.
- **Video ya descargado:** *"Sácame la receta de este video"* y adjúntalo o di cómo se llama (lo busca en Descargas).
- **Corregir una receta:** *"En la receta de panqueques cambia la leche a 300 ml"*.
- **Bajar mejoras:** *"Actualiza la skill de recetas"*. Tus recetas no se tocan.

Las fichas quedan en `Documentos\Recetario`, una carpeta por receta con el PDF, la foto y los datos. Cada ficha es una hoja carta horizontal: imprime, dobla o corta al medio.

<div align="center">

<img src="docs/media/01-trailer.gif" width="280" alt="Tráiler de Vectyo Motion, hecho con Vectyo Motion">

# Vectyo Motion

### Entra JSON. Sale motion graphics.

Escribís unas líneas de JSON y obtenés un video animado listo para publicar en Reels, TikTok, YouTube o tu web,<br>con música, efectos de sonido y tu marca. Sin línea de tiempo y sin After Effects. Pensado para personas **y** para agentes de IA.

**[Web](https://lucianoduca.github.io/vectyo-motion/)** · **[Playground](https://lucianoduca.github.io/vectyo-motion/playground.html)** · **[English](README.md)**

</div>

---

## Empezar

```bash
pip install git+https://github.com/LucianoDuca/vectyo-motion
python -m playwright install chromium     # una sola vez: el navegador que dibuja los cuadros

vmotion new mi-video --theme midnight     # crea mi-video/video.json
vmotion preview mi-video                  # lo ves en el navegador
vmotion render mi-video --gif             # MP4 con música y efectos, y un GIF
```

## Un video entero en un archivo

```json
{
  "format": "vertical",
  "theme": "sunset",
  "brand": { "name": "BRASA", "tagline": "parrilla", "signature": "@brasa" },
  "progress": true,
  "scenes": [
    { "type": "kinetic", "text": "El sábado *prendemos el fuego*" },
    { "type": "list", "title": "En el *menú*", "items": [["Costillar ahumado", "12 horas a la leña"], ["Flan", "con dulce de leche"]] },
    { "type": "outro", "text": "Te esperamos", "action": "Reservá tu mesa" }
  ]
}
```

- `*palabra*` la pinta del color de acento y `\n` arranca un renglón nuevo (cada renglón entra por separado).
- Las duraciones se calculan solas según lo que hay para leer. Se pueden pisar con `"dur": 4.5`.
- Los títulos largos se achican solos para entrar.

## Lo que trae

- **16 tipos de escena**: `title`, `kinetic`, `punch`, `marquee`, `showcase`, `intro`, `list`, `steps`, `stats`, `screens`, `code`, `quote`, `chat`, `compare`, `logo` y `outro`. Detalle en [docs/SCENES.md](docs/SCENES.md).
- **Cortes al ritmo (2.0)**: con `"bpm"` cada escena dura un número entero de tiempos y la música (sintetizada, sin licencias) arranca filtrada, sube y tiene su *drop* donde marcás `"drop": true`. Transiciones (`cut`, `flash`, `slide`, `zoom`, `whip`, `wipe`, `circle`), fondos de color por escena o por palabra, cámara que se mueve, títulos con máscara y `==resaltador==`, y celulares en 3D que reproducen otros videos.
- **6 temas** (`vectyo`, `midnight`, `sunset`, `neon`, `paper` y `mono`) y temas propios con `"extends"`. Ver [docs/THEMES.md](docs/THEMES.md).
- **4 formatos**: vertical 9:16, feed 4:5, cuadrado 1:1 y horizontal 16:9.
- **Sonido propio**: música y efectos sintetizados, sin problemas de licencias. O tu pista en `audio/music.mp3`.
- **Exportación cuadro por cuadro**: el resultado es siempre igual, a cualquier fps.
- **Para agentes de IA**: [docs/AI.md](docs/AI.md) tiene todo lo que necesita Claude para escribir el `video.json`, revisar la hoja de cuadros y exportar.

## Hecho por Vectyo

Lo hicimos en Mendoza, Argentina, desde **[Vectyo](https://vectyo-landing-page.vercel.app)**, una comunidad abierta de programadores, diseñadores y creadores que trabajan con IA para negocios chicos. Este motor nació como la herramienta con la que armamos los videos de prototipo para nuestros clientes, y lo abrimos para que lo pueda usar cualquiera.

El código es [MIT](LICENSE). El nombre y los logos de Vectyo son marcas y no entran en esa licencia: ver [NOTICE](NOTICE).

# Changelog

## 3.0.0 — 2026-12-06

The release that makes it a full toolkit: your own audio, captions, looks, niches and plugins.

- **Own animation core** (`runtime/anim.js`, MIT): a seek-only tween engine replaces GSAP. No external libraries, works offline, same output.
- **Your music**: `"music"` with `"bpm": "auto"` detects the tempo and the drop of any song and lines its drop up with the video's. `vmotion beats song.mp3` prints them.
- **Voice-over** with ducking (`"voice"`), **word-timed captions** (`"captions"`, styles `pop`, `karaoke`, `clean`), `vmotion captions` (faster-whisper) and `vmotion voice` (Kokoro), both optional.
- **Looks**: `editorial`, `brutalist`, `retro`, `glass`, `minimal`, `y2k`, on top of any theme.
- **Niche packs**: `vmotion new --pack barbershop | restaurant | real-estate | gym | beauty | saas`.
- **`vmotion brand <url>`**: a theme (logo, colours, Google Fonts) from a website.
- **Media**: photos and clips behind any scene, frame-exact; `vmotion stock` for free Pexels stock.
- **New scenes**: `chart` (bar, line, donut), `logo3d`, `lottie`.
- **Icons** from Iconify with `[[icon:set:name]]`, **particles** (`fx`), **colour grades** (`"grade"` or a `.cube` LUT), **safe-zone** contact sheets (`frames --safe`).
- **Plugins** (`"plugins"`: scene types and effects in a `.js` file) and **batch** rendering from a CSV (`vmotion batch`).

## 2.0.0 — 2026-12-06

The release that makes it look like a 2026 Reel.

- **Cut on the beat**: `"bpm"` snaps every scene to whole beats; `"beats"` sets a scene's length in beats.
- **Arranged soundtrack**: pads, arpeggio, bass and drums, a riser into the scene marked `"drop": true`, a short silence, an impact, and a calmer ending on the last scene. New `hit` and `swish` effects.
- **Transitions**: `cut`, `flash`, `slide`, `zoom`, `whip` (motion blur), `wipe` (brand-colour panels), `circle` (iris) and the old `fade`. Set a default with `"transition"` or one per scene.
- **Cameras**: every scene moves (`push` by default, `pull`, `drift`, `rise`, `none`).
- **Colour fields**: `"bg"` on any scene, `"bgs"` per word in `punch`. Text, accents and pills are chosen to stay readable.
- **Typography**: lines slide up from behind masks; `==word==` highlighter pills, `~~word~~` outlined words; `"fill": true` makes every line of a title span the width; `"align": "left"`.
- **New scenes**: `punch` (one word per beat, full screen), `marquee` (giant tickers) and `showcase` (phones and screens in 3D playing other Vectyo Motion videos, frame-accurate).
- Vignette, a new trailer, and typing that always finishes inside its scene.

## 1.1.0 — 2026-12-05

- **Claude Code skill**: `vmotion skill` installs it; then ask Claude for a video or type `/vectyo-motion`. The skill writes the script, reviews its own contact sheet and renders.
- **JSON Schema** (`schema/video.schema.json`): autocompletion and typo checking in VS Code and other editors. `vmotion new` adds the `$schema` line for you.
- **Test suite** (35 tests): themes, validation, schema, and frame-repeatability checks in a real browser. CI runs on Python 3.10 and 3.13.
- Fix: scenes start from the same state whether you play forward or seek backwards, so a frame always renders the same.

## 1.0.0 — 2026-12-05

First public release.

- 13 scene types: `title`, `kinetic`, `intro`, `list`, `steps`, `stats`, `screens`, `code`, `quote`, `chat`, `compare`, `logo`, `outro`.
- 6 themes (`vectyo`, `midnight`, `sunset`, `neon`, `paper`, `mono`) and custom themes with `extends`.
- 4 animated backdrops: `beams`, `aurora`, `grid`, `solid`.
- 4 formats: vertical 9:16, portrait 4:5, square 1:1, landscape 16:9.
- `vmotion` CLI: `new`, `build`, `preview`, `frames`, `sound`, `export`, `render`, `themes`, `scenes`.
- Frame-accurate, repeatable export to MP4 and GIF, with a synthesised soundtrack and sound cues.
- Browser playground on GitHub Pages that runs the same engine.

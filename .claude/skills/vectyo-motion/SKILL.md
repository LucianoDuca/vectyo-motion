---
name: vectyo-motion
description: Make short motion graphics videos (Reels, TikTok, Shorts, YouTube, website loops) with Vectyo Motion. Writes a video.json, reviews a contact sheet of its own frames, fixes what looks wrong and renders an MP4 with music. Use when someone asks for "a video", "a reel", "a promo", "an animated explainer", "a launch video" or /vectyo-motion <idea>.
---

# Vectyo Motion

You turn an idea into a finished MP4 by writing one JSON file. The engine animates it; your job is the story, the words and checking the result.

## 0. Make sure it is installed

```bash
vmotion --version || pip install git+https://github.com/LucianoDuca/vectyo-motion
python -m playwright install chromium   # only the first time
```

## 1. Brief (ask only what you can't infer)

- **Goal**: what should the viewer do or feel after watching?
- **Where it goes** → `format`: `vertical` (Reels, TikTok, Stories, Shorts), `portrait` (feed post), `square`, `landscape` (YouTube, website).
- **Brand** → `brand.name`, `tagline`, `signature` (handle or URL), logo files if they exist.
- **Mood** → theme: `midnight` (tech), `sunset` (food, events), `neon` (developers), `paper` (light, editorial), `mono` (pure type), `vectyo`. Or `{ "extends": "midnight", "primary": "#hex", "accent": "#hex", "fontDisplay": "Google Font" }`.
- **Facts**: real numbers, real reviews, real product screenshots. Never invent them.

## 2. Write `<folder>/video.json`

Start the file with `"$schema": "https://raw.githubusercontent.com/LucianoDuca/vectyo-motion/main/schema/video.schema.json"`.

Story rules:
- First 2 seconds = hook: `kinetic` or `title` with a question, a bold claim or a surprising real number.
- One idea per scene, 5 to 8 scenes, 20 to 45 s for social (up to 75 s for explainers).
- Titles: 2 to 6 words per line, max 3 lines, break lines with `\n` where the meaning breaks.
- `*word*` on the one or two words that matter. Not more.
- End with `outro` and a concrete `action`.
- `stats` only with real figures. `quote` only with real quotes and permission.

Scenes: `title` (label, text, subtitle, size) · `kinetic` (text, pace) · `intro` (label, text) · `list` (label, title, items [[bold, detail]], style "bad") · `steps` (title, items) · `stats` (label, items [[value, text, detail]]) · `screens` (items [{title, text, frame phone|laptop, image|html, url}]) · `code` (title, filename, code, caption, speed) · `quote` (text, author) · `chat` (title, name, items [["us"|"them", msg]]) · `compare` (title, before {title, items}, after {title, items}) · `logo` (text) · `outro` (label, text, subtitle, action). Any scene accepts `dur`.

Full reference: `docs/SCENES.md` and `docs/THEMES.md` in the repo.

## 3. Review your own work

```bash
vmotion frames <folder>
```

Open `<folder>/frames.png` and look at it. Fix and repeat until all of these are true:
- No text is cut, overlapping or too small to read on a phone.
- Every scene says something new; the hook is strong; the action is clear.
- The brand looks right (logo, colours) and nothing claims something you can't back up.

Check specific moments with `vmotion frames <folder> 1.5 6 12.3`.

## 4. Render and report

```bash
vmotion render <folder>            # add --gif for a GIF, --style energetic|warm|calm for the music
```

Report: the MP4 path, its duration, the format, and one line on each scene. Offer a caption for the post if it is for social media.

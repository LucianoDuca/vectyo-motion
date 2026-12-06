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
- **Look** (optional, on top of the theme): `editorial` (fashion, food, premium), `brutalist` (streetwear, music, agencies), `retro` (cafés, barbers), `glass` (apps, fintech), `minimal` (architecture, real estate, beauty), `y2k` (parties, gaming).
- **Their website?** `vmotion brand https://their-site.com <folder>` writes a `theme.json` with their logo, colours and fonts. Check it, then use `"theme": "theme.json"`.
- **A common niche?** Start from a pack: `vmotion new <folder> --pack barbershop|restaurant|real-estate|gym|beauty|saas`, then replace the sample brand and texts.
- **Their own music, voice or footage?** `"music": "song.mp3", "bpm": "auto"` (the drop lines up with your `drop` scene), `"voice": "voice.mp3"` (music ducks under it) plus `vmotion captions <folder>` for word-timed captions, and `"media": "media/clip.mp4"` behind any scene.
- **Facts**: real numbers, real reviews, real product screenshots. Never invent them.

## 2. Write `<folder>/video.json`

Start the file with `"$schema": "https://raw.githubusercontent.com/LucianoDuca/vectyo-motion/main/schema/video.schema.json"`.

Make it look like a Reel from today (social videos):
- Set `"bpm": 120` (or 100 to 128) and `"transition": "cut"`: scenes snap to whole beats and every cut lands on the music. Use `"beats"` (4 to 10) instead of `dur`.
- Open with `punch` (one word per beat, `"bgs"` alternating `base`, `primary`, `white`) or a `title` with `"fill": true`.
- Mark the reveal with `"drop": true` (the music drops there) and give it a `flash` or `zoom` transition. Mix `whip`, `slide`, `wipe`, `circle` on the big turns; plain `cut` elsewhere.
- Alternate colour fields (`"bg": "secondary"`, `"primary"`, `"white"`) so consecutive scenes never look the same.
- `==word==` for the one phrase that matters, `marquee` for energy, `showcase` to show several videos or products at once.

Story rules:
- First 2 seconds = hook: `kinetic` or `title` with a question, a bold claim or a surprising real number.
- One idea per scene, 5 to 8 scenes, 20 to 45 s for social (up to 75 s for explainers).
- Titles: 2 to 6 words per line, max 3 lines, break lines with `\n` where the meaning breaks.
- `*word*` on the one or two words that matter. Not more.
- End with `outro` and a concrete `action`.
- `stats` only with real figures. `quote` only with real quotes and permission.

Extras: `chart` (kind bar|line|donut, items [[label, number]]) for real figures, `logo3d` for the sign-off, `"fx": "confetti"` on the reveal, `[[icon:mdi:scissors]]` inside text, `"grade": "film"` for a filmic finish, `"captions"` when there is a voice.

Scenes: `punch` (text or words, bgs) · `marquee` (rows, text) · `showcase` (label, title, items [{video, from}|{image}]) · `title` (label, text, subtitle, size, fill) · `kinetic` (text, pace) · `intro` (label, text) · `list` (label, title, items [[bold, detail]], style "bad") · `steps` (title, items) · `stats` (label, items [[value, text, detail]]) · `screens` (items [{title, text, frame phone|laptop, image|html, url}]) · `code` (title, filename, code, caption, speed) · `quote` (text, author) · `chat` (title, name, items [["us"|"them", msg]]) · `compare` (title, before {title, items}, after {title, items}) · `chart` (label, title, kind, items, unit, highlight) · `logo3d` (text) · `lottie` (src, title, seconds) · `logo` (text) · `outro` (label, text, subtitle, action). Any scene accepts `dur` or `beats`, `bg`, `transition`, `camera`, `align`, `drop`, `media`, `fx`.

Full reference: `docs/SCENES.md` and `docs/THEMES.md` in the repo.

## 3. Review your own work

```bash
vmotion frames <folder>
```

For vertical social videos use `vmotion frames <folder> --safe`: red areas are where Instagram and TikTok draw their own buttons, so keep text out of them.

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

<div align="center">

<img src="docs/media/01-trailer.gif" width="300" alt="Vectyo Motion trailer, made with Vectyo Motion">

# Vectyo Motion

### JSON in. Motion graphics out.

Write a few lines of JSON and get an animated, ready-to-post video for Reels, TikTok, YouTube or your website,<br>with music, sound effects and your brand. No timeline, no After Effects. Built for humans **and** AI agents.

[![License: MIT](https://img.shields.io/badge/license-MIT-0057B8)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-542F3C)](pyproject.toml)
[![CI](https://github.com/LucianoDuca/vectyo-motion/actions/workflows/ci.yml/badge.svg)](https://github.com/LucianoDuca/vectyo-motion/actions/workflows/ci.yml)
[![Playground](https://img.shields.io/badge/try_it-in_the_browser-CCDDF1)](https://lucianoduca.github.io/vectyo-motion/playground.html)

**[Website](https://lucianoduca.github.io/vectyo-motion/)** · **[Playground](https://lucianoduca.github.io/vectyo-motion/playground.html)** · **[Scenes](docs/SCENES.md)** · **[Themes](docs/THEMES.md)** · **[For AI agents](docs/AI.md)** · **[Español](README.es.md)**

</div>

---

## Gallery

Every video below is one `video.json` from [`examples/`](examples). The trailer above is one too.

| Paper · 4:5 | Neon · 1:1 | Sunset · 9:16 | Mono · 9:16 |
|:---:|:---:|:---:|:---:|
| <img src="docs/media/02-coffee-shop.gif" width="200"> | <img src="docs/media/04-dev-tool.gif" width="200"> | <img src="docs/media/05-restaurant.gif" width="150"> | <img src="docs/media/06-manifesto.gif" width="150"> |
| A café's order-ahead promo | A CLI launch | A restaurant's weekend menu | Kinetic typography |

<div align="center">
<img src="docs/media/03-saas-launch.gif" width="640" alt="Midnight theme, landscape 16:9">
<br><sub><b>Midnight · 16:9</b> · a SaaS launch with devices, counters and a before/after</sub>
</div>

<div align="center">
<img src="docs/media/07-bakery.gif" width="200" alt="Sunset theme with the retro look, vertical 9:16">
<br><sub><b>Sunset + retro look · 9:16</b> · new in 3.0: a bar chart, particles, a 3D logo and a warm grade</sub>
</div>

## Quick start

```bash
pip install git+https://github.com/LucianoDuca/vectyo-motion
python -m playwright install chromium     # once: the headless browser that renders the frames

vmotion new my-video --theme midnight     # creates my-video/video.json
vmotion preview my-video                  # watch it in your browser
vmotion render my-video --gif             # MP4 with music + sound effects, and a GIF
```

That's it. Edit `video.json`, preview, render.

## A whole video in one file

```jsonc
{
  "title": "Orbit — launch video",
  "format": "vertical",              // vertical 9:16 · portrait 4:5 · square 1:1 · landscape 16:9
  "theme": "midnight",               // vectyo · midnight · sunset · neon · paper · mono · or your own
  "brand": { "name": "ORBIT", "tagline": "analytics", "signature": "orbit.example" },
  "progress": true,                  // a thin progress bar on top (great for Reels)
  "scenes": [
    { "type": "kinetic", "text": "Analytics that *explain themselves*" },
    { "type": "stats",   "items": [["3", "minutes to the first insight"]] },
    { "type": "code",    "filename": "terminal", "code": "$ orbit connect stripe\n✓ ready" },
    { "type": "chat",    "name": "Orbit", "items": [["them", "Why did sign-ups drop?"], ["us", "An email outage on Tuesday."]] },
    { "type": "outro",   "text": "Stop reading charts.\n*Start asking.*", "action": "Join the waitlist" }
  ]
}
```

- `*word*` paints a word in the accent colour, `\n` starts a new line (each line animates on its own).
- Durations are automatic, based on how much there is to read. Override any scene with `"dur": 4.5`.
- Long titles shrink themselves to fit. You never pick font sizes.

## Cut on the beat (new in 2.0)

Modern Reels are edited to the music. Give the script a tempo and the engine does the rest:

```jsonc
{
  "bpm": 120,                        // every scene lasts a whole number of beats: cuts land on the music
  "transition": "cut",               // cut · flash · slide · zoom · whip · wipe · circle · fade
  "scenes": [
    { "type": "punch", "text": "Watch *this* video.", "bgs": ["base", "primary", "white"] },
    { "type": "title", "text": "Every word.\n==Every sound.==", "fill": true, "bg": "secondary", "transition": "whip" },
    { "type": "marquee", "rows": ["ONE TEXT FILE", "OPEN SOURCE"], "text": "We ==wrote it.==", "drop": true },
    { "type": "showcase", "items": [{ "video": "../05-restaurant" }, { "video": "../02-coffee-shop" }] }
  ]
}
```

- **The soundtrack is arranged for your video**: it starts filtered, builds with a riser, *drops* on the scene you mark with `"drop": true` and winds down for the last scene. Cuts and words slam in with their own hits.
- **Colour fields**: any scene (or any word of a `punch`) can sit on `base`, `primary`, `secondary`, `accent`, `white` or any `#hex`. Text colours adapt to stay readable.
- **Cameras**: every shot moves (`push`, `pull`, `drift`, `rise`), titles slide up from behind masks, and `==word==` sweeps in a highlighter pill.
- **Videos inside videos**: `showcase` puts phones and screens in 3D, each one playing another Vectyo Motion video, live and frame-accurate.

## New in 3.0: your audio, looks, niches and plugins

```jsonc
{
  "look": "editorial",               // editorial · brutalist · retro · glass · minimal · y2k
  "music": "song.mp3", "bpm": "auto",// your own track: tempo and drop detected, the drop lands on your "drop" scene
  "voice": "voice.mp3",              // a voice-over; the music ducks under it
  "captions": "captions.json",       // word-timed subtitles (vmotion captions) that light up word by word
  "grade": "film",                   // warm · cool · film · vivid · bw · matte · or your own .cube LUT
  "scenes": [
    { "type": "title", "text": "Fresh bread [[icon:mdi:bread-slice]]", "media": "media/oven.mp4", "fx": "sparkles" },
    { "type": "chart", "kind": "bar", "title": "Orders *per day*", "items": [["Mon", 40], ["Sat", 120]] },
    { "type": "logo3d", "text": "See you *tomorrow*", "fx": "confetti" }
  ]
}
```

- **Real audio**: `vmotion beats song.mp3` finds the tempo and the drop of any song; with `"music"` the cuts follow it and the drop lands where you marked it. `"voice"` mixes a voice-over with ducking, `vmotion captions` transcribes it into word-timed captions ([faster-whisper](https://github.com/SYSTRAN/faster-whisper)), and `vmotion voice` can even synthesise the voice from `"say"` lines ([Kokoro](https://github.com/hexgrad/kokoro)). Both are optional installs.
- **Looks** change type, texture and shapes without touching your colours. Combine any of the 6 looks with any theme.
- **Niche packs**: `vmotion new my-video --pack barbershop` (or `restaurant`, `real-estate`, `gym`, `beauty`, `saas`) starts from a finished video for that kind of business. `vmotion packs` lists them.
- **Your brand in one command**: `vmotion brand https://yourbrand.com my-video` reads the site's name, logo, colours and Google Fonts into a `theme.json`.
- **Photos and clips** behind any scene (`"media"`), frame-exact, with free stock from Pexels: `vmotion stock coffee shop --video`.
- **Icons**: `[[icon:set:name]]` in any text, from the 200,000+ open icons on [Iconify](https://icon-sets.iconify.design). **Lottie** animations play frame-exact in the `lottie` scene.
- **Particles** (`confetti`, `sparkles`, `snow`, `bubbles`, `dust`), seeded so every frame is repeatable.
- **Plugins**: a `.js` file can add scene types and effects (`"plugins": ["countdown.js"]`, see [examples/plugins](examples/plugins)).
- **Batch**: `vmotion batch template/ clients.csv --render` makes one video per row, filling every `{{column}}`.
- **Safe zones**: `vmotion frames my-video --safe` shades where Instagram and TikTok draw their buttons.

## 19 scene types

| Scene | What it does | Scene | What it does |
|---|---|---|---|
| `punch` | One word per beat, filling the screen | `marquee` | Giant tickers of text crossing the screen |
| `showcase` | Devices in 3D playing other videos | `title` | Big statement; `fill` makes every line span the width |
| `screens` | Phone or laptop mockups, HTML or real screenshots | | |
| `kinetic` | Word-by-word kinetic type, `*hot*` words punch in | `code` | Code typed live with syntax highlighting |
| `intro` | Your logo, big, then the idea | `quote` | A review or a quote |
| `list` | Bullets that pop in one by one | `chat` | A messaging conversation |
| `steps` | Numbered steps | `compare` | Before / after |
| `stats` | Huge numbers that count up | `logo` · `outro` | Sign-off and call to action |
| `chart` | Bar, line and donut charts that build up | `logo3d` | Your logo as a solid that spins into place |
| `lottie` | A Lottie animation, frame-exact | | |

Every field is in **[docs/SCENES.md](docs/SCENES.md)**. Run `vmotion scenes` for the cheat sheet.

## Themes

Six built-in themes, each with its own colours, fonts and animated backdrop (`beams`, `aurora`, `grid` or `solid`).

| Theme | Fonts | Backdrop | Mood |
|---|---|---|---|
| ![](https://img.shields.io/badge/-vectyo-542F3C) | Sora + Inter | beams | Deep plum ink and electric blue |
| ![](https://img.shields.io/badge/-midnight-3A2CFF) | Space Grotesk + Inter | aurora | SaaS, tech, launches |
| ![](https://img.shields.io/badge/-sunset-FF5E3A) | Syne + Inter | beams | Food, events, lifestyle |
| ![](https://img.shields.io/badge/-neon-00F5A0) | Unbounded + Inter | grid | Developers, gaming |
| ![](https://img.shields.io/badge/-paper-E2482D) | Fraunces + Inter | aurora | Light and editorial |
| ![](https://img.shields.io/badge/-mono-0A0A0A) | Inter Tight + Inter | solid | Type and timing, nothing else |

Bring your own in three lines:

```json
"theme": { "extends": "midnight", "primary": "#FF3366", "accent": "#FFD1DC", "fontDisplay": "Poppins" }
```

Any [Google Font](https://fonts.google.com) works. Logos can be SVG or PNG. See **[docs/THEMES.md](docs/THEMES.md)**.

## Built for AI agents

Timelines are hard for an AI. JSON isn't. Hand Claude (or any agent) **[docs/AI.md](docs/AI.md)** and ask for a video: it writes `video.json`, runs `vmotion frames` to look at a contact sheet of its own work, fixes what it doesn't like and renders. That loop is exactly how the examples in this repo were made.

```text
You    › Make a 30-second vertical video for my bakery's new sourdough. Warm and friendly.
Claude › Writing video.json with the sunset theme: intro → list → stats → quote → outro.
         $ vmotion frames bakery   → reviews the contact sheet
         $ vmotion render bakery   → bakery/video.mp4
```

### Use it from Claude Code

```bash
vmotion skill          # installs the skill in ~/.claude/skills (or --project . for just this project)
```

Then ask Claude Code *"make a 30-second reel about our new sourdough"* or type `/vectyo-motion`. The [skill](.claude/skills/vectyo-motion/SKILL.md) writes the script, reviews its own contact sheet and renders the MP4. If you clone this repo and open it in Claude Code, the skill is already there.

Editors also get autocompletion and validation: start your `video.json` with
`"$schema": "https://raw.githubusercontent.com/LucianoDuca/vectyo-motion/main/schema/video.schema.json"` (`vmotion new` does it for you).

## Commands

| Command | |
|---|---|
| `vmotion new <folder> [--theme] [--format] [--look] [--pack]` | Start from a template or a niche pack |
| `vmotion brand <url> [folder]` | A theme from your website: logo, colours and fonts |
| `vmotion preview <folder>` | Open in the browser with play, pause and scrubbing. Rebuilds on save |
| `vmotion frames <folder> [seconds…]` | Contact sheet (`frames.png`): one frame per scene, or the seconds you choose |
| `vmotion sound <folder> [--style warm\|energetic\|calm]` | Synthesise a soundtrack arranged to the video (tempo, riser, drop, ending) and its sound effects |
| `vmotion export <folder> [out.mp4] [--gif] [--until 5] [--fps 60]` | Render to MP4 (and GIF) |
| `vmotion render <folder>` | All of the above in one go |
| `vmotion beats <song>` | Tempo, first beat and drop of a song |
| `vmotion captions <folder> [voice.mp3]` | Word-timed captions from a voice (needs `pip install faster-whisper`) |
| `vmotion voice <folder>` | A synthetic voice-over from the `"say"` lines (needs `pip install kokoro soundfile`) |
| `vmotion stock <words> [--video]` | Free stock photos or clips from Pexels (needs `PEXELS_API_KEY`) |
| `vmotion batch <template> <rows.csv> [out] [--render]` | One video per row of a spreadsheet |
| `vmotion skill [--project .]` | Install the Claude Code skill |
| `vmotion themes` · `looks` · `packs` · `scenes` | Cheat sheets |

Want your own music? Drop it in `my-video/audio/music.mp3`. Sound effects (`whoosh`, `pop`, `click`) are picked up from the same folder.

## How it works

```mermaid
flowchart LR
  A[video.json] -->|vmotion build| B[video.html<br/>self-contained page]
  B -->|seekable timeline,<br/>one pure frame per time| C[Headless Chromium]
  C -->|one screenshot per frame| D[ffmpeg]
  E[audio/ music + cues] --> D
  D --> F[video.mp4 / .gif]
```

1. The script becomes a single, self-contained HTML page: engine, styles, theme and logos inlined.
2. Every scene adds tweens to one seek-only timeline (our own tiny MIT animation core, `runtime/anim.js`: no external libraries, works offline) and drops sound cues (`whoosh` on cuts, `pop` on bullets, `click` on taps).
3. The exporter seeks that timeline to the exact time of each frame and takes a screenshot. **No real-time playback, no dropped frames:** every frame is exact and repeatable, at any fps.
4. ffmpeg encodes the frames, applies the colour grade, and mixes the music, the voice (with ducking) and the cues at their timestamps.

The same page powers the [playground](https://lucianoduca.github.io/vectyo-motion/playground.html), so what you see in the browser is exactly what you export.

## Roadmap

- [ ] Publish to PyPI
- [ ] More scene types: map, timeline, pricing table, image collage
- [ ] A gallery of community plugins and looks
- [ ] Render in parallel browser tabs for long videos

Ideas and pull requests are welcome: see **[CONTRIBUTING.md](CONTRIBUTING.md)**.

## Credits

Made in Mendoza, Argentina by **[Vectyo](https://vectyo-landing-page.vercel.app)**, an open community of developers, designers and creators building with AI for small businesses. This engine started as the tool we use to make prototype videos for our clients; we opened it so anyone can use it.

Rendering by [Playwright](https://playwright.dev) and [ffmpeg](https://ffmpeg.org). Optional: icons from [Iconify](https://iconify.design), [lottie-web](https://github.com/airbnb/lottie-web) for Lottie scenes (MIT, downloaded on first use), stock from [Pexels](https://www.pexels.com), captions with [faster-whisper](https://github.com/SYSTRAN/faster-whisper) and voices with [Kokoro](https://github.com/hexgrad/kokoro).

## License

The code is [MIT](LICENSE). The Vectyo name and logos (in `vectyo_motion/themes/vectyo/`) are trademarks of Vectyo and are **not** covered by the MIT License: see [NOTICE](NOTICE). The sample brands in `examples/` are fictional.

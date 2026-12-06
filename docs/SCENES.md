# Scene reference

A video is a list of scenes. Each scene has a `type` and its own fields. Every scene also accepts:

| Field | |
|---|---|
| `dur` | Duration in seconds. If you leave it out, it is computed from how much there is to read. |
| `className` | Extra CSS class for the scene, if you want to style it yourself. |
| `beats` | Length in beats (needs a top-level `bpm`). |
| `bg` | A solid colour field behind the scene: `base`, `primary`, `secondary`, `accent`, `white`, `black`, `ink` or `#hex`. Text, accents and pills switch colour to stay readable. |
| `transition` | How this scene comes in: `cut` · `flash` · `slide` · `zoom` · `whip` · `wipe` · `circle` · `fade` (default). |
| `camera` | How the shot moves while the scene is on: `push` (default) · `pull` · `drift` · `rise` · `none`. |
| `drop` | `true` on the scene where the music drops (drums and bass come in, with a riser before it). |
| `align` | `left` for editorial, left-aligned layouts. |
| `media` | A photo or clip behind the scene: `"media/shop.jpg"`, `"media/clip.mp4"`, or `{ "video", "from", "seconds", "dim", "shade", "blur", "zoom", "position" }`. Clips are turned into frames, so the export is exact. |
| `fx` | Particles over the scene: `confetti` · `sparkles` · `snow` · `bubbles` · `dust` (or one from a plugin). Seeded: every frame is repeatable. |

Text conventions, everywhere: `*word*` → accent colour (italic in themes with `"emphasis": "italic"`), `==word==` → a highlighter pill that sweeps in, `~~word~~` → outlined letters, `[[icon:mdi:scissors]]` → any [Iconify](https://icon-sets.iconify.design) icon, `\n` → new line (each line slides up from behind its own mask).

---

### `punch`
One word at a time, filling the whole screen, each on its own beat. The hook of a modern Reel.

```json
{ "type": "punch", "text": "Watch *this* video.", "bgs": ["base", "primary", "white"] }
```
`words` instead of `text` if you want to choose the splits (`["Made", "for", "*everyone.*"]`). `bgs`: a colour field per word, cycling. `pace` (seconds per word) or `wordBeats` (beats per word, with `bpm`).

### `marquee`
Giant rows of text crossing the screen in opposite directions, tilted, with an optional statement on top.

```json
{ "type": "marquee", "rows": ["ONE TEXT FILE", "JSON → VIDEO", "OPEN SOURCE"], "text": "We ==wrote it.==" }
```

### `showcase`
Phones and screens in 3D, each one playing **another Vectyo Motion video**, live and frame-accurate. The device shape follows that video's format.

```json
{ "type": "showcase", "label": "one engine", "title": "Any brand.
==Any style.==", "items": [
  { "video": "../05-restaurant", "from": 3.5 },
  { "video": "../02-coffee-shop", "from": 4 },
  { "video": "../06-manifesto" }
] }
```
`video`: the folder of another video, relative to this one. `from`: the second it starts at (it loops). Items can also use `image` or `html` like `screens`.

### `title`
Big statement. The workhorse. `"fill": true` makes every line grow to the full width (editorial look); pair it with `"align": "left"`.

```json
{ "type": "title", "label": "introducing", "text": "Analytics that\n*explain themselves*", "subtitle": "One line that explains it.", "size": "xl" }
```
`size`: `xl` (default), `l`, `m`, `s`. Titles shrink automatically if they don't fit.

### `kinetic`
Kinetic typography: one word at a time. Words wrapped in `*` punch in bigger, with a small camera shake and a pop.

```json
{ "type": "kinetic", "text": "Deploys should take *seconds*", "pace": 0.3 }
```
`pace`: seconds between words (default `0.32`).

### `intro`
Your logo (or wordmark) big, a label, then the idea.

```json
{ "type": "intro", "label": "presents", "text": "Order *before*\nyou arrive" }
```

### `list`
Bullets that pop in one by one.

```json
{ "type": "list", "label": "why", "title": "What you *get*", "items": [["Bold part", "detail"], ["Only bold"]], "style": "bad" }
```
`style: "bad"` uses empty circles (for problems, pain points).

### `steps`
Numbered steps (2 to 4 work best). In landscape they sit side by side.

```json
{ "type": "steps", "title": "How it *works*", "items": [["Write", "a script"], ["Preview", "in the browser"], ["Render", "to MP4"]] }
```

### `stats`
Huge numbers, one at a time, counting up. Prefixes, suffixes, decimals and thousands separators are kept: `"$1,200"`, `"98.5%"`, `"x3"`.

```json
{ "type": "stats", "label": "in the beta", "items": [["40", "integrations", "Postgres, Stripe, GA4 and more"]] }
```

### `screens`
Phone or laptop mockups. Each item is one device; they slide in one after the other.

```json
{ "type": "screens", "label": "the product", "items": [
  { "title": "Ask *anything*", "text": "One line.", "frame": "laptop", "url": "app.example.com", "image": "screenshot.png" },
  { "title": "On your *phone*", "frame": "phone", "html": "<div class='ui-card'>…</div>" }
] }
```
- `image`: a real screenshot, relative to the video folder.
- `html`: build the screen with the ready-made UI classes: `ui-nav`, `ui-avatar`, `ui-mini`, `ui-hello`, `ui-big`, `ui-card`, `ui-bar`, `ui-text`, `ui-btn`, `ui-list`, `ui-grid`, `ui-center`, `ui-chip`, `ui-chart` (see [examples/03-saas-launch](../examples/03-saas-launch/video.json)).

### `code`
A code window, typed live with syntax highlighting and a caret. Great for developer tools.

```json
{ "type": "code", "title": "Run *one* command", "filename": "terminal", "code": "$ vmotion render my-video\n✓ done", "caption": "That's all.", "speed": 30 }
```
`speed`: characters per second (default `38`; typing never takes more than 9 s).

### `quote`
```json
{ "type": "quote", "text": "I *never* wait in line anymore.", "author": "A regular" }
```
Only use real quotes from real people, with their permission.

### `chat`
A messaging conversation. Each item is `[who, message]`; `who` is `us` (right side, brand colour) or anything else (left side).

```json
{ "type": "chat", "title": "It's this *easy*", "name": "Café Lumbre", "status": "online", "items": [["them", "A flat white for 8:15?"], ["us", "Done!"]] }
```

### `compare`
Before and after, side by side in landscape, stacked otherwise.

```json
{ "type": "compare", "title": "Your Monday, *rewritten*", "before": { "title": "Before", "items": [["Six dashboards"]] }, "after": { "title": "With Orbit", "items": [["One answer"]] } }
```

### `chart`

Bars grow, lines draw themselves, donuts sweep in. Values are numbers; the third item, if any, is what is shown.

```json
{ "type": "chart", "kind": "bar", "label": "2026", "title": "Orders *per day*", "items": [["Mon", 40], ["Fri", 95, "95!"], ["Sat", 120]], "unit": "", "highlight": 2 }
```

`kind`: `bar` (the last bar, or `highlight`, takes the brand colour) · `line` · `donut` (shares, with a legend). Optional `max`, `unit`, `caption`.

### `logo3d`

Your logo (the `mark`, or the first letter of the brand) stacked into a solid that spins into place.

```json
{ "type": "logo3d", "text": "Since *2019*", "depth": 28 }
```

### `lottie`

A [Lottie](https://lottiefiles.com) animation, played frame by frame so the export is exact. lottie-web is downloaded once and cached.

```json
{ "type": "lottie", "src": "animations/rocket.json", "title": "We *launch*", "seconds": 3, "speed": 1, "loop": true }
```

### `logo`
Your logo alone, with a line under it (defaults to the brand signature).

```json
{ "type": "logo", "text": "orbit.example" }
```

### `outro`
Call to action: title, optional subtitle, a button-like action, your logo and the signature.

```json
{ "type": "outro", "label": "open source", "text": "Make videos\nlike *code*", "action": "pip install vectyo-motion" }
```

---

## Top-level fields

| Field | Default | |
|---|---|---|
| `title` | folder name | Page title and metadata |
| `format` | `vertical` | `vertical` 1080×1920 · `portrait` 1080×1350 · `square` 1080×1080 · `landscape` 1920×1080 |
| `fps` | `30` | Frames per second (export can override with `--fps`) |
| `theme` | `vectyo` | A built-in name, a path to a theme `.json`, or an object (see [THEMES.md](THEMES.md)) |
| `brand` | from theme | `{ "name", "tagline", "signature", "logo": { "horizontal", "vertical", "mark" } }` |
| `progress` | `false` | Thin progress bar on top |
| `bpm` | | Tempo. Scene lengths snap to whole beats and the soundtrack uses it, so cuts land on the music |
| `transition` | `fade` | Default transition for every scene |
| `camera` | `push` | Default camera move |
| `tail` | `0.6` | Seconds of stillness at the end |
| `lang` | `en` | Language of the page |
| `look` | | `editorial` · `brutalist` · `retro` · `glass` · `minimal` · `y2k`: type, texture and shapes; your colours stay |
| `grade` | | Colour grade on export: `warm` · `cool` · `film` · `vivid` · `bw` · `matte` · or a `.cube` LUT |
| `music` | | Your own song: `"song.mp3"` or `{ "file", "start", "volume" }`. With `"bpm": "auto"` the tempo is read from it, and its drop lands on your `drop` scene |
| `voice` | | A voice-over: `"voice.mp3"` or `{ "file", "start", "volume", "duck" }`. The music ducks under it |
| `captions` | | `"captions.json"` (from `vmotion captions` or `vmotion voice`), or `[[start, end, "line"], …]` |
| `captionStyle` | `pop` | `pop` · `karaoke` · `clean` |
| `say` | | Lines for `vmotion voice`: `[[second, "text"], …]` |
| `plugins` | | Your own `.js` files that add scene types and effects |
| `scenes` | | The list of scenes |

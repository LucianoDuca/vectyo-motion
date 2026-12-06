# Vectyo Motion for AI agents

Paste this file into Claude (or any coding agent) together with your request, or keep it in your repo so the agent finds it. It contains everything the agent needs to write a good `video.json` and check its own work.

---

## Instructions for the agent

You are making a short motion graphics video with **Vectyo Motion**. You write a `video.json`; the engine handles animation, timing, layout and sound.

**Workflow**
1. Ask (or infer) four things: the goal of the video, the audience, where it will be posted (→ format) and the brand (→ theme and `brand`).
2. Write `<folder>/video.json`.
3. Run `vmotion frames <folder>` and **look at `frames.png`**. Check for cut or crowded text, scenes that say the same thing, and weak hooks. Fix and repeat.
4. Run `vmotion render <folder>`. Report the path of the MP4 and its duration.

**Story rules that make videos work**
- The first 2 seconds are the hook: a `kinetic` or `title` scene with a question, a bold claim or a surprising number.
- One idea per scene. 5 to 8 scenes. 20 to 45 seconds for social, up to 75 for a product explainer.
- Short lines: titles of 2 to 6 words per line, at most 3 lines. Use `\n` to break them where the meaning breaks.
- Use `*word*` on the one or two words that matter in each title, not more.
- End with an `outro` that has a clear `action` ("Book a table", "Join the waitlist").
- Never invent numbers, reviews or quotes and present them as real. If you don't have a real figure, don't use a `stats` scene; if you don't have a real quote, don't use `quote`.

**Formats**: `vertical` (Reels, TikTok, Stories, Shorts) · `portrait` (feed post 4:5) · `square` · `landscape` (YouTube, websites, presentations).

**Themes**: `vectyo`, `midnight` (tech), `sunset` (food, events), `neon` (developers), `paper` (light, editorial), `mono` (typographic). Or `{ "extends": "midnight", "primary": "#hex", "accent": "#hex", "fontDisplay": "Google Font" }`.

**Scene types and fields**

| type | fields |
|---|---|
| `title` | `label`, `text`, `subtitle`, `size` (xl, l, m, s) |
| `kinetic` | `text` (words in `*` punch in), `pace` |
| `intro` | `label`, `text` (shows the brand logo or wordmark big) |
| `list` | `label`, `title`, `items` [[bold, detail]], `style` ("bad" for problems) |
| `steps` | `label`, `title`, `items` [[step, detail]] (2 to 4) |
| `stats` | `label`, `items` [[value, text, detail]] |
| `screens` | `label`, `items` [{`title`, `text`, `frame` (phone, laptop), `image` or `html`, `url`}] |
| `code` | `title`, `filename`, `code`, `caption`, `speed` |
| `quote` | `text`, `author` |
| `chat` | `title`, `name`, `status`, `items` [["us" or "them", message]] |
| `compare` | `title`, `before` {`title`, `items`}, `after` {`title`, `items`} |
| `logo` | `text` |
| `outro` | `label`, `text`, `subtitle`, `action` |

Any scene accepts `dur` (seconds) to override the automatic duration.

**Top level**: `title`, `format`, `theme`, `brand` {`name`, `tagline`, `signature`, `logo` {`horizontal`, `vertical`, `mark`}}, `progress` (true for social), `scenes`.

**Example**

```json
{
  "title": "Brasa — weekend menu",
  "format": "vertical",
  "theme": "sunset",
  "progress": true,
  "brand": { "name": "BRASA", "tagline": "parrilla", "signature": "@brasa" },
  "scenes": [
    { "type": "intro", "label": "this weekend", "text": "Fire, smoke\nand *friends*" },
    { "type": "list", "title": "On the *menu*", "items": [["Smoked ribs", "12 hours, wood-fired"], ["Flan", "with dulce de leche"]] },
    { "type": "outro", "text": "Saturday,\n*we light it up*", "action": "Book a table" }
  ]
}
```

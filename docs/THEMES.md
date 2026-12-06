# Themes

A theme is the look: colours, fonts and the animated backdrop. A **brand** is the identity: name, logo and signature. You can mix any theme with any brand.

## Built-in themes

Run `vmotion themes` to see them in your terminal.

| Name | Backdrop | Fonts |
|---|---|---|
| `vectyo` | beams | Sora + Inter |
| `midnight` | aurora | Space Grotesk + Inter |
| `sunset` | beams | Syne + Inter |
| `neon` | grid | Unbounded + Inter |
| `paper` | aurora (light theme) | Fraunces + Inter |
| `mono` | solid | Inter Tight + Inter |

## Your own theme

Inline, starting from a built-in one:

```json
"theme": { "extends": "midnight", "primary": "#FF3366", "accent": "#FFD1DC", "fontDisplay": "Poppins" }
```

Or in a file next to your video (`"theme": "my-theme.json"`):

```json
{
  "name": "Acme",
  "extends": "midnight",
  "background": "#0B0B12",
  "primary": "#FF3366",
  "accent": "#FFD1DC",
  "brand": { "name": "ACME", "logo": { "horizontal": "acme-logo.svg", "mark": "acme-mark.svg" }, "signature": "acme.com" }
}
```

## Every key

| Key | What it colours or does |
|---|---|
| `background` | The canvas |
| `text` | All body text |
| `primary` | Buttons, bullets, our chat bubbles, the "after" block |
| `onPrimary` | Text on top of `primary` |
| `accent` | Emphasised words (`*word*`), labels, big numbers |
| `muted` | Secondary text |
| `beam1`, `beam2` | The colours of the animated backdrop |
| `surface` | Cards such as the chat window (defaults to a darker background) |
| `screen` | Background of phone and laptop screens |
| `fontDisplay`, `fontBody`, `fontMono` | Any Google Fonts family |
| `displayWeight` | Weight of the titles (400 to 800) |
| `emphasis` | `normal` or `italic` for `*word*` |
| `backdrop` | `beams`, `aurora`, `grid` or `solid` |
| `glow` | Strength of the aurora, from 0 to 1 (lower it on light themes) |
| `grain` | `false` to remove the film grain |
| `bigLetter` | Show the first letter of the brand, huge and faded, behind everything (when there is no logo mark) |
| `googleFonts` | Exact Google Fonts specs, for families with special axes (`["Fraunces:ital,wght@0,400;1,600"]`) |
| `brand` | Default brand for this theme |

## Contrast

Keep body text at 4.5:1 against the background or more, and check `accent` on `background` too. Never put `primary` text on `accent` or the other way round unless you have checked it. A quick checker: [webaim.org/resources/contrastchecker](https://webaim.org/resources/contrastchecker/).

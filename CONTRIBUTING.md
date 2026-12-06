# Contributing

Thanks for wanting to help! Vectyo Motion is small on purpose: one engine file, one stylesheet, a thin Python CLI. Contributions that keep it that way are the easiest to merge.

## Set up

```bash
git clone https://github.com/LucianoDuca/vectyo-motion
cd vectyo-motion
pip install -e ".[dev]"
python -m playwright install chromium
vmotion frames examples/01-trailer     # should write examples/01-trailer/frames.png
```

## Where things live

| Path | What |
|---|---|
| `vectyo_motion/runtime/engine.js` | The engine: scene types, timeline, preview player |
| `vectyo_motion/runtime/engine.css` | All the styles; themes arrive as CSS variables |
| `vectyo_motion/themes/` | Built-in themes |
| `vectyo_motion/build.py` · `render.py` · `sound.py` · `cli.py` | Build the page, render frames, synthesise sound, the CLI |
| `examples/` | One folder per example video |
| `docs/` | The website and playground (GitHub Pages). `docs/vm/` is generated |

## Adding a scene type

1. Add it to `TYPES` in `engine.js` with `dur`, `build` and `animate`. Animate **only** through the shared `tl` timeline (never `setTimeout` or CSS animations), so export stays deterministic.
2. Style it in `engine.css`, including the `.vm-low` (short formats) and `.vm-wide` (landscape) variants.
3. Register it in `vectyo_motion/scenes.py` and `schema/video.schema.json`, and document it in `docs/SCENES.md`, `docs/AI.md` and the skill (`.claude/skills/vectyo-motion/SKILL.md`, copied to `vectyo_motion/skill/`).
4. Use it in an example and check `vmotion frames` in at least the vertical and landscape formats.

## Before opening a pull request

```bash
pytest                                  # 35 tests, a few seconds
python tools/sync_site.py               # refresh docs/vm for the playground
for d in examples/*/; do vmotion frames "$d"; done
```

Look at the contact sheets. Attach one to the pull request if you changed anything visual.

## Code of conduct

Be kind, assume good faith, and help newcomers. This project comes from a community that learns in public.

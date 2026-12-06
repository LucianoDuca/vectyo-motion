"""Render every example to docs/media/ (MP4 with sound + a light GIF for the README).

    python tools/render_gallery.py            # all examples
    python tools/render_gallery.py 01 04      # only the ones whose folder starts with these
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vectyo_motion.build import build  # noqa: E402
from vectyo_motion.render import export, gif  # noqa: E402
from vectyo_motion.sound import generate  # noqa: E402

STYLE = {"01": "energetic", "02": "warm", "03": "calm", "04": "energetic", "05": "warm", "06": "calm", "07": "warm"}
MEDIA = ROOT / "docs" / "media"
MEDIA.mkdir(parents=True, exist_ok=True)

only = sys.argv[1:]
for folder in sorted((ROOT / "examples").iterdir()):
    if not (folder / "video.json").exists() or (only and not any(folder.name.startswith(o) for o in only)):
        continue
    html = build(folder)
    fmt = json.loads((folder / "video.json").read_text(encoding="utf-8")).get("format", "vertical")
    mp4 = MEDIA / f"{folder.name}.mp4"
    # first pass without sound tells us the exact duration; then synthesise music and render for real
    info, errors, _ = export(html, mp4, until=0.1)
    generate(folder, 60, STYLE.get(folder.name[:2], "warm"), bpm=info.get("bpm"), drop=info.get("drop"), end=info.get("end"))
    info, errors, _ = export(html, mp4)
    width = 640 if fmt == "landscape" else 360
    gif(mp4, MEDIA / f"{folder.name}.gif", width=width, fps=12)
    print(f"{folder.name}: {info['duration']:.1f} s", "· errors: " + "; ".join(errors) if errors else "")

"""Copy the runtime, themes and examples into docs/ so the website and playground use the real engine.

    python tools/sync_site.py          # CI runs it with --check to make sure docs/ is up to date
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vectyo_motion.build import LOOKS, THEMES, available_looks, engine_js, font_link, resolve_theme  # noqa: E402

OUT = ROOT / "docs" / "vm"


def files():
    rt = ROOT / "vectyo_motion" / "runtime"
    yield "engine.js", engine_js()
    yield "engine.css", (rt / "engine.css").read_text(encoding="utf-8")
    themes = {}
    for f in sorted(THEMES.glob("*.json")):
        t = resolve_theme(f.stem, ROOT)
        t["_fonts"] = font_link(t)
        themes[f.stem] = t
    yield "themes.json", json.dumps(themes, ensure_ascii=False, indent=1)
    looks = {}
    for name, look in available_looks().items():
        looks[name] = {**look, "css": (LOOKS / f"{name}.css").read_text(encoding="utf-8")}
    yield "looks.json", json.dumps(looks, ensure_ascii=False, indent=1)
    examples = {}
    for d in sorted((ROOT / "examples").iterdir()):
        if (d / "video.json").exists():
            examples[d.name] = json.loads((d / "video.json").read_text(encoding="utf-8"))
    yield "examples.json", json.dumps(examples, ensure_ascii=False, indent=1)


def main():
    check = "--check" in sys.argv
    OUT.mkdir(parents=True, exist_ok=True)
    stale = []
    for name, content in files():
        p = OUT / name
        if check:
            if not p.exists() or p.read_text(encoding="utf-8") != content:
                stale.append(name)
        else:
            p.write_text(content, encoding="utf-8")
    if stale:
        sys.exit("docs/vm is out of date (" + ", ".join(stale) + "). Run: python tools/sync_site.py")
    print("docs/vm is up to date" if check else f"Synced to {OUT}")


if __name__ == "__main__":
    main()

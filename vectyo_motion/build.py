"""Build a self-contained video.html from a video.json script."""
from __future__ import annotations

import base64
import html
import json
import mimetypes
import pathlib
import urllib.parse

PKG = pathlib.Path(__file__).resolve().parent
RUNTIME = PKG / "runtime"
THEMES = PKG / "themes"
GSAP = "https://cdn.jsdelivr.net/npm/gsap@3.13.0/dist/gsap.min.js"
FORMATS = {"vertical": (1080, 1920), "portrait": (1080, 1350), "square": (1080, 1080), "landscape": (1920, 1080)}


class ScriptError(ValueError):
    """The video.json has a problem the user must fix."""


def available_themes() -> dict[str, dict]:
    out = {}
    for f in sorted(THEMES.glob("*.json")):
        out[f.stem] = json.loads(f.read_text(encoding="utf-8"))
    return out


def _data_uri(path: pathlib.Path) -> str:
    mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    if path.suffix.lower() == ".svg":
        mime = "image/svg+xml"
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode()}"


def _inline_logos(logo: dict | None, base: pathlib.Path) -> dict | None:
    if not logo:
        return logo
    out = {}
    for kind, rel in logo.items():
        if not isinstance(rel, str) or rel.startswith(("data:", "http://", "https://")):
            out[kind] = rel
            continue
        p = (base / rel).resolve()
        if not p.exists():
            raise ScriptError(f"Logo not found: {rel} (looked in {base})")
        out[kind] = _data_uri(p)
    return out


def resolve_theme(spec, folder: pathlib.Path) -> dict:
    """A theme can be a built-in name ("midnight"), a path to a .json file, or an object.
    Objects may use "extends" to start from another theme and override a few keys."""
    if spec is None:
        spec = "vectyo"
    if isinstance(spec, str):
        builtin = THEMES / f"{spec}.json"
        custom = (folder / spec).resolve()
        if builtin.exists():
            theme, base = json.loads(builtin.read_text(encoding="utf-8")), THEMES
        elif custom.exists():
            theme, base = json.loads(custom.read_text(encoding="utf-8")), custom.parent
        else:
            raise ScriptError(f'Unknown theme "{spec}". Built-in themes: {", ".join(available_themes())}')
        if "extends" in theme:
            parent = resolve_theme(theme.pop("extends"), base)
            theme = {**parent, **theme}
        if theme.get("brand", {}).get("logo"):
            theme["brand"] = {**theme["brand"], "logo": _inline_logos(theme["brand"]["logo"], base)}
        return theme
    if isinstance(spec, dict):
        spec = dict(spec)
        parent = resolve_theme(spec.pop("extends", "vectyo"), folder)
        if "brand" in spec and spec["brand"].get("logo"):
            spec["brand"] = {**spec["brand"], "logo": _inline_logos(spec["brand"]["logo"], folder)}
        return {**parent, **spec}
    raise ScriptError("\"theme\" must be a name, a path or an object")


def font_link(theme: dict) -> str:
    fams = list(theme.get("googleFonts") or [])
    have = {f.split(":")[0].replace("+", " ") for f in fams}
    for key in ("fontDisplay", "fontBody", "fontMono"):
        name = theme.get(key) or ("JetBrains Mono" if key == "fontMono" else "Inter")
        if name not in have:
            fams.append(f"{name}:wght@400;500;600;700{';800' if key == 'fontDisplay' and name not in ('Space Grotesk',) else ''}")
            have.add(name)
    q = "&".join("family=" + urllib.parse.quote(f, safe=":,;@") for f in fams)
    return f"https://fonts.googleapis.com/css2?{q}&display=block"


def validate(script: dict) -> list[str]:
    """Light checks with friendly messages. Returns warnings; raises ScriptError on fatal problems."""
    from .scenes import SCENES
    warnings = []
    if script.get("format", "vertical") not in FORMATS:
        raise ScriptError(f'Unknown format "{script.get("format")}". Use one of: {", ".join(FORMATS)}')
    scenes = script.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        raise ScriptError('"scenes" must be a non-empty list')
    for i, s in enumerate(scenes, 1):
        t = s.get("type")
        if t not in SCENES:
            raise ScriptError(f'Scene {i}: unknown type "{t}". Valid types: {", ".join(SCENES)}')
        missing = [k for k in SCENES[t]["required"] if k not in s]
        if missing:
            warnings.append(f'Scene {i} ({t}): missing {", ".join(missing)}')
    return warnings


def _embed_videos(script: dict, folder: pathlib.Path, depth: int) -> dict:
    """showcase items with "video": "<folder>" carry that whole video inside, so it plays in the device."""
    scenes = []
    for s in script.get("scenes", []):
        if s.get("type") == "showcase":
            items = []
            for it in s.get("items", []):
                if isinstance(it, dict) and it.get("video"):
                    if depth > 1:
                        raise ScriptError("A video inside a video inside a video is one level too deep")
                    src = find_script((folder / it["video"]).resolve())
                    child = json.loads(src.read_text(encoding="utf-8"))
                    it = {**it, "format": child.get("format", "vertical"), "srcdoc": render_html(child, src.parent, embed=True, _depth=depth + 1)}
                items.append(it)
            s = {**s, "items": items}
        scenes.append(s)
    return {**script, "scenes": scenes}


def render_html(script: dict, folder: pathlib.Path, embed: bool = False, _depth: int = 0) -> str:
    script = dict(script)
    script = _embed_videos(script, folder, _depth)
    script["theme"] = resolve_theme(script.get("theme"), folder)
    if script.get("brand", {}).get("logo"):
        script["brand"] = {**script["brand"], "logo": _inline_logos(script["brand"]["logo"], folder)}
    data = json.dumps(script, ensure_ascii=False, indent=1).replace("</", "<\\/")
    title = html.escape(script.get("title") or folder.name)
    css = (RUNTIME / "engine.css").read_text(encoding="utf-8")
    js = (RUNTIME / "engine.js").read_text(encoding="utf-8")
    return f"""<!doctype html>
<html lang="{html.escape(script.get('lang', 'en'))}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<!-- Built with Vectyo Motion (https://github.com/LucianoDuca/vectyo-motion). Edit video.json, not this file. -->
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="{html.escape(font_link(script['theme']))}" rel="stylesheet">
<style>
{css}
</style>
<script src="{GSAP}"></script>
</head>
<body>
{"<script>window.__vmEmbed = 1; window.__vmPassive = 1;</script>" if embed else ""}
<script type="application/json" id="vm-script">
{data}
</script>
<script>
{js}
</script>
</body>
</html>
"""


def find_script(path) -> pathlib.Path:
    p = pathlib.Path(path).resolve()
    if p.is_dir():
        p = p / "video.json"
    if not p.exists():
        raise ScriptError(f"No video.json found at {path}")
    return p


def build(path) -> pathlib.Path:
    src = find_script(path)
    try:
        script = json.loads(src.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ScriptError(f"{src.name} is not valid JSON: line {e.lineno}, column {e.colno}: {e.msg}") from e
    for w in validate(script):
        print("  warning:", w)
    out = src.with_name("video.html")
    out.write_text(render_html(script, src.parent), encoding="utf-8")
    return out

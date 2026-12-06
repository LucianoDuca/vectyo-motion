"""Build a self-contained video.html from a video.json script."""
from __future__ import annotations

import base64
import html
import json
import mimetypes
import pathlib
import re
import urllib.parse

PKG = pathlib.Path(__file__).resolve().parent
RUNTIME = PKG / "runtime"
THEMES = PKG / "themes"
FORMATS = {"vertical": (1080, 1920), "portrait": (1080, 1350), "square": (1080, 1080), "landscape": (1920, 1080)}


def engine_js() -> str:
    """The animation core and the engine, in one script (no external libraries, works offline)."""
    return (RUNTIME / "anim.js").read_text(encoding="utf-8") + chr(10) + (RUNTIME / "engine.js").read_text(encoding="utf-8")


class ScriptError(ValueError):
    """The video.json has a problem the user must fix."""


LOOKS = pathlib.Path(__file__).resolve().parent / "looks"


def available_looks() -> dict[str, dict]:
    """Looks change the type, texture and shapes of a video while keeping the theme's colours."""
    return json.loads((LOOKS / "looks.json").read_text(encoding="utf-8"))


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


PLUGIN_SCENE = re.compile(r"""\.scene\(\s*['"]([\w-]+)['"]""")
PLUGIN_FX = re.compile(r"""\.fx\(\s*['"]([\w-]+)['"]""")


def _plugins(script: dict, folder: pathlib.Path) -> list[tuple[pathlib.Path, str]]:
    out = []
    for rel in script.get("plugins") or []:
        f = (folder / rel).resolve()
        if not f.exists():
            raise ScriptError(f"Plugin not found: {rel}")
        out.append((f, f.read_text(encoding="utf-8")))
    return out


def validate(script: dict, folder: pathlib.Path | None = None) -> list[str]:
    """Light checks with friendly messages. Returns warnings; raises ScriptError on fatal problems."""
    from .scenes import FX, SCENES
    warnings = []
    extra, extra_fx = {}, []
    if folder is not None:
        for _, code in _plugins(script, folder):
            extra.update({n: {"required": []} for n in PLUGIN_SCENE.findall(code)})
            extra_fx += PLUGIN_FX.findall(code)
    SCENES = {**SCENES, **extra}
    if script.get("format", "vertical") not in FORMATS:
        raise ScriptError(f'Unknown format "{script.get("format")}". Use one of: {", ".join(FORMATS)}')
    scenes = script.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        raise ScriptError('"scenes" must be a non-empty list')
    for i, s in enumerate(scenes, 1):
        t = s.get("type")
        if t not in SCENES:
            raise ScriptError(f'Scene {i}: unknown type "{t}". Valid types: {", ".join(SCENES)}')
        if s.get("fx") and s["fx"] not in FX + extra_fx:
            raise ScriptError(f'Scene {i}: unknown fx "{s["fx"]}". Effects: {", ".join(FX + extra_fx)}')
        missing = [k for k in SCENES[t]["required"] if k not in s]
        if missing:
            warnings.append(f'Scene {i} ({t}): missing {", ".join(missing)}')
    return warnings


def _analysis(path: pathlib.Path) -> dict:
    """Beat and drop analysis of a song, cached next to the video."""
    import hashlib
    from .audio import analyse
    key = hashlib.sha1(f"{path.resolve()}|{path.stat().st_mtime}".encode()).hexdigest()[:12]
    cache = path.parent / ".vm-cache" / f"beats-{path.stem}-{key}.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    res = analyse(path)
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(res), encoding="utf-8")
    return res


def _audio(script: dict, folder: pathlib.Path) -> dict:
    """"music": your own song (its tempo and drop are detected) · "voice": a voice-over · "captions": subtitles."""
    script = dict(script)
    m = script.get("music")
    if m:
        m = {"file": m} if isinstance(m, str) else dict(m)
        f = (folder / m["file"]).resolve()
        if not f.exists():
            raise ScriptError(f"Music not found: {m['file']}")
        a = _analysis(f)
        if script.get("bpm") == "auto":
            script["bpm"] = a["bpm"]
        script["_music"] = {"file": str(f), "analysis": a, "start": m.get("start", "auto"), "volume": m.get("volume", 0.9)}
    elif script.get("bpm") == "auto":
        script["bpm"] = 120
    v = script.get("voice")
    if v:
        v = {"file": v} if isinstance(v, str) else dict(v)
        f = (folder / v["file"]).resolve()
        if not f.exists():
            raise ScriptError(f"Voice not found: {v['file']}")
        script["_voice"] = {"file": str(f), "start": v.get("start", 0), "volume": v.get("volume", 1.0), "duck": v.get("duck", True)}
    c = script.get("captions")
    if isinstance(c, str):
        f = folder / c
        if not f.exists():
            raise ScriptError(f"Captions not found: {c} (make them with: vmotion captions <folder>)")
        script["captions"] = json.loads(f.read_text(encoding="utf-8"))
    return script


CACHE = pathlib.Path.home() / ".cache" / "vectyo-motion"
LOTTIE_URL = "https://cdnjs.cloudflare.com/ajax/libs/lottie-web/5.12.2/lottie.min.js"


def _download(url: str, dest: pathlib.Path) -> pathlib.Path:
    """Fetched once, then reused offline from ~/.cache/vectyo-motion."""
    if not dest.exists():
        import urllib.request
        dest.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(url, headers={"User-Agent": "vectyo-motion"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                data = r.read()
        except Exception as e:
            raise ScriptError(f"Could not download {url} ({e}). It is needed once; after that it works offline.") from e
        dest.write_bytes(data)
    return dest


ICON = re.compile(r"\[\[icon:([\w-]+):([\w-]+)\]\]")


def _icons(script: dict) -> dict:
    """[[icon:mdi:scissors]] anywhere in a text: 200,000+ open icons from Iconify (https://icon-sets.iconify.design)."""
    found = sorted(set(ICON.findall(json.dumps(script, ensure_ascii=False))))
    out = {}
    for prefix, name in found:
        f = _download(f"https://api.iconify.design/{prefix}/{name}.svg", CACHE / "icons" / f"{prefix}--{name}.svg")
        body = f.read_bytes()
        if b"<svg" not in body[:200]:
            f.unlink(missing_ok=True)
            raise ScriptError(f"Icon not found: {prefix}:{name}. Search at https://icon-sets.iconify.design")
        out[f"{prefix}:{name}"] = _data_uri(f)
    return out


def _lotties(script: dict, folder: pathlib.Path) -> tuple[dict, bool]:
    used = False
    scenes = []
    for i, s in enumerate(script.get("scenes", []), 1):
        if s.get("type") == "lottie" and s.get("src"):
            f = folder / s["src"]
            if not f.exists():
                raise ScriptError(f"Scene {i}: Lottie file not found: {s['src']}")
            s = {**s, "_data": json.loads(f.read_text(encoding="utf-8"))}
            used = True
        scenes.append(s)
    return {**script, "scenes": scenes}, used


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
    from .media import MediaError, prepare
    try:
        script = prepare(script, folder)
    except MediaError as e:
        raise ScriptError(str(e)) from e
    script = _audio(script, folder)
    raw_theme = script.get("theme")
    icons = _icons(script)
    if icons:
        script["_icons"] = icons
    script, uses_lottie = _lotties(script, folder)
    extra_js = ""
    if uses_lottie:
        extra_js += _download(LOTTIE_URL, CACHE / "lottie-5.12.2.min.js").read_text(encoding="utf-8") + chr(10)
    for f, code in _plugins(script, folder):
        extra_js += f"/* plugin: {f.name} */" + chr(10) + code + chr(10)
    script["theme"] = resolve_theme(script.get("theme"), folder)
    look_css = ""
    if script.get("look"):
        look = available_looks().get(script["look"])
        if not look:
            raise ScriptError(f'Unknown look "{script["look"]}". Looks: {", ".join(available_looks())}')
        # the look sets type and texture; colours stay the theme's, and anything you set in "theme" wins
        explicit = raw_theme if isinstance(raw_theme, dict) else {}
        script["theme"] = {**script["theme"], **look["theme"], **{k: v for k, v in explicit.items() if k != "extends"}}
        look_css = (LOOKS / f"{script['look']}.css").read_text(encoding="utf-8")
    if script.get("brand", {}).get("logo"):
        script["brand"] = {**script["brand"], "logo": _inline_logos(script["brand"]["logo"], folder)}
    data = json.dumps(script, ensure_ascii=False, indent=1).replace("</", "<\\/")
    title = html.escape(script.get("title") or folder.name)
    css = (RUNTIME / "engine.css").read_text(encoding="utf-8")
    js = engine_js()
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
{look_css}
</style>
</head>
<body>
{"<script>window.__vmEmbed = 1; window.__vmPassive = 1;</script>" if embed else ""}
<script type="application/json" id="vm-script">
{data}
</script>
{f"<script>{chr(10)}{extra_js}</script>" if extra_js else ""}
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
    for w in validate(script, src.parent):
        print("  warning:", w)
    out = src.with_name("video.html")
    out.write_text(render_html(script, src.parent), encoding="utf-8")
    return out

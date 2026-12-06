"""vmotion — the Vectyo Motion command line.

  vmotion new my-video [--theme midnight] [--format landscape]   start a video from a template
  vmotion new my-video --pack barbershop                          start from a ready-made niche video
  vmotion brand https://yourbrand.com my-video                    a theme from your website (logo, colours, fonts)
  vmotion build my-video                                          video.json -> video.html
  vmotion preview my-video                                        open it in the browser (rebuilds on every save)
  vmotion frames my-video [0.5 3 7.2 ...] [--safe]                contact sheet to review (--safe: Reels/TikTok UI zones)
  vmotion sound my-video [--style warm|energetic|calm]            synthesise music and sound effects
  vmotion export my-video [out.mp4] [--gif] [--until 5]           render to MP4 (and GIF)
  vmotion render my-video                                         build + sound + export, all in one
  vmotion batch template/ rows.csv [out/] [--render]              one video per row: {{column}} in video.json is filled in
  vmotion beats song.mp3                                          tempo and drop of your own music
  vmotion captions my-video [voice.mp3] [--language es]           word-timed captions (faster-whisper)
  vmotion voice my-video [--voice ef_dora]                        synthetic voice-over from "say" lines (Kokoro)
  vmotion stock coffee shop [--video]                             free stock photos or clips (Pexels)
  vmotion skill [--project .]                                     install the Claude Code skill
  vmotion themes | looks | packs | scenes                         list what is built in
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import unicodedata
import time
import webbrowser

from . import __version__
from .build import FORMATS, ScriptError, available_themes, build, find_script

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

C = sys.stdout.isatty()
def _c(code, s): return f"\033[{code}m{s}\033[0m" if C else s
def ok(s): print(_c("32", "✓ ") + s)
def info(s): print(_c("36", "› ") + s)
def fail(s): print(_c("31", "✗ ") + s, file=sys.stderr)


def _bar(i, total):
    w = 30
    k = int(w * i / total)
    sys.stdout.write(f"\r  [{'█' * k}{'·' * (w - k)}] {i}/{total} frames")
    sys.stdout.flush()
    if i == total:
        sys.stdout.write("\n")


TEMPLATE = {
    "$schema": "https://raw.githubusercontent.com/LucianoDuca/vectyo-motion/main/schema/video.schema.json",
    "title": "My first Vectyo Motion video",
    "format": "vertical",
    "theme": "vectyo",
    "progress": True,
    "brand": {"name": "Your brand", "tagline": "since 2026", "signature": "yourbrand.com · @yourbrand"},
    "scenes": [
        {"type": "kinetic", "text": "Your videos are *one* JSON away"},
        {"type": "title", "label": "Step one", "text": "Write a\n*script*", "subtitle": "Scenes, text and timing in plain JSON."},
        {"type": "list", "title": "What you *get*", "items": [["16 scene types", "titles, punch words, tickers, stats, chats, code, devices…"], ["6 themes", "or bring your own colours and fonts"], ["MP4 + GIF", "with music and sound effects"]]},
        {"type": "stats", "label": "Rendered at", "items": [["60", "frames per second", "if you ask for it"]]},
        {"type": "outro", "text": "Now make\n*yours*", "action": "vmotion render"},
    ],
}


PACKS = pathlib.Path(__file__).resolve().parent / "packs"


def available_packs() -> dict[str, dict]:
    return {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in sorted(PACKS.glob("*.json"))}


def cmd_new(a):
    folder = pathlib.Path(a.folder)
    if (folder / "video.json").exists():
        fail(f"{folder}/video.json already exists"); return 1
    if a.pack:
        packs = available_packs()
        if a.pack not in packs:
            fail(f'Unknown pack "{a.pack}". Packs: {", ".join(packs)}'); return 2
        script = {k: v for k, v in packs[a.pack].items() if k != "_pack"}
        if a.theme:
            script["theme"] = a.theme
        if a.format:
            script["format"] = a.format
        if a.look:
            script["look"] = a.look
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "video.json").write_text(json.dumps(script, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        ok(f"Created {folder / 'video.json'} from the {a.pack} pack (a sample brand: change the name, texts and colours)")
        info(f"Next: vmotion preview {folder}")
        return 0
    folder.mkdir(parents=True, exist_ok=True)
    theme = a.theme or "vectyo"
    script = dict(TEMPLATE, theme=theme, format=a.format or "vertical")
    if a.look:
        script["look"] = a.look
    if theme != "vectyo":
        script["brand"] = TEMPLATE["brand"]
    else:
        script.pop("brand")
    (folder / "video.json").write_text(json.dumps(script, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    ok(f"Created {folder / 'video.json'}")
    info(f"Next: vmotion preview {folder}")
    return 0


def cmd_build(a):
    out = build(a.video)
    ok(f"Built {out}")
    return 0


def cmd_preview(a):
    from .render import Server
    src = find_script(a.video)
    out = build(src)
    srv = Server(out.parent)
    url = srv.url(out.name)
    ok(f"Preview at {url}  (Ctrl+C to stop)")
    info("Edit video.json and refresh the page: it rebuilds on every save.")
    webbrowser.open(url)
    last = src.stat().st_mtime
    try:
        while True:
            time.sleep(.6)
            m = src.stat().st_mtime
            if m != last:
                last = m
                try:
                    build(src); ok("Rebuilt — refresh the browser")
                except ScriptError as e:
                    fail(str(e))
    except KeyboardInterrupt:
        srv.close()
    return 0


def cmd_frames(a):
    from .render import frames
    out = build(a.video)
    sheet = out.with_name("frames.png")
    meta, errors = frames(out, [float(x) for x in a.times], sheet, a.safe)
    for e in errors:
        fail("page error: " + e)
    ok(f"{meta['duration']} s · contact sheet at {sheet}")
    return 1 if errors else 0


def _meta(html):
    from .render import frames
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        meta, _ = frames(html, [0], pathlib.Path(d) / "probe.png")
    return meta


def _soundtrack(html, style):
    from .sound import generate
    m = _meta(html)
    folder = generate(html.parent, m["duration"], style, bpm=m.get("bpm"), drop=m.get("drop"), end=m.get("end"))
    (folder / ".generated").write_text("music.wav was synthesised by vmotion; delete this file to keep it.", encoding="utf-8")
    return m, folder


def cmd_sound(a):
    out = build(a.video)
    m, folder = _soundtrack(out, a.style)
    ok(f"Soundtrack ({a.style}, {m['duration']:.1f} s) in {folder}")
    return 0


def cmd_export(a):
    from .render import export, gif
    html = build(a.video)
    out = pathlib.Path(a.out).resolve() if a.out else html.with_name("video.mp4")
    info(f"Rendering {html.parent.name} …")
    t0 = time.time()
    meta, errors, audio = export(html, out, a.fps, a.until, _bar)
    for e in errors:
        fail("page error: " + e)
    ok(f"{out}  ({meta['duration']:.1f} s, {'with' if audio else 'no'} audio, {time.time() - t0:.0f} s to render)")
    if a.gif:
        g = out.with_suffix(".gif")
        gif(out, g, a.gif_width)
        ok(f"{g}")
    return 1 if errors else 0


def cmd_render(a):
    html = build(a.video)
    audio = html.parent / "audio"
    script = json.loads(find_script(a.video).read_text(encoding="utf-8"))
    # "music" in the script or your own audio/music.mp3 is kept; a synthesised one is rebuilt so it follows the latest edit
    if script.get("music"):
        pass
    elif not (audio.exists() and any(audio.glob("music.*"))) or (audio / ".generated").exists():
        _soundtrack(html, a.style)
        ok("Soundtrack ready")
    return cmd_export(a)


def _fill(value, row):
    if isinstance(value, str):
        return re.sub(r"\{\{\s*([^}]+?)\s*\}\}", lambda m: row.get(m.group(1), m.group(0)), value)
    if isinstance(value, list):
        return [_fill(v, row) for v in value]
    if isinstance(value, dict):
        return {k: _fill(v, row) for k, v in value.items()}
    return value


def _slug(s):
    s = re.sub(r"[^a-zA-Z0-9]+", "-", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()).strip("-").lower()
    return s or "video"


def cmd_batch(a):
    """One video per row of a CSV: every {{column}} in the template's video.json is replaced by that row's value."""
    import csv
    import shutil
    src = find_script(a.template)
    template = json.loads(src.read_text(encoding="utf-8"))
    rows = list(csv.DictReader(open(a.csv, encoding="utf-8-sig", newline="")))
    if not rows:
        fail(f"{a.csv} has no rows"); return 1
    out = pathlib.Path(a.out or (src.parent.parent / (src.parent.name + "-batch")))
    key = a.name or next(iter(rows[0]))
    skip = {"video.json", "video.html", "video.mp4", "frames.png", ".vm-cache", ".generated"}
    made = []
    for i, row in enumerate(rows, 1):
        folder = out / f"{i:02d}-{_slug(row.get(key, str(i)))}"
        folder.mkdir(parents=True, exist_ok=True)
        for f in src.parent.iterdir():          # media, music and logos come along
            if f.name in skip or f.name.endswith(".mp4"):
                continue
            dest = folder / f.name
            if f.is_dir():
                shutil.copytree(f, dest, dirs_exist_ok=True)
            else:
                shutil.copy2(f, dest)
        script = _fill(template, row)
        (folder / "video.json").write_text(json.dumps(script, indent=2, ensure_ascii=False) + chr(10), encoding="utf-8")
        missing = sorted(set(re.findall(r"\{\{\s*([^}]+?)\s*\}\}", json.dumps(script, ensure_ascii=False))))
        if missing:
            fail(f"{folder.name}: no column for {', '.join(missing)}")
        made.append(folder)
        ok(str(folder))
    if a.render:
        for folder in made:
            info(f"Rendering {folder.name} …")
            cmd_render(argparse.Namespace(video=str(folder), out=None, fps=None, until=None, gif=False, gif_width=480, style=a.style))
    else:
        info(f"{len(made)} videos ready. Render them all with --render, or one by one with vmotion render <folder>.")
    return 0


def cmd_beats(a):
    from .audio import analyse
    r = analyse(pathlib.Path(a.song))
    ok(f"{r['bpm']} BPM · first beat at {r['beat0']} s · drop at {r['drop'] if r['drop'] is not None else 'none found'} · {r['duration']} s")
    info('Use it with  "music": "' + pathlib.Path(a.song).name + '", "bpm": "auto"  and a scene with "drop": true')
    return 0


def cmd_captions(a):
    from .audio import save_words, transcribe
    src = find_script(a.video)
    script = json.loads(src.read_text(encoding="utf-8"))
    v = a.audio or (script.get("voice") if isinstance(script.get("voice"), str) else (script.get("voice") or {}).get("file"))
    if not v:
        fail('Say which audio to transcribe: vmotion captions <folder> voice.mp3  (or set "voice" in video.json)'); return 1
    f = (src.parent / v) if not pathlib.Path(v).is_absolute() else pathlib.Path(v)
    info(f"Transcribing {f.name} …")
    words = transcribe(f, a.language, a.model)
    out = src.parent / "captions.json"
    save_words(words, out)
    ok(f"{len(words)} words in {out}")
    info('Add  "captions": "captions.json"  to video.json (check the spelling first: it is a transcription).')
    return 0


def cmd_voice(a):
    from .audio import save_words, speak
    src = find_script(a.video)
    script = json.loads(src.read_text(encoding="utf-8"))
    lines = script.get("say")
    if not lines:
        fail('Add "say": [[0.5, "First line"], [4, "Second line"]] to video.json first.'); return 1
    out = src.parent / "voice.wav"
    info("Synthesising the voice-over …")
    words = speak(lines, out, a.voice, a.lang, a.speed)
    save_words(words, src.parent / "captions.json")
    ok(f"{out} and captions.json")
    info('Add  "voice": "voice.wav", "captions": "captions.json"  to video.json.')
    return 0


def cmd_stock(a):
    from .media import MediaError, stock
    try:
        files = stock(" ".join(a.query), pathlib.Path(a.into), "video" if a.video else "photo", a.count,
                      "landscape" if a.landscape else "portrait")
    except MediaError as e:
        fail(str(e)); return 1
    for f in files:
        ok(str(f))
    info("Credits in " + str(pathlib.Path(a.into) / "CREDITS.md") + ". Use them as \"media\": \"media/<file>\" on a scene.")
    return 0


def cmd_skill(a):
    """Install the Claude Code skill so you can just ask Claude for a video."""
    src = pathlib.Path(__file__).resolve().parent / "skill" / "SKILL.md"
    base = pathlib.Path(a.project).resolve() / ".claude" if a.project else pathlib.Path.home() / ".claude"
    dest = base / "skills" / "vectyo-motion" / "SKILL.md"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
    ok(f"Claude Code skill installed at {dest}")
    info('Now open Claude Code and ask: "make a 30-second reel about …" or type /vectyo-motion')
    return 0


def cmd_themes(a):
    for name, t in available_themes().items():
        sw = " ".join(_c(f"38;2;{int(t[k][1:3], 16)};{int(t[k][3:5], 16)};{int(t[k][5:7], 16)}", "●") for k in ("background", "primary", "accent", "beam1"))
        print(f"  {sw}  {_c('1', name):<12} {t.get('fontDisplay', ''):<14} {t.get('backdrop', ''):<7} {t.get('description', '')}")
    return 0


def cmd_looks(a):
    from .build import available_looks
    for name, l in available_looks().items():
        print(f"  {_c('1', name):<12} {l['description']}")
    return 0


def cmd_packs(a):
    for name, p in available_packs().items():
        print(f"  {_c('1', name):<13} {p.get('_pack', '')}\n                theme {p['theme'] if isinstance(p['theme'], str) else 'custom'} · look {p.get('look', '-')} · {p.get('bpm', '-')} bpm")
    return 0


def cmd_brand(a):
    from .brand import from_url
    folder = pathlib.Path(a.folder)
    info(f"Reading {a.url} …")
    try:
        r = from_url(a.url, folder, dark=not a.light)
    except Exception as e:
        fail(f"Could not read {a.url}: {e}"); return 1
    t = r["theme"]
    sw = " ".join(_c(f"38;2;{int(t[k][1:3], 16)};{int(t[k][3:5], 16)};{int(t[k][5:7], 16)}", "●") + " " + t[k] for k in ("background", "primary", "accent"))
    ok(f"{folder / 'theme.json'}  ·  {t['name']}")
    print(f"  {sw}")
    print(f"  fonts: {t.get('fontDisplay', 'theme default')} / {t.get('fontBody', 'theme default')}   logo: {r['logo'] or 'none found'}")
    info('Use it with  "theme": "theme.json"  — and check the colours and logo before you publish.')
    return 0


def cmd_scenes(a):
    from .scenes import SCENES
    for k, v in SCENES.items():
        print(f"  {_c('1', k):<10} {v['use']}\n             {_c('2', v['fields'])}")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="vmotion", description="Vectyo Motion: JSON in, motion graphics out.",
                                formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    p.add_argument("--version", action="version", version=f"vectyo-motion {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)
    from .build import available_looks
    s = sub.add_parser("new", help="start a video from a template or a niche pack")
    s.add_argument("folder"); s.add_argument("--theme", choices=list(available_themes()))
    s.add_argument("--format", choices=list(FORMATS)); s.add_argument("--pack", help="barbershop, restaurant, gym… (vmotion packs)")
    s.add_argument("--look", choices=list(available_looks())); s.set_defaults(fn=cmd_new)
    s = sub.add_parser("brand", help="a theme from your website"); s.add_argument("url"); s.add_argument("folder", nargs="?", default=".")
    s.add_argument("--light", action="store_true", help="light background instead of dark"); s.set_defaults(fn=cmd_brand)
    for name, fn, h in (("build", cmd_build, "video.json -> video.html"), ("preview", cmd_preview, "open in the browser")):
        s = sub.add_parser(name, help=h); s.add_argument("video"); s.set_defaults(fn=fn)
    s = sub.add_parser("frames", help="contact sheet to review"); s.add_argument("video"); s.add_argument("times", nargs="*")
    s.add_argument("--safe", action="store_true", help="shade where Instagram/TikTok draw their buttons"); s.set_defaults(fn=cmd_frames)
    s = sub.add_parser("stock", help="download free stock photos or clips from Pexels (needs PEXELS_API_KEY)")
    s.add_argument("query", nargs="+"); s.add_argument("--into", default="media"); s.add_argument("--video", action="store_true")
    s.add_argument("--count", type=int, default=3); s.add_argument("--landscape", action="store_true"); s.set_defaults(fn=cmd_stock)
    s = sub.add_parser("sound", help="synthesise music and effects"); s.add_argument("video")
    s.add_argument("--style", default="warm", choices=["warm", "energetic", "calm"]); s.set_defaults(fn=cmd_sound)
    for name, fn, h in (("export", cmd_export, "render to MP4"), ("render", cmd_render, "build + sound + export")):
        s = sub.add_parser(name, help=h); s.add_argument("video"); s.add_argument("out", nargs="?")
        s.add_argument("--fps", type=int); s.add_argument("--until", type=float, help="only the first N seconds")
        s.add_argument("--gif", action="store_true", help="also write a GIF"); s.add_argument("--gif-width", type=int, default=480)
        s.add_argument("--style", default="warm", choices=["warm", "energetic", "calm"]); s.set_defaults(fn=fn)
    s = sub.add_parser("batch", help="one video per row of a CSV"); s.add_argument("template"); s.add_argument("csv"); s.add_argument("out", nargs="?")
    s.add_argument("--name", help="column used to name the folders (default: the first)"); s.add_argument("--render", action="store_true")
    s.add_argument("--style", default="warm", choices=["warm", "energetic", "calm"]); s.set_defaults(fn=cmd_batch)
    s = sub.add_parser("beats", help="tempo and drop of a song"); s.add_argument("song"); s.set_defaults(fn=cmd_beats)
    s = sub.add_parser("captions", help="word-timed captions from a voice (faster-whisper)"); s.add_argument("video")
    s.add_argument("audio", nargs="?"); s.add_argument("--language"); s.add_argument("--model", default="base"); s.set_defaults(fn=cmd_captions)
    s = sub.add_parser("voice", help="synthetic voice-over from the \"say\" lines (Kokoro)"); s.add_argument("video")
    s.add_argument("--voice", default="ef_dora"); s.add_argument("--lang", default="e"); s.add_argument("--speed", type=float, default=1.0)
    s.set_defaults(fn=cmd_voice)
    s = sub.add_parser("skill", help="install the Claude Code skill"); s.add_argument("--project", help="install into this project instead of ~/.claude")
    s.set_defaults(fn=cmd_skill)
    sub.add_parser("themes", help="list built-in themes").set_defaults(fn=cmd_themes)
    sub.add_parser("scenes", help="list scene types").set_defaults(fn=cmd_scenes)
    sub.add_parser("looks", help="list looks").set_defaults(fn=cmd_looks)
    sub.add_parser("packs", help="list niche packs").set_defaults(fn=cmd_packs)
    a = p.parse_args(argv)
    try:
        return a.fn(a)
    except ScriptError as e:
        fail(str(e)); return 2


if __name__ == "__main__":
    sys.exit(main())

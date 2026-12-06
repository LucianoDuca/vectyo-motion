"""vmotion — the Vectyo Motion command line.

  vmotion new my-video [--theme midnight] [--format landscape]   start a video from a template
  vmotion build my-video                                          video.json -> video.html
  vmotion preview my-video                                        open it in the browser (rebuilds on every save)
  vmotion frames my-video [0.5 3 7.2 ...]                         contact sheet to review before exporting
  vmotion sound my-video [--style warm|energetic|calm]            synthesise music and sound effects
  vmotion export my-video [out.mp4] [--gif] [--until 5]           render to MP4 (and GIF)
  vmotion render my-video                                         build + sound + export, all in one
  vmotion skill [--project .]                                     install the Claude Code skill
  vmotion themes | scenes                                         list built-in themes and scene types
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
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


def cmd_new(a):
    folder = pathlib.Path(a.folder)
    if (folder / "video.json").exists():
        fail(f"{folder}/video.json already exists"); return 1
    folder.mkdir(parents=True, exist_ok=True)
    script = dict(TEMPLATE, theme=a.theme, format=a.format)
    if a.theme != "vectyo":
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
    meta, errors = frames(out, [float(x) for x in a.times], sheet)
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
    # your own music (audio/music.mp3…) is kept; a synthesised one is rebuilt so it follows the latest edit
    if not (audio.exists() and any(audio.glob("music.*"))) or (audio / ".generated").exists():
        _soundtrack(html, a.style)
        ok("Soundtrack ready")
    return cmd_export(a)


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
    s = sub.add_parser("new", help="start a video from a template")
    s.add_argument("folder"); s.add_argument("--theme", default="vectyo", choices=list(available_themes()))
    s.add_argument("--format", default="vertical", choices=list(FORMATS)); s.set_defaults(fn=cmd_new)
    for name, fn, h in (("build", cmd_build, "video.json -> video.html"), ("preview", cmd_preview, "open in the browser")):
        s = sub.add_parser(name, help=h); s.add_argument("video"); s.set_defaults(fn=fn)
    s = sub.add_parser("frames", help="contact sheet to review"); s.add_argument("video"); s.add_argument("times", nargs="*"); s.set_defaults(fn=cmd_frames)
    s = sub.add_parser("sound", help="synthesise music and effects"); s.add_argument("video")
    s.add_argument("--style", default="warm", choices=["warm", "energetic", "calm"]); s.set_defaults(fn=cmd_sound)
    for name, fn, h in (("export", cmd_export, "render to MP4"), ("render", cmd_render, "build + sound + export")):
        s = sub.add_parser(name, help=h); s.add_argument("video"); s.add_argument("out", nargs="?")
        s.add_argument("--fps", type=int); s.add_argument("--until", type=float, help="only the first N seconds")
        s.add_argument("--gif", action="store_true", help="also write a GIF"); s.add_argument("--gif-width", type=int, default=480)
        s.add_argument("--style", default="warm", choices=["warm", "energetic", "calm"]); s.set_defaults(fn=fn)
    s = sub.add_parser("skill", help="install the Claude Code skill"); s.add_argument("--project", help="install into this project instead of ~/.claude")
    s.set_defaults(fn=cmd_skill)
    sub.add_parser("themes", help="list built-in themes").set_defaults(fn=cmd_themes)
    sub.add_parser("scenes", help="list scene types").set_defaults(fn=cmd_scenes)
    a = p.parse_args(argv)
    try:
        return a.fn(a)
    except ScriptError as e:
        fail(str(e)); return 2


if __name__ == "__main__":
    sys.exit(main())

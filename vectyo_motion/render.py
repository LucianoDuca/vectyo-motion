"""Headless rendering: frame sheets, MP4 and GIF export (Playwright + ffmpeg)."""
from __future__ import annotations

import asyncio
import http.server
import io
import pathlib
import shutil
import socketserver
import subprocess
import threading

AUDIO_EXT = (".wav", ".mp3", ".m4a", ".aac", ".ogg")


def ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
    except ImportError as e:
        raise SystemExit("ffmpeg not found. Install it, or run: pip install imageio-ffmpeg") from e
    return imageio_ffmpeg.get_ffmpeg_exe()


class Server:
    """Serves the video folder on a random localhost port (so relative images load)."""

    def __init__(self, folder: pathlib.Path):
        folder = str(folder)

        class Handler(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *a, **k):
                super().__init__(*a, directory=folder, **k)

            def log_message(self, *a):
                pass

        self.srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def url(self, name: str, query: str = "") -> str:
        return f"http://127.0.0.1:{self.srv.server_address[1]}/{name}{query}"

    def close(self):
        self.srv.shutdown()


async def _browser(p):
    try:
        return await p.chromium.launch(channel="chrome")
    except Exception:
        return await p.chromium.launch()


async def _open(html: pathlib.Path, errors: list):
    from playwright.async_api import async_playwright
    pw = await async_playwright().start()
    nav = await _browser(pw)
    page = await nav.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: m.type == "error" and "Failed to load resource" not in m.text and errors.append(m.text))
    page.on("response", lambda r: r.status >= 400 and "favicon" not in r.url and errors.append(f"{r.status} {r.url}"))
    srv = Server(html.parent)
    await page.goto(srv.url(html.name, "?export=1"))
    await page.wait_for_function("window.vmReady === true", timeout=90000)
    info = await page.evaluate("window.VM")
    await page.set_viewport_size({"width": info["width"], "height": info["height"]})
    return pw, nav, page, srv, info


GRADES = {
    "warm": "colorbalance=rs=.06:gs=.02:bs=-.06:rm=.04:bm=-.04,eq=saturation=1.08",
    "cool": "colorbalance=rs=-.05:bs=.07:rm=-.02:bm=.04,eq=saturation=1.02",
    "film": "eq=contrast=1.06:saturation=.9,colorbalance=rs=.03:bs=-.03:rh=.03:bh=-.04,noise=alls=7:allf=t,vignette=PI/5",
    "vivid": "eq=saturation=1.28:contrast=1.05",
    "bw": "hue=s=0,eq=contrast=1.1",
    "matte": "curves=all='0/0.06 1/0.95',eq=saturation=.9",
}


def grade_filter(grade, folder: pathlib.Path):
    """ffmpeg filter for a "grade": a preset name or your own .cube LUT."""
    if not grade:
        return None
    if grade in GRADES:
        return GRADES[grade]
    lut = (folder / grade).resolve()
    if lut.suffix.lower() == ".cube" and lut.exists():
        path = lut.as_posix().replace(":", "\\:").replace("'", "")
        return f"lut3d=file='{path}'"
    raise ValueError(f"Unknown grade {grade!r}: use one of {', '.join(GRADES)} or a .cube file")


# where Instagram, TikTok and Shorts draw their own buttons and captions over a vertical video
SAFE = {"top": 250, "bottom": 440, "right": 140, "right_from": 900}


def _safe_overlay(im):
    from PIL import Image, ImageDraw
    w, h = im.size
    if h <= w:
        return im
    k = h / 1920
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    red = (255, 40, 60, 90)
    d.rectangle([0, 0, w, SAFE["top"] * k], fill=red)
    d.rectangle([0, h - SAFE["bottom"] * k, w, h], fill=red)
    d.rectangle([w - SAFE["right"] * k, SAFE["right_from"] * k, w, h - SAFE["bottom"] * k], fill=red)
    return Image.alpha_composite(im.convert("RGBA"), ov)


async def _frames(html, times, out, safe=False):
    from PIL import Image, ImageDraw
    errors: list = []
    pw, nav, page, srv, info = await _open(html, errors)
    if not times:
        times = [round(s["start"] + s["dur"] - .75, 2) for s in info["scenes"]]
    shots = []
    for t in times:
        await page.evaluate("t => window.vmSeek(t)", t)
        await page.evaluate("window.vmSettle && window.vmSettle()")
        im = Image.open(io.BytesIO(await page.screenshot(type="png")))
        shots.append((t, _safe_overlay(im) if safe else im))
    await nav.close(); await pw.stop(); srv.close()
    w = 300 if info["width"] <= info["height"] else 480
    h = round(w * info["height"] / info["width"])
    cols = min(6 if w == 300 else 4, len(shots))
    rows = (len(shots) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * (h + 30)), "#111014")
    d = ImageDraw.Draw(sheet)
    for i, (t, im) in enumerate(shots):
        x, y = (i % cols) * w, (i // cols) * (h + 30)
        sheet.paste(im.convert("RGB").resize((w, h)), (x, y + 30))
        d.text((x + 8, y + 8), f"{t:.2f} s", fill="#ffffff")
    sheet.save(out)
    return info, errors


def frames(html: pathlib.Path, times: list[float], out: pathlib.Path, safe: bool = False):
    return asyncio.run(_frames(html, times, out, safe))


def _find(folder: pathlib.Path, name: str):
    for ext in AUDIO_EXT:
        f = folder / (name + ext)
        if f.exists():
            return f
    return None


def _mix(ff, silent, out, audio_dir, info):
    dur = info["duration"]
    inputs, filters, labels = [], [], []
    ext = info.get("music")
    music = pathlib.Path(ext["file"]) if ext else (_find(audio_dir, "music") if audio_dir.exists() else None)
    if music:
        start = 0.0
        if ext:
            from .audio import music_start
            start = float(ext["start"]) if ext.get("start") not in (None, "auto") else music_start(ext["analysis"], info.get("drop"))
        vol = ext.get("volume", 0.9) if ext else 0.9
        inputs += ["-ss", f"{start:.3f}", "-i", str(music)]
        n = len([x for x in inputs if x == "-i"])
        filters.append(f"[{n}:a]atrim=0:{dur},asetpts=N/SR/TB,afade=t=in:st=0:d=0.3,afade=t=out:st={max(0, dur - 1.6)}:d=1.6,volume={vol}[m0]")
    voice = info.get("voice")
    if voice:
        inputs += ["-i", voice["file"]]
        n = len([x for x in inputs if x == "-i"])
        ms = int(float(voice.get("start", 0)) * 1000)
        filters.append(f"[{n}:a]adelay={ms}|{ms},volume={voice.get('volume', 1.0)},apad=whole_dur={dur},atrim=0:{dur},asplit=2[v1][v2]")
        labels.append("[v2]")
        if music:
            if voice.get("duck", True):
                filters.append("[m0][v1]sidechaincompress=threshold=0.02:ratio=10:attack=20:release=400[m]")
            else:
                filters.append("[v1]anullsink;[m0]anull[m]")
            labels.append("[m]")
        else:
            filters.append("[v1]anullsink")
    elif music:
        filters.append("[m0]anull[m]")
        labels.append("[m]")
    for i, c in enumerate(info.get("cues", [])):
        f = _find(audio_dir, c["type"]) if audio_dir.exists() else None
        if not f or c["t"] >= dur:
            continue
        inputs += ["-i", str(f)]
        n = len([x for x in inputs if x == "-i"])
        ms = int(c["t"] * 1000)
        filters.append(f"[{n}:a]adelay={ms}|{ms},volume={c.get('vol', 0.6) * (0.6 if voice else 1)}[c{i}]")
        labels.append(f"[c{i}]")
    if not labels:
        shutil.move(silent, out)
        return False
    filters.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0,alimiter=limit=0.95[a]")
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", str(silent), *inputs, "-filter_complex", ";".join(filters),
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", str(dur),
                    "-movflags", "+faststart", str(out)], check=True)
    pathlib.Path(silent).unlink(missing_ok=True)
    return True


async def _export(html, out, fps, until, progress):
    errors: list = []
    pw, nav, page, srv, info = await _open(html, errors)
    fps = fps or info["fps"]
    dur = min(info["duration"], until or info["duration"])
    total = round(dur * fps)
    ff = ffmpeg()
    silent = out.with_name(out.stem + ".silent.mp4")
    vf = grade_filter(info.get("grade"), html.parent)
    proc = subprocess.Popen([ff, "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps), "-i", "-",
                             *(["-vf", vf] if vf else []), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-preset", "medium", "-r", str(fps),
                             "-movflags", "+faststart", str(silent)], stdin=subprocess.PIPE)
    for i in range(total):
        await page.evaluate("t => window.vmSeek(t)", i / fps)
        await page.evaluate("window.vmSettle && window.vmSettle()")
        proc.stdin.write(await page.screenshot(type="jpeg", quality=95))
        if progress:
            progress(i + 1, total)
    proc.stdin.close(); proc.wait()
    await nav.close(); await pw.stop(); srv.close()
    info["duration"] = dur
    has_audio = _mix(ff, silent, out, html.parent / "audio", info)
    return info, errors, has_audio


def export(html: pathlib.Path, out: pathlib.Path, fps=None, until=None, progress=None):
    return asyncio.run(_export(html, out, fps, until, progress))


def gif(mp4: pathlib.Path, out: pathlib.Path, width=480, fps=15):
    ff = ffmpeg()
    vf = f"fps={fps},scale={width}:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=160:stats_mode=diff[p];[b][p]paletteuse=dither=sierra2_4a:diff_mode=rectangle"
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", str(mp4), "-vf", vf, "-loop", "0", str(out)], check=True)

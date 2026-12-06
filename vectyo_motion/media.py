"""Photos and video for scenes: frame extraction (so video is exact frame by frame) and stock search."""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import subprocess
import urllib.parse
import urllib.request

FORMATS = {"vertical": (1080, 1920), "portrait": (1080, 1350), "square": (1080, 1080), "landscape": (1920, 1080)}


class MediaError(ValueError):
    pass


def extract_frames(video: pathlib.Path, folder: pathlib.Path, size: tuple[int, int], fps: int,
                   start: float = 0.0, seconds: float = 12.0) -> dict:
    """Turns a clip into numbered JPEGs that fill the frame (cached in <folder>/.vm-cache)."""
    from .render import ffmpeg
    if not video.exists():
        raise MediaError(f"Video not found: {video}")
    w, h = size
    key = hashlib.sha1(f"{video.resolve()}|{video.stat().st_mtime}|{start}|{seconds}|{w}x{h}|{fps}".encode()).hexdigest()[:12]
    out = folder / ".vm-cache" / f"{video.stem}-{key}"
    if not out.exists() or not any(out.glob("*.jpg")):
        out.mkdir(parents=True, exist_ok=True)
        vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={fps}"
        subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-ss", str(start), "-t", str(seconds), "-i", str(video),
                        "-vf", vf, "-q:v", "3", str(out / "%05d.jpg")], check=True)
    count = len(list(out.glob("*.jpg")))
    if not count:
        raise MediaError(f"Could not read any frame from {video.name}")
    return {"dir": out.relative_to(folder).as_posix(), "count": count, "fps": fps}


def prepare(script: dict, folder: pathlib.Path) -> dict:
    """Resolves "media" on every scene: checks images exist and turns videos into frame sequences."""
    size = FORMATS.get(script.get("format", "vertical"), FORMATS["vertical"])
    fps = int(script.get("fps") or 30)
    scenes = []
    for i, s in enumerate(script.get("scenes", []), 1):
        m = s.get("media")
        if isinstance(m, str):
            m = {"video": m} if m.lower().endswith((".mp4", ".mov", ".webm", ".m4v")) else {"image": m}
        if isinstance(m, dict):
            m = dict(m)
            if m.get("video"):
                m["frames"] = extract_frames((folder / m["video"]), folder, size, fps, float(m.get("from", 0)), float(m.get("seconds", 12)))
            elif m.get("image") and not m["image"].startswith(("http://", "https://", "data:")) and not (folder / m["image"]).exists():
                raise MediaError(f"Scene {i}: image not found: {m['image']}")
            s = {**s, "media": m}
        scenes.append(s)
    return {**script, "scenes": scenes}


# ---------- stock photos and clips (Pexels) ----------
def stock(query: str, into: pathlib.Path, kind: str = "photo", count: int = 3, orientation: str = "portrait") -> list[pathlib.Path]:
    """Downloads free stock from Pexels (https://www.pexels.com/api/). Needs PEXELS_API_KEY."""
    key = os.environ.get("PEXELS_API_KEY")
    if not key:
        raise MediaError("Set PEXELS_API_KEY (free at https://www.pexels.com/api/) to search stock photos and clips.")
    base = "https://api.pexels.com/videos/search" if kind == "video" else "https://api.pexels.com/v1/search"
    url = base + "?" + urllib.parse.urlencode({"query": query, "per_page": count, "orientation": orientation})
    req = urllib.request.Request(url, headers={"Authorization": key, "User-Agent": "vectyo-motion"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    into.mkdir(parents=True, exist_ok=True)
    saved, credits = [], []
    for item in (data.get("videos") if kind == "video" else data.get("photos")) or []:
        if kind == "video":
            files = sorted((f for f in item.get("video_files", []) if f.get("file_type") == "video/mp4"),
                           key=lambda f: abs((f.get("height") or 0) - 1920))
            if not files:
                continue
            src, ext, who = files[0]["link"], ".mp4", item.get("user", {}).get("name", "")
        else:
            src, ext, who = item["src"].get("large2x") or item["src"]["original"], ".jpg", item.get("photographer", "")
        name = f"{'clip' if kind == 'video' else 'photo'}-{item['id']}{ext}"
        dest = into / name
        dl = urllib.request.Request(src, headers={"User-Agent": "vectyo-motion"})
        with urllib.request.urlopen(dl, timeout=120) as r, open(dest, "wb") as f:
            f.write(r.read())
        saved.append(dest)
        credits.append(f"- {name}: {who} on Pexels ({item.get('url', '')})")
    if credits:
        with open(into / "CREDITS.md", "a", encoding="utf-8") as f:
            f.write("\n".join(credits) + "\n")
    return saved

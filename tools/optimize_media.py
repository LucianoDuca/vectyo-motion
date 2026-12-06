"""Shrink docs/media for the web: lighter MP4s for the website and short GIF previews for the README.

    python tools/optimize_media.py
"""
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from vectyo_motion.render import ffmpeg  # noqa: E402

MEDIA = ROOT / "docs" / "media"
# GIF preview: (seconds from the start, width)
GIFS = {"01-trailer": (19, 300), "02-coffee-shop": (12, 300), "03-saas-launch": (11, 560),
        "04-dev-tool": (12, 300), "05-restaurant": (10, 240), "06-manifesto": (9, 240)}
ff = ffmpeg()
for mp4 in sorted(MEDIA.glob("*.mp4")):
    if mp4.stem.endswith(".silent"):
        mp4.unlink(); continue
    tmp = mp4.with_suffix(".web.mp4")
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", str(mp4), "-c:v", "libx264", "-crf", "27", "-preset", "slow",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(tmp)], check=True)
    tmp.replace(mp4)
    secs, width = GIFS.get(mp4.stem, (10, 300))
    vf = (f"fps=12,scale={width}:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128:stats_mode=diff[p];"
          "[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle")
    subprocess.run([ff, "-y", "-loglevel", "error", "-t", str(secs), "-i", str(mp4), "-vf", vf, "-loop", "0",
                    str(mp4.with_suffix(".gif"))], check=True)
    print(f"{mp4.name}: {mp4.stat().st_size / 1e6:.1f} MB · gif {mp4.with_suffix('.gif').stat().st_size / 1e6:.1f} MB")

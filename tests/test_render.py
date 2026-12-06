"""Rendering tests: need Playwright's Chromium (`python -m playwright install chromium`)."""
import asyncio
import io
import json
import pathlib

import pytest

pytest.importorskip("playwright")

from vectyo_motion.build import build  # noqa: E402
from vectyo_motion.render import _open  # noqa: E402

SCRIPT = {
    "format": "square",
    "theme": "neon",
    "brand": {"name": "TEST"},
    "scenes": [
        {"type": "kinetic", "text": "Hello *world*"},
        {"type": "stats", "items": [["1,250", "things"]]},
        {"type": "code", "code": "x = 1.5 # ok"},
        {"type": "outro", "action": "Go"},
    ],
}


@pytest.fixture(scope="module")
def html(tmp_path_factory):
    d = tmp_path_factory.mktemp("video")
    (d / "video.json").write_text(json.dumps(SCRIPT), encoding="utf-8")
    return build(d)


def max_diff(a, b):
    """Largest per-channel difference between two PNGs (GPU rasterising can wobble by a level or two)."""
    from PIL import Image, ImageChops
    d = ImageChops.difference(Image.open(io.BytesIO(a)).convert("RGB"), Image.open(io.BytesIO(b)).convert("RGB"))
    return max(hi for _, hi in d.getextrema())


def run(coro):
    return asyncio.run(coro)


def test_seeking_is_deterministic(html):
    """The same second must always produce the same frame: that is what makes export reliable."""
    async def go():
        errors = []
        pw, nav, page, srv, info = await _open(html, errors)
        shots = []
        for t in (2.0, 7.3, 2.0, 7.3):
            await page.evaluate("t => window.vmSeek(t)", t)
            shots.append(await page.screenshot(type="png"))
        await nav.close(); await pw.stop(); srv.close()
        return info, errors, shots
    info, errors, shots = run(go())
    assert not errors, errors
    assert max_diff(shots[0], shots[2]) <= 3 and max_diff(shots[1], shots[3]) <= 3
    assert max_diff(shots[0], shots[1]) > 50


def test_metadata(html):
    async def go():
        errors = []
        pw, nav, page, srv, info = await _open(html, errors)
        await page.evaluate("t => window.vmSeek(t)", info["scenes"][1]["start"] + 1.6)
        counted = await page.evaluate("document.querySelector('.vm-stat .k').textContent")
        await nav.close(); await pw.stop(); srv.close()
        return info, counted
    info, counted = run(go())
    assert (info["width"], info["height"]) == (1080, 1080)
    assert [s["type"] for s in info["scenes"]] == ["kinetic", "stats", "code", "outro"]
    assert {c["type"] for c in info["cues"]} >= {"whoosh", "pop", "click"}
    assert counted == "1,250", "the counter should land on the exact value, with its thousands separator"

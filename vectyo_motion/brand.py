"""A theme from a website: name, logo, colours and Google fonts, read from the page itself.

    vmotion brand https://example.com my-video      -> my-video/theme.json + my-video/brand/logo.*

Best effort and offline-friendly: everything it finds is written to theme.json, where you can fix it by hand.
"""
from __future__ import annotations

import colorsys
import io
import json
import pathlib
import re
import urllib.parse
import urllib.request
from html.parser import HTMLParser

UA = {"User-Agent": "Mozilla/5.0 (vectyo-motion brand reader)"}


class _Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta, self.links, self.imgs, self.title, self._in_title, self.styles, self._in_style = {}, [], [], "", False, [], False

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "meta":
            key = (a.get("property") or a.get("name") or "").lower()
            if key:
                self.meta[key] = a.get("content", "")
        elif tag == "link":
            self.links.append(a)
        elif tag == "img":
            self.imgs.append(a)
        elif tag == "title":
            self._in_title = True
        elif tag == "style":
            self._in_style = True

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        elif tag == "style":
            self._in_style = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if self._in_style:
            self.styles.append(data)


def read_page(html: str, base: str) -> dict:
    """What a page says about its brand: name, theme colour, logo candidates and Google fonts."""
    p = _Page()
    p.feed(html)
    name = p.meta.get("og:site_name") or re.split(r"\s[|\-–—·:]\s", p.title.strip())[0].strip()
    logos = []
    for img in p.imgs:
        hint = " ".join([img.get("src", ""), img.get("alt", ""), img.get("class", ""), img.get("id", "")]).lower()
        if "logo" in hint and img.get("src"):
            logos.append(urllib.parse.urljoin(base, img["src"]))
    for ln in p.links:
        rel = ln.get("rel", "").lower()
        if ("apple-touch-icon" in rel or "icon" in rel) and ln.get("href"):
            logos.append(urllib.parse.urljoin(base, ln["href"]))
    fonts = []
    for ln in p.links:
        href = ln.get("href", "")
        if "fonts.googleapis.com" in href:
            for fam in re.findall(r"family=([^&:]+)", urllib.parse.unquote(href)):
                f = fam.replace("+", " ").strip()
                if f and f not in fonts:
                    fonts.append(f)
    css = "\n".join(p.styles)
    for fam in re.findall(r"font-family\s*:\s*['\"]?([A-Za-z0-9 ]+)['\"]?", css):
        f = fam.strip()
        if f and f.lower() not in ("inherit", "sans serif", "serif", "monospace", "system ui", "arial", "helvetica") and f not in fonts:
            fonts.append(f)
    colours = [c for c in [p.meta.get("theme-color"), p.meta.get("msapplication-tilecolor")] if c and re.fullmatch(r"#[0-9a-fA-F]{6}|#[0-9a-fA-F]{3}", c)]
    colours += [c for c in re.findall(r"#[0-9a-fA-F]{6}\b", css)]
    return {"name": name, "logos": logos, "fonts": fonts, "colours": colours,
            "description": p.meta.get("og:description") or p.meta.get("description", "")}


# ---------- colour ----------
def _hex(rgb):
    return "#%02X%02X%02X" % tuple(int(max(0, min(255, round(c)))) for c in rgb)


def _rgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _lum(rgb):
    def ch(c):
        c /= 255
        return c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in rgb)
    return .2126 * r + .7152 * g + .0722 * b


def contrast(a, b):
    la, lb = _lum(_rgb(a)), _lum(_rgb(b))
    return (max(la, lb) + .05) / (min(la, lb) + .05)


def palette_from_image(data: bytes, count: int = 5) -> list[str]:
    """The brand colours in a logo or picture: most used first, ignoring near-white, near-black and greys."""
    from PIL import Image
    im = Image.open(io.BytesIO(data)).convert("RGBA")
    im.thumbnail((160, 160))
    px = [(r, g, b) for r, g, b, a in im.getdata() if a > 200]
    if not px:
        return []
    flat = Image.new("RGB", (len(px), 1))
    flat.putdata(px)
    q = flat.quantize(colors=12, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()
    out = []
    for n, idx in sorted(q.getcolors(), reverse=True):
        rgb = tuple(pal[idx * 3: idx * 3 + 3])
        h, l, s = colorsys.rgb_to_hls(*(c / 255 for c in rgb))
        if s < .18 or l < .08 or l > .94:
            continue
        hx = _hex(rgb)
        if all(contrast(hx, o) > 1.25 for o in out):
            out.append(hx)
    return out[:count]


def _mix(a, b, t):
    ra, rb = _rgb(a), _rgb(b)
    return _hex(tuple(x + (y - x) * t for x, y in zip(ra, rb)))


def theme_from(colours: list[str], fonts: list[str], dark: bool = True) -> dict:
    """A full theme from a couple of brand colours: the most saturated leads, the background is a deep tint of it."""
    cols = [c.upper() if len(c) == 7 else _hex(_rgb(c)) for c in colours if c]
    hls = lambda c: colorsys.rgb_to_hls(*(x / 255 for x in _rgb(c)))
    cols = list(dict.fromkeys(c for c in cols if hls(c)[2] > .15 and .08 < hls(c)[1] < .95))
    if not cols:
        cols = ["#3D7BFF"]
    primary = max(cols[:3], key=lambda c: hls(c)[2])
    others = [c for c in cols if c != primary]
    bg = _mix(primary, "#07070A", .86) if dark else _mix(primary, "#FFFFFF", .94)
    text = "#FFFFFF" if dark else "#141217"
    accent = next((c for c in others if contrast(c, bg) >= 4.5), None) or (_mix(primary, "#FFFFFF", .55) if dark else _mix(primary, "#000000", .35))
    on_primary = "#FFFFFF" if contrast(primary, "#FFFFFF") >= contrast(primary, "#111111") else "#111111"
    t = {"extends": "midnight" if dark else "paper", "background": bg, "text": text, "primary": primary, "onPrimary": on_primary,
         "accent": accent, "beam1": primary, "beam2": others[0] if others else accent,
         "muted": _mix(text, bg, .4), "screen": _mix(bg, "#000000" if dark else "#FFFFFF", .3)}
    if fonts:
        t["fontDisplay"] = fonts[0]
        t["fontBody"] = fonts[1] if len(fonts) > 1 else "Inter"
    return t


def _get(url: str, limit: int = 4_000_000) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
        return r.read(limit)


def from_url(url: str, folder: pathlib.Path, dark: bool = True) -> dict:
    """Reads a website and writes <folder>/theme.json (and the logo it found into <folder>/brand/)."""
    if not re.match(r"https?://", url):
        url = "https://" + url
    page = read_page(_get(url).decode("utf-8", "replace"), url)
    folder.mkdir(parents=True, exist_ok=True)
    logo_file, colours = None, list(page["colours"])
    for src in page["logos"]:
        try:
            data = _get(src)
        except Exception:
            continue
        ext = pathlib.Path(urllib.parse.urlparse(src).path).suffix.lower() or ".png"
        if ext not in (".png", ".jpg", ".jpeg", ".webp", ".svg", ".ico"):
            continue
        (folder / "brand").mkdir(exist_ok=True)
        logo_file = folder / "brand" / f"logo{ext}"
        logo_file.write_bytes(data)
        if ext == ".svg":
            colours = re.findall(r"#[0-9a-fA-F]{6}\b", data.decode("utf-8", "replace")) + colours
        else:
            try:
                colours = palette_from_image(data) + colours
            except Exception:
                pass
        break
    theme = theme_from(colours, page["fonts"], dark)
    theme["name"] = page["name"] or urllib.parse.urlparse(url).netloc
    theme["description"] = f"Read from {url}. Check the colours and fonts before you publish."
    theme["brand"] = {"name": page["name"]}
    if logo_file and logo_file.suffix in (".svg", ".png", ".webp"):
        theme["brand"]["logo"] = {"horizontal": logo_file.relative_to(folder).as_posix()}
    (folder / "theme.json").write_text(json.dumps(theme, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {"theme": theme, "logo": logo_file, "page": page}

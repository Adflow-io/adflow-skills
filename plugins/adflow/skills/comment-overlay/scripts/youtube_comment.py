#!/usr/bin/env python3
"""
YouTube comment — herbruikbaar component (YouTube-reactie, look van nov 2026).

Kaart met avatar (of YouTube-standaard: gekleurd rondje met beginletter), @handle (optioneel met
vinkje), tijd ("2 days ago"), reactietekst, en de werkbalk: duim omhoog + aantal likes, duim omlaag,
"Reply". Optioneel daaronder de knop "12 replies" met het lijntje vanaf de avatar.

Gebruik als module:
    from youtube_comment import render_youtube_comment
    render_youtube_comment("@sannedevries", "Werkt dit ook bij krullend haar?", likes=128).save("yt.png")

Gebruik als CLI:
    python3 scripts/youtube_comment.py -n "@sannedevries" -c "Werkt dit ook bij krullend haar?" --likes 128 -o yt.png
    python3 scripts/youtube_comment.py -n "..." -c "..." --time "3 weeks ago" --replies 12 --verified -o yt.png
    python3 scripts/youtube_comment.py -n "..." -c "..." --lang nl -o yt.png      # "Beantwoorden", "12 antwoorden"
    python3 scripts/youtube_comment.py -n "..." -c "..." --invert -o yt.png       # donkere modus
    python3 scripts/youtube_comment.py -n "..." -c "..." --video in.mp4 -o out.mp4 --start 0 --end 3
    python3 scripts/youtube_comment.py --batch comments.json   # lijst van {"name","comment","out",...}

Maten, kleuren en iconen (svg-paden) live gemeten in de DOM van youtube.com (watch-pagina, desktop,
29-11-2026), omgerekend naar 1080 px breed (1 css-px = 2.625 px, schaal 1.0). Donkere kleuren gemeten;
lichte kleuren uit YouTube's lichte thema (#0f0f0f / #606060), niet live gemeten.
Lettertype: Roboto (scripts/fonts/Roboto.ttf, OFL), hetzelfde font als YouTube zelf.

Dit bestand bevat ook gedeelde helpers voor reddit_comment.py, x_post.py en threads_post.py:
svg_icon (svg-pad -> RGBA-icoon), apple_font + _Tracked (SF Pro met Apple-tracking, Inter als
terugval) en fmt_count (1.2K / 1,2K).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
from instagram_comment import _IGType, _card  # noqa: E402
from tiktok_comment import POSITIONS, SS, blur_name, resolve_avatar, _runs, _truncate, _video_width, _wrap_words, overlay_on_video  # noqa: E402

FONT_DIR = Path(__file__).resolve().parent / "fonts"
ROBOTO = FONT_DIR / "Roboto.ttf"
INTER = FONT_DIR / "Inter.ttf"
SFNS = Path("/System/Library/Fonts/SFNS.ttf")
DP = 2.625


# ---------- gedeelde helpers: svg-pad -> icoon ----------
_NUM = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


def _tokens(d: str):
    """Svg-pad in (commando, [getallen]); boog-vlaggen mogen aan elkaar geschreven zijn ("012.44")."""
    out, i, cmd, nums = [], 0, None, []
    while i < len(d):
        ch = d[i]
        if ch.isalpha():
            if cmd:
                out.append((cmd, nums))
            cmd, nums = ch, []
            i += 1
        elif ch in " ,\t\n":
            i += 1
        else:
            # in een boog zijn het 4e en 5e getal vlaggen van één cijfer
            if cmd in "aA" and len(nums) % 7 in (3, 4) and ch in "01":
                nums.append(float(ch))
                i += 1
                continue
            m = _NUM.match(d, i)
            nums.append(float(m.group()))
            i = m.end()
    if cmd:
        out.append((cmd, nums))
    return out


def _arc(p0, rx, ry, phi, large, sweep, p1, n=16):
    """Svg-boog (eindpunt-notatie) als lijst punten, volgens de svg-spec."""
    if rx == 0 or ry == 0:
        return [p1]
    rx, ry = abs(rx), abs(ry)
    c, s = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    dx, dy = (p0[0] - p1[0]) / 2, (p0[1] - p1[1]) / 2
    x1, y1 = c * dx + s * dy, -s * dx + c * dy
    lam = x1 * x1 / (rx * rx) + y1 * y1 / (ry * ry)
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    num = rx * rx * ry * ry - rx * rx * y1 * y1 - ry * ry * x1 * x1
    den = rx * rx * y1 * y1 + ry * ry * x1 * x1
    co = math.sqrt(max(0.0, num / den)) if den else 0.0
    if large == sweep:
        co = -co
    cx1, cy1 = co * rx * y1 / ry, -co * ry * x1 / rx
    cx = c * cx1 - s * cy1 + (p0[0] + p1[0]) / 2
    cy = s * cx1 + c * cy1 + (p0[1] + p1[1]) / 2

    def ang(ux, uy, vx, vy):
        a = math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)
        return a

    t1 = ang(1, 0, (x1 - cx1) / rx, (y1 - cy1) / ry)
    dt = ang((x1 - cx1) / rx, (y1 - cy1) / ry, (-x1 - cx1) / rx, (-y1 - cy1) / ry)
    if not sweep and dt > 0:
        dt -= 2 * math.pi
    elif sweep and dt < 0:
        dt += 2 * math.pi
    pts = []
    for i in range(1, n + 1):
        t = t1 + dt * i / n
        px, py = rx * math.cos(t), ry * math.sin(t)
        pts.append((c * px - s * py + cx, s * px + c * py + cy))
    return pts


def _path_polys(d: str) -> list[list[tuple[float, float]]]:
    """Svg-pad -> lijst gesloten polygonen (curves afgevlakt)."""
    polys, cur = [], []
    x = y = sx = sy = 0.0
    last_c = None  # laatste controlepunt (voor S/T)

    def bez(p0, p1, p2, p3, n=12):
        return [((1 - t) ** 3 * p0[0] + 3 * (1 - t) ** 2 * t * p1[0] + 3 * (1 - t) * t * t * p2[0] + t ** 3 * p3[0],
                 (1 - t) ** 3 * p0[1] + 3 * (1 - t) ** 2 * t * p1[1] + 3 * (1 - t) * t * t * p2[1] + t ** 3 * p3[1])
                for t in (i / n for i in range(1, n + 1))]

    def quad(p0, p1, p2, n=10):
        return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                 (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in (i / n for i in range(1, n + 1))]

    for cmd, nums in _tokens(d):
        rel = cmd.islower()
        C = cmd.upper()
        if C == "Z":
            if cur:
                polys.append(cur)
            cur, x, y, last_c = [], sx, sy, None
            continue
        size = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7}[C]
        for j in range(0, len(nums), size):
            a = nums[j:j + size]
            if len(a) < size:
                break
            ox, oy = (x, y) if rel else (0.0, 0.0)
            if C == "M" and j == 0:
                if cur:
                    polys.append(cur)
                x, y = a[0] + ox, a[1] + oy
                sx, sy = x, y
                cur = [(x, y)]
                last_c = None
            elif C in "LM":  # volgende paren na M zijn lijnen
                x, y = a[0] + ox, a[1] + oy
                cur.append((x, y))
                last_c = None
            elif C == "H":
                x = a[0] + (x if rel else 0)
                cur.append((x, y))
                last_c = None
            elif C == "V":
                y = a[0] + (y if rel else 0)
                cur.append((x, y))
                last_c = None
            elif C == "C":
                p1, p2, p3 = (a[0] + ox, a[1] + oy), (a[2] + ox, a[3] + oy), (a[4] + ox, a[5] + oy)
                cur += bez((x, y), p1, p2, p3)
                last_c, (x, y) = ("C", p2), p3
            elif C == "S":
                p1 = (2 * x - last_c[1][0], 2 * y - last_c[1][1]) if last_c and last_c[0] == "C" else (x, y)
                p2, p3 = (a[0] + ox, a[1] + oy), (a[2] + ox, a[3] + oy)
                cur += bez((x, y), p1, p2, p3)
                last_c, (x, y) = ("C", p2), p3
            elif C == "Q":
                p1, p2 = (a[0] + ox, a[1] + oy), (a[2] + ox, a[3] + oy)
                cur += quad((x, y), p1, p2)
                last_c, (x, y) = ("Q", p1), p2
            elif C == "T":
                p1 = (2 * x - last_c[1][0], 2 * y - last_c[1][1]) if last_c and last_c[0] == "Q" else (x, y)
                p2 = (a[0] + ox, a[1] + oy)
                cur += quad((x, y), p1, p2)
                last_c, (x, y) = ("Q", p1), p2
            elif C == "A":
                p1 = (a[5] + ox, a[6] + oy)
                cur += _arc((x, y), a[0], a[1], a[2], int(a[3]), int(a[4]), p1)
                x, y = p1
                last_c = None
    if cur:
        polys.append(cur)
    return polys


def svg_icon(d: str | list[str], size: float, color, vb: float = 24, rotate: int = 0) -> Image.Image:
    """Tekent een svg-pad (viewBox 0 0 vb vb) als RGBA-icoon van size×size px. Gaten via even-odd
    (werkt voor de gemeten iconen: binnencontouren van outline-iconen worden uitgespaard)."""
    n = max(1, int(round(size)))
    q = 4  # intern supersamplen voor gladde randen
    S = n * q
    mask = Image.new("L", (S, S), 0)
    paths = [d] if isinstance(d, str) else d
    for path in paths:
        for poly in _path_polys(path):
            if len(poly) < 3:
                continue
            layer = Image.new("L", (S, S), 0)
            ImageDraw.Draw(layer).polygon([(px * S / vb, py * S / vb) for px, py in poly], fill=255)
            mask = ImageChops.difference(mask, layer)  # 0/255-maskers: verschil = XOR
    mask = mask.resize((n, n), Image.BOX)
    if rotate:
        mask = mask.rotate(rotate)
    out = Image.new("RGBA", (n, n), color)
    out.putalpha(mask.point(lambda p, a=color[3] if len(color) > 3 else 255: p * a // 255))
    return out


# ---------- gedeelde helpers: SF Pro met tracking ----------
# Apple-tracking in pt per tekstgrootte (SF Pro Text). Gekalibreerd: Chrome rendert system-ui 15 px
# met -0,277 px/teken (gemeten op x.com en threads.com, 29-11-2026), Apple's tabel zegt -0,23 -> ×1,2.
_APPLE_TRACK = {11: 0.06, 12: 0.0, 13: -0.08, 14: -0.15, 15: -0.23, 16: -0.31, 17: -0.43, 18: -0.44,
                20: -0.45, 22: -0.26, 24: 0.07}


def apple_track_em(css_size: float) -> float:
    keys = sorted(_APPLE_TRACK)
    s = min(max(css_size, keys[0]), keys[-1])
    lo = max(k for k in keys if k <= s)
    hi = min(k for k in keys if k >= s)
    t = _APPLE_TRACK[lo] if lo == hi else _APPLE_TRACK[lo] + (_APPLE_TRACK[hi] - _APPLE_TRACK[lo]) * (s - lo) / (hi - lo)
    return t * 1.2 / css_size


def apple_font(size: float, weight: int = 400) -> ImageFont.FreeTypeFont:
    """SF Pro (systeemfont op de Mac, tekst-optiek opsz 17) met Inter als terugval (Linux/Windows).
    Beide zijn bij dezelfde maat even breed (gemeten: 725 vs 724 px voor dezelfde zin), dus de
    regels breken op dezelfde plek."""
    if SFNS.exists():
        f = ImageFont.truetype(str(SFNS), size)
        try:
            f.set_variation_by_axes([100, 17, 400, weight])  # Width, Optical Size, GRAD, Weight
            return f
        except Exception:
            pass
    f = ImageFont.truetype(str(INTER), size)
    try:
        f.set_variation_by_axes([14, weight])
    except Exception:
        pass
    return f


class _Tracked(_IGType):
    """_IGType met letterspatiëring (Apple-tracking); emoji zoals _IGType."""

    def __init__(self, font: ImageFont.FreeTypeFont, size: float, track: float = 0.0):
        super().__init__(font, size)
        self.track = track  # px per teken (negatief = krapper)

    def width(self, s: str) -> float:
        return sum((self.lead + self.em) if (e and self.efont) else self.font.getlength(p) + self.track * len(p)
                   for e, p in _runs(s))

    def draw(self, canvas: Image.Image, x: float, baseline: float, s: str, fill) -> None:
        if not self.track:
            return super().draw(canvas, x, baseline, s, fill)
        d = ImageDraw.Draw(canvas)
        for e, part in _runs(s):
            if e and self.efont:
                super().draw(canvas, x, baseline, part, fill)
                x += self.lead + self.em
            else:
                for i, ch in enumerate(part):
                    if not ch.isspace():
                        d.text((x + self.font.getlength(part[:i]) + i * self.track, baseline), ch, font=self.font,
                               fill=fill, anchor="ls")
                x += self.font.getlength(part) + self.track * len(part)


def apple_type(css_size: float, k: float, weight: int = 400) -> _Tracked:
    """Typesetter in SF Pro op css-maat css_size, geschaald met k (px per css-px)."""
    return _Tracked(apple_font(css_size * k, weight), css_size * k, apple_track_em(css_size) * css_size * k)


def fmt_count(n, lang: str = "en") -> str:
    """128 -> "128", 1234 -> "1.2K" (nl/de/fr: "1,2K"), 2500000 -> "2.5M". Tekst blijft tekst."""
    if n is None:
        return ""
    if isinstance(n, str):
        return n
    for div, suf in ((1_000_000_000, "B"), (1_000_000, "M"), (1_000, "K")):
        if abs(n) >= div:
            v = n / div
            s = f"{v:.1f}".rstrip("0").rstrip(".") if v < 10 else f"{int(v)}"
            return (s.replace(".", ",") if lang != "en" else s) + suf
    return str(n)


# ---------- YouTube ----------
THEMES = {
    "light": {"card": (255, 255, 255, 255), "text": (15, 15, 15, 255), "meta": (96, 96, 96, 255),
              "icon": (15, 15, 15, 255), "line": (229, 229, 229, 255)},
    "invert": {"card": (15, 15, 15, 255), "text": (241, 241, 241, 255), "meta": (170, 170, 170, 255),
               "icon": (241, 241, 241, 255), "line": (63, 63, 63, 255)},
}
# kleuren van YouTube's standaard-avatars (beginletter op gekleurd rondje)
AVATAR_COLORS = [(239, 108, 0), (92, 107, 192), (0, 137, 123), (194, 24, 91), (121, 85, 72), (3, 155, 229),
                 (124, 179, 66), (126, 87, 194), (84, 110, 122), (244, 81, 30)]

LABELS = {
    "en": {"reply": "Reply", "replies": "{n} replies", "reply1": "1 reply", "time": "2 days ago"},
    "nl": {"reply": "Beantwoorden", "replies": "{n} antwoorden", "reply1": "1 antwoord", "time": "2 dagen geleden"},
    "de": {"reply": "Antworten", "replies": "{n} Antworten", "reply1": "1 Antwort", "time": "vor 2 Tagen"},
    "fr": {"reply": "Répondre", "replies": "{n} réponses", "reply1": "1 réponse", "time": "il y a 2 jours"},
}

# svg-paden zoals op youtube.com (viewBox 18×18 voor de duimen en het vinkje, 24×24 voor de pijl)
ICON_LIKE = ("m7.748.854.779.13a3 3 0 012.44 3.588L10.5 6.75h3.046a2.748 2.748 0 012.204 4.387l.015.066A2.862 2.862 0 0115 "
             "13.874v.033c0 .227-.037.452-.109.668l-.08.21a2.815 2.815 0 01-2.59 1.715H9.516l-.294-.005a9.002 9.002 0 01-3.918"
             "-1.041l-.256-.142-.204-.116a1.502 1.502 0 00-.55-.186L4.102 15H2.625l-.116-.006a1.126 1.126 0 01-1.003-1.005l-.006"
             "-.114v-4.5c0-.62.504-1.124 1.125-1.124h1.342a.75.75 0 00.66-.395l.048-.107 2.24-6.403a.75.75 0 01.833-.491ZM6.09 "
             "8.243A2.25 2.25 0 013.967 9.75H3v3.749h1.1a3 3 0 011.49.395l.202.116a7.503 7.503 0 003.724.99h2.703c.566 0 1.07-.363 "
             "1.248-.9a.61.61 0 00.032-.193v-.655l.44-.439a1.36 1.36 0 00.363-1.272l-.014-.065-.157-.675.413-.556a1.248 1.248 0 "
             "00-.999-1.995H10.5a1.501 1.501 0 01-1.467-1.815L9.5 4.257a1.5 1.5 0 00-1.22-1.794l-.157-.026L6.09 8.243Z")
ICON_DISLIKE = ("m8.482 1.5.294.005a9.01 9.01 0 013.918 1.04l.257.143.203.116c.17.097.357.16.55.185l.194.012h1.477l.115.006c.53"
                ".054.95.475 1.004 1.005l.006.114v4.499c0 .621-.504 1.125-1.125 1.125h-1.343a.75.75 0 00-.66.395l-.048.107-2.24 "
                "6.402a.75.75 0 01-.832.491l-.78-.13a3 3 0 01-2.439-3.587L7.5 11.25H4.454a2.749 2.749 0 01-2.683-2.151 2.762 2.762 "
                "0 01.479-2.237l-.016-.065A2.862 2.862 0 013 4.125v-.032c0-.227.037-.453.108-.668l.08-.211A2.816 2.816 0 015.78 "
                "1.5h2.703ZM5.78 3c-.566 0-1.069.362-1.248.9a.613.613 0 00-.031.193v.654l-.44.44c-.333.332-.47.813-.364 1.271l.015"
                ".065.157.675-.413.557a1.248 1.248 0 00.999 1.995H7.5a1.501 1.501 0 011.467 1.815L8.5 13.742a1.5 1.5 0 001.22 "
                "1.794l.157.027 2.031-5.806a2.25 2.25 0 012.124-1.507H15V4.501h-1.102a3.001 3.001 0 01-1.489-.396l-.202-.116A7.504 "
                "7.504 0 008.482 3H5.78Z")
ICON_CHECK = "M9.896 2.896 4.25 8.543 2.103 6.396l-.078-.064a.5.5 0 00-.629.771L4.25 9.957l6.354-6.354a.5.5 0 10-.708-.707Z"
ICON_CHEVRON = "M18.707 8.793a1 1 0 00-1.414 0L12 14.086 6.707 8.793a1 1 0 10-1.414 1.414L12 16.914l6.707-6.707a1 1 0 000-1.414Z"

# maten in css-px, gemeten op youtube.com (desktop, nov 2026); x/y t.o.v. linksboven van de reactie
BASE_DP = {
    "width": 380, "pad_x": 16, "pad_top": 16, "pad_bottom": 8, "radius": 12,
    "avatar": 36, "text_x": 52,             # avatar 36, tekst begint op 52
    "head": 12, "head_baseline": 13.1,      # @handle 12/500, tijd 12/400, regelhoogte 18
    "head_gap": 4, "check": 12,
    "text": 14, "text_top": 23.5, "line": 20, "asc": 13.0,  # Roboto 14/20: glyph-box 16,5 hoog
    "toolbar_gap": 6, "toolbar_h": 32,      # onderkant tekst -> werkbalk (32 hoog), begint op x 44
    "tb_x": 44, "icon": 18, "count": 12, "btn": 32, "btn_pad": 12,
    "replies_gap": 12, "replies_h": 40, "replies_text": 14, "chevron": 24,
    "line_x": 18, "line_top": 40, "line_radius": 16,
}


def _font(size: float, weight: int) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(ROBOTO), size)
    try:
        f.set_variation_by_axes([weight, 100])
    except Exception:
        pass
    return f


def _avatar(source, name: str, size: int) -> Image.Image:
    source = resolve_avatar(source)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    if source:
        img = ImageOps.fit(Image.open(source).convert("RGBA"), (size, size), Image.LANCZOS)
    else:
        idx = int(hashlib.md5(name.encode()).hexdigest(), 16) % len(AVATAR_COLORS)
        img = Image.new("RGBA", (size, size), AVATAR_COLORS[idx] + (255,))
        letter = (name.strip().lstrip("@")[:1] or "?").upper()
        ImageDraw.Draw(img).text((size / 2, size / 2), letter, font=_font(size * 0.5, 400),
                                 fill=(255, 255, 255, 255), anchor="mm")
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    return out


def render_youtube_comment(
    name: str,
    comment: str,
    avatar: str | Path | None = None,
    *,
    time: str | None = None,
    likes: int | str | None = None,
    replies: int | None = None,
    verified: bool = False,
    reply_button: bool = True,
    lang: str = "en",
    scale: float = 1.0,
    theme: str = "light",
    width: int | None = None,
    max_lines: int | None = None,
    shadow: bool = True,
    square: bool = False,
    blur: bool | str = False,
) -> Image.Image:
    """
    name          @handle (zonder @ wordt hij toegevoegd)
    time          tekst naast de naam ("2 days ago"); standaard per --lang
    likes         getal (1234 -> "1.2K") of eigen tekst; None/0 = alleen het duimpje
    replies       aantal antwoorden -> knop "12 replies" met lijntje vanaf de avatar
    verified      vinkje achter de naam
    reply_button  False = zonder "Reply"-knop
    """
    if theme == "dark":
        theme = "invert"
    c = THEMES[theme]
    L = LABELS.get(lang, LABELS["en"])
    k = scale * SS * DP
    s = {key: v * k for key, v in BASE_DP.items()}
    if width:
        s["width"] = width * scale * SS

    handle = name.strip()
    if not handle.startswith("@"):
        handle = "@" + handle.replace(" ", "").lower()
    time = time if time is not None else L["time"]

    f_name = _IGType(_font(s["head"], 500), s["head"])
    f_time = _font(s["head"], 400)
    f_text = _IGType(_font(s["text"], 400), s["text"])
    f_count = _font(s["count"], 400)
    f_btn = _font(s["count"], 500)
    f_rep = _font(s["replies_text"], 500)

    W = s["width"]
    text_w = W - 2 * s["pad_x"] - s["text_x"]
    lines = _truncate(_wrap_words(comment.strip(), f_text, text_w), f_text, text_w, max_lines)

    # verticale opbouw (t.o.v. linksboven van de reactie, binnen de padding)
    y_tb = s["text_top"] + (s["asc"] + 3.5 * k) + (len(lines) - 1) * s["line"] + s["toolbar_gap"]  # box 16,5 hoog
    y_end = y_tb + s["toolbar_h"]
    if replies:
        y_rep = y_end + s["replies_gap"]
        y_end = y_rep + s["replies_h"]
    H = s["pad_top"] + y_end + s["pad_bottom"]

    canvas, m = _card(int(W), int(H), 0 if square else int(s["radius"]), scale * SS, c["card"], shadow)
    d = ImageDraw.Draw(canvas)
    ox, oy = m + s["pad_x"], m + s["pad_top"]

    # lijntje van avatar naar de replies-knop (1 css-px, afgeronde hoek linksonder)
    if replies:
        lw = max(1, int(round(1 * k)))
        lx = ox + s["line_x"]
        r = s["line_radius"]
        yb = oy + y_rep + s["replies_h"] / 2
        d.line([(lx, oy + s["line_top"]), (lx, yb - r)], fill=c["line"], width=lw)
        d.arc((lx, yb - 2 * r, lx + 2 * r, yb), 90, 180, fill=c["line"], width=lw)
        d.line([(lx + r, yb - lw / 2), (ox + 36 * k, yb - lw / 2)], fill=c["line"], width=lw)

    canvas.alpha_composite(_avatar(avatar, handle, int(s["avatar"])), (int(ox), int(oy)))

    # kop: @handle, vinkje, tijd
    tx = ox + s["text_x"]
    hb = oy + s["head_baseline"]
    f_name.draw(canvas, tx, hb, handle, c["text"])
    if blur:
        blur_name(canvas, f_name, tx, hb, handle, handle, blur)
    x = tx + f_name.width(handle) + s["head_gap"]
    if verified:
        canvas.alpha_composite(svg_icon(ICON_CHECK, s["check"], c["meta"], vb=12), (int(x), int(oy + 3.5 * k)))
        x += s["check"] + s["head_gap"]
    d.text((x, hb), time, font=f_time, fill=c["meta"], anchor="ls")

    # reactietekst
    for n, line in enumerate(lines):
        f_text.draw(canvas, tx, oy + s["text_top"] + s["asc"] + n * s["line"], line, c["text"])

    # werkbalk: duim omhoog + aantal, duim omlaag, Reply
    bx = ox + s["tb_x"]
    by = oy + y_tb
    icon_y = int(by + (s["btn"] - s["icon"]) / 2)
    canvas.alpha_composite(svg_icon(ICON_LIKE, s["icon"], c["icon"], vb=18), (int(bx + 7 * k), icon_y))
    x = bx + s["btn"]
    count = fmt_count(likes, lang) if likes else ""
    base = by + 7 * k + s["head_baseline"]
    if count:
        d.text((x, base), count, font=f_count, fill=c["meta"], anchor="ls")
        x += f_count.getlength(count) + 8 * k
    else:
        x += 4 * k
    canvas.alpha_composite(svg_icon(ICON_DISLIKE, s["icon"], c["icon"], vb=18), (int(x + 7 * k), icon_y))
    x += s["btn"] + 8 * k
    if reply_button:
        d.text((x + s["btn_pad"], by + s["btn"] / 2 + s["count"] * 0.36), L["reply"], font=f_btn, fill=c["text"],
               anchor="ls")

    # knop "12 replies" + pijltje
    if replies:
        label = L["reply1"] if replies == 1 else L["replies"].format(n=fmt_count(replies, lang))
        rx = ox + 52 * k
        rb = oy + y_rep + 24.5 * k
        d.text((rx, rb), label, font=f_rep, fill=c["text"], anchor="ls")
        cx = rx + f_rep.getlength(label) + 6 * k
        canvas.alpha_composite(svg_icon(ICON_CHEVRON, s["chevron"], c["text"]), (int(cx), int(oy + y_rep + 8 * k)))

    return canvas.resize((max(1, canvas.width // SS), max(1, canvas.height // SS)), Image.BOX)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="YouTube-reactie renderen (PNG of over video).")
    p.add_argument("-n", "--name", help="@handle")
    p.add_argument("-c", "--comment")
    p.add_argument("-a", "--avatar", help="foto of naam uit avatars/; zonder = gekleurd rondje met beginletter")
    p.add_argument("-o", "--out")
    p.add_argument("--time", help='tijd naast de naam, bv. "3 weeks ago" (standaard per --lang)')
    p.add_argument("--likes", help="aantal likes (1234 -> 1.2K) of eigen tekst")
    p.add_argument("--replies", type=int, help='aantal antwoorden -> knop "12 replies"')
    p.add_argument("--verified", action="store_true", help="vinkje achter de naam")
    p.add_argument("--no-reply", action="store_true", help='zonder "Reply"-knop')
    p.add_argument("--lang", choices=list(LABELS), default="en")
    p.add_argument("--invert", action="store_true", help="donkere modus")
    p.add_argument("--no-shadow", action="store_true")
    p.add_argument("--square", action="store_true", help="vierkante hoeken, zoals een screenshot")
    p.add_argument("--blur-name", nargs="?", const="all", choices=["all", "last"])
    p.add_argument("--scale", type=float, help="standaard: videobreedte/1080 × 0.92, of 1.0 zonder video")
    p.add_argument("--width", type=int, help="kaartbreedte in px bij schaal 1 (standaard 998)")
    p.add_argument("--max-lines", type=int)
    p.add_argument("--video")
    p.add_argument("--start", type=float)
    p.add_argument("--end", type=float)
    p.add_argument("--position", choices=list(POSITIONS), default="top")
    p.add_argument("--batch")
    args = p.parse_args(argv)

    if args.batch:
        jobs = json.loads(Path(args.batch).read_text())
    else:
        if not (args.name and args.comment and args.out):
            p.error("--name, --comment en --out zijn verplicht (of gebruik --batch)")
        jobs = [{"name": args.name, "comment": args.comment, "avatar": args.avatar, "out": args.out,
                 "video": args.video, "start": args.start, "end": args.end}]
    for job in jobs:
        video = Path(job["video"]) if job.get("video") else None
        scale = job.get("scale") or args.scale or (_video_width(video) / 1080 * 0.92 if video else 1.0)
        likes = job.get("likes", args.likes)
        if isinstance(likes, str) and likes.isdigit():
            likes = int(likes)
        img = render_youtube_comment(
            job["name"], job["comment"], job.get("avatar"),
            time=job.get("time", args.time), likes=likes, replies=job.get("replies", args.replies),
            verified=job.get("verified", args.verified), reply_button=not job.get("no_reply", args.no_reply),
            lang=job.get("lang", args.lang), scale=scale,
            theme=job.get("theme", "invert" if args.invert else "light"), width=job.get("width", args.width),
            max_lines=job.get("max_lines", args.max_lines), shadow=not job.get("no_shadow", args.no_shadow),
            square=job.get("square", args.square), blur=job.get("blur_name", args.blur_name),
        )
        out = Path(job["out"])
        if video:
            png = out.with_suffix(".comment.png")
            img.save(png)
            overlay_on_video(png, video, out, job.get("start"), job.get("end"), job.get("position", args.position))
            print(f"✓ {out}  (reactie: {png})")
        else:
            img.save(out)
            print(f"✓ {out}  ({img.width}×{img.height})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

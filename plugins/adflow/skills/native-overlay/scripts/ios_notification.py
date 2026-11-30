#!/usr/bin/env python3
"""
iOS-melding — herbruikbaar component (lockscreen / banner-notificatie, iOS 16–18-look).

Matglazen afgeronde kaart (licht doorschijnend grijs, of donker met --invert) met app-icoon (eigen
afbeelding via --icon, anders een neutraal afgerond vierkant met de beginletter van --app), vette
titel, tijd ("nu", "2 min geleden") rechts en de meldingstekst (standaard max. 4 regels, daarna "…").
Met --stack N (2–3) ligt de melding bovenop een stapel, zoals iOS gegroepeerde meldingen toont.
Met --avatar wordt het een "communicatie"-melding: ronde profielfoto met klein app-icoon erop.

Over video krijgt de kaart standaard een echte vervaagde achtergrond (ffmpeg gblur achter de kaart),
zoals iOS-materiaal; --no-frost legt alleen de doorschijnende PNG erover.

Let op: vanaf iOS 16 toont een melding mét titel de appnaam niet meer; zonder --title is de appnaam
de vette regel. --layout classic geeft de oudere opbouw (iOS 15: kopregel met klein icoon, APPNAAM en
tijd, daaronder vette titel en tekst).

Gebruik als module:
    from ios_notification import render_ios_notification
    render_ios_notification("bol", "Je pakket komt vandaag", "Tussen 14:00 en 16:00 bij je thuis.").save("n.png")

Gebruik als CLI:
    python3 scripts/ios_notification.py --app "bol" -t "Je pakket komt vandaag" -b "Tussen 14:00 en 16:00." -o n.png
    python3 scripts/ios_notification.py --app "Mail" -t "Sanne de Vries" -b "..." --time "2 min geleden" --lang nl -o n.png
    python3 scripts/ios_notification.py --app "Shop" --icon logo.png -t "..." -b "..." --stack 3 --invert -o n.png
    python3 scripts/ios_notification.py --app "WhatsApp" -t "Sanne de Vries" -b "..." --avatar vrouw-28-auto -o n.png
    python3 scripts/ios_notification.py --app "Shop" -t "..." -b "..." --video in.mp4 -o out.mp4 --start 0 --end 3
    python3 scripts/ios_notification.py --batch meldingen.json   # lijst van {"app","title","body","out",...}

Maten: uit iOS-metrics, niet gemeten (iOS is een app-UI). 1 pt = 3 px op een 1080 px brede
iPhone-screenshot (schaal 1.0). Lettertype: SF Pro van het systeem (/System/Library/Fonts/SFNS.ttf,
variabel: gewicht + optische maat, plus Apples tracking-tabel), met automatisch Inter (scripts/fonts,
OFL) als SF Pro ontbreekt (Linux/Windows); Inter wordt dan zo geschaald dat regels op dezelfde plek
afbreken (breedtes gemeten tegen SF Pro). Geen echte Apple-app-iconen: alleen eigen --icon.
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
from instagram_comment import _card  # noqa: E402
from tiktok_comment import (  # noqa: E402  gedeelde helpers
    EMOJI_FONT, EMOJI_NATIVE, POSITIONS, SS, blur_name, resolve_avatar, _runs, _truncate, _video_width, _wrap_words,
    overlay_on_video,
)

# ---------- iOS-typografie (gedeeld met notes_app.py en email_mail.py) ----------
FONT_DIR = Path(__file__).resolve().parent / "fonts"
SF_PRO = Path("/System/Library/Fonts/SFNS.ttf")
SF_ROUNDED = Path("/System/Library/Fonts/SFNSRounded.ttf")
INTER = FONT_DIR / "Inter.ttf"
HAS_SF = SF_PRO.exists()
PT = 3  # 1 pt = 3 px bij 1080 px breed

WEIGHTS = {"Regular": 400, "Medium": 510, "Semibold": 590, "Bold": 700, "Heavy": 860}
# Apples tracking-tabel voor SF Pro (pt -> tracking in pt), uit de HIG; tussenwaarden lineair
TRACKING = {11: 0.06, 12: 0.0, 13: -0.08, 14: -0.15, 15: -0.23, 16: -0.31, 17: -0.43, 18: -0.44, 19: -0.45,
            20: -0.45, 21: -0.36, 22: -0.26, 23: -0.10, 24: 0.07, 25: 0.15, 26: 0.22, 27: 0.29, 28: 0.38,
            29: 0.40, 30: 0.40, 32: 0.41, 34: 0.40, 40: 0.37}
# Inter-fallback: maatfactor zodat Inter even breed loopt als SF Pro mét tracking (gemeten op
# Nederlandse/Engelse zinnen, nov 2026): factor per pt-maat (Regular) + toeslag per gewicht.
INTER_FIT_PT = {13: 0.984, 15: 0.968, 17: 0.956, 20: 0.947, 22: 0.943, 28: 0.965, 34: 0.983}
INTER_FIT_W = {400: 0.0, 510: 0.011, 590: 0.020, 700: 0.031, 860: 0.042}


def _interp(table: dict, x: float) -> float:
    keys = sorted(table)
    if x <= keys[0]:
        return table[keys[0]]
    if x >= keys[-1]:
        return table[keys[-1]]
    for a, b in zip(keys, keys[1:]):
        if a <= x <= b:
            return table[a] + (table[b] - table[a]) * (x - a) / (b - a)
    return 0.0


def _tracking(pt: float) -> float:
    return _interp(TRACKING, pt)


def ios_font(pt: float, weight: str, k: float, rounded: bool = False) -> "_SFType":
    """SF Pro (of Inter-fallback) op `pt` punten; k = px per pt (incl. schaal en supersampling)."""
    w = WEIGHTS.get(weight, 400)
    if rounded and SF_ROUNDED.exists():
        f = ImageFont.truetype(str(SF_ROUNDED), max(1, int(round(pt * k))))
        f.set_variation_by_axes([400, w])
        return _SFType(f, pt * k, 0.0)
    if HAS_SF:
        f = ImageFont.truetype(str(SF_PRO), max(1, int(round(pt * k))))
        f.set_variation_by_axes([100, min(96, max(17, pt)), 400, w])  # breedte, optische maat, GRAD, gewicht
        return _SFType(f, pt * k, _tracking(pt) * k)
    size = pt * k * (_interp(INTER_FIT_PT, pt) + INTER_FIT_W.get(w, 0.0))
    f = ImageFont.truetype(str(INTER), max(1, int(round(size))))
    f.set_variation_by_axes([min(32, max(14, pt)), min(900, w)])
    return _SFType(f, pt * k, 0.0)


class _SFType:
    """Tekst met tracking + Apple-emoji op één baseline (zelfde interface als _IGType)."""

    def __init__(self, font: ImageFont.FreeTypeFont, size: float, tracking: float = 0.0):
        self.font, self.size, self.tracking = font, size, tracking
        self.em = size * 1.06       # emoji iets groter dan de kapitaalhoogte, zoals iOS
        self.drop = size * 0.17     # emoji zakt iets onder de baseline
        self.lead = size * 0.04
        try:
            self.efont = ImageFont.truetype(EMOJI_FONT, EMOJI_NATIVE)
        except OSError:
            self.efont = None

    def _tw(self, s: str) -> float:
        return self.font.getlength(s) + self.tracking * len(s)

    def width(self, s: str) -> float:
        return sum((self.lead + self.em) if (e and self.efont) else self._tw(p) for e, p in _runs(s))

    def draw(self, canvas: Image.Image, x: float, baseline: float, s: str, fill) -> None:
        d = ImageDraw.Draw(canvas)
        for e, part in _runs(s):
            if e and self.efont:
                n = EMOJI_NATIVE
                im = Image.new("RGBA", (int(n * 1.3), n), (0, 0, 0, 0))
                ImageDraw.Draw(im).text((0, n), part, font=self.efont, embedded_color=True, anchor="ls")
                im = im.crop((0, 0, n, n)).resize((max(1, int(self.em)), max(1, int(self.em))), Image.LANCZOS)
                canvas.alpha_composite(im, (int(x + self.lead), int(baseline + self.drop - self.em)))
                x += self.lead + self.em
            elif abs(self.tracking) < 0.01:
                d.text((x, baseline), part, font=self.font, fill=fill, anchor="ls")
                x += self.font.getlength(part)
            else:  # letter voor letter, met kerning (lengte van het voorvoegsel) + tracking
                for i, ch in enumerate(part):
                    if not ch.isspace():
                        d.text((x + self.font.getlength(part[:i]) + i * self.tracking, baseline), ch,
                               font=self.font, fill=fill, anchor="ls")
                x += self._tw(part)


def ellipsize(text: str, ts: _SFType, max_w: float) -> str:
    """Eén regel afkappen met … zodat hij in max_w past."""
    if ts.width(text) <= max_w:
        return text
    while text and ts.width(text + "…") > max_w:
        text = text[:-1]
    return text.rstrip() + "…"


def squircle_mask(size: int, n: float = 5.0) -> Image.Image:
    """iOS-icoonvorm (superellips, 'continuous corners') als L-masker."""
    big = size * 4
    r = big / 2
    pts = []
    for i in range(720):
        t = 2 * math.pi * i / 720
        c, s = math.cos(t), math.sin(t)
        pts.append((r + r * math.copysign(abs(c) ** (2 / n), c), r + r * math.copysign(abs(s) ** (2 / n), s)))
    m = Image.new("L", (big, big), 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return m.resize((size, size), Image.LANCZOS)


def circle_photo(source, size: int) -> Image.Image | None:
    source = resolve_avatar(source)
    if not source:
        return None
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(ImageOps.fit(Image.open(source).convert("RGBA"), (size, size), Image.LANCZOS), (0, 0), mask)
    return out


def overlay_frosted(png: Path, video: Path, out: Path, start, end, position: str, sigma: float = 30) -> None:
    """Zoals overlay_on_video, maar met een vervaagde uitsnede van de video achter de kaart (iOS-materiaal)."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0", str(video)], capture_output=True, text=True, check=True)
    VW, VH = (int(v) for v in r.stdout.strip().split(",")[:2])
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
                       capture_output=True, text=True, check=True)
    duration = r.stdout.strip()  # het masker is een herhaald beeld: zonder -t loopt ffmpeg eindeloos door
    img = Image.open(png)
    w, h = img.size
    ex, ey = POSITIONS.get(position, POSITIONS["top"])
    env = {"W": VW, "H": VH, "w": w, "h": h}
    x = max(0, min(VW - w, int(eval(ex, {}, env))))  # noqa: S307  vaste expressies uit POSITIONS
    y = max(0, min(VH - h, int(eval(ey, {}, env))))  # noqa: S307
    mask = img.getchannel("A").point(lambda a: 255 if a >= 110 else 0)  # alleen de kaart(en), niet de schaduw
    enable = ""
    if start is not None or end is not None:
        enable = f":enable='between(t,{start or 0},{end if end is not None else 1e9})'"
    with tempfile.TemporaryDirectory() as tmp:
        mpath = Path(tmp) / "mask.png"
        mask.save(mpath)
        graph = (f"[0:v]split[base][tmp];[tmp]format=rgba,crop={w}:{h}:{x}:{y},gblur=sigma={sigma}[bl];"
                 f"[2:v]format=gray,scale={w}:{h}[m];[bl][m]alphamerge[blm];"
                 f"[base][blm]overlay={x}:{y}{enable}[b2];[b2][1:v]overlay={x}:{y}{enable}[v]")
        subprocess.run([
            "ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", str(png), "-loop", "1", "-i", str(mpath),
            "-filter_complex", graph, "-map", "[v]", "-map", "0:a?", "-t", duration,
            "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-c:a", "copy", "-movflags", "+faststart", str(out),
        ], check=True)


# ---------- melding ----------
THEMES = {
    # iOS-materiaal: licht = wit-grijs doorschijnend, donker = antraciet doorschijnend (alpha = dekking)
    "light": {"card": (246, 246, 246, 214), "back": (240, 240, 240, 150), "title": (0, 0, 0, 255),
              "text": (0, 0, 0, 255), "meta": (96, 96, 102, 255), "icon_bg": (142, 142, 147, 255),
              "icon_fg": (255, 255, 255, 255)},
    "invert": {"card": (38, 38, 40, 210), "back": (78, 78, 82, 165), "title": (255, 255, 255, 255),
               "text": (255, 255, 255, 255), "meta": (170, 170, 176, 255), "icon_bg": (99, 99, 102, 255),
               "icon_fg": (255, 255, 255, 255)},
}
LABELS = {"en": {"now": "now"}, "nl": {"now": "nu"}, "de": {"now": "jetzt"}, "fr": {"now": "maintenant"}}

# maten in pt (uit iOS-metrics, niet gemeten)
BASE_PT = {
    "width": 328, "radius": 23, "pad_x": 14, "pad_top": 12, "pad_bottom": 13,
    "icon": 38, "icon_gap": 10, "min_h": 64,
    "title": 15, "body": 15, "time": 13.5, "line": 20, "baseline": 15.4,  # baseline binnen een regel van 20
    "time_gap": 8,
    # stapel: elke kaart erachter is smaller en steekt eronder uit
    "stack_inset": 12, "stack_peek": 8.5,
    # communicatie-melding: klein app-icoon rechtsonder op de profielfoto
    "badge": 17, "badge_off": 3,
    # classic (iOS 15)
    "c_icon": 20, "c_head": 13, "c_head_h": 32, "c_pad_top": 10,
}


def _icon(source, app: str, size: int, c: dict) -> Image.Image:
    mask = squircle_mask(size)
    src = resolve_avatar(source) if source else None
    if src:
        img = ImageOps.fit(Image.open(src).convert("RGBA"), (size, size), Image.LANCZOS)
    else:
        img = Image.new("RGBA", (size, size), c["icon_bg"])
        letter = (app.strip()[:1] or "?").upper()
        f = ios_font(size / PT * 0.5, "Semibold", PT)
        ImageDraw.Draw(img).text((size / 2, size / 2), letter, font=f.font, fill=c["icon_fg"], anchor="mm")
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(img, (0, 0), ImageChops.multiply(mask, img.getchannel("A")))
    return out


def render_ios_notification(
    app: str,
    title: str | None,
    body: str,
    *,
    icon: str | Path | None = None,
    avatar: str | Path | None = None,
    time: str | None = None,
    lang: str = "en",
    layout: str = "modern",
    stack: int = 1,
    scale: float = 1.0,
    theme: str = "light",
    width: int | None = None,
    max_lines: int | None = 4,
    opacity: float | None = None,
    shadow: bool = True,
    square: bool = False,
    blur: bool | str = False,
) -> Image.Image:
    """
    app        appnaam (vette regel als er geen titel is; in classic-layout de kopregel)
    title      vette titel (bv. afzender); None = appnaam
    body       meldingstekst, \\n = harde regelbreuk
    icon       eigen app-icoon (pad); zonder = grijs afgerond vierkant met beginletter
    avatar     profielfoto (pad of naam uit avatars/) -> communicatie-melding met klein app-icoon
    time       "nu" / "2 min geleden"; standaard "now" in de gekozen taal
    stack      1 = losse melding, 2–3 = gestapeld (gegroepeerde meldingen)
    opacity    dekking van de kaart 0–1 (standaard ~0,84 licht); 1 = massief
    """
    if theme == "dark":
        theme = "invert"
    c = dict(THEMES[theme])
    if opacity is not None:
        a = int(255 * max(0.0, min(1.0, opacity)))
        c["card"] = c["card"][:3] + (a,)
        c["back"] = c["back"][:3] + (int(a * 0.7),)
    k = scale * SS * PT
    s = {key: v * k for key, v in BASE_PT.items()}
    if width:
        s["width"] = width * scale * SS
    W = s["width"]
    time = time if time is not None else LABELS.get(lang, LABELS["en"])["now"]
    stack = max(1, min(3, int(stack or 1)))

    f_title = ios_font(BASE_PT["title"], "Semibold", k)
    f_body = ios_font(BASE_PT["body"], "Regular", k)
    f_time = ios_font(BASE_PT["time"], "Regular", k)
    f_head = ios_font(BASE_PT["c_head"], "Regular", k)

    classic = layout == "classic"
    heading = title.strip() if title else ("" if classic else app.strip())
    tx = s["pad_x"] if classic else s["pad_x"] + s["icon"] + s["icon_gap"]
    text_w = W - tx - s["pad_x"]
    t_w = f_time.width(time)
    body_lines = _truncate(_wrap_words(body.strip(), f_body, text_w), f_body, text_w, max_lines) if body.strip() else []

    # verticale opbouw op baselines
    y0 = s["pad_top"] + (s["c_head_h"] - s["c_pad_top"] if classic else 0)
    lines = []  # (baseline, tekst, font, kleur)
    y = y0 + s["baseline"]
    if heading:
        head_w = text_w if classic else text_w - t_w - s["time_gap"]
        lines.append((y, ellipsize(heading, f_title, head_w), f_title, c["title"]))
        y += s["line"]
    for ln in body_lines:
        lines.append((y, ln, f_body, c["text"]))
        y += s["line"]
    H = max(s["min_h"], y - s["line"] + (s["line"] - s["baseline"]) + s["pad_bottom"])

    radius = 0 if square else int(s["radius"])
    peek = s["stack_peek"]
    front, m = _card(int(W), int(H), radius, k / PT, c["card"], shadow)
    canvas = Image.new("RGBA", (front.width, front.height + int(peek * (stack - 1))), (0, 0, 0, 0))

    # stapel: kaarten erachter, smaller en lager; alleen het stukje onder de voorste kaart blijft zichtbaar
    if stack > 1:
        back = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        for i in range(stack - 1, 0, -1):
            bw = W - 2 * s["stack_inset"] * i
            fill = c["back"][:3] + (int(c["back"][3] * (1 - 0.25 * (i - 1))),)
            layer, mb = _card(int(bw), int(H), radius, k / PT, fill, False)  # geen eigen schaduw: blijft licht
            back.alpha_composite(layer, (int(m - mb + s["stack_inset"] * i), int(m - mb + peek * i)))
        cover = front.getchannel("A").point(lambda a: 255 if a >= 100 else 0)
        hole = Image.new("L", canvas.size, 0)
        hole.paste(cover, (0, 0))
        back.putalpha(ImageChops.subtract(back.getchannel("A"), hole))
        canvas.alpha_composite(back)
    canvas.alpha_composite(front, (0, 0))
    ox, oy = m, m

    # icoon / profielfoto
    if classic:
        ic = int(s["c_icon"])
        canvas.alpha_composite(_icon(icon, app, ic, c), (int(ox + s["pad_x"]), int(oy + s["c_pad_top"] + 1 * k)))
        hb = oy + s["c_pad_top"] + 1 * k + ic / 2 + s["c_head"] * 0.36
        f_head.draw(canvas, ox + s["pad_x"] + ic + 8 * k, hb, app.strip().upper(), c["meta"])
        f_time.draw(canvas, ox + W - s["pad_x"] - t_w, hb, time, c["meta"])
    else:
        ic = int(s["icon"])
        iy = oy + (H - ic) / 2
        photo = circle_photo(avatar, ic) if avatar else None
        if photo:
            canvas.alpha_composite(photo, (int(ox + s["pad_x"]), int(iy)))
            b = int(s["badge"])
            canvas.alpha_composite(_icon(icon, app, b, c), (int(ox + s["pad_x"] + ic - b + s["badge_off"]),
                                                             int(iy + ic - b + s["badge_off"])))
        else:
            canvas.alpha_composite(_icon(icon, app, ic, c), (int(ox + s["pad_x"]), int(iy)))
        if lines:
            f_time.draw(canvas, ox + W - s["pad_x"] - t_w, oy + lines[0][0], time, c["meta"])

    for n, (b, txt, f, col) in enumerate(lines):
        f.draw(canvas, ox + tx, oy + b, txt, col)
        if blur and n == 0 and heading and title:
            blur_name(canvas, f, ox + tx, oy + b, txt, title.strip(), blur)

    return canvas.resize((max(1, canvas.width // SS), max(1, canvas.height // SS)), Image.BOX)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="iOS-melding renderen (PNG of over video).")
    p.add_argument("--app", help="appnaam")
    p.add_argument("-t", "--title", help="vette titel (bv. afzender); zonder = appnaam")
    p.add_argument("-b", "--body", help="meldingstekst; \\n = nieuwe regel")
    p.add_argument("-o", "--out")
    p.add_argument("--icon", help="eigen app-icoon (png/jpg); zonder = grijs vierkant met beginletter")
    p.add_argument("-a", "--avatar", help="profielfoto of naam uit avatars/ (communicatie-melding)")
    p.add_argument("--time", help='"nu", "2 min geleden"; standaard "now"/"nu"/... per --lang')
    p.add_argument("--lang", choices=list(LABELS), default="en")
    p.add_argument("--layout", choices=["modern", "classic"], default="modern",
                   help="modern = iOS 16–18 (standaard), classic = iOS 15 met APPNAAM-kopregel")
    p.add_argument("--stack", type=int, default=1, help="2 of 3 = gestapelde (gegroepeerde) meldingen")
    p.add_argument("--opacity", type=float, help="dekking van de kaart 0–1 (1 = massief)")
    p.add_argument("--invert", action="store_true", help="donkere modus")
    p.add_argument("--no-shadow", action="store_true")
    p.add_argument("--square", action="store_true", help="vierkante hoeken")
    p.add_argument("--blur-name", nargs="?", const="all", choices=["all", "last"], help="titel (naam) vervagen")
    p.add_argument("--scale", type=float, help="standaard: videobreedte/1080 × 0.92, of 1.0 zonder video")
    p.add_argument("--width", type=int, help="kaartbreedte in px bij schaal 1 (standaard 984)")
    p.add_argument("--max-lines", type=int, default=4, help="max. regels meldingstekst (standaard 4)")
    p.add_argument("--video")
    p.add_argument("--start", type=float)
    p.add_argument("--end", type=float)
    p.add_argument("--position", choices=list(POSITIONS), default="top")
    p.add_argument("--no-frost", action="store_true", help="over video: geen vervaagde achtergrond achter de kaart")
    p.add_argument("--batch")
    args = p.parse_args(argv)

    def unescape(v):
        return v.replace("\\n", "\n") if isinstance(v, str) else v

    if args.batch:
        jobs = json.loads(Path(args.batch).read_text())
    else:
        if not (args.app and (args.body or args.title) and args.out):
            p.error("--app, --body (of --title) en --out zijn verplicht (of gebruik --batch)")
        jobs = [{"app": args.app, "title": args.title, "body": args.body or "", "out": args.out,
                 "video": args.video, "start": args.start, "end": args.end}]
    for job in jobs:
        video = Path(job["video"]) if job.get("video") else None
        scale = job.get("scale") or args.scale or (_video_width(video) / 1080 * 0.92 if video else 1.0)
        img = render_ios_notification(
            job["app"], unescape(job.get("title")), unescape(job.get("body", "")),
            icon=job.get("icon", args.icon), avatar=job.get("avatar", args.avatar), time=job.get("time", args.time),
            lang=job.get("lang", args.lang), layout=job.get("layout", args.layout), stack=job.get("stack", args.stack),
            scale=scale, theme=job.get("theme", "invert" if args.invert else "light"),
            width=job.get("width", args.width), max_lines=job.get("max_lines", args.max_lines),
            opacity=job.get("opacity", args.opacity), shadow=not job.get("no_shadow", args.no_shadow),
            square=job.get("square", args.square), blur=job.get("blur_name", args.blur_name),
        )
        out = Path(job["out"])
        if video:
            png = out.with_suffix(".notification.png")
            img.save(png)
            if job.get("no_frost", args.no_frost):
                overlay_on_video(png, video, out, job.get("start"), job.get("end"), job.get("position", args.position))
            else:
                overlay_frosted(png, video, out, job.get("start"), job.get("end"), job.get("position", args.position))
            print(f"✓ {out}  (melding: {png})")
        else:
            img.save(out)
            print(f"✓ {out}  ({img.width}×{img.height})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

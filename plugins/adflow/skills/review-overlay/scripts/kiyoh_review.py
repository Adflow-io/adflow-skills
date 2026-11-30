#!/usr/bin/env python3
"""
Kiyoh review — herbruikbaar component (losse reviewkaart, Kiyoh-look van nov 2026, mobiele weergave).

Witte kaart met dun grijs randje: links het score-tekstballonnetje (groen vanaf 7, oranje vanaf 5,
anders rood) met het cijfer, rechts de sterren (cijfer / 2, halve sterren mogelijk), vette titel,
grijze reviewtekst, optioneel "Ik ben:" + antwoord (bv. "Vaker klant geweest"), het groene label
"Beveelt ons aan" / "Beveelt niet aan", een lijntje, datum met kalendericoon, naam, woonplaats en de
oranje knop "Delen". Optioneel de reactie van het bedrijf ("Reactie van ...").

Gebruik als CLI:
    python3 scripts/kiyoh_review.py -n "Sanne" --place "Utrecht" -s 9 -t "Snel geleverd" -c "Alles netjes binnen." -o k.png
    python3 scripts/kiyoh_review.py -n "..." -c "..." -s 10 --ik-ben "Vaker klant geweest" --date "27 november 2026" -o k.png
    python3 scripts/kiyoh_review.py -n "..." -c "..." -s 4 --not-recommended --reply "Wat vervelend!" --company "Merknaam" -o k.png
    python3 scripts/kiyoh_review.py -n "..." -c "..." --video in.mp4 -o out.mp4 --start 0 --end 3
    python3 scripts/kiyoh_review.py --batch reviews.json

Maten, kleuren, gewichten en de ballonvorm (SVG-pad van kiyoh.com) gemeten in de DOM van
kiyoh.com/reviews/... op 412 css-px breed (29-11-2026), omgerekend naar 1080 px breed
(1 css-px = 2.625 px, schaal 1.0). Kleurgrenzen ballon (>=7 groen, >=5 oranje) uit de site-code.
Kiyoh gebruikt Gotham (niet vrij); wij Inter, 4,4% (tekst) / 3% (vet) groter zodat de regels op
dezelfde plek afbreken (tekstbreedtes in de pagina nagemeten). De Engelse labels (--lang en) zijn
niet live gemeten. Geen donkere modus en geen profielfoto's op Kiyoh, dus geen --invert/--avatar.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from overlay_common import _IGType, _card  # noqa: E402
from overlay_common import POSITIONS, SS, blur_name, _truncate, _video_width, _wrap_words, overlay_on_video  # noqa: E402

INTER = Path(__file__).resolve().parent / "fonts" / "Inter.ttf"
DP = 2.625
GOTHAM_REG = 1.044   # Inter-grootte t.o.v. Gotham Book (zelfde regelbreedte)
GOTHAM_BOLD = 1.03   # idem voor Gotham Bold

COLORS = {
    "card": (255, 255, 255, 255), "border": (218, 224, 231, 255), "title": (17, 24, 39, 255),
    "text": (98, 112, 132, 255), "dark": (17, 24, 39, 255), "star": (253, 199, 0, 255),
    "star_off": (209, 213, 219, 255), "chip": (216, 234, 205, 255), "chip_text": (0, 130, 54, 255),
    "button": (221, 104, 37, 255), "white": (255, 255, 255, 255),
}
BUBBLE = {"green": (104, 176, 61, 255), "orange": (221, 104, 38, 255), "red": (231, 60, 12, 255)}
# tekstballon van kiyoh.com (bubble-green.svg, viewBox 60x61); oranje/rood zijn dezelfde vorm
BUBBLE_PATH = (
    "M55.6902 15.1222C58.0296 19.3989 59.0811 24.0277 58.9789 28.5723L58.98 28.6024C58.8669 33.2646 57.5386 "
    "37.8368 55.1241 41.8511C53.8511 43.9693 52.2737 45.9339 50.4128 47.6693L50.4247 47.6847C48.3593 49.6941 "
    "46.2153 51.4054 44.0541 52.8562C39.4388 55.9599 34.7384 57.8881 30.4891 59.0762C21.7705 61.5111 14.9542 "
    "60.8216 14.6785 60.7498C14.6785 60.7498 18.7748 57.898 22.4375 54.3712C19.9834 53.745 17.6195 52.8133 "
    "15.4103 51.6027C12.6855 50.1068 10.1984 48.1824 8.07569 45.8658C6.60032 44.2535 5.29888 42.4542 4.21587 "
    "40.4756C3.44305 39.0618 2.81163 37.6104 2.31795 36.1442C-0.439239 27.9495 1.07222 19.1452 6.00612 "
    "12.2776C8.61973 8.6418 12.1904 5.54891 16.5957 3.37653C28.8454 -2.65651 43.5381 0.415754 52.086 "
    "10.0143C53.4564 11.5533 54.6703 13.2575 55.6902 15.1222Z"
)

LABELS = {
    "nl": {"iam": "Ik ben:", "rec": "Beveelt ons aan", "notrec": "Beveelt niet aan", "share": "Delen",
           "reply": "Reactie van {company}"},
    "en": {"iam": "I am:", "rec": "Recommends us", "notrec": "Does not recommend", "share": "Share",
           "reply": "Response from {company}"},
}

# maten in css-px (gemeten, kaart 380 breed)
BASE = {
    "width": 380, "radius": 14, "border": 1, "pad_bottom": 20,
    "bubble_x": 20, "bubble_y": 20, "bubble": 60, "score": 30,
    "col_x": 96, "col_w": 238,
    "stars_top": 20, "star": 27, "star_step": 33,
    "title_top": 55, "title": 16, "title_lh": 24, "after_title": 8,
    "text": 14, "line": 20, "block_gap": 12,
    "chip_h": 24, "chip_text": 12, "chip_pad": 8, "chip_icon": 12, "chip_icon_gap": 9,
    "sep_gap": 8, "meta_first": 13, "meta_step": 32, "meta": 12, "meta_lh": 16, "cal": 16, "cal_gap": 6,
    "btn_gap": 16, "btn_w": 84, "btn_h": 30, "btn_text": 13.5, "btn_icon": 11, "btn_icon_x": 13, "btn_text_x": 31,
    "reply_gap": 8, "reply_text_gap": 16,
}


def _font(size: float, weight: int) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(INTER), size)
    try:
        f.set_variation_by_axes([14, weight])  # opsz, wght
    except Exception:
        pass
    return f


def _baseline(top: float, lh: float, size: float) -> float:
    """Baseline van een tekstregel met line-height lh die op 'top' begint (Inter-metrics)."""
    return top + (lh - size * 1.21) / 2 + size * 0.97


def _path_points(d: str, steps: int = 16) -> list[tuple[float, float]]:
    """Absoluut SVG-pad (M/L/C/Z) naar een polygoon."""
    toks = re.findall(r"[MLCZ]|-?\d*\.?\d+(?:e-?\d+)?", d)
    pts, i, cmd, cur = [], 0, "M", (0.0, 0.0)
    while i < len(toks):
        if toks[i] in "MLCZ":
            cmd = toks[i]
            i += 1
            if cmd == "Z":
                continue
        nums = lambda n: [float(t) for t in toks[i:i + n]]  # noqa: E731
        if cmd in "ML":
            cur = tuple(nums(2))
            pts.append(cur)
            i += 2
        elif cmd == "C":
            x1, y1, x2, y2, x, y = nums(6)
            x0, y0 = cur
            for s in range(1, steps + 1):
                t = s / steps
                a, b, c, e = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t ** 2, t ** 3
                pts.append((a * x0 + b * x1 + c * x2 + e * x, a * y0 + b * y1 + c * y2 + e * y))
            cur = (x, y)
            i += 6
        else:
            i += 1
    return pts


def _bubble(size: int, color) -> Image.Image:
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    u = size / 61  # viewBox 60x61 in een vak van 60x60 (contain)
    ox = (size - 60 * u) / 2
    ImageDraw.Draw(im).polygon([(ox + x * u, y * u) for x, y in _path_points(BUBBLE_PATH)], fill=color)
    return im


def _star_pts(x, y, s):
    """Font Awesome-ster (iets afgerond) in een vak van s×s."""
    cx, cy, R, r = x + s / 2, y + s * 0.53, s * 0.5, s * 0.25
    return [(cx + (R if i % 2 == 0 else r) * math.cos(-math.pi / 2 + i * math.pi / 5),
             cy + (R if i % 2 == 0 else r) * math.sin(-math.pi / 2 + i * math.pi / 5)) for i in range(10)]


def _stars(canvas, x, y, size, step, value, on, off, lw):
    d = ImageDraw.Draw(canvas)
    for i in range(5):
        sx = x + i * step
        pts = _star_pts(sx, y, size)
        fill = max(0.0, min(1.0, value - i))
        if fill < 1:
            d.polygon(pts, outline=off, width=lw)  # lege ster = grijze omlijning
        if fill > 0:
            layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
            ImageDraw.Draw(layer).polygon(pts, fill=on)
            if fill < 1:
                ImageDraw.Draw(layer).rectangle((sx + size * fill, 0, canvas.width, canvas.height), fill=(0, 0, 0, 0))
            canvas.alpha_composite(layer)


def _icon_thumb(d, x, y, s, col, w, down=False):
    """Duimpje (lucide 'thumbs-up'), in een vak van s×s; down=True spiegelt verticaal."""
    u = s / 12
    pts = [(3.5, 5), (3.5, 11)]
    hand = [(7.5, 2.9), (7, 5), (9.9, 5), (10.6, 5.4), (10.9, 6.3), (9.7, 10.3), (8.8, 11), (2, 11), (1, 10),
            (1, 6), (2, 5), (3.4, 5), (4.3, 4.4), (6, 1), (7.2, 1.6), (7.5, 2.9)]
    f = (lambda px, py: (x + px * u, y + (12 - py if down else py) * u))
    d.line([f(*p) for p in pts], fill=col, width=w)
    d.line([f(*p) for p in hand], fill=col, width=w, joint="curve")


def _icon_calendar(d, x, y, s, col, w):
    u = s / 16
    d.rounded_rectangle((x + 2 * u, y + 3 * u, x + 14 * u, y + 14.5 * u), radius=2 * u, outline=col, width=w)
    d.line([(x + 2 * u, y + 6.8 * u), (x + 14 * u, y + 6.8 * u)], fill=col, width=w)
    for px in (5.3, 10.7):
        d.line([(x + px * u, y + 1.3 * u), (x + px * u, y + 4.5 * u)], fill=col, width=w)


def _icon_share(d, x, y, s, col):
    u = s / 11
    r = 1.9 * u
    pts = [(8.6, 2), (2.2, 5.5), (8.6, 9)]
    d.line([(x + pts[0][0] * u, y + pts[0][1] * u), (x + pts[1][0] * u, y + pts[1][1] * u),
            (x + pts[2][0] * u, y + pts[2][1] * u)], fill=col, width=max(1, int(1.2 * u)))
    for px, py in pts:
        d.ellipse((x + px * u - r, y + py * u - r, x + px * u + r, y + py * u + r), fill=col)


def render_kiyoh_review(
    name: str,
    comment: str,
    *,
    score: int = 10,
    title: str | None = None,
    place: str | None = None,
    date: str | None = None,
    ik_ben: str | None = None,
    recommended: bool | None = True,
    reply: str | None = None,
    company: str = "het bedrijf",
    share: bool = True,
    lang: str = "nl",
    scale: float = 1.0,
    width: int | None = None,
    max_lines: int | None = None,
    shadow: bool = True,
    square: bool = False,
    blur: bool | str = False,
) -> Image.Image:
    """
    score        cijfer 1–10 in het ballonnetje; sterren = score / 2
    ik_ben       antwoord onder "Ik ben:", bv. "Vaker klant geweest" / "Eerste keer klant"
    recommended  True = "Beveelt ons aan", False = "Beveelt niet aan", None = geen label
    reply        reactie van het bedrijf ("Reactie van {company}")
    """
    c = COLORS
    L = LABELS.get(lang, LABELS["nl"])
    k = scale * SS * DP
    s = {key: v * k for key, v in BASE.items()}
    if width:
        s["width"] = width * scale * SS
        s["col_w"] = s["width"] - (BASE["width"] - BASE["col_w"]) * k
    score = max(1, min(10, int(round(score))))

    f_score = _font(s["score"] * 1.02, 700)
    f_title = _IGType(_font(s["title"] * GOTHAM_BOLD, 700), s["title"])
    f_text = _IGType(_font(s["text"] * GOTHAM_REG, 380), s["text"])
    f_iam = _font(s["text"] * GOTHAM_REG, 500)
    f_chip = _font(s["chip_text"] * GOTHAM_REG, 400)
    f_meta = _font(s["meta"] * GOTHAM_REG, 400)
    f_name = _IGType(_font(s["meta"] * GOTHAM_BOLD, 700), s["meta"])
    f_btn = _font(s["btn_text"] * GOTHAM_REG, 500)
    f_reply = _IGType(_font(s["text"] * GOTHAM_REG, 380), s["text"])

    cw = s["col_w"]
    tlines = _wrap_words(title.strip(), f_title, cw) if title else []
    lines = _truncate(_wrap_words(comment.strip(), f_text, cw), f_text, cw, max_lines) if comment else []
    ilines = _wrap_words(ik_ben.strip(), f_text, cw) if ik_ben else []
    rh = _wrap_words(L["reply"].format(company=company), f_title, cw) if reply else []
    rlines = _wrap_words(reply.strip(), f_reply, cw) if reply else []

    # verticale opbouw (relatief aan de kaart)
    y = s["title_top"]
    y_title = []
    for _ in tlines:
        y_title.append(y)
        y += s["title_lh"]
    if tlines and lines:
        y += s["after_title"]
    y_text = []
    for _ in lines:
        y_text.append(y)
        y += s["line"]
    y_iam = None
    if ilines:
        y += s["block_gap"]
        y_iam = y
        y += s["line"] * (1 + len(ilines))
    y_chip = None
    if recommended is not None:
        y += s["block_gap"]
        y_chip = y
        y += s["chip_h"]
    y_sep = y + s["sep_gap"]
    metas = [m for m in (("date", date), ("name", name), ("place", place)) if m[1]]
    y_meta = [y_sep + s["meta_first"] + i * s["meta_step"] for i in range(len(metas))]
    y = (y_meta[-1] + s["meta_lh"]) if metas else y_sep
    y_btn = None
    if share:
        y_btn = y + s["btn_gap"]
        y = y_btn + s["btn_h"]
    if rlines:
        y_rh = y + s["reply_gap"]
        y_rt = y_rh + len(rh) * s["title_lh"] + s["reply_text_gap"]
        y = y_rt + len(rlines) * s["line"]
    y = max(y, s["bubble_y"] + s["bubble"])
    W, H = s["width"], y + s["pad_bottom"]

    radius = 0 if square else int(s["radius"])
    canvas, m = _card(int(W), int(H), radius, scale * SS, c["border"], shadow)
    bw = max(1, int(round(s["border"])))
    ImageDraw.Draw(canvas).rounded_rectangle((m + bw, m + bw, m + int(W) - 1 - bw, m + int(H) - 1 - bw),
                                             radius=max(0, radius - bw), fill=c["card"])
    d = ImageDraw.Draw(canvas)
    ox, oy = m, m
    cx = ox + s["col_x"]

    # ballon + cijfer
    col = BUBBLE["green"] if score >= 7 else BUBBLE["orange"] if score >= 5 else BUBBLE["red"]
    bs = int(s["bubble"])
    canvas.alpha_composite(_bubble(bs, col), (int(ox + s["bubble_x"]), int(oy + s["bubble_y"])))
    d.text((ox + s["bubble_x"] + bs / 2, oy + s["bubble_y"] + bs / 2), str(score), font=f_score,
           fill=c["white"], anchor="mm")

    # sterren
    _stars(canvas, cx, oy + s["stars_top"], s["star"], s["star_step"], score / 2, c["star"], c["star_off"],
           max(1, int(1.6 * k)))

    # titel + tekst
    for top, line in zip(y_title, tlines):
        f_title.draw(canvas, cx, oy + _baseline(top, s["title_lh"], s["title"]), line, c["title"])
    for top, line in zip(y_text, lines):
        f_text.draw(canvas, cx, oy + _baseline(top, s["line"], s["text"]), line, c["text"])
    if y_iam is not None:
        d.text((cx, oy + _baseline(y_iam, s["line"], s["text"])), L["iam"], font=f_iam, fill=c["dark"], anchor="ls")
        for n, line in enumerate(ilines):
            f_text.draw(canvas, cx, oy + _baseline(y_iam + (n + 1) * s["line"], s["line"], s["text"]), line, c["text"])

    # label aanbevolen
    if y_chip is not None:
        label = L["rec"] if recommended else L["notrec"]
        chw = s["chip_pad"] * 2 + s["chip_icon"] + s["chip_icon_gap"] + f_chip.getlength(label)
        top = oy + y_chip
        d.rounded_rectangle((cx, top, cx + chw, top + s["chip_h"]), radius=int(4 * k), fill=c["chip"])
        _icon_thumb(d, cx + s["chip_pad"], top + (s["chip_h"] - s["chip_icon"]) / 2, s["chip_icon"],
                    c["dark"], max(1, int(1.0 * k)), down=not recommended)
        d.text((cx + s["chip_pad"] + s["chip_icon"] + s["chip_icon_gap"], _baseline(top, s["chip_h"], s["chip_text"])),
               label, font=f_chip, fill=c["chip_text"], anchor="ls")

    # lijntje + datum / naam / plaats
    d.line([(cx, oy + y_sep), (cx + cw, oy + y_sep)], fill=c["border"], width=max(1, int(k)))
    for (kind, val), top in zip(metas, y_meta):
        base = oy + _baseline(top, s["meta_lh"], s["meta"])
        if kind == "date":
            _icon_calendar(d, cx, oy + top, s["cal"], c["dark"], max(1, int(1.2 * k)))
            d.text((cx + s["cal"] + s["cal_gap"], base), val, font=f_meta, fill=c["dark"], anchor="ls")
        elif kind == "name":
            f_name.draw(canvas, cx, base, val, c["dark"])
            if blur:
                blur_name(canvas, f_name, cx, base, val, val, blur)
        else:
            d.text((cx, base), val, font=f_meta, fill=c["dark"], anchor="ls")

    # knop Delen (rechts uitgelijnd met de tekstkolom)
    if y_btn is not None:
        bx, by = cx + cw - s["btn_w"], oy + y_btn
        d.rounded_rectangle((bx, by, bx + s["btn_w"], by + s["btn_h"]), radius=int(s["btn_h"] / 2), fill=c["button"])
        _icon_share(d, bx + s["btn_icon_x"], by + (s["btn_h"] - s["btn_icon"]) / 2, s["btn_icon"], c["white"])
        d.text((bx + s["btn_text_x"], _baseline(by, s["btn_h"], s["btn_text"])), L["share"], font=f_btn,
               fill=c["white"], anchor="ls")

    # reactie van het bedrijf
    if rlines:
        for n, line in enumerate(rh):
            f_title.draw(canvas, cx, oy + _baseline(y_rh + n * s["title_lh"], s["title_lh"], s["title"]), line, c["title"])
        for n, line in enumerate(rlines):
            f_reply.draw(canvas, cx, oy + _baseline(y_rt + n * s["line"], s["line"], s["text"]), line, c["dark"])

    return canvas.resize((max(1, canvas.width // SS), max(1, canvas.height // SS)), Image.BOX)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Kiyoh review renderen (PNG of over video).")
    p.add_argument("-n", "--name", help="naam van de schrijver")
    p.add_argument("-c", "--comment", help="reviewtekst")
    p.add_argument("-t", "--title", help="titel van de review (vet)")
    p.add_argument("-s", "--score", type=int, default=10, help="cijfer 1–10")
    p.add_argument("-o", "--out")
    p.add_argument("--place", help="woonplaats onder de naam")
    p.add_argument("--date", help='bv. "27 november 2026"')
    p.add_argument("--ik-ben", help='antwoord onder "Ik ben:", bv. "Vaker klant geweest"')
    p.add_argument("--not-recommended", action="store_true", help='label "Beveelt niet aan"')
    p.add_argument("--no-recommend", action="store_true", help="zonder aanbevelingslabel")
    p.add_argument("--reply", help="reactie van het bedrijf")
    p.add_argument("--company", default="het bedrijf")
    p.add_argument("--no-share", action="store_true", help="zonder knop Delen")
    p.add_argument("--lang", choices=list(LABELS), default="nl")
    p.add_argument("--no-shadow", action="store_true")
    p.add_argument("--square", action="store_true", help="vierkante hoeken, zoals een screenshot")
    p.add_argument("--blur-name", nargs="?", const="all", choices=["all", "last"])
    p.add_argument("--scale", type=float)
    p.add_argument("--width", type=int, help="kaartbreedte in css-px (standaard 380 = 998 px)")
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
        jobs = [{"name": args.name, "comment": args.comment, "out": args.out,
                 "video": args.video, "start": args.start, "end": args.end}]
    for job in jobs:
        video = Path(job["video"]) if job.get("video") else None
        scale = job.get("scale") or args.scale or (_video_width(video) / 1080 * 0.92 if video else 1.0)
        g = lambda key, default=None: job.get(key, getattr(args, key, default))  # noqa: E731
        rec = job.get("recommended", None if args.no_recommend else not args.not_recommended)
        img = render_kiyoh_review(
            job["name"], job["comment"], score=g("score"), title=g("title"), place=g("place"), date=g("date"),
            ik_ben=g("ik_ben"), recommended=rec, reply=g("reply"), company=g("company"),
            share=not g("no_share"), lang=g("lang"), scale=scale, width=g("width"), max_lines=g("max_lines"),
            shadow=not g("no_shadow"), square=g("square"), blur=g("blur_name"),
        )
        out = Path(job["out"])
        if video:
            png = out.with_suffix(".review.png")
            img.save(png)
            overlay_on_video(png, video, out, job.get("start"), job.get("end"), job.get("position", args.position))
            print(f"✓ {out}  (review: {png})")
        else:
            img.save(out)
            print(f"✓ {out}  ({img.width}×{img.height})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

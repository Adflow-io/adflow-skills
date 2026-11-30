#!/usr/bin/env python3
"""
bol.com review — herbruikbaar component (klantreview van een bol-productpagina, mobiele weergave nov 2026).

Kleine gele sterren, vette titel, grijze metaregel(s) "datum • leeftijd • woonplaats • Heeft dit
artikel gekocht • naam" (breekt per onderdeel af, zoals bol), plus- en minpunten met groen "+" en
rood "−" in een rondje, de reviewtekst en onderaan de knoppen met duim omhoog/omlaag + aantallen en
"Review melden". Optioneel een reactie van de verkoper (niet live gezien, geschat).

Op bol staat een review los in een lijst (geen kaart); wij tekenen hem op een witte kaart.

Gebruik als CLI:
    python3 scripts/bol_review.py -n "Sanne" -s 5 -t "Doet wat het belooft" -c "Fijn product." --date "30 november 2026" -o b.png
    python3 scripts/bol_review.py -n "..." -c "..." --age "30-39 jaar" --place "Utrecht" --pro "Goede prijs/kwaliteit" \\
        --pro "Makkelijk schoon te maken" --con "Wat groot" --helpful 12 --unhelpful 1 -o b.png
    python3 scripts/bol_review.py -n "..." -c "..." --reply "Dank je wel!" --company "Merknaam" -o b.png
    python3 scripts/bol_review.py -n "..." -c "..." --video in.mp4 -o out.mp4 --start 0 --end 3
    python3 scripts/bol_review.py --batch reviews.json

Maten, kleuren (oklch omgerekend) en gewichten gemeten in de DOM van een bol.com-productpagina op
412 css-px breed (29-11-2026), omgerekend naar 1080 px breed (1 css-px = 2.625 px, schaal 1.0).
bol gebruikt Graphik (niet vrij); wij Inter op 98,4% van de grootte (tekstbreedtes in de pagina
nagemeten). Kaartpadding (16), afstand tussen meerdere plus/minpunten (8) en de verkopersreactie zijn
geschat. bol heeft geen Engelse site, geen donkere modus op het web en geen profielfoto's bij reviews,
dus alleen Nederlandse labels en geen --invert/--avatar.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from overlay_common import _IGType, _card  # noqa: E402
from overlay_common import POSITIONS, SS, blur_name, _truncate, _video_width, _wrap_words, overlay_on_video  # noqa: E402

INTER = Path(__file__).resolve().parent / "fonts" / "Inter.ttf"
DP = 2.625
GRAPHIK = 0.984  # Inter-grootte t.o.v. Graphik (zelfde regelbreedte)

COLORS = {
    "card": (255, 255, 255, 255), "text": (19, 19, 19, 255), "meta": (109, 109, 109, 255),
    "border": (216, 216, 216, 255), "star": (253, 181, 1, 255), "star_off": (233, 233, 233, 255),
    "pro_bg": (188, 237, 210, 255), "pro_fg": (5, 111, 75, 255),
    "con_bg": (255, 222, 226, 255), "con_fg": (204, 7, 32, 255), "reply_bg": (245, 245, 245, 255),
}
LABELS = {"nl": {"bought": "Heeft dit artikel gekocht", "report": "Review melden", "reply": "Reactie van {company}"}}
# bol-ster (afgeronde punten), viewBox 24
STAR_PATH = [(12, 1.0), (14.86, 7.35), (21.24, 8.28), (16.62, 12.79), (17.71, 19.15), (12, 16.15),
             (6.29, 19.15), (7.38, 12.79), (2.76, 8.28), (9.14, 7.35)]

# maten in css-px (gemeten; pad/pro_gap/reply geschat)
BASE = {
    "width": 380, "pad": 16, "radius": 12,
    "star": 12, "star_step": 13,
    "title_gap": 12, "title": 14, "title_lh": 20,
    "meta": 12, "meta_lh": 16,
    "pro_gap": 12, "pro_row": 24, "pro_space": 8, "pro_icon": 16, "pro_text_x": 36,
    "text_gap_pro": 24, "text_gap": 12, "text": 14, "line": 20,
    "btn_gap": 12, "btn_h": 36, "btn_pad": 16, "btn_icon": 16, "btn_icon_gap": 8, "btn_space": 8,
    "reply_gap": 12, "reply_pad": 12, "reply_radius": 8,
}


def _font(size: float, weight: int) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(INTER), size * GRAPHIK)
    try:
        f.set_variation_by_axes([14, weight])  # opsz, wght
    except Exception:
        pass
    return f


def _baseline(top: float, lh: float, size: float) -> float:
    """Baseline van een tekstregel met line-height lh die op 'top' begint (Inter-metrics)."""
    return top + (lh - size * 1.21) / 2 + size * 0.97


def _star(d, x, y, s, fill):
    u = s / 24
    d.polygon([(x + px * u, y + py * u) for px, py in STAR_PATH], fill=fill)


def _meta_lines(items: list[str], font, max_w: float) -> list[list[str]]:
    """Onderdelen met ' • ' erachter; afbreken per onderdeel (bol laat de punt achteraan staan)."""
    parts = [it + (" • " if i < len(items) - 1 else "") for i, it in enumerate(items)]
    lines, cur, w = [], [], 0.0
    for part in parts:
        pw = font.width(part.rstrip())
        if cur and w + pw > max_w:
            lines.append(cur)
            cur, w = [], 0.0
        cur.append(part)
        w += font.width(part)
    if cur:
        lines.append(cur)
    return lines


def _thumb(d, x, y, s, col, w, down=False):
    """Duimpje (outline) in een vak van s×s; down=True spiegelt verticaal."""
    u = s / 16
    f = (lambda px, py: (x + px * u, y + (16 - py if down else py) * u))
    d.line([f(1.5, 7.5), f(1.5, 14), f(4.5, 14)], fill=col, width=w, joint="curve")
    d.line([f(4.5, 7), f(4.5, 14.5)], fill=col, width=w)
    d.line([f(4.5, 7), f(7.5, 1.5), f(8.8, 1.8), f(9.5, 3.5), f(9, 6.5), f(13.3, 6.5), f(14.5, 7.8), f(13.2, 13.6),
            f(12, 14.5), f(4.5, 14.5)], fill=col, width=w, joint="curve")


def render_bol_review(
    name: str | None,
    comment: str,
    *,
    stars: int = 5,
    title: str | None = None,
    date: str | None = None,
    age: str | None = None,
    place: str | None = None,
    bought: bool = True,
    pros: list[str] | None = None,
    cons: list[str] | None = None,
    helpful: int | None = 0,
    unhelpful: int | None = 0,
    actions: bool = True,
    reply: str | None = None,
    company: str = "de verkoper",
    lang: str = "nl",
    scale: float = 1.0,
    width: int | None = None,
    max_lines: int | None = None,
    shadow: bool = True,
    square: bool = False,
    blur: bool | str = False,
) -> Image.Image:
    """
    pros / cons   lijsten met plus- en minpunten (groen + / rood −)
    bought        "Heeft dit artikel gekocht" in de metaregel
    helpful       aantallen naast duim omhoog / omlaag; actions=False laat de knoppenrij weg
    reply         reactie van de verkoper (geschatte stijl: grijs blok)
    """
    c = COLORS
    L = LABELS["nl"]
    k = scale * SS * DP
    s = {key: v * k for key, v in BASE.items()}
    if width:
        s["width"] = width * scale * SS
    W, P = s["width"], s["pad"]
    tw = W - 2 * P

    f_title = _IGType(_font(s["title"], 600), s["title"])
    f_meta = _IGType(_font(s["meta"], 400), s["meta"])
    f_text = _IGType(_font(s["text"], 400), s["text"])
    f_bold = _font(s["text"], 600)
    f_btn = _font(s["text"], 400)

    tlines = _wrap_words(title.strip(), f_title, tw) if title else []
    items = [x for x in (date, age, place, L["bought"] if bought else None, name) if x]
    mlines = _meta_lines(items, f_meta, tw)
    rows = [("pro", t) for t in (pros or [])] + [("con", t) for t in (cons or [])]
    rows = [(kind, _wrap_words(t, f_text, tw - s["pro_text_x"])) for kind, t in rows]
    lines = _truncate(_wrap_words(comment.strip(), f_text, tw), f_text, tw, max_lines) if comment else []
    rlines = _wrap_words(reply.strip(), f_text, tw - 2 * s["reply_pad"]) if reply else []

    # verticale opbouw (binnenkant kaart)
    y = s["star"]
    y_title = []
    for _ in tlines:
        y_title.append(y)
        y += s["title_lh"]
    y_meta = []
    for _ in mlines:
        y_meta.append(y)
        y += s["meta_lh"]
    y_rows = []
    if rows:
        y += s["pro_gap"]
        for i, (_, rl) in enumerate(rows):
            y_rows.append(y)
            y += max(s["pro_row"], len(rl) * s["line"] + 2 * k) + (s["pro_space"] if i < len(rows) - 1 else 0)
    if lines:
        y += s["text_gap_pro"] if rows else s["text_gap"]
    y_text = []
    for _ in lines:
        y_text.append(y)
        y += s["line"]
    if rlines:
        y_reply = y + s["reply_gap"]
        y = y_reply + 2 * s["reply_pad"] + (1 + len(rlines)) * s["line"]
    if actions:
        y_btn = y + s["btn_gap"]
        y = y_btn + s["btn_h"]
    H = y + 2 * P

    radius = 0 if square else int(s["radius"])
    canvas, m = _card(int(W), int(H), radius, scale * SS, c["card"], shadow)
    d = ImageDraw.Draw(canvas)
    ox, oy = m + P, m + P
    right = m + W - P

    for i in range(5):
        _star(d, ox + i * s["star_step"], oy, s["star"], c["star"] if i < stars else c["star_off"])
    for top, line in zip(y_title, tlines):
        f_title.draw(canvas, ox, oy + _baseline(top, s["title_lh"], s["title"]), line, c["text"])
    for top, parts in zip(y_meta, mlines):
        x = ox
        base = oy + _baseline(top, s["meta_lh"], s["meta"])
        for part in parts:
            f_meta.draw(canvas, x, base, part, c["meta"])
            if blur and name and part.startswith(name) and part.rstrip(" •") == name:
                blur_name(canvas, f_meta, x, base, name, name, blur)
            x += f_meta.width(part)

    # plus- en minpunten
    lw = max(1, int(1.6 * k))
    for top, (kind, rl) in zip(y_rows, rows):
        bg, fg = (c["pro_bg"], c["pro_fg"]) if kind == "pro" else (c["con_bg"], c["con_fg"])
        ty = oy + top
        d.ellipse((ox, ty, ox + s["pro_row"], ty + s["pro_row"]), fill=bg)
        cx, cy, a = ox + s["pro_row"] / 2, ty + s["pro_row"] / 2, s["pro_icon"] * 0.29
        d.line([(cx - a, cy), (cx + a, cy)], fill=fg, width=lw)
        if kind == "pro":
            d.line([(cx, cy - a), (cx, cy + a)], fill=fg, width=lw)
        for n, line in enumerate(rl):
            f_text.draw(canvas, ox + s["pro_text_x"], oy + _baseline(top + 2 * k + n * s["line"], s["line"], s["text"]),
                        line, c["text"])

    for top, line in zip(y_text, lines):
        f_text.draw(canvas, ox, oy + _baseline(top, s["line"], s["text"]), line, c["text"])

    if rlines:
        ry = oy + y_reply
        d.rounded_rectangle((ox, ry, right, ry + 2 * s["reply_pad"] + (1 + len(rlines)) * s["line"]),
                            radius=int(s["reply_radius"]), fill=c["reply_bg"])
        rx = ox + s["reply_pad"]
        d.text((rx, _baseline(ry + s["reply_pad"], s["line"], s["text"])), L["reply"].format(company=company),
               font=f_bold, fill=c["text"], anchor="ls")
        for n, line in enumerate(rlines):
            f_text.draw(canvas, rx, _baseline(ry + s["reply_pad"] + (n + 1) * s["line"], s["line"], s["text"]),
                        line, c["text"])

    # knoppen
    if actions:
        by = oy + y_btn
        x = ox
        for val, down in ((helpful, False), (unhelpful, True)):
            txt = str(val or 0)
            bw = s["btn_pad"] * 2 + s["btn_icon"] + s["btn_icon_gap"] + f_bold.getlength(txt)
            d.rounded_rectangle((x, by, x + bw, by + s["btn_h"]), radius=int(s["btn_h"] / 2), fill=c["card"],
                                outline=c["border"], width=max(1, int(k)))
            _thumb(d, x + s["btn_pad"], by + (s["btn_h"] - s["btn_icon"]) / 2, s["btn_icon"], c["text"],
                   max(1, int(1.3 * k)), down)
            d.text((x + s["btn_pad"] + s["btn_icon"] + s["btn_icon_gap"], _baseline(by, s["btn_h"], s["text"])), txt,
                   font=f_bold, fill=c["text"], anchor="ls")
            x += bw + s["btn_space"]
        base = _baseline(by, s["btn_h"], s["text"])
        d.text((right, base), L["report"], font=f_btn, fill=c["text"], anchor="rs")
        uw = f_btn.getlength(L["report"])
        d.line([(right - uw, base + 3 * k), (right, base + 3 * k)], fill=c["text"], width=max(1, int(k)))

    return canvas.resize((max(1, canvas.width // SS), max(1, canvas.height // SS)), Image.BOX)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="bol.com review renderen (PNG of over video).")
    p.add_argument("-n", "--name", help="naam/schermnaam van de schrijver (laatste onderdeel van de metaregel)")
    p.add_argument("-c", "--comment", help="reviewtekst")
    p.add_argument("-t", "--title", help="titel van de review (vet)")
    p.add_argument("-s", "--stars", type=int, default=5)
    p.add_argument("-o", "--out")
    p.add_argument("--date", help='bv. "30 november 2026"')
    p.add_argument("--age", help='bv. "30-39 jaar"')
    p.add_argument("--place", help="woonplaats")
    p.add_argument("--not-bought", action="store_true", help='zonder "Heeft dit artikel gekocht"')
    p.add_argument("--pro", action="append", help="pluspunt (mag vaker)")
    p.add_argument("--con", action="append", help="minpunt (mag vaker)")
    p.add_argument("--helpful", type=int, default=0, help="aantal duim omhoog")
    p.add_argument("--unhelpful", type=int, default=0, help="aantal duim omlaag")
    p.add_argument("--no-actions", action="store_true", help="zonder knoppenrij")
    p.add_argument("--reply", help="reactie van de verkoper (geschatte stijl)")
    p.add_argument("--company", default="de verkoper")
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
        if not (args.comment and args.out):
            p.error("--comment en --out zijn verplicht (of gebruik --batch)")
        jobs = [{"name": args.name, "comment": args.comment, "out": args.out,
                 "video": args.video, "start": args.start, "end": args.end}]
    for job in jobs:
        video = Path(job["video"]) if job.get("video") else None
        scale = job.get("scale") or args.scale or (_video_width(video) / 1080 * 0.92 if video else 1.0)
        g = lambda key, default=None: job.get(key, getattr(args, key, default))  # noqa: E731
        img = render_bol_review(
            job.get("name"), job["comment"], stars=g("stars"), title=g("title"), date=g("date"), age=g("age"),
            place=g("place"), bought=job.get("bought", not args.not_bought), pros=job.get("pros", args.pro),
            cons=job.get("cons", args.con), helpful=g("helpful"), unhelpful=g("unhelpful"),
            actions=not g("no_actions"), reply=g("reply"), company=g("company"), lang=g("lang"), scale=scale,
            width=g("width"), max_lines=g("max_lines"), shadow=not g("no_shadow"), square=g("square"),
            blur=g("blur_name"),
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

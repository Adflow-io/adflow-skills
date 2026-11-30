#!/usr/bin/env python3
"""
Feedback Company review — herbruikbaar component (losse reviewkaart, feedbackcompany.com, mobiel nov 2026).

Witte kaart met dun grijs randje: naam met lijntje eronder, vijf grote sterren (cijfer / 2, halve
sterren mogelijk) met het cijfer "8/10" ernaast, de reviewtekst (optioneel ingekort met "Lees meer"),
en onder een lijntje "Gepubliceerd op 22-11-2026". Optioneel het antwoord van het bedrijf in een
mintgroen blok met groene rand links ("Antwoord <bedrijf>") en "Geantwoord op <datum>".

Gebruik als CLI:
    python3 scripts/feedbackcompany_review.py -n "Sanne de Vries" -s 9 -c "Snel geleverd!" --date "22-11-2026" -o fc.png
    python3 scripts/feedbackcompany_review.py -n "..." -c "..." -s 6 --reply "Dank je wel!" --company "Merknaam" \\
        --reply-date "23-11-2026" -o fc.png
    python3 scripts/feedbackcompany_review.py -n "..." -c "lange tekst" --max-lines 3 -o fc.png   # met "Lees meer"
    python3 scripts/feedbackcompany_review.py -n "..." -c "..." --lang en -o fc.png     # "Published on", "Answer ..."
    python3 scripts/feedbackcompany_review.py -n "..." -c "..." --video in.mp4 -o out.mp4 --start 0 --end 3
    python3 scripts/feedbackcompany_review.py --batch reviews.json

Maten, kleuren, gewichten en de sterren (SVG's van de site) gemeten in de DOM van
feedbackcompany.com/nl-nl/reviews/... op 412 css-px breed (29-11-2026), omgerekend naar 1080 px breed
(1 css-px = 2.625 px, schaal 1.0). De site gebruikt Open Sans, dat zit vrij in scripts/fonts (zelfde
regelafbreking). Labels nl/en/de gemeten op de site; fr "Répondu le" en de kleur van "Lees meer"
geschat. "Ik beveel dit bedrijf aan" staat (nov 2026) niet bij de losse reviews op de site, dus niet
opgenomen. Geen donkere modus en geen profielfoto's, dus geen --invert/--avatar.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from overlay_common import _IGType, _card  # noqa: E402
from overlay_common import POSITIONS, SS, blur_name, _truncate, _video_width, _wrap_words, overlay_on_video  # noqa: E402

OPENSANS = Path(__file__).resolve().parent / "fonts" / "OpenSans.ttf"
DP = 2.625

COLORS = {
    "card": (255, 255, 255, 255), "border": (229, 229, 234, 255), "text": (0, 0, 0, 255),
    "meta": (199, 199, 204, 255), "star": (254, 205, 88, 255), "star_off": (229, 229, 234, 255),
    "reply_bg": (235, 255, 249, 255), "reply_bar": (53, 255, 198, 255), "link": (76, 139, 245, 255),
}
LABELS = {
    "nl": {"published": "Gepubliceerd op", "answer": "Antwoord {company}", "answered": "Geantwoord op", "more": "Lees meer"},
    "en": {"published": "Published on", "answer": "Answer {company}", "answered": "Answered on", "more": "Read more"},
    "de": {"published": "Veröffentlicht am", "answer": "Antwort {company}", "answered": "Beantwortet am", "more": "Mehr lesen"},
    "fr": {"published": "Publié le", "answer": "Réponse {company}", "answered": "Répondu le", "more": "Lire la suite"},
}
# ster van de site (star-1.svg, viewBox 36)
STAR = [(29.4225, 36), (25.1084, 22.2653), (36, 13.6976), (22.3933, 13.6976), (18, 0), (13.6067, 13.6976),
        (0, 13.6976), (10.8916, 22.2653), (6.57749, 36), (18, 27.6779)]

# maten in css-px (gemeten, kaart 372 breed)
BASE = {
    "width": 372, "pad": 17, "radius": 8, "border": 1,
    "name": 14, "name_lh": 20, "name_pb": 8, "header_mb": 8,
    "star": 36, "score": 18, "score_lh": 28, "score_gap": 12, "score_dy": 6, "stars_mb": 16,
    "text": 16, "line": 26, "text_w": 310,
    "pub_gap": 24, "pub_pt": 12, "meta": 12, "meta_lh": 16,
    "reply_gap": 12, "reply_box_gap": 24, "reply_bar": 4, "reply_pad": 16, "reply_head_lh": 24, "reply_head_gap": 8,
    "answered_gap": 16,
}


def _font(size: float, weight: int) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(OPENSANS), size)
    try:
        f.set_variation_by_axes([weight, 100])  # wght, wdth
    except Exception:
        pass
    return f


def _baseline(top: float, lh: float, size: float) -> float:
    """Baseline van een tekstregel met line-height lh die op 'top' begint (Open Sans-metrics)."""
    return top + (lh - size * 1.362) / 2 + size * 1.069


def _star(canvas, x, y, s, fill, on, off):
    u = s / 36
    pts = [(x + px * u, y + py * u) for px, py in STAR]
    ImageDraw.Draw(canvas).polygon(pts, fill=off)
    if fill > 0:
        layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer).polygon(pts, fill=on)
        if fill < 1:
            ImageDraw.Draw(layer).rectangle((x + s * fill, 0, canvas.width, canvas.height), fill=(0, 0, 0, 0))
        canvas.alpha_composite(layer)


def render_feedbackcompany_review(
    name: str,
    comment: str,
    *,
    score: float = 10,
    date: str | None = None,
    reply: str | None = None,
    company: str = "het bedrijf",
    reply_date: str | None = None,
    lang: str = "nl",
    scale: float = 1.0,
    width: int | None = None,
    max_lines: int | None = None,
    shadow: bool = True,
    square: bool = False,
    blur: bool | str = False,
) -> Image.Image:
    """
    score       cijfer 1–10 ("8/10" naast de sterren); sterren = score / 2, afgerond op een halve
    date        datum achter "Gepubliceerd op", bv. "22-11-2026"
    max_lines   tekst inkorten met "…" en daaronder "Lees meer" (zoals de site)
    reply       antwoord van het bedrijf; reply_date achter "Geantwoord op"
    """
    c = COLORS
    L = LABELS.get(lang, LABELS["nl"])
    k = scale * SS * DP
    s = {key: v * k for key, v in BASE.items()}
    if width:
        s["width"] = width * scale * SS
        s["text_w"] = s["width"] - (BASE["width"] - BASE["text_w"]) * k
    W, P = s["width"], s["pad"]
    cw = W - 2 * P
    score_txt = (f"{score:g}" if isinstance(score, (int, float)) else str(score)).replace(".", ",") + "/10"
    try:
        stars = round(float(str(score).replace(",", ".")) / 2 * 2) / 2
    except ValueError:
        stars = 5

    f_name = _IGType(_font(s["name"], 400), s["name"])
    f_score = _font(s["score"], 700)
    f_text = _IGType(_font(s["text"], 400), s["text"])
    f_meta = _font(s["meta"], 400)
    f_head = _IGType(_font(s["text"], 600), s["text"])

    full = _wrap_words(comment.strip(), f_text, s["text_w"]) if comment else []
    lines = _truncate(full, f_text, s["text_w"], max_lines)
    more = len(lines) < len(full)
    rw = cw - s["reply_bar"] - 2 * s["reply_pad"]
    rh = _wrap_words(L["answer"].format(company=company), f_head, rw) if reply else []
    rlines = _wrap_words(reply.strip(), f_text, rw) if reply else []

    # verticale opbouw (binnenkant kaart)
    y_rule = s["name_lh"] + s["name_pb"]
    y_stars = y_rule + 1 * k + s["header_mb"]
    y = y_stars + s["star"] + s["stars_mb"]
    y_text = []
    for _ in lines:
        y_text.append(y)
        y += s["line"]
    if more:
        y_more = y
        y += s["line"]
    if not lines:
        y -= s["stars_mb"]
    y_pub = y + s["pub_gap"]
    y = y_pub + 1 * k + s["pub_pt"] + s["meta_lh"]
    if rlines:
        y_rrule = y + s["reply_gap"]
        y_box = y_rrule + s["reply_box_gap"]
        y_rh = y_box + s["reply_pad"]
        y_rt = y_rh + len(rh) * s["reply_head_lh"] + s["reply_head_gap"]
        y_box_end = y_rt + len(rlines) * s["line"] + s["reply_pad"]
        y = y_box_end
        if reply_date:
            y_ans = y + s["answered_gap"]
            y = y_ans + s["meta_lh"]
    H = y + 2 * P

    radius = 0 if square else int(s["radius"])
    canvas, m = _card(int(W), int(H), radius, scale * SS, c["border"], shadow)
    bw = max(1, int(round(s["border"])))
    ImageDraw.Draw(canvas).rounded_rectangle((m + bw, m + bw, m + int(W) - 1 - bw, m + int(H) - 1 - bw),
                                             radius=max(0, radius - bw), fill=c["card"])
    d = ImageDraw.Draw(canvas)
    ox, oy = m + P, m + P
    lw = max(1, int(k))

    # naam + lijntje
    base = oy + _baseline(0, s["name_lh"], s["name"])
    f_name.draw(canvas, ox, base, name, c["text"])
    if blur:
        blur_name(canvas, f_name, ox, base, name, name, blur)
    d.line([(ox, oy + y_rule), (ox + cw, oy + y_rule)], fill=c["border"], width=lw)

    # sterren + cijfer
    for i in range(5):
        _star(canvas, ox + i * s["star"], oy + y_stars, s["star"], max(0.0, min(1.0, stars - i)), c["star"], c["star_off"])
    d.text((ox + 5 * s["star"] + s["score_gap"], oy + _baseline(y_stars + s["score_dy"], s["score_lh"], s["score"])),
           score_txt, font=f_score, fill=c["text"], anchor="ls")

    # tekst
    for top, line in zip(y_text, lines):
        f_text.draw(canvas, ox, oy + _baseline(top, s["line"], s["text"]), line, c["text"])
    if more:
        d.text((ox, oy + _baseline(y_more, s["line"], s["text"])), L["more"], font=f_text.font, fill=c["link"], anchor="ls")

    # gepubliceerd
    d.line([(ox, oy + y_pub), (ox + cw, oy + y_pub)], fill=c["border"], width=lw)
    pub = f"{L['published']} {date}" if date else L["published"]
    if date:
        d.text((ox, oy + _baseline(y_pub + 1 * k + s["pub_pt"], s["meta_lh"], s["meta"])), pub, font=f_meta,
               fill=c["meta"], anchor="ls")

    # antwoord bedrijf
    if rlines:
        d.line([(ox, oy + y_rrule), (ox + cw, oy + y_rrule)], fill=c["border"], width=lw)
        d.rectangle((ox, oy + y_box, ox + cw, oy + y_box_end), fill=c["reply_bg"])
        d.rectangle((ox, oy + y_box, ox + s["reply_bar"], oy + y_box_end), fill=c["reply_bar"])
        rx = ox + s["reply_bar"] + s["reply_pad"]
        for n, line in enumerate(rh):
            f_head.draw(canvas, rx, oy + _baseline(y_rh + n * s["reply_head_lh"], s["reply_head_lh"], s["text"]), line,
                        c["text"])
        for n, line in enumerate(rlines):
            f_text.draw(canvas, rx, oy + _baseline(y_rt + n * s["line"], s["line"], s["text"]), line, c["text"])
        if reply_date:
            d.text((ox, oy + _baseline(y_ans, s["meta_lh"], s["meta"])), f"{L['answered']} {reply_date}", font=f_meta,
                   fill=c["meta"], anchor="ls")

    return canvas.resize((max(1, canvas.width // SS), max(1, canvas.height // SS)), Image.BOX)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Feedback Company review renderen (PNG of over video).")
    p.add_argument("-n", "--name")
    p.add_argument("-c", "--comment", help="reviewtekst")
    p.add_argument("-s", "--score", type=float, default=10, help="cijfer 1–10")
    p.add_argument("-o", "--out")
    p.add_argument("--date", help='datum achter "Gepubliceerd op", bv. "22-11-2026"')
    p.add_argument("--reply", help="antwoord van het bedrijf")
    p.add_argument("--company", default="het bedrijf")
    p.add_argument("--reply-date", help='datum achter "Geantwoord op"')
    p.add_argument("--lang", choices=list(LABELS), default="nl")
    p.add_argument("--no-shadow", action="store_true")
    p.add_argument("--square", action="store_true", help="vierkante hoeken, zoals een screenshot")
    p.add_argument("--blur-name", nargs="?", const="all", choices=["all", "last"])
    p.add_argument("--scale", type=float)
    p.add_argument("--width", type=int, help="kaartbreedte in css-px (standaard 372 = 977 px)")
    p.add_argument("--max-lines", type=int, help='tekst inkorten + "Lees meer"')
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
        img = render_feedbackcompany_review(
            job["name"], job["comment"], score=g("score"), date=g("date"), reply=g("reply"), company=g("company"),
            reply_date=g("reply_date"), lang=g("lang"), scale=scale, width=g("width"), max_lines=g("max_lines"),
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

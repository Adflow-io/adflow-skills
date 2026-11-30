#!/usr/bin/env python3
"""
Review-score badge — herbruikbaar component (compacte beoordelingssamenvatting voor statics en video's).

Twee platformen, elk in twee stijlen:
- Google (--platform google)
    inline   zoals de kop van een Google Maps-bedrijfspaneel: optioneel de bedrijfsnaam, dan
             "4,8 ★★★★★ (1.234)" en een grijze regel "Google-reviews" (eigen tekst via --label).
    summary  zoals het Reviews-tabblad: groot "4,8", vijf sterren, "1.234 reviews".
- Trustpilot (--platform trustpilot)
    summary  zoals het scorevak op een nl.trustpilot.com-bedrijfspagina: groot TrustScore-getal,
             beoordelingswoord ("Uitstekend"), sterblokjes in de scorekleur, "Gebaseerd op 1.234 reviews".
    inline   zoals de regel onder de bedrijfsnaam: "Reviews 1.234 • ★★★★★ 4,8".
Sterren in halve stappen (Google: afgerond op de dichtstbijzijnde halve ster, Trustpilot: naar beneden,
4,7 → 4,5), het halve blokje/de halve ster zoals op de echte site.

Geen logo's: het Google-logo wordt nooit getekend. Voor Trustpilot kan met --wordmark een eenvoudig
tekst-woordmerk (groene ster + "Trustpilot", zoals tp_logo in review_static.py) onderaan; standaard uit.

Gebruik als module:
    from review_score import render_review_score
    render_review_score("google", 4.8, 1234, lang="nl").save("g.png")

Gebruik als CLI:
    python3 scripts/review_score.py --platform google --score 4.8 --count 1234 --lang nl -o g.png
    python3 scripts/review_score.py --platform google --style summary --score 4.7 --count 312 --lang nl -o g.png
    python3 scripts/review_score.py --platform google --title "Merknaam Amsterdam" --score 4.9 --count 87 -o g.png
    python3 scripts/review_score.py --platform trustpilot --score 4.6 --count 1234 --lang nl -o tp.png
    python3 scripts/review_score.py --platform trustpilot --style inline --score 4.6 --count 1234 --lang nl -o tp.png
    python3 scripts/review_score.py --platform trustpilot --score 4.6 --count 1234 --wordmark --invert -o tp.png
    python3 scripts/review_score.py --platform google --score 4.8 --count 1234 --video in.mp4 -o out.mp4 --start 0 --end 3
    python3 scripts/review_score.py --batch badges.json   # lijst van {"platform","score","count","out",...}

Maten, kleuren en gewichten gemeten in de DOM (29-11-2026): Google op een Google Maps-bedrijfspaneel
(kop + Reviews-tabblad), Trustpilot op een nl.trustpilot.com-bedrijfspagina (scorevak + kopregel).
Omgerekend met 1 css-px = 2.625 px en daarna ×1.75 vergroot (zoals VIDEO_SCALE in instagram_comment),
zodat de badge op een 1080 px brede video leesbaar is bij schaal 1.0 (Trustpilot inline ×1.4, anders te breed).
Lettertypen: Google Sans → Roboto (kleiner gezet waar de cijfers breder uitvallen), Trustpilot Sans → Inter (−5%), zoals google_review.py en
trustpilot_review.py, zodat tekstbreedtes overeenkomen. Donkere modus (--invert) is geschat.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from overlay_common import _card  # noqa: E402
from overlay_common import POSITIONS, SS, _video_width, overlay_on_video  # noqa: E402
from google_review import _font as _gfont  # noqa: E402  (Roboto met Google-gewichten)
from trustpilot_review import STAR_COLORS, _font as _tfont, _star_box  # noqa: E402  (Inter, sterblokje)

DP = 2.625
ZOOM = 1.75
TP_GREEN = (0, 182, 122, 255)

THEMES = {
    "google": {
        "light": {"card": (255, 255, 255, 255), "title": (31, 31, 31, 255), "big": (31, 31, 31, 255),
                  "meta": (94, 94, 94, 255), "star": (250, 189, 5, 255), "star_off": (218, 220, 224, 255)},
        "invert": {"card": (31, 31, 31, 255), "title": (227, 227, 227, 255), "big": (227, 227, 227, 255),
                   "meta": (168, 172, 177, 255), "star": (250, 189, 5, 255), "star_off": (95, 99, 104, 255)},
    },
    "trustpilot": {
        "light": {"card": (255, 255, 255, 255), "big": (37, 33, 30, 255), "meta": (78, 71, 67, 255),
                  "star_off": (220, 220, 230, 255), "border": (227, 223, 220, 255), "word": (25, 25, 25, 255)},
        "invert": {"card": (28, 28, 28, 255), "big": (240, 240, 240, 255), "meta": (200, 196, 192, 255),
                   "star_off": (70, 70, 80, 255), "border": (60, 60, 60, 255), "word": (240, 240, 240, 255)},
    },
}

LABELS = {
    "en": {"dec": ".", "sep": ",", "google": "Google reviews", "g_count": "{n} reviews",
           "tp_based": "Based on {n} reviews", "tp_reviews": "Reviews",
           "words": ["Bad", "Poor", "Average", "Great", "Excellent"]},
    "nl": {"dec": ",", "sep": ".", "google": "Google-reviews", "g_count": "{n} reviews",
           "tp_based": "Gebaseerd op {n} reviews", "tp_reviews": "Reviews",
           "words": ["Onvoldoende", "Slecht", "Gemiddeld", "Goed", "Uitstekend"]},
    "de": {"dec": ",", "sep": ".", "google": "Google-Rezensionen", "g_count": "{n} Rezensionen",
           "tp_based": "Basierend auf {n} Bewertungen", "tp_reviews": "Bewertungen",
           "words": ["Ungenügend", "Mangelhaft", "Akzeptabel", "Gut", "Hervorragend"]},
    "fr": {"dec": ",", "sep": " ", "google": "Avis Google", "g_count": "{n} avis",
           "tp_based": "Basé sur {n} avis", "tp_reviews": "Avis",
           "words": ["Mauvais", "Médiocre", "Moyen", "Bien", "Excellent"]},
}

# maten in css-px (gemeten)
G = {
    "pad_x": 16, "pad_y": 14, "radius": 16,
    "title": 22, "title_lh": 28, "title_gap": 8,        # kop 22 px Google Sans; ratingregel 36 onder bovenkant kop
    "row": 13.5, "row_lh": 20,  # 14 px; Roboto-cijfers zijn breder dan Google Sans Text
    "score_gap": 6, "star": 14, "star_h": 13, "count_gap": 4,
    "sub_lh": 22,
    "big": 46.5, "big_lh": 52, "sum_star": 14, "sum_pitch": 16, "sum_star_lh": 18.8, "sum_count": 11.3, "sum_count_lh": 16,
    "sum_pad": 16,
}
T = {
    "pad_top": 24, "pad_x": 20, "pad_bottom": 16, "radius": 16,
    "big": 53.2, "big_lh": 40, "big_w": 500,             # 56 px in Trustpilot Sans
    "word": 13.4, "word_lh": 24, "word_w": 575,
    "box": 17.6, "box_gap": 1.5, "box_h": 18,
    "count": 11.5, "count_lh": 16, "count_gap": 8,
    "in": 15.2, "in_lh": 22, "dot": 10, "dot_gap": 4, "in_box_gap": 8, "in_pad": 14,
    "wm": 15.2, "wm_gap": 14,
}


def _fmt_score(score: float, L: dict) -> str:
    return f"{score:.1f}".replace(".", L["dec"])


def _fmt_count(n: int, L: dict) -> str:
    return f"{n:,}".replace(",", L["sep"])


def _tp_level(score: float) -> int:
    """TrustScore → kleur/woord (1–5), zoals Trustpilot: <1.8, <2.8, <3.8, <4.3, rest."""
    for lvl, lim in enumerate((1.8, 2.8, 3.8, 4.3), start=1):
        if score < lim:
            return lvl
    return 5


def _gstar_img(size: int, h: int, col) -> Image.Image:
    im = Image.new("RGBA", (size, h), (0, 0, 0, 0))
    cx, cy, R = size / 2, h * 0.54, min(size, h) * 0.54
    r = R * 0.5  # Material-ster: dikke armen
    pts = [(cx + (R if i % 2 == 0 else r) * math.cos(-math.pi / 2 + i * math.pi / 5),
            cy + (R if i % 2 == 0 else r) * math.sin(-math.pi / 2 + i * math.pi / 5)) for i in range(10)]
    ImageDraw.Draw(im).polygon(pts, fill=col)
    return im


def _gstars(canvas, x, y, size, h, pitch, score, on, off) -> None:
    """Vijf Google-sterren, afgerond op halve sterren (halve ster = linkerhelft geel)."""
    filled = round(score * 2) / 2
    full, part = _gstar_img(int(size), int(h), on), _gstar_img(int(size), int(h), off)
    for i in range(5):
        px = int(x + i * pitch)
        if filled >= i + 1:
            canvas.alpha_composite(full, (px, int(y)))
        else:
            canvas.alpha_composite(part, (px, int(y)))
            if filled > i:
                canvas.alpha_composite(full.crop((0, 0, int(size / 2), int(h))), (px, int(y)))


def _tp_boxes(canvas, x, y, box, h, gap, score, off) -> float:
    """Vijf Trustpilot-sterblokjes in de scorekleur; halve stap = linkerhelft gekleurd."""
    filled = math.floor(score * 2) / 2
    col = STAR_COLORS[_tp_level(score)]
    b, bh = int(box), int(h)
    for i in range(5):
        px = int(x + i * (box + gap))
        if filled >= i + 1:
            im = _star_box(b, col)
        else:
            im = _star_box(b, off)
            if filled > i:
                half = _star_box(b, col).crop((0, 0, b // 2, b))
                im.alpha_composite(half, (0, 0))
        if bh != b:
            im = im.resize((b, bh), Image.LANCZOS)
        canvas.alpha_composite(im, (px, int(y)))
    return 5 * box + 4 * gap


def _wordmark(d, x, base, size, col, star_col) -> None:
    """Tekst-woordmerk: groene ster + 'Trustpilot' (geen logo-afbeelding)."""
    f = _tfont(size, 600)
    R = size * 0.62
    cx, cy = x + R, base - size * 0.36
    pts = [(cx + (R if i % 2 == 0 else R * 0.42) * math.cos(-math.pi / 2 + i * math.pi / 5),
            cy + (R if i % 2 == 0 else R * 0.42) * math.sin(-math.pi / 2 + i * math.pi / 5)) for i in range(10)]
    d.polygon(pts, fill=star_col)
    d.text((x + 2 * R + size * 0.2, base), "Trustpilot", font=f, fill=col, anchor="ls")


def _wordmark_w(size) -> float:
    return size * 1.24 + size * 0.2 + _tfont(size, 600).getlength("Trustpilot")


def render_review_score(
    platform: str,
    score: float,
    count: int,
    *,
    style: str | None = None,
    title: str | None = None,
    label: str | None = None,
    word: str | None = None,
    wordmark: bool = False,
    lang: str = "en",
    scale: float = 1.0,
    theme: str = "light",
    shadow: bool = True,
    square: bool = False,
    border: bool = True,
) -> Image.Image:
    """
    platform    "google" of "trustpilot"
    style       "inline" of "summary" (standaard: google=inline, trustpilot=summary)
    title       Google inline: bedrijfsnaam boven de ratingregel (optioneel)
    label       Google: tekst onder de ratingregel (standaard "Google-reviews"; "" = weglaten)
                Trustpilot summary: eigen tekst i.p.v. "Gebaseerd op N reviews"
    word        Trustpilot: eigen beoordelingswoord i.p.v. "Uitstekend"/"Goed"/...
    wordmark    Trustpilot: groene ster + "Trustpilot" als tekst onderaan (geen logo)
    border      Trustpilot: dun randje om het vak (zoals op de site)
    """
    if theme == "dark":
        theme = "invert"
    platform = platform.lower()
    style = style or ("inline" if platform == "google" else "summary")
    L = LABELS.get(lang, LABELS["en"])
    score = max(0.0, min(5.0, float(score)))
    zoom = ZOOM * (0.8 if (platform == "trustpilot" and style == "inline") else 1.0)  # brede regel: past op 1080
    k = scale * SS * DP * zoom
    sc, cnt = _fmt_score(score, L), _fmt_count(int(count), L)

    if platform == "google":
        c = THEMES["google"][theme]
        s = {key: v * k for key, v in G.items()}
        if style == "summary":
            f_big = _gfont(s["big"], "Regular")
            f_cnt = _gfont(s["sum_count"], "Regular")
            ctext = L["g_count"].format(n=cnt)
            sub = label or None
            stars_w = 4 * s["sum_pitch"] + s["sum_star"]
            inner = max(f_big.getlength(sc), stars_w, f_cnt.getlength(ctext), f_cnt.getlength(sub) if sub else 0)
            W = inner + 2 * s["sum_pad"] * 1.5
            H = s["big_lh"] + s["sum_star_lh"] + s["sum_count_lh"] * (2 if sub else 1) + 2 * s["sum_pad"]
            canvas, m = _card(int(W), int(H), 0 if square else int(s["radius"]), scale * SS * zoom, c["card"], shadow)
            d = ImageDraw.Draw(canvas)
            cx, y = m + W / 2, m + s["sum_pad"]
            d.text((cx, y + s["big_lh"] / 2 + s["big"] * 0.36), sc, font=f_big, fill=c["big"], anchor="ms")
            y += s["big_lh"]
            _gstars(canvas, cx - stars_w / 2, y + (s["sum_star_lh"] - s["sum_star"]) / 2, s["sum_star"],
                    s["sum_star"], s["sum_pitch"], score, c["star"], c["star_off"])
            y += s["sum_star_lh"]
            for t in [ctext] + ([sub] if sub else []):
                d.text((cx, y + s["sum_count_lh"] / 2 + s["sum_count"] * 0.36), t, font=f_cnt, fill=c["meta"], anchor="ms")
                y += s["sum_count_lh"]
        else:
            f_title = _gfont(s["title"], "Regular")
            f_row = _gfont(s["row"], "Regular")
            ctext = f"({cnt})"
            sub = L["google"] if label is None else (label or None)
            row_w = (f_row.getlength(sc) + s["score_gap"] + 5 * s["star"] + s["count_gap"] + f_row.getlength(ctext))
            inner = max(row_w, f_title.getlength(title) if title else 0, f_row.getlength(sub) if sub else 0)
            W = inner + 2 * s["pad_x"]
            H = (s["title_lh"] + s["title_gap"] if title else 0) + s["row_lh"] + (s["sub_lh"] if sub else 0) + 2 * s["pad_y"]
            canvas, m = _card(int(W), int(H), 0 if square else int(s["radius"]), scale * SS * zoom, c["card"], shadow)
            d = ImageDraw.Draw(canvas)
            x, y = m + s["pad_x"], m + s["pad_y"]
            if title:
                d.text((x, y + s["title_lh"] / 2 + s["title"] * 0.36), title, font=f_title, fill=c["title"], anchor="ls")
                y += s["title_lh"] + s["title_gap"]
            base = y + s["row_lh"] / 2 + s["row"] * 0.36
            d.text((x, base), sc, font=f_row, fill=c["meta"], anchor="ls")
            sx = x + f_row.getlength(sc) + s["score_gap"]
            _gstars(canvas, sx, y + (s["row_lh"] - s["star_h"]) / 2 - 0.5 * k, s["star"], s["star_h"], s["star"],
                    score, c["star"], c["star_off"])
            d.text((sx + 5 * s["star"] + s["count_gap"], base), ctext, font=f_row, fill=c["meta"], anchor="ls")
            if sub:
                y += s["row_lh"]
                d.text((x, y + s["sub_lh"] / 2 + s["row"] * 0.36), sub, font=f_row, fill=c["meta"], anchor="ls")

    elif platform == "trustpilot":
        c = THEMES["trustpilot"][theme]
        s = {key: v * k for key, v in T.items()}
        boxes_w = 5 * s["box"] + 4 * s["box_gap"]
        if style == "inline":
            f_in = _tfont(s["in"], 350)
            f_dot = _tfont(s["dot"], 400)
            lead = f"{L['tp_reviews']} {cnt}"
            row_w = (f_in.getlength(lead) + 2 * s["dot_gap"] + f_dot.getlength("•") + boxes_w + s["in_box_gap"]
                     + f_in.getlength(sc))
            inner = max(row_w, _wordmark_w(s["wm"]) if wordmark else 0)
            W = inner + 2 * s["in_pad"]
            H = s["in_lh"] + (s["wm_gap"] + s["wm"] * 1.3 if wordmark else 0) + 2 * s["in_pad"]
            canvas, m = _card(int(W), int(H), 0 if square else int(s["radius"]), scale * SS * zoom, c["card"], shadow)
            d = ImageDraw.Draw(canvas)
            x, y = m + s["in_pad"], m + s["in_pad"]
            base = y + s["in_lh"] / 2 + s["in"] * 0.36
            d.text((x, base), lead, font=f_in, fill=c["big"], anchor="ls")
            lw = f_in.getlength(lead)
            d.line([(x, base + 2.2 * k), (x + lw, base + 2.2 * k)], fill=c["big"], width=max(1, int(1 * k)))
            x += lw + s["dot_gap"]
            d.text((x, base - 1.5 * k), "•", font=f_dot, fill=c["big"], anchor="ls")
            x += f_dot.getlength("•") + s["dot_gap"]
            x += _tp_boxes(canvas, x, y + (s["in_lh"] - s["box_h"]) / 2, s["box"], s["box_h"], s["box_gap"], score,
                           c["star_off"]) + s["in_box_gap"]
            d.text((x, base), sc, font=f_in, fill=c["big"], anchor="ls")
            if wordmark:
                _wordmark(d, m + s["in_pad"], y + s["in_lh"] + s["wm_gap"] + s["wm"], s["wm"], c["word"], TP_GREEN)
        else:
            f_big = _tfont(s["big"], T["big_w"])
            f_word = _tfont(s["word"], T["word_w"])
            f_cnt = _tfont(s["count"], 400)
            wtext = word or L["words"][_tp_level(score) - 1]
            ctext = label or L["tp_based"].format(n=cnt)
            inner = max(f_big.getlength(sc), f_word.getlength(wtext), boxes_w, f_cnt.getlength(ctext),
                        _wordmark_w(s["wm"]) if wordmark else 0)
            W = inner + 2 * s["pad_x"]
            H = (s["pad_top"] + s["big_lh"] + 4 * k + s["word_lh"] + s["box_h"] + s["count_gap"] + s["count_lh"]
                 + (s["wm_gap"] + s["wm"] * 1.3 if wordmark else 0) + s["pad_bottom"])
            radius = 0 if square else int(s["radius"])
            canvas, m = _card(int(W), int(H), radius, scale * SS * zoom, c["card"], shadow)
            d = ImageDraw.Draw(canvas)
            if border:
                box = (m, m, m + int(W) - 1, m + int(H) - 1)
                bw = max(1, int(k))
                if radius:
                    d.rounded_rectangle(box, radius=radius, outline=c["border"], width=bw)
                else:
                    d.rectangle(box, outline=c["border"], width=bw)
            x, y = m + s["pad_x"], m + s["pad_top"]
            # groot getal: line-height 40 bij 56 px, cijfers vullen de regel (cap-hoogte ≈ 0,72 em)
            d.text((x - 0.04 * s["big"], y + s["big_lh"] / 2 + s["big"] * 0.36), sc, font=f_big, fill=c["big"], anchor="ls")
            y += s["big_lh"] + 4 * k
            d.text((x, y + s["word_lh"] / 2 + s["word"] * 0.36), wtext, font=f_word, fill=c["meta"], anchor="ls")
            y += s["word_lh"]
            _tp_boxes(canvas, x, y, s["box"], s["box_h"], s["box_gap"], score, c["star_off"])
            y += s["box_h"] + s["count_gap"]
            d.text((x, y + s["count_lh"] / 2 + s["count"] * 0.36), ctext, font=f_cnt, fill=c["meta"], anchor="ls")
            y += s["count_lh"]
            if wordmark:
                _wordmark(d, x, y + s["wm_gap"] + s["wm"], s["wm"], c["word"], TP_GREEN)
    else:
        raise ValueError(f"onbekend platform: {platform} (google of trustpilot)")

    return canvas.resize((max(1, canvas.width // SS), max(1, canvas.height // SS)), Image.BOX)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Review-score badge (Google / Trustpilot) renderen (PNG of over video).")
    p.add_argument("--platform", choices=["google", "trustpilot"], default="google")
    p.add_argument("--style", choices=["inline", "summary"], help="standaard: google=inline, trustpilot=summary")
    p.add_argument("--score", type=float, help="bv. 4.8")
    p.add_argument("--count", type=int, help="aantal reviews, bv. 1234")
    p.add_argument("--title", help="Google inline: bedrijfsnaam boven de ratingregel")
    p.add_argument("--label", help='Google: regel onder de score ("" = weglaten); Trustpilot: i.p.v. "Gebaseerd op ..."')
    p.add_argument("--word", help='Trustpilot: eigen beoordelingswoord i.p.v. "Uitstekend"')
    p.add_argument("--wordmark", action="store_true", help="Trustpilot: groene ster + 'Trustpilot' als tekst (geen logo)")
    p.add_argument("--no-border", action="store_true", help="Trustpilot summary: zonder dun randje")
    p.add_argument("-o", "--out")
    p.add_argument("--lang", choices=list(LABELS), default="en")
    p.add_argument("--invert", action="store_true", help="donkere modus (geschat)")
    p.add_argument("--no-shadow", action="store_true")
    p.add_argument("--square", action="store_true", help="vierkante hoeken")
    p.add_argument("--scale", type=float, help="standaard: videobreedte/1080 × 0.92, of 1.0 zonder video")
    p.add_argument("--video")
    p.add_argument("--start", type=float)
    p.add_argument("--end", type=float)
    p.add_argument("--position", choices=list(POSITIONS), default="top")
    p.add_argument("--batch")
    args = p.parse_args(argv)

    if args.batch:
        jobs = json.loads(Path(args.batch).read_text())
    else:
        if args.score is None or args.count is None or not args.out:
            p.error("--score, --count en --out zijn verplicht (of gebruik --batch)")
        jobs = [{"score": args.score, "count": args.count, "out": args.out, "video": args.video,
                 "start": args.start, "end": args.end}]
    for job in jobs:
        video = Path(job["video"]) if job.get("video") else None
        scale = job.get("scale") or args.scale or (_video_width(video) / 1080 * 0.92 if video else 1.0)
        g = lambda key, default=None: job.get(key, getattr(args, key, default))  # noqa: E731
        if g("wordmark") and g("platform") == "google":
            print("let op: --wordmark geldt alleen voor Trustpilot; genegeerd", file=sys.stderr)
        img = render_review_score(
            g("platform"), job["score"], job["count"], style=g("style"), title=g("title"), label=g("label"),
            word=g("word"), wordmark=g("wordmark") and g("platform") == "trustpilot", lang=g("lang"), scale=scale,
            theme=job.get("theme", "invert" if args.invert else "light"), shadow=not g("no_shadow"),
            square=g("square"), border=not g("no_border"),
        )
        out = Path(job["out"])
        if video:
            png = out.with_suffix(".badge.png")
            img.save(png)
            overlay_on_video(png, video, out, job.get("start"), job.get("end"), job.get("position", args.position))
            print(f"✓ {out}  (badge: {png})")
        else:
            img.save(out)
            print(f"✓ {out}  ({img.width}×{img.height})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

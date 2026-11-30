#!/usr/bin/env python3
"""
Amazon review — herbruikbaar component (losse klantreview zoals op een Amazon-productpagina, nov 2026).

Witte kaart met profielfoto (of Amazons grijze standaard-avatar), naam, sterren + vette titel op één
regel, "Beoordeeld in Nederland op <datum>", optioneel productvariant ("Kleur: Blauw") met grijze
scheidingsstreepjes en het oranje "Geverifieerde aankoop", reviewtekst, "N mensen vonden dit nuttig"
en de knoppen "Nuttig" | "Rapporteren".

Gebruik als module:
    from amazon_review import render_amazon_review
    render_amazon_review("Sanne de Vries", "Werkt echt goed.", title="Aanrader", lang="nl").save("a.png")

Gebruik als CLI:
    python3 scripts/amazon_review.py -n "Sanne de Vries" -t "Aanrader" -c "Werkt echt goed." --lang nl -o a.png
    python3 scripts/amazon_review.py -n "..." -t "..." -c "..." --stars 4 --date "12 november 2026" \\
        --variant "Kleur: Blauw" --variant "Maat: M" --helpful 16 --lang nl -o a.png
    python3 scripts/amazon_review.py -n "..." -c "..." --no-verified --no-actions -o a.png
    python3 scripts/amazon_review.py -n "..." -c "..." --video in.mp4 -o out.mp4 --start 0 --end 3
    python3 scripts/amazon_review.py --batch reviews.json   # lijst van {"name","comment","out",...}

Maten, kleuren en gewichten gemeten in de DOM van amazon.nl (desktop-productpagina, 29-11-2026),
omgerekend naar 1080 px breed (1 css-px = 2.625 px, schaal 1.0); kaartbreedte 380 css-px (998 px).
Amazon gebruikt "Amazon Ember" (niet vrij); wij Roboto (scripts/fonts/Roboto.ttf, OFL), 4–7% groter
zodat tekstbreedtes (en dus regelafbrekingen) gelijk zijn aan Ember op 14 px.
De donkere modus (--invert) volgt de Amazon-app en is geschat, niet live gemeten.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
from overlay_common import _IGType, _card  # noqa: E402
from overlay_common import POSITIONS, SS, blur_name, resolve_avatar, _truncate, _video_width, _wrap_words, overlay_on_video  # noqa: E402

ROBOTO = Path(__file__).resolve().parent / "fonts" / "Roboto.ttf"
DP = 2.625

THEMES = {
    "light": {"card": (255, 255, 255, 255), "text": (15, 17, 17, 255), "meta": (86, 89, 89, 255),
              "star": (255, 97, 1, 255), "badge": (196, 85, 0, 255), "sep": (213, 217, 217, 255),
              "btn_border": (136, 140, 140, 255), "btn": (255, 255, 255, 255),
              "av_bg": (170, 183, 183, 255), "av_fg": (255, 255, 255, 255)},
    # Amazon-app in donkere modus (geschat)
    "invert": {"card": (24, 26, 27, 255), "text": (232, 234, 234, 255), "meta": (170, 175, 175, 255),
               "star": (255, 120, 30, 255), "badge": (255, 153, 60, 255), "sep": (70, 74, 74, 255),
               "btn_border": (120, 124, 124, 255), "btn": (24, 26, 27, 255),
               "av_bg": (95, 105, 105, 255), "av_fg": (200, 206, 206, 255)},
}

LABELS = {
    "en": {"reviewed": "Reviewed in {country} on {date}", "country": "the Netherlands", "date": "15 November 2026",
           "verified": "Verified Purchase", "helpful": "Helpful", "report": "Report",
           "one": "One person found this helpful", "many": "{n} people found this helpful", "sep": ","},
    "nl": {"reviewed": "Beoordeeld in {country} op {date}", "country": "Nederland", "date": "15 november 2026",
           "verified": "Geverifieerde aankoop", "helpful": "Nuttig", "report": "Rapporteren",
           "one": "Eén persoon vond dit nuttig", "many": "{n} mensen vonden dit nuttig", "sep": "."},
    "de": {"reviewed": "Rezension aus {country} vom {date}", "country": "den Niederlanden", "date": "15. November 2026",
           "verified": "Verifizierter Kauf", "helpful": "Hilfreich", "report": "Melden",
           "one": "Eine Person fand diese Informationen hilfreich",
           "many": "{n} Personen fanden diese Informationen hilfreich", "sep": "."},
    "fr": {"reviewed": "Commenté {country} le {date}", "country": "aux Pays-Bas", "date": "15 novembre 2026",
           "verified": "Achat vérifié", "helpful": "Utile", "report": "Signaler",
           "one": "Une personne a trouvé cela utile", "many": "{n} personnes ont trouvé cela utile", "sep": " "},
}

# maten in css-px, gemeten op amazon.nl (bovenkant review = 0)
BASE = {
    "width": 380, "pad": 16, "radius": 12,
    "avatar": 34, "name_x": 43, "name": 13, "name_top": 7.5, "name_lh": 19,
    "star_top": 41, "star_box": 16, "star_h": 18, "title_x": 85,
    "row_top": 39.5, "row": 20,                # sterren/titel-rij, daarna datum- en variant-rij (20 hoog)
    "text": 14, "badge": 12, "variant_gap": 4,  # a-spacing-mini onder de variant-rij
    "sep_gap": 9.5, "sep_h": 14,
    "helpful_gap": 8.5, "btn_gap": 8, "btn_h": 32, "btn_min": 101, "btn_pad": 24,
    "report_gap": 14,                          # rand knop -> scheidingsstreepje
}
# Roboto -> Amazon Ember (zelfde tekstbreedte): normaal ×1.038 (gewicht 430, Ember oogt iets voller), vet ×1.066
EMBER_REG, EMBER_BOLD = 1.038, 1.066


def _font(size: float, weight: int = 400) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(ROBOTO), size * (EMBER_BOLD if weight >= 600 else EMBER_REG))
    try:
        f.set_variation_by_axes([430 if weight == 400 else weight, 100])
    except Exception:
        pass
    return f


def _baseline(top: float, lh: float, size: float) -> float:
    """Baseline van een regel met line-height lh die op 'top' begint (Ember-achtige metrics)."""
    return top + lh / 2 + size * 0.36


def _avatar(source, size: int, c: dict) -> Image.Image:
    """Profielfoto, of Amazons standaard-avatar: grijs rondje met wit silhouet."""
    source = resolve_avatar(source)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    if source:
        img = ImageOps.fit(Image.open(source).convert("RGBA"), (size, size), Image.LANCZOS)
    else:
        img = Image.new("RGBA", (size, size), c["av_bg"])
        d = ImageDraw.Draw(img)
        u = size / 34
        d.ellipse((10.5 * u, 6 * u, 23.5 * u, 19 * u), fill=c["av_fg"])                 # hoofd
        d.ellipse((4.5 * u, 21 * u, 29.5 * u, 44 * u), fill=c["av_fg"])                 # schouders
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    return out


def _star_pts(cx: float, cy: float, R: float) -> list[tuple[float, float]]:
    r = R * 0.45
    return [(cx + (R if i % 2 == 0 else r) * math.cos(-math.pi / 2 + i * math.pi / 5),
             cy + (R if i % 2 == 0 else r) * math.sin(-math.pi / 2 + i * math.pi / 5)) for i in range(10)]


def _stars(d: ImageDraw.ImageDraw, x: float, y: float, box: float, h: float, n: int, col, lw: int) -> None:
    """Vijf Amazon-sterren (16 css-px per ster); lege sterren als dunne oranje omtrek."""
    for i in range(5):
        pts = _star_pts(x + box * i + box / 2, y + h * 0.53, box * 0.5)
        if i < n:
            d.polygon(pts, fill=col)
        else:
            d.line(pts + [pts[0]], fill=col, width=lw, joint="curve")


def _num(n: int, sep: str) -> str:
    return f"{n:,}".replace(",", sep)


def render_amazon_review(
    name: str,
    comment: str,
    avatar: str | Path | None = None,
    *,
    title: str | None = None,
    stars: int = 5,
    date: str | None = None,
    country: str | None = None,
    reviewed: str | None = None,
    variants: list[str] | None = None,
    verified: bool = True,
    helpful: int | None = None,
    actions: bool = True,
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
    title       vette titel naast de sterren
    date        datum in de "Beoordeeld in ... op <datum>"-regel (standaard per taal)
    country     land in die regel, al in de juiste taal ("Nederland", "the Netherlands", "Belgien")
    reviewed    hele regel zelf opgeven (overschrijft date/country)
    variants    productvariant-velden, bv. ["Kleur: Blauw", "Maat: M"], gescheiden door grijze streepjes
    verified    oranje "Geverifieerde aankoop"/"Verified Purchase"
    helpful     aantal mensen dat het nuttig vond (None/0 = geen regel)
    actions     False = zonder Nuttig/Rapporteren-knoppen
    """
    if theme == "dark":
        theme = "invert"
    c = THEMES[theme]
    L = LABELS.get(lang, LABELS["en"])
    k = scale * SS * DP
    s = {key: v * k for key, v in BASE.items()}
    if width:
        s["width"] = width * scale * SS
    stars = max(0, min(5, stars))

    f_name = _IGType(_font(s["name"]), s["name"])
    f_title = _IGType(_font(s["text"], 700), s["text"])
    f_text = _IGType(_font(s["text"]), s["text"])
    f_meta = _font(s["text"])
    f_badge = _font(s["badge"], 700)

    W, P = s["width"], s["pad"]
    tw = W - 2 * P
    title_w = tw - s["title_x"]
    tlines = _wrap_words(title.strip(), f_title, title_w) if title else []
    lines = _truncate(_wrap_words(comment.strip(), f_text, tw), f_text, tw, max_lines)
    if reviewed is None:
        reviewed = L["reviewed"].format(country=country or L["country"], date=date or L["date"])
    variants = [v for v in (variants or []) if v]
    vrow = variants or verified

    # verticale opbouw (relatief aan bovenkant review)
    y_title = s["row_top"]
    y = s["row_top"] + max(1, len(tlines)) * s["row"]
    y_date = y
    y += s["row"]
    if vrow:
        y_var = y
        y += s["row"] + s["variant_gap"]
    y_text = y
    y += len(lines) * s["row"]
    if helpful:
        y_help = y + s["helpful_gap"]
        y = y_help + s["row"]
    if actions:
        y_btn = y + s["btn_gap"]
        y = y_btn + s["btn_h"]
    H = y + 2 * P

    canvas, m = _card(int(W), int(H), 0 if square else int(s["radius"]), scale * SS, c["card"], shadow)
    d = ImageDraw.Draw(canvas)
    ox, oy = m + P, m + P

    # kop: avatar + naam
    canvas.alpha_composite(_avatar(avatar, int(s["avatar"]), c), (int(ox), int(oy)))
    nx, nb = ox + s["name_x"], oy + _baseline(s["name_top"], s["name_lh"], s["name"])
    f_name.draw(canvas, nx, nb, name, c["text"])
    if blur:
        blur_name(canvas, f_name, nx, nb, name, name, blur)

    # sterren + titel
    _stars(d, ox, oy + s["star_top"], s["star_box"], s["star_h"], stars, c["star"], max(1, int(1.1 * k)))
    for n, line in enumerate(tlines):
        f_title.draw(canvas, ox + s["title_x"], oy + _baseline(y_title + n * s["row"], s["row"], s["text"]), line, c["text"])

    # "Beoordeeld in ... op ..."
    d.text((ox, oy + _baseline(y_date, s["row"], s["text"])), reviewed, font=f_meta, fill=c["meta"], anchor="ls")

    # variant | variant | Geverifieerde aankoop
    if vrow:
        base = oy + _baseline(y_var, s["row"], s["text"])
        x = ox
        items = [(v, f_meta, c["meta"]) for v in variants]
        if verified:
            items.append((L["verified"], f_badge, c["badge"]))
        for i, (txt, f, col) in enumerate(items):
            if i:
                x += s["sep_gap"]
                sy = oy + y_var + (s["row"] - s["sep_h"]) / 2
                d.rectangle((x, sy, x + max(1, k), sy + s["sep_h"]), fill=c["sep"])
                x += max(1, k) + s["sep_gap"]
            d.text((x, base), txt, font=f, fill=col, anchor="ls")
            x += f.getlength(txt)

    # reviewtekst
    for n, line in enumerate(lines):
        f_text.draw(canvas, ox, oy + _baseline(y_text + n * s["row"], s["row"], s["text"]), line, c["text"])

    # "16 mensen vonden dit nuttig"
    if helpful:
        txt = L["one"] if helpful == 1 else L["many"].format(n=_num(helpful, L["sep"]))
        d.text((ox, oy + _baseline(y_help, s["row"], s["text"])), txt, font=f_meta, fill=c["meta"], anchor="ls")

    # [ Nuttig ]  |  Rapporteren
    if actions:
        by = oy + y_btn
        bw = max(s["btn_min"], f_meta.getlength(L["helpful"]) + 2 * s["btn_pad"])
        d.rounded_rectangle((ox, by, ox + bw, by + s["btn_h"]), radius=int(s["btn_h"] / 2), fill=c["btn"],
                            outline=c["btn_border"], width=max(1, int(k)))
        base = oy + _baseline(y_btn + (s["btn_h"] - s["row"]) / 2, s["row"], s["text"])
        d.text((ox + bw / 2, base), L["helpful"], font=f_meta, fill=c["text"], anchor="ms")
        x = ox + bw + s["report_gap"]
        sy = by + (s["btn_h"] - s["sep_h"]) / 2
        d.rectangle((x, sy, x + max(1, k), sy + s["sep_h"]), fill=c["sep"])
        x += max(1, k) + 10 * k
        d.text((x, base), L["report"], font=f_meta, fill=c["meta"], anchor="ls")

    return canvas.resize((max(1, canvas.width // SS), max(1, canvas.height // SS)), Image.BOX)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Amazon review renderen (PNG of over video).")
    p.add_argument("-n", "--name")
    p.add_argument("-c", "--comment", help="reviewtekst")
    p.add_argument("-t", "--title", help="vette titel naast de sterren")
    p.add_argument("-a", "--avatar", help="foto of naam uit avatars/; zonder = Amazons grijze standaard-avatar")
    p.add_argument("-o", "--out")
    p.add_argument("--stars", type=int, default=5)
    p.add_argument("--date", help='datum, bv. "12 november 2026" (standaard per taal)')
    p.add_argument("--country", help='land in de juiste taal, bv. "Nederland", "België", "the Netherlands"')
    p.add_argument("--reviewed", help='hele regel zelf, bv. "Reviewed in the United States on May 2, 2026"')
    p.add_argument("--variant", action="append", help='productvariant, herhaalbaar: --variant "Kleur: Blauw"')
    p.add_argument("--no-verified", action="store_true", help='zonder "Geverifieerde aankoop"')
    p.add_argument("--helpful", type=int, help="aantal mensen dat het nuttig vond")
    p.add_argument("--no-actions", action="store_true", help="zonder Nuttig/Rapporteren-knoppen")
    p.add_argument("--lang", choices=list(LABELS), default="en")
    p.add_argument("--invert", action="store_true", help="donkere modus (Amazon-app, geschat)")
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
        g = lambda key, default=None: job.get(key, getattr(args, key, default))  # noqa: E731
        img = render_amazon_review(
            job["name"], job["comment"], job.get("avatar"), title=g("title"), stars=g("stars"),
            date=g("date"), country=g("country"), reviewed=g("reviewed"),
            variants=job.get("variants", args.variant), verified=not g("no_verified"), helpful=g("helpful"),
            actions=not g("no_actions"), lang=g("lang"), scale=scale,
            theme=job.get("theme", "invert" if args.invert else "light"), width=g("width"),
            max_lines=g("max_lines"), shadow=not g("no_shadow"), square=g("square"), blur=g("blur_name"),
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

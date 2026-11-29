#!/usr/bin/env python3
"""
Trustpilot review — herbruikbaar component (losse reviewkaart, Trustpilot-look van nov 2026).

Kaart met avatar (of initialen op pastelrondje), naam, "NL • 15 reviews", datum rechtsboven,
sterblokjes (kleur volgt de score: 1 rood, 2 oranje, 3 geel, 4 lichtgroen, 5 groen), vette titel,
reviewtekst, grijze labels (datum van ervaring, "Geverifieerd" of "Review zonder uitnodiging"),
en onderaan "Nuttig", "Delen" en het vlaggetje. Optioneel een antwoord van het bedrijf.

Voor complete "wat klanten zeggen"-statics met achtergrond en logo: review_static.py in Ads Machine/tools (statics).
Dit component is de losse kaart, als PNG of over een video.

Gebruik als CLI:
    python3 scripts/trustpilot_review.py -n "Sanne de Vries" -t "Aanrader" -c "Top product!" --lang nl -o tp.png
    python3 scripts/trustpilot_review.py -n "..." -c "..." --country NL --reviews 3 --date "2 dagen geleden" \\
        --experience "26 november 2026" --label "Geverifieerd" --useful 4 -o tp.png
    python3 scripts/trustpilot_review.py -n "..." -c "..." --reply "Dank je wel!" --company "Merknaam" \\
        --company-logo logo.png --reply-date "Een dag geleden" -o tp.png
    python3 scripts/trustpilot_review.py -n "..." -c "..." --video in.mp4 -o out.mp4 --start 0 --end 3
    python3 scripts/trustpilot_review.py --batch reviews.json

Maten, kleuren en gewichten gemeten in de DOM van nl.trustpilot.com (28-11-2026), omgerekend naar
1080 px breed (1 css-px = 2.625 px, schaal 1.0). Trustpilot gebruikt "Trustpilot Sans" (niet vrij);
wij Inter op dezelfde gewichten (350 tekst, 575 naam/titel).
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

INTER = Path(__file__).resolve().parent / "fonts" / "Inter.ttf"
DP = 2.625

STAR_COLORS = {1: (255, 55, 34, 255), 2: (255, 134, 34, 255), 3: (255, 206, 0, 255),
               4: (115, 207, 17, 255), 5: (0, 182, 122, 255)}
THEMES = {
    "light": {"card": (253, 253, 253, 255), "name": (37, 33, 30, 255), "text": (78, 71, 67, 255),
              "meta": (103, 96, 91, 255), "star_off": (220, 220, 230, 255), "chip": (234, 234, 234, 255),
              "initials": (34, 34, 34, 255), "border": (197, 190, 186, 255), "curve": (197, 190, 186, 255)},
    "invert": {"card": (28, 28, 28, 255), "name": (240, 240, 240, 255), "text": (225, 222, 220, 255),
               "meta": (170, 165, 160, 255), "star_off": (70, 70, 80, 255), "chip": (55, 55, 55, 255),
               "initials": (34, 34, 34, 255), "border": (70, 70, 70, 255), "curve": (90, 90, 90, 255)},
}
# pastels van Trustpilots initialen-avatars
AVATAR_COLORS = [(255, 230, 210), (232, 248, 205), (220, 235, 255), (250, 222, 236), (233, 226, 255), (255, 243, 200)]

LABELS = {
    "en": {"useful": "Useful", "share": "Share", "review": "review", "reviews": "reviews",
           "reply": "Reply from {company}", "verified": "Verified"},
    "nl": {"useful": "Nuttig", "share": "Delen", "review": "review", "reviews": "reviews",
           "reply": "Antwoord van {company}", "verified": "Geverifieerd"},
    "de": {"useful": "Hilfreich", "share": "Teilen", "review": "Bewertung", "reviews": "Bewertungen",
           "reply": "Antwort von {company}", "verified": "Verifiziert"},
    "fr": {"useful": "Utile", "share": "Partager", "review": "avis", "reviews": "avis",
           "reply": "Réponse de {company}", "verified": "Vérifié"},
}

# maten in css-px (gemeten)
BASE = {
    "width": 380, "pad": 16, "radius": 16,
    "avatar": 44, "avatar_gap": 8, "initials": 16,
    # lettergroottes iets kleiner dan gemeten: Inter is ~5% breder dan Trustpilot Sans (zelfde regelafbreking)
    "name": 15.2, "sub": 13.4, "date": 14, "title": 15.2, "text": 13.5, "chip_text": 12, "action": 13.6,
    "name_baseline": 18, "sub_baseline": 42.5, "date_baseline": 16.5,
    "stars_top": 64, "star": 20, "star_space": 2,
    "title_top_gap": 8,       # onderkant sterren -> bovenkant titel
    "title_lh": 24, "title_after": 8, "line": 20,
    "chip_gap": 16, "chip_h": 20, "chip_pad": 8, "chip_space": 8,
    "action_gap": 16,         # onderkant labels -> bovenkant actierij
    "action_h": 20, "action_icon": 14, "action_icon_gap": 8, "action_space": 24,
    "reply_gap": 16, "reply_indent": 30, "reply_logo_w": 40, "reply_logo_h": 30,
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


def _initials(name: str) -> str:
    parts = [p for p in name.replace(".", " ").split() if p]
    return "".join(p[0].upper() for p in parts[:2]) or "?"


def _avatar(source, name: str, size: int, fsize: float, fg) -> Image.Image:
    source = resolve_avatar(source)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    if source:
        img = ImageOps.fit(Image.open(source).convert("RGBA"), (size, size), Image.LANCZOS)
    else:
        bg = AVATAR_COLORS[sum(map(ord, name)) % len(AVATAR_COLORS)]
        img = Image.new("RGBA", (size, size), bg + (255,))
        ImageDraw.Draw(img).text((size / 2, size / 2), _initials(name), font=_font(fsize, 500), fill=fg, anchor="mm")
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    return out


def _star_box(size: int, color) -> Image.Image:
    im = Image.new("RGBA", (size, size), color)
    cx, cy, R, r = size / 2, size * 0.53, size * 0.38, size * 0.155
    pts = [(cx + (R if i % 2 == 0 else r) * math.cos(-math.pi / 2 + i * math.pi / 5),
            cy + (R if i % 2 == 0 else r) * math.sin(-math.pi / 2 + i * math.pi / 5)) for i in range(10)]
    ImageDraw.Draw(im).polygon(pts, fill=(255, 255, 255, 255))
    return im


def _icon_thumb(d, x, y, s, col, w):
    u = s / 14
    d.rectangle((x + 0.5 * u, y + 6 * u, x + 3 * u, y + 13.5 * u), outline=col, width=w)
    d.line([(x + 3 * u, y + 13.5 * u), (x + 11 * u, y + 13.5 * u), (x + 13.5 * u, y + 7.5 * u), (x + 13.2 * u, y + 6 * u),
            (x + 12 * u, y + 5.2 * u), (x + 8.5 * u, y + 5.2 * u), (x + 9.2 * u, y + 2 * u), (x + 8 * u, y + 0.6 * u),
            (x + 7 * u, y + 0.8 * u), (x + 3 * u, y + 6 * u)], fill=col, width=w, joint="curve")


def _icon_share(d, x, y, s, col, w):
    u = s / 14
    pts = [(11.3, 2.6), (2.7, 7), (11.3, 11.4)]
    r = 2.1 * u
    d.line([(x + 9.4 * u, y + 3.6 * u), (x + 4.6 * u, y + 6 * u)], fill=col, width=w)
    d.line([(x + 4.6 * u, y + 8 * u), (x + 9.4 * u, y + 10.4 * u)], fill=col, width=w)
    for px, py in pts:
        d.ellipse((x + px * u - r, y + py * u - r, x + px * u + r, y + py * u + r), outline=col, width=w)


def _icon_flag(d, x, y, s, col, w):
    u = s / 16
    d.line([(x + 2 * u, y + 15.5 * u), (x + 2 * u, y + 1 * u)], fill=col, width=w)
    d.line([(x + 2 * u, y + 1.5 * u), (x + 14 * u, y + 1.5 * u), (x + 10.5 * u, y + 5.5 * u), (x + 14 * u, y + 9.5 * u),
            (x + 2 * u, y + 9.5 * u)], fill=col, width=w, joint="curve")


def render_trustpilot_review(
    name: str,
    comment: str,
    avatar: str | Path | None = None,
    *,
    title: str | None = None,
    stars: int = 5,
    date: str | None = "2 days ago",
    country: str | None = "NL",
    reviews: int | None = 1,
    experience: str | None = None,
    label: str | None = None,
    verified: bool = False,
    useful: int | None = None,
    reply: str | None = None,
    company: str = "the company",
    company_logo: str | Path | None = None,
    reply_date: str | None = None,
    actions: bool = True,
    lang: str = "en",
    scale: float = 1.0,
    theme: str = "light",
    width: int | None = None,
    max_lines: int | None = None,
    shadow: bool = True,
    border: bool = False,
    square: bool = False,
    blur: bool | str = False,
) -> Image.Image:
    """
    experience  eerste grijze label (datum van ervaring, bv. "26 november 2026")
    label       tweede grijs label, bv. "Review zonder uitnodiging"; verified=True zet "Geverifieerd"
    useful      getal (vet) achter "Nuttig"
    reply       antwoord van het bedrijf; company = naam, company_logo = logo-afbeelding
    border      dun grijs randje zoals de kaarten bovenaan de bedrijfspagina
    """
    if theme == "dark":
        theme = "invert"
    c = THEMES[theme]
    L = LABELS.get(lang, LABELS["en"])
    k = scale * SS * DP
    s = {key: v * k for key, v in BASE.items()}
    if width:
        s["width"] = width * scale * SS
    if verified and not label:
        label = L["verified"]

    f_name = _IGType(_font(s["name"], 575), s["name"])
    f_sub = _font(s["sub"], 350)
    f_bullet = _font(10 * k, 400)
    f_title = _IGType(_font(s["title"], 575), s["title"])
    f_text = _IGType(_font(s["text"], 350), s["text"])
    f_chip = _font(s["chip_text"], 400)
    f_act = _font(s["action"], 350)
    f_act_b = _font(s["action"], 675)
    f_rhead = _font(s["text"], 575)
    f_rdate = _font(12 * k, 350)

    W = s["width"]
    P = s["pad"]
    tw = W - 2 * P
    tlines = _wrap_words(title.strip(), f_title, tw) if title else []
    lines = _truncate(_wrap_words(comment.strip(), f_text, tw), f_text, tw, max_lines)
    rlines = _wrap_words(reply.strip(), f_text, tw - s["reply_indent"]) if reply else []
    chips = [x for x in (experience, label) if x]

    # verticale opbouw (relatief aan de binnenkant van de kaart)
    y = s["stars_top"] + s["star"] + s["title_top_gap"]
    y_title = []
    for _ in tlines:
        y_title.append(y)
        y += s["title_lh"]
    if tlines:
        y += s["title_after"]
    y_text = []
    for _ in lines:
        y_text.append(y)
        y += s["line"]
    if chips:
        y_chips = y + s["chip_gap"]
        y = y_chips + s["chip_h"]
    if actions:
        y_act = y + s["action_gap"]
        y = y_act + s["action_h"]
    if rlines:
        y_reply = y + s["reply_gap"]
        y_rtext0 = y_reply + s["reply_logo_h"] + 12 * k
        y = y_rtext0 + len(rlines) * s["line"]
    H = y + 2 * P

    radius = 0 if square else int(s["radius"])
    canvas, m = _card(int(W), int(H), radius, scale * SS, c["card"], shadow)
    d = ImageDraw.Draw(canvas)
    if border:
        d.rounded_rectangle((m, m, m + int(W) - 1, m + int(H) - 1), radius=int(s["radius"]), outline=c["border"],
                            width=max(1, int(k))) if radius else d.rectangle((m, m, m + int(W) - 1, m + int(H) - 1), outline=c["border"], width=max(1, int(k)))
    ox, oy = m + P, m + P
    right = m + W - P

    # kop
    canvas.alpha_composite(_avatar(avatar, name, int(s["avatar"]), s["initials"], c["initials"]), (int(ox), int(oy)))
    nx = ox + s["avatar"] + s["avatar_gap"]
    f_name.draw(canvas, nx, oy + s["name_baseline"], name, c["name"])
    if blur:
        blur_name(canvas, f_name, nx, oy + s["name_baseline"], name, name, blur)
    parts = [p for p in (country, f"{reviews} {L['review'] if reviews == 1 else L['reviews']}" if reviews else None) if p]
    x = nx
    for i, part in enumerate(parts):
        if i:
            x += 4 * k
            d.text((x, oy + s["sub_baseline"] - 1.5 * k), "•", font=f_bullet, fill=c["meta"], anchor="ls")
            x += f_bullet.getlength("•") + 4 * k
        d.text((x, oy + s["sub_baseline"]), part, font=f_sub, fill=c["meta"], anchor="ls")
        x += f_sub.getlength(part)
    if date:
        d.text((right, oy + s["date_baseline"]), date, font=f_sub, fill=c["meta"], anchor="rs")

    # sterren
    col = STAR_COLORS.get(max(1, min(5, stars)))
    sx = ox
    for i in range(5):
        canvas.alpha_composite(_star_box(int(s["star"]), col if i < stars else c["star_off"]),
                               (int(sx), int(oy + s["stars_top"])))
        sx += s["star"] + s["star_space"]

    # titel + tekst
    for top, line in zip(y_title, tlines):
        f_title.draw(canvas, ox, oy + _baseline(top, s["title_lh"], s["title"]), line, c["text"])
    for top, line in zip(y_text, lines):
        f_text.draw(canvas, ox, oy + _baseline(top, s["line"], s["text"]), line, c["text"])

    # labels
    if chips:
        x = ox
        for chip in chips:
            cw = f_chip.getlength(chip) + 2 * s["chip_pad"]
            d.rectangle((x, oy + y_chips, x + cw, oy + y_chips + s["chip_h"]), fill=c["chip"])
            d.text((x + s["chip_pad"], oy + _baseline(y_chips, s["chip_h"], s["chip_text"])), chip, font=f_chip,
                   fill=c["text"], anchor="ls")
            x += cw + s["chip_space"]

    # Nuttig / Delen / vlag
    if actions:
        lw = max(1, int(1.15 * k))
        ic = s["action_icon"]
        base = oy + _baseline(y_act, s["action_h"], s["action"])
        iy = oy + y_act + 3 * k
        x = ox
        _icon_thumb(d, x, iy, ic, c["meta"], lw)
        x += ic + s["action_icon_gap"]
        d.text((x, base), L["useful"], font=f_act, fill=c["meta"], anchor="ls")
        x += f_act.getlength(L["useful"])
        if useful:
            x += 4 * k
            d.text((x, base), str(useful), font=f_act_b, fill=c["meta"], anchor="ls")
            x += f_act_b.getlength(str(useful))
        x += s["action_space"]
        _icon_share(d, x, iy, ic, c["meta"], lw)
        x += ic + s["action_icon_gap"]
        d.text((x, base), L["share"], font=f_act, fill=c["meta"], anchor="ls")
        x += f_act.getlength(L["share"]) + s["action_space"]
        _icon_flag(d, x, oy + y_act + 2 * k, 16 * k, c["meta"], lw)

    # antwoord bedrijf: boogje links, logo, kop + datum, tekst ingesprongen
    if rlines:
        ry = oy + y_reply
        d.arc((ox, ry - 14 * k, ox + 28 * k, ry + 38 * k), 90, 180, fill=c["curve"], width=max(1, int(k)))
        lx = ox + s["reply_indent"]
        lwid, lh = int(s["reply_logo_w"]), int(s["reply_logo_h"])
        logo = resolve_avatar(company_logo) if company_logo else None
        if logo:
            li = ImageOps.contain(Image.open(logo).convert("RGBA"), (lwid, lh), Image.LANCZOS)
            canvas.alpha_composite(li, (int(lx + (lwid - li.width) / 2), int(ry + (lh - li.height) / 2)))
        else:
            d.rounded_rectangle((lx, ry, lx + lwid, ry + lh), radius=int(4 * k), fill=c["chip"])
            d.text((lx + lwid / 2, ry + lh / 2), _initials(company), font=_font(12 * k, 575), fill=c["name"], anchor="mm")
        hx = lx + lwid + 8 * k
        d.text((hx, ry + 14 * k), L["reply"].format(company=company), font=f_rhead, fill=c["name"], anchor="ls")
        if reply_date:
            d.text((hx, ry + 30 * k), reply_date, font=f_rdate, fill=c["name"], anchor="ls")
        for n, line in enumerate(rlines):
            f_text.draw(canvas, lx, oy + _baseline(y_rtext0 + n * s["line"], s["line"], s["text"]), line, c["text"])

    return canvas.resize((max(1, canvas.width // SS), max(1, canvas.height // SS)), Image.BOX)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Trustpilot review renderen (PNG of over video).")
    p.add_argument("-n", "--name")
    p.add_argument("-c", "--comment", help="reviewtekst")
    p.add_argument("-t", "--title", help="titel van de review (vet)")
    p.add_argument("-a", "--avatar", help="foto of naam uit avatars/; zonder = initialen op pastelrondje")
    p.add_argument("-o", "--out")
    p.add_argument("--stars", type=int, default=5)
    p.add_argument("--date", default="2 days ago", help='rechtsboven, bv. "2 dagen geleden" ("" = weglaten)')
    p.add_argument("--country", default="NL", help='landcode onder de naam ("" = weglaten)')
    p.add_argument("--reviews", type=int, default=1, help="aantal reviews van de schrijver (0 = weglaten)")
    p.add_argument("--experience", help='grijs label met datum van ervaring, bv. "26 november 2026"')
    p.add_argument("--label", help='tweede grijs label, bv. "Review zonder uitnodiging"')
    p.add_argument("--verified", action="store_true", help='tweede label = "Geverifieerd"/"Verified"')
    p.add_argument("--useful", type=int, help="getal achter Nuttig")
    p.add_argument("--reply", help="antwoord van het bedrijf")
    p.add_argument("--company", default="the company")
    p.add_argument("--company-logo")
    p.add_argument("--reply-date")
    p.add_argument("--no-actions", action="store_true", help="zonder Nuttig/Delen-rij")
    p.add_argument("--lang", choices=list(LABELS), default="en")
    p.add_argument("--invert", action="store_true", help="donkere modus")
    p.add_argument("--no-shadow", action="store_true")
    p.add_argument("--border", action="store_true", help="dun grijs randje om de kaart")
    p.add_argument("--square", action="store_true", help="vierkante hoeken, zoals een screenshot")
    p.add_argument("--blur-name", nargs="?", const="all", choices=["all", "last"])
    p.add_argument("--scale", type=float)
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
        img = render_trustpilot_review(
            job["name"], job["comment"], job.get("avatar"), title=g("title"), stars=g("stars"),
            date=g("date") or None, country=g("country") or None, reviews=g("reviews"),
            experience=g("experience"), label=g("label"), verified=g("verified"), useful=g("useful"),
            reply=g("reply"), company=g("company"), company_logo=g("company_logo"), reply_date=g("reply_date"),
            actions=not g("no_actions"), lang=g("lang"), scale=scale,
            theme=job.get("theme", "invert" if args.invert else "light"), width=g("width"),
            max_lines=g("max_lines"), shadow=not g("no_shadow"), border=g("border"), square=g("square"), blur=g("blur_name"),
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

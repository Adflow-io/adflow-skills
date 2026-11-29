#!/usr/bin/env python3
"""
Google review — herbruikbaar component (Google Maps-reviewkaart, Android-look).

Witte kaart met profielfoto (of Google-standaard: gekleurd rondje met beginletter), naam,
"Local Guide · 54 reviews · 12 photos", sterren + datum, reviewtekst en onderaan "Like" en
"Share". Optioneel een reactie van de eigenaar.

Gebruik als module:
    from google_review import render_google_review
    render_google_review("Sanne de Vries", "Super fijne winkel!", stars=5, date="2 weeks ago").save("g.png")

Gebruik als CLI:
    python3 scripts/google_review.py -n "Sanne de Vries" -c "Super fijne winkel!" --stars 5 --date "2 weeks ago" -o g.png
    python3 scripts/google_review.py -n "..." -c "..." --meta "Local Guide · 54 reviews · 12 photos" --likes 3 -o g.png
    python3 scripts/google_review.py -n "..." -c "..." --owner "Dank je wel Sanne!" --owner-date "1 week ago" -o g.png
    python3 scripts/google_review.py -n "..." -c "..." --lang nl -o g.png        # "Vind ik leuk", "Delen", ...
    python3 scripts/google_review.py -n "..." -c "..." --video in.mp4 -o out.mp4 --start 0 --end 3
    python3 scripts/google_review.py --batch reviews.json   # lijst van {"name","comment","out",...}

Maten, kleuren en lettergroottes gemeten in de DOM van Google Maps (web, 28-11-2026), omgerekend
naar 1080 px breed (1 css-px = 2.625 px, schaal 1.0). Google gebruikt Google Sans Text; wij Roboto.
Lettertype: Roboto (scripts/fonts/Roboto.ttf, OFL), Google Sans is niet vrij te gebruiken.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
from overlay_common import _IGType, _card  # noqa: E402
from overlay_common import POSITIONS, SS, blur_name, resolve_avatar, _truncate, _video_width, _wrap_words, overlay_on_video  # noqa: E402

ROBOTO = Path(__file__).resolve().parent / "fonts" / "Roboto.ttf"
DP = 2.625

THEMES = {
    "light": {"card": (255, 255, 255, 255), "name": (31, 31, 31, 255), "text": (31, 31, 31, 255),
              "meta": (94, 94, 94, 255), "star_off": (227, 227, 227, 255), "icon": (31, 31, 31, 255),
              "rule": (218, 220, 224, 255)},
    "invert": {"card": (31, 31, 31, 255), "name": (227, 227, 227, 255), "text": (227, 227, 227, 255),
               "meta": (168, 172, 177, 255), "star_off": (95, 99, 104, 255), "icon": (196, 199, 197, 255),
               "rule": (68, 71, 70, 255)},
}
STAR_ON = (255, 187, 41, 255)
# kleuren van Googles standaard-avatars (beginletter op gekleurd rondje)
AVATAR_COLORS = [(92, 107, 192), (0, 137, 123), (233, 30, 99), (121, 85, 72), (3, 155, 229),
                 (124, 179, 66), (244, 81, 30), (126, 87, 194), (84, 110, 122), (192, 202, 51)]

LABELS = {
    "en": {"like": "Like", "share": "Share", "owner": "Response from the owner"},
    "nl": {"like": "Een like geven", "share": "Delen", "owner": "Reactie van de eigenaar"},
    "de": {"like": "Gefällt mir", "share": "Teilen", "owner": "Antwort vom Inhaber"},
    "fr": {"like": "J'aime", "share": "Partager", "owner": "Réponse du propriétaire"},
}

# maten in CSS-px, gemeten in de DOM van Google Maps (web, nov 2026; reviewbreedte 402)
BASE_DP = {
    "width": 402, "pad_x": 24, "pad_top": 18, "pad_bottom": 6, "radius": 16,
    "avatar": 32, "avatar_gap": 12,
    "name": 16.5, "sub": 14.5, "text": 14.5, "date": 14.5, "action": 14.5,  # +3,5%: Roboto is smaller dan Google Sans Text
    "name_baseline": 13,      # bovenkant avatar -> baseline naam
    "sub_gap": 18.5,          # baseline naam -> baseline subregel
    "stars_gap": 18,          # onderkant avatar -> bovenkant sterren
    "star": 16, "star_space": 0, "date_gap": 7,
    "text_gap": 39.5,         # bovenkant sterren -> baseline eerste regel
    "line": 21,
    "action_gap": 14,         # baseline laatste regel -> bovenkant actierij (zonder foto's)
    "action_h": 40, "action_pad": 12, "action_icon": 18, "action_icon_gap": 8, "action_space": 36,
    "owner_gap": 14, "owner_indent": 0, "owner_line": 20,
}


def _font(size: float, weight: str) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(ROBOTO), size)
    w = {"Regular": 400, "Medium": 500, "Name": 450}.get(weight, 400)  # Name ≈ Google Sans Text 400
    try:
        f.set_variation_by_axes([w, 100])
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
        letter = (name.strip()[:1] or "?").upper()
        ImageDraw.Draw(img).text((size / 2, size / 2), letter, font=_font(size * 0.5, "Regular"),
                                 fill=(255, 255, 255, 255), anchor="mm")
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    return out


def _star(d: ImageDraw.ImageDraw, x: float, y: float, size: float, fill) -> None:
    import math
    cx, cy, R, r = x + size / 2, y + size * 0.52, size * 0.43, size * 0.18  # ster vult ~85% van het 16px-vak
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rad = R if i % 2 == 0 else r
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    d.polygon(pts, fill=fill)


def _thumb(d: ImageDraw.ImageDraw, x: float, y: float, s: float, col, w: int) -> None:
    """Duim-omhoog (outline), Material 'thumb_up_off_alt'-achtig, in een vak van s×s."""
    u = s / 24
    d.rounded_rectangle((x + 2 * u, y + 10 * u, x + 6 * u, y + 21 * u), radius=u, outline=col, width=w)
    d.line([(x + 8 * u, y + 21 * u), (x + 18 * u, y + 21 * u), (x + 21 * u, y + 13 * u), (x + 21 * u, y + 11 * u),
            (x + 19.5 * u, y + 9.5 * u), (x + 14 * u, y + 9.5 * u), (x + 15 * u, y + 4.5 * u),
            (x + 13 * u, y + 2.5 * u), (x + 8 * u, y + 9.5 * u), (x + 8 * u, y + 21 * u)],
           fill=col, width=w, joint="curve")


def _share(d: ImageDraw.ImageDraw, x: float, y: float, s: float, col, w: int) -> None:
    u = s / 24
    pts = [(18, 5), (6, 12), (18, 19)]
    d.line([(x + 18 * u, y + 5 * u), (x + 6 * u, y + 12 * u), (x + 18 * u, y + 19 * u)], fill=col, width=w)
    for px, py in pts:
        r = 3 * u
        d.ellipse((x + px * u - r, y + py * u - r, x + px * u + r, y + py * u + r), fill=col)


def render_google_review(
    name: str,
    comment: str,
    avatar: str | Path | None = None,
    *,
    stars: int = 5,
    date: str = "2 weeks ago",
    meta: str | None = None,
    likes: int | None = None,
    owner: str | None = None,
    owner_date: str | None = None,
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
    stars       1–5 gele sterren
    date        tekst naast de sterren ("2 weeks ago", "een maand geleden")
    meta        regel onder de naam ("Local Guide · 54 reviews"); None = geen regel
    likes       getal naast het duimpje (None/0 = alleen het woord "Like")
    owner       reactie van de eigenaar onder de review (optioneel)
    actions     False = zonder Like/Share-rij
    """
    if theme == "dark":
        theme = "invert"
    c = THEMES[theme]
    L = LABELS.get(lang, LABELS["en"])
    k = scale * SS * DP
    s = {key: v * k for key, v in BASE_DP.items()}
    if width:
        s["width"] = width * scale * SS

    f_name = _IGType(_font(s["name"], "Name"), s["name"])
    f_sub = _font(s["sub"], "Regular")
    f_text = _IGType(_font(s["text"], "Regular"), s["text"])
    f_date = _font(s["date"], "Regular")
    f_act = _font(s["action"], "Medium")
    f_owner_h = _font(s["text"], "Medium")

    W = s["width"]
    text_w = W - 2 * s["pad_x"]
    lines = _truncate(_wrap_words(comment.strip(), f_text, text_w), f_text, text_w, max_lines)
    owner_lines = _wrap_words(owner.strip(), f_text, text_w - s["owner_indent"]) if owner else []

    # verticale opbouw
    y_av = s["pad_top"]
    y_stars = y_av + s["avatar"] + s["stars_gap"]
    y_text0 = y_stars + s["text_gap"]
    y_last = y_text0 + (len(lines) - 1) * s["line"]
    y = y_last
    if owner_lines:
        y_owner_h = y + s["owner_gap"] + s["line"]
        y_owner0 = y_owner_h + s["owner_line"]
        y = y_owner0 + (len(owner_lines) - 1) * s["owner_line"]
    if actions:
        y_act = y + s["action_gap"]
        H = y_act + s["action_h"] + s["pad_bottom"]
    else:
        H = y + s["pad_top"]

    canvas, m = _card(int(W), int(H), 0 if square else int(s["radius"]), scale * SS, c["card"], shadow)
    d = ImageDraw.Draw(canvas)
    ox, oy = m, m
    px = ox + s["pad_x"]

    # kop: avatar, naam, subregel, drie puntjes
    canvas.alpha_composite(_avatar(avatar, name, int(s["avatar"])), (int(px), int(oy + y_av)))
    nx = px + s["avatar"] + s["avatar_gap"]
    nb = oy + y_av + s["name_baseline"]
    if not meta:
        nb = oy + y_av + s["avatar"] / 2 + s["name"] * 0.36
    f_name.draw(canvas, nx, nb, name, c["name"])
    if blur:
        blur_name(canvas, f_name, nx, nb, name, name, blur)
    if meta:
        d.text((nx, nb + s["sub_gap"]), meta, font=f_sub, fill=c["meta"], anchor="ls")
    dot_r = 1.5 * k
    dx = ox + W - 33 * k
    dcy = oy + y_av + 18 * k
    for i in (-1, 0, 1):
        d.ellipse((dx - dot_r, dcy + i * 4.5 * k - dot_r, dx + dot_r, dcy + i * 4.5 * k + dot_r), fill=c["icon"])

    # sterren + datum
    sx = px
    for i in range(5):
        _star(d, sx, oy + y_stars, s["star"], STAR_ON if i < stars else c["star_off"])
        sx += s["star"] + s["star_space"]
    d.text((sx - s["star_space"] + s["date_gap"], oy + y_stars + s["star"] * 0.91), date, font=f_date,
           fill=c["meta"], anchor="ls")

    # reviewtekst
    for n, line in enumerate(lines):
        f_text.draw(canvas, px, oy + y_text0 + n * s["line"], line, c["text"])

    # reactie eigenaar
    if owner_lines:
        hx = px + s["owner_indent"]
        d.text((hx, oy + y_owner_h), L["owner"], font=f_owner_h, fill=c["name"], anchor="ls")
        if owner_date:
            d.text((hx + f_owner_h.getlength(L["owner"]) + 8 * k, oy + y_owner_h), owner_date, font=f_date,
                   fill=c["meta"], anchor="ls")
        for n, line in enumerate(owner_lines):
            f_text.draw(canvas, hx, oy + y_owner0 + n * s["owner_line"], line, c["text"])

    # Like / Share
    if actions:
        lw = max(1, int(1.8 * k))
        ic = s["action_icon"]
        cy = oy + y_act + s["action_h"] / 2
        base = cy + s["action"] * 0.36
        x = px + s["action_pad"]
        _thumb(d, x, cy - ic / 2, ic, c["icon"], lw)
        x += ic + s["action_icon_gap"]
        label = str(likes) if likes else L["like"]
        d.text((x, base), label, font=f_act, fill=c["icon"], anchor="ls")
        x += f_act.getlength(label) + s["action_space"]
        _share(d, x, cy - ic / 2, ic, c["icon"], lw)
        x += ic + s["action_icon_gap"]
        d.text((x, base), L["share"], font=f_act, fill=c["icon"], anchor="ls")

    return canvas.resize((max(1, canvas.width // SS), max(1, canvas.height // SS)), Image.BOX)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Google review renderen (PNG of over video).")
    p.add_argument("-n", "--name")
    p.add_argument("-c", "--comment")
    p.add_argument("-a", "--avatar", help="foto of naam uit avatars/; zonder = gekleurd rondje met beginletter")
    p.add_argument("-o", "--out")
    p.add_argument("--stars", type=int, default=5)
    p.add_argument("--date", default="2 weeks ago")
    p.add_argument("--meta", help='regel onder de naam, bv. "Local Guide · 54 reviews · 12 photos"')
    p.add_argument("--likes", type=int, help="getal naast het duimpje")
    p.add_argument("--owner", help="reactie van de eigenaar")
    p.add_argument("--owner-date")
    p.add_argument("--no-actions", action="store_true", help="zonder Like/Share-rij")
    p.add_argument("--lang", choices=list(LABELS), default="en", help="taal van Like/Share/eigenaar-kop")
    p.add_argument("--invert", action="store_true", help="donkere modus")
    p.add_argument("--no-shadow", action="store_true")
    p.add_argument("--square", action="store_true", help="vierkante hoeken, zoals een screenshot")
    p.add_argument("--blur-name", nargs="?", const="all", choices=["all", "last"])
    p.add_argument("--scale", type=float, help="standaard: videobreedte/1080, of 1.0 zonder video")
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
        img = render_google_review(
            job["name"], job["comment"], job.get("avatar"),
            stars=job.get("stars", args.stars), date=job.get("date", args.date), meta=job.get("meta", args.meta),
            likes=job.get("likes", args.likes), owner=job.get("owner", args.owner),
            owner_date=job.get("owner_date", args.owner_date), actions=not job.get("no_actions", args.no_actions),
            lang=job.get("lang", args.lang), scale=scale,
            theme=job.get("theme", "invert" if args.invert else "light"), width=job.get("width", args.width),
            max_lines=job.get("max_lines", args.max_lines), shadow=not job.get("no_shadow", args.no_shadow),
            square=job.get("square", args.square),
            blur=job.get("blur_name", args.blur_name),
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

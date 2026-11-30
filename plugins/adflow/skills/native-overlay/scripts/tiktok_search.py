#!/usr/bin/env python3
"""
TikTok-zoeken — herbruikbaar component, twee onderdelen:

1. De regel "Others searched for" / "Anderen zochten naar" onder een video (standaard).
   --style feed (standaard): de balk onderaan een video in de For You-feed: half doorzichtig
   donker, vergrootglas, "Anderen zochten naar · <zoekterm>" en een pijltje > rechts.
   --style comments: de regel bovenaan de reacties: grijs label, blauw vergrootglas + zoekterm.
2. --search: de TikTok-zoekpagina: terugpijl, grijze zoekbalk met de getypte tekst (en cursor),
   kruisje, rood "Zoeken", en daaronder de suggesties (vergrootglas, tekst, pijltje ↖).

Gebruik als module:
    from tiktok_search import render_tiktok_others, render_tiktok_search
    render_tiktok_others("shampoo voor krullend haar", lang="nl").save("t.png")
    render_tiktok_search("shampoo voor", ["shampoo voor krullend haar", "shampoo voor blond haar"]).save("s.png")

Gebruik als CLI:
    python3 scripts/tiktok_search.py --term "shampoo voor krullend haar" --lang nl -o t.png
    python3 scripts/tiktok_search.py --term "..." --style comments -o t.png
    python3 scripts/tiktok_search.py --search --query "shampoo voor" \\
        --suggestions "shampoo voor krullend haar" "shampoo voor blond haar" --lang nl -o s.png
    python3 scripts/tiktok_search.py --search --query "..." --suggestions "..." --invert --square -o s.png
    python3 scripts/tiktok_search.py --term "..." --video in.mp4 -o out.mp4 --start 0 --end 3
    python3 scripts/tiktok_search.py --batch zoek.json   # lijst van {"kind": "others|search", "term"/"query", "out", ...}

NIET live gemeten: tiktok.com toont aan een geautomatiseerde browser een puzzel-captcha (die lossen
we niet op), en de zoekregel/zoekpagina zitten vooral in de app. Maten en kleuren komen uit de
TikTok-app (iOS, pt × 3 = px op een 1080 brede screenshot) en zijn geschat. TikTok-rood #FE2C55
en tekstzwart #161823 zijn TikToks eigen merkkleuren. Lettertype: TikTok Sans (scripts/fonts, OFL),
het echte app-font.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from instagram_comment import _IGType, _card  # noqa: E402
from tiktok_comment import POSITIONS, SS, _load_font, _video_width, overlay_on_video  # noqa: E402

TIKTOK_SANS = Path(__file__).resolve().parent / "fonts" / "TikTokSans.ttf"
PT = 3.0  # 1 pt = 3 px op een 1080 brede iPhone-screenshot

RED = (254, 44, 85, 255)
LINK = (43, 93, 185, 255)

LABELS = {
    "en": {"others": "Others searched for", "search": "Search"},
    "nl": {"others": "Anderen zochten naar", "search": "Zoeken"},
    "de": {"others": "Andere suchten nach", "search": "Suchen"},
    "fr": {"others": "D'autres ont recherché", "search": "Rechercher"},
}

THEMES = {
    "light": {"page": (255, 255, 255, 255), "field": (241, 241, 242, 255), "text": (22, 24, 35, 255),
              "sub": (22, 24, 35, 150), "icon": (138, 139, 145, 255), "clear": (170, 171, 176, 255),
              "back": (22, 24, 35, 255)},
    "invert": {"page": (18, 18, 18, 255), "field": (47, 47, 47, 255), "text": (255, 255, 255, 235),
               "sub": (255, 255, 255, 150), "icon": (160, 160, 165, 255), "clear": (110, 110, 115, 255),
               "back": (255, 255, 255, 255)},
}

# maten in pt (iOS), geschat uit de TikTok-app
BASE_PT = {
    "width": 333,
    # feed-balk
    "bar_h": 40, "bar_r": 8, "bar_pad": 12, "bar_icon": 16, "bar_gap": 8, "bar_size": 13, "chev": 10,
    # comments-regel
    "row_h": 44, "row_r": 12, "row_pad": 16, "row_size": 14, "row_icon": 14, "row_gap": 6,
    # zoekpagina
    "top_pad": 8, "back_x": 10, "back": 22, "field_x": 42, "field_h": 36, "field_r": 4,
    "field_icon": 18, "field_icon_x": 10, "field_text_x": 36, "text": 16, "clear": 16,
    "btn_pad": 14, "btn_size": 16,
    "list_gap": 6, "sug_h": 48, "sug_icon": 18, "sug_icon_x": 16, "sug_text_x": 48, "sug_size": 16,
    "arrow": 18, "arrow_right": 16, "pad_bottom": 8, "caret_w": 1.5, "caret_h": 20,
}


def _font(size: float, weight: int):
    return _load_font((str(TIKTOK_SANS), 0, weight), size)


def _magnifier(d, x, y, s, col, w=None):
    u = s / 24
    w = w or max(1, int(2.4 * u))
    cx, cy, r = x + 10.5 * u, y + 10.5 * u, 6.8 * u
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=col, width=w)
    d.line([(x + 15.6 * u, y + 15.6 * u), (x + 21 * u, y + 21 * u)], fill=col, width=w)


def _chevron(d, x, y, s, col, left=False):
    u = s / 24
    w = max(1, int(2.6 * u))
    pts = [(9, 4), (17, 12), (9, 20)] if not left else [(16, 4), (8, 12), (16, 20)]
    d.line([(x + px * u, y + py * u) for px, py in pts], fill=col, width=w, joint="curve")


def _north_west(d, x, y, s, col):
    u = s / 24
    w = max(1, int(2.2 * u))
    d.line([(x + 18 * u, y + 18 * u), (x + 7 * u, y + 7 * u)], fill=col, width=w)
    d.line([(x + 7 * u, y + 15 * u), (x + 7 * u, y + 7 * u), (x + 15 * u, y + 7 * u)], fill=col, width=w, joint="curve")


def _clear(d, cx, cy, size, bg, fg):
    r = size / 2
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=bg)
    a, w = r * 0.38, max(1, int(size * 0.1))
    d.line([(cx - a, cy - a), (cx + a, cy + a)], fill=fg, width=w)
    d.line([(cx + a, cy - a), (cx - a, cy + a)], fill=fg, width=w)


def _baseline(t: _IGType, cy: float) -> float:
    asc, desc = t.font.getmetrics()
    return cy - (asc + desc) / 2 + asc


def render_tiktok_others(
    term: str,
    *,
    style: str = "feed",
    lang: str = "en",
    label: str | None = None,
    scale: float = 1.0,
    theme: str = "light",
    shadow: bool = False,
    square: bool = False,
    width: float | None = None,
) -> Image.Image:
    """
    term    de zoekterm (van de gebruiker)
    style   feed = balk onderaan de video; comments = regel bovenaan de reacties
    label   eigen label i.p.v. "Others searched for"
    """
    if theme == "dark":
        theme = "invert"
    c = THEMES[theme]
    k = scale * SS * PT
    s = {key: v * k for key, v in BASE_PT.items()}
    lab = label or LABELS.get(lang, LABELS["en"])["others"]
    W_max = width * scale * SS if width else 352 * k  # max. breedte; korter = balk krimpt mee

    if style == "comments":
        f_lab = _IGType(_font(s["row_size"], 400), s["row_size"])
        f_term = _IGType(_font(s["row_size"], 600), s["row_size"])
        H = s["row_h"]
        need = 2 * s["row_pad"] + f_lab.width(lab + ":") + s["row_gap"] * 2.5 + s["row_icon"] + f_term.width(term)
        W = min(W_max, need)
        canvas, m = _card(int(W), int(H), 0 if square else int(s["row_r"]), scale * SS, c["page"], shadow)
        d = ImageDraw.Draw(canvas)
        cy = m + H / 2
        base = _baseline(f_lab, cy)
        x = m + s["row_pad"]
        f_lab.draw(canvas, x, base, lab + ":", c["sub"])
        x += f_lab.width(lab + ":") + s["row_gap"] * 1.5
        _magnifier(d, x, cy - s["row_icon"] / 2, s["row_icon"], LINK)
        x += s["row_icon"] + s["row_gap"]
        max_w = m + W - s["row_pad"] - x
        t = term
        while t and f_term.width(t) > max_w:
            t = t[:-2] + "…" if len(t) > 2 else ""
        f_term.draw(canvas, x, base, t, LINK)
    else:
        # feed: half doorzichtige donkere balk, witte tekst (licht/donker maakt hier niets uit)
        f_lab = _IGType(_font(s["bar_size"], 400), s["bar_size"])
        f_term = _IGType(_font(s["bar_size"], 600), s["bar_size"])
        H = s["bar_h"]
        need = (2 * s["bar_pad"] + s["bar_icon"] + 2 * s["bar_gap"] + f_lab.width(f"{lab} · ")
                + f_term.width(term) + s["chev"] + s["bar_gap"])
        W = min(W_max, need)
        canvas, m = _card(int(W), int(H), 0 if square else int(s["bar_r"]), scale * SS, (0, 0, 0, 115), shadow)
        d = ImageDraw.Draw(canvas)
        cy = m + H / 2
        base = _baseline(f_lab, cy)
        x = m + s["bar_pad"]
        _magnifier(d, x, cy - s["bar_icon"] / 2, s["bar_icon"], (255, 255, 255, 255))
        x += s["bar_icon"] + s["bar_gap"]
        pre = f"{lab} · "
        f_lab.draw(canvas, x, base, pre, (255, 255, 255, 200))
        x += f_lab.width(pre)
        max_w = m + W - s["bar_pad"] - s["chev"] - s["bar_gap"] - x
        t = term
        while t and f_term.width(t) > max_w:
            t = t[:-2] + "…" if len(t) > 2 else ""
        f_term.draw(canvas, x, base, t, (255, 255, 255, 255))
        _chevron(d, m + W - s["bar_pad"] - s["chev"], cy - s["chev"] / 2, s["chev"], (255, 255, 255, 200))
    return canvas.resize((max(1, canvas.width // SS), max(1, canvas.height // SS)), Image.BOX)


def render_tiktok_search(
    query: str,
    suggestions: list[str] | None = None,
    *,
    cursor: bool = True,
    lang: str = "en",
    scale: float = 1.0,
    theme: str = "light",
    shadow: bool = True,
    square: bool = False,
    max_suggestions: int | None = None,
) -> Image.Image:
    """
    query        getypte tekst in de zoekbalk
    suggestions  suggesties (van de gebruiker); leeg = alleen de zoekbalk
    """
    if theme == "dark":
        theme = "invert"
    c = THEMES[theme]
    k = scale * SS * PT
    s = {key: v * k for key, v in BASE_PT.items()}
    L = LABELS.get(lang, LABELS["en"])
    sugs = list(suggestions or [])[: max_suggestions or None]

    f_text = _IGType(_font(s["text"], 400), s["text"])
    f_btn = _font(s["btn_size"], 600)
    f_sug = _IGType(_font(s["sug_size"], 500), s["sug_size"])

    W = s["width"]
    field_y = s["top_pad"]
    list_y = field_y + s["field_h"] + s["list_gap"]
    H = list_y + len(sugs) * s["sug_h"] + s["pad_bottom"] if sugs else field_y * 2 + s["field_h"]

    canvas, m = _card(int(W), int(H), 0 if square else int(12 * k), scale * SS, c["page"], shadow)
    d = ImageDraw.Draw(canvas)
    ox, oy = m, m

    # bovenbalk: terugpijl, zoekveld, "Zoeken"
    cy = oy + field_y + s["field_h"] / 2
    _chevron(d, ox + s["back_x"], cy - s["back"] / 2, s["back"], c["back"], left=True)
    btn = L["search"]
    btn_w = f_btn.getlength(btn)
    fx0 = ox + s["field_x"]
    fx1 = ox + W - s["btn_pad"] * 2 - btn_w
    d.rounded_rectangle((fx0, oy + field_y, fx1, oy + field_y + s["field_h"]), radius=s["field_r"], fill=c["field"])
    d.text((ox + W - s["btn_pad"], _baseline(f_text, cy)), btn, font=f_btn, fill=RED, anchor="rs")
    _magnifier(d, fx0 + s["field_icon_x"], cy - s["field_icon"] / 2, s["field_icon"], c["icon"])
    tx = fx0 + s["field_text_x"]
    clear_cx = fx1 - 10 * k - s["clear"] / 2
    max_tw = clear_cx - s["clear"] / 2 - 8 * k - tx
    q = query
    while q and f_text.width(q) > max_tw:
        q = q[1:]
    f_text.draw(canvas, tx, _baseline(f_text, cy), q, c["text"])
    if cursor:
        cx = tx + f_text.width(q) + 1 * k
        d.rectangle((cx, cy - s["caret_h"] / 2, cx + s["caret_w"], cy + s["caret_h"] / 2), fill=RED)
    if query:
        _clear(d, clear_cx, cy, s["clear"], c["clear"], c["field"])

    # suggesties
    y = oy + list_y
    for sug in sugs:
        rcy = y + s["sug_h"] / 2
        _magnifier(d, ox + s["sug_icon_x"], rcy - s["sug_icon"] / 2, s["sug_icon"], c["icon"])
        _north_west(d, ox + W - s["arrow_right"] - s["arrow"], rcy - s["arrow"] / 2, s["arrow"], c["icon"])
        sx = ox + s["sug_text_x"]
        max_w = ox + W - s["arrow_right"] - s["arrow"] - 12 * k - sx
        t = sug.strip()
        while t and f_sug.width(t) > max_w:
            t = t[:-2] + "…" if len(t) > 2 else ""
        f_sug.draw(canvas, sx, _baseline(f_sug, rcy), t, c["text"])
        y += s["sug_h"]
    return canvas.resize((max(1, canvas.width // SS), max(1, canvas.height // SS)), Image.BOX)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="TikTok 'Others searched for'-regel of zoekpagina renderen (PNG of over video).")
    p.add_argument("-t", "--term", help="zoekterm voor de 'Others searched for'-regel")
    p.add_argument("--style", choices=["feed", "comments"], default="feed")
    p.add_argument("--label", help='eigen label, bv. "Ook gezocht"')
    p.add_argument("--search", action="store_true", help="zoekpagina met suggesties")
    p.add_argument("-q", "--query", help="getypte tekst (met --search)")
    p.add_argument("-s", "--suggestions", nargs="*", default=[])
    p.add_argument("--max-suggestions", type=int)
    p.add_argument("--no-cursor", action="store_true")
    p.add_argument("--lang", choices=list(LABELS), default="en")
    p.add_argument("-o", "--out")
    p.add_argument("--invert", action="store_true", help="donkere modus")
    p.add_argument("--no-shadow", action="store_true")
    p.add_argument("--shadow", action="store_true", help="feed/comments-regel met schaduw (standaard uit)")
    p.add_argument("--square", action="store_true", help="vierkante hoeken")
    p.add_argument("--width", type=float, help="max. breedte van de regel in pt bij schaal 1 (standaard 352 = 1056 px); korter krimpt mee")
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
        if not args.out or (args.search and args.query is None) or (not args.search and not args.term):
            p.error("--out plus --term (regel) of --search --query (zoekpagina) zijn verplicht (of gebruik --batch)")
        jobs = [{"kind": "search" if args.search else "others", "term": args.term, "query": args.query,
                 "suggestions": args.suggestions, "out": args.out,
                 "video": args.video, "start": args.start, "end": args.end}]
    for job in jobs:
        g = lambda key: job.get(key, getattr(args, key, None))  # noqa: E731
        video = Path(job["video"]) if job.get("video") else None
        scale = job.get("scale") or args.scale or (_video_width(video) / 1080 * 0.92 if video else 1.0)
        theme = job.get("theme", "invert" if args.invert else "light")
        if job.get("kind", "others") == "search":
            img = render_tiktok_search(job["query"], job.get("suggestions") or [], cursor=not g("no_cursor"),
                                       lang=g("lang") or "en", scale=scale, theme=theme,
                                       shadow=not g("no_shadow"), square=g("square"),
                                       max_suggestions=g("max_suggestions"))
        else:
            img = render_tiktok_others(job["term"], style=g("style") or "feed", lang=g("lang") or "en",
                                       label=g("label"), scale=scale, theme=theme,
                                       shadow=bool(g("shadow")) and not g("no_shadow"), square=g("square"),
                                       width=g("width"))
        out = Path(job["out"])
        if video:
            png = out.with_suffix(".search.png")
            img.save(png)
            overlay_on_video(png, video, out, job.get("start"), job.get("end"), job.get("position", args.position))
            print(f"✓ {out}  (overlay: {png})")
        else:
            img.save(out)
            print(f"✓ {out}  ({img.width}×{img.height})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

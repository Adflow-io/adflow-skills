#!/usr/bin/env python3
"""
iPhone Notities — herbruikbaar component (een notitie uit de Notities-app, iOS 17–18-look).

Witte (of zwarte met --invert) kaart met de datumregel gecentreerd bovenaan, een vette titel (groot) en
de tekst. In de tekst:
    - [ ] item     -> checklist-rondje (leeg)
    - [x] item     -> checklist-rondje geel gevuld met wit vinkje
    - item / * item / • item -> opsommingsteken
    ## kop / ### subkop      -> Notities-"Kop" (22 pt vet) en "Subkop" (17 pt semibold)
    emoji mag overal; een lege regel = witregel
Optioneel --header: de gele bovenbalk "‹ Notities" met deel- en meer-icoon.

Gebruik als module:
    from notes_app import render_notes
    render_notes("Boodschappen", "- [x] Havermelk\\n- [ ] Bananen 🍌").save("note.png")

Gebruik als CLI:
    python3 scripts/notes_app.py -t "Boodschappen" -b "- [x] Havermelk\\n- [ ] Bananen 🍌\\n- [ ] Brood" -o note.png
    python3 scripts/notes_app.py -t "..." --body-file notitie.txt --header --lang nl -o note.png
    python3 scripts/notes_app.py -t "..." -b "..." --invert --square -o note.png
    python3 scripts/notes_app.py -t "..." -b "..." --video in.mp4 -o out.mp4 --start 0 --end 3
    python3 scripts/notes_app.py --batch notities.json   # lijst van {"title","body","out",...}

Maten: uit iOS-metrics, niet gemeten (de Notities-app heeft geen webversie om te meten). 1 pt = 3 px
op 1080 px breed (schaal 1.0). Lettertype: SF Pro van het systeem met automatische Inter-fallback
(zelfde regelbreuken, zie ios_notification.py). Datum standaard: vandaag in de taal van --lang.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from instagram_comment import _card  # noqa: E402
from ios_notification import PT, ios_font  # noqa: E402  SF Pro + Inter-fallback, tracking, emoji
from tiktok_comment import POSITIONS, SS, _video_width, _wrap_words, overlay_on_video  # noqa: E402

YELLOW = (227, 172, 0, 255)  # Notities-accentkleur (geschat)
THEMES = {
    "light": {"bg": (255, 255, 255, 255), "text": (0, 0, 0, 255), "date": (142, 142, 147, 255),
              "circle": (199, 199, 204, 255), "accent": YELLOW},
    "invert": {"bg": (0, 0, 0, 255), "text": (255, 255, 255, 255), "date": (142, 142, 147, 255),
               "circle": (84, 84, 88, 255), "accent": (255, 199, 0, 255)},
}
MONTHS = {
    "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
           "November", "December"],
    "nl": ["januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus", "september", "oktober",
           "november", "december"],
    "de": ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober",
           "November", "Dezember"],
    "fr": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
           "novembre", "décembre"],
}
LABELS = {"en": {"back": "Notes", "at": "at"}, "nl": {"back": "Notities", "at": "om"},
          "de": {"back": "Notizen", "at": "um"}, "fr": {"back": "Notes", "at": "à"}}

# maten in pt (uit iOS-metrics, niet gemeten)
BASE_PT = {
    "width": 330, "radius": 20, "pad_x": 20, "pad_top": 16, "pad_bottom": 22,
    "header_h": 44, "date": 13, "date_gap": 14,       # baseline datum -> bovenkant titelregel
    "title": 28, "title_line": 34, "title_base": 27, "title_after": 4,  # titel: Notities-stijl "Titel"
    "h2": 22, "h2_line": 28, "h2_base": 21.5, "h3": 17, "h3_line": 24, "h3_base": 17.5,
    "body": 17, "line": 22, "base": 16.5,              # tekst: 17 pt, regel 22 pt
    "check": 22, "check_gap": 10, "check_extra": 8,   # rondje 22 pt; extra ruimte per checklist-item
    "bullet_x": 6, "bullet_text": 22,
}


def _default_date(lang: str) -> str:
    n = dt.datetime.now()
    m = MONTHS.get(lang, MONTHS["en"])[n.month - 1]
    at = LABELS.get(lang, LABELS["en"])["at"]
    if lang == "en":
        return f"{m} {n.day}, {n.year} {at} {n:%H:%M}"
    return f"{n.day} {m} {n.year} {at} {n:%H:%M}"


def _parse(body: str) -> list[tuple[str, str]]:
    """Regels -> (soort, tekst); soort: check, done, bullet, h2, h3, text."""
    out = []
    for raw in body.split("\n"):
        line = raw.rstrip()
        m = re.match(r"^\s*[-*]\s*\[( |x|X)\]\s*(.*)$", line)
        if m:
            out.append(("done" if m.group(1).lower() == "x" else "check", m.group(2)))
        elif re.match(r"^\s*([-*•])\s+", line):
            out.append(("bullet", re.sub(r"^\s*[-*•]\s+", "", line)))
        elif line.startswith("### "):
            out.append(("h3", line[4:]))
        elif line.startswith("## "):
            out.append(("h2", line[3:]))
        else:
            out.append(("text", line))
    return out


def _chevron(d, x, y, h, col, w):
    d.line([(x + h * 0.5, y), (x, y + h / 2), (x + h * 0.5, y + h)], fill=col, width=w, joint="curve")


def _share_icon(d, x, y, s, col, w):
    u = s / 24
    d.line([(x + 8 * u, y + 9 * u), (x + 5 * u, y + 9 * u), (x + 5 * u, y + 23 * u), (x + 19 * u, y + 23 * u),
            (x + 19 * u, y + 9 * u), (x + 16 * u, y + 9 * u)], fill=col, width=w, joint="curve")
    d.line([(x + 12 * u, y + 1 * u), (x + 12 * u, y + 15 * u)], fill=col, width=w)
    d.line([(x + 8 * u, y + 5 * u), (x + 12 * u, y + 1 * u), (x + 16 * u, y + 5 * u)], fill=col, width=w, joint="curve")


def _more_icon(d, x, y, s, col, w):
    d.ellipse((x, y, x + s, y + s), outline=col, width=w)
    r = s * 0.06
    for i in (-1, 0, 1):
        cx, cy = x + s / 2 + i * s * 0.24, y + s / 2
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)


def _check_circle(d, x, y, s, done, c, k):
    if done:
        d.ellipse((x, y, x + s, y + s), fill=c["accent"])
        w = max(1, int(1.9 * k * PT))
        d.line([(x + s * 0.28, y + s * 0.52), (x + s * 0.44, y + s * 0.67), (x + s * 0.72, y + s * 0.36)],
               fill=(255, 255, 255, 255), width=w, joint="curve")
    else:
        d.ellipse((x, y, x + s, y + s), outline=c["circle"], width=max(1, int(1.5 * k * PT)))


def render_notes(
    title: str,
    body: str = "",
    *,
    date: str | None = None,
    header: bool = False,
    lang: str = "en",
    scale: float = 1.0,
    theme: str = "light",
    width: int | None = None,
    shadow: bool = True,
    square: bool = False,
) -> Image.Image:
    """
    title    vette titelregel (Notities-stijl "Titel", 28 pt)
    body     tekst; "- [ ]" / "- [x]" = checklist, "- " = opsomming, "## " = kop
    date     datumregel bovenaan; None = vandaag in de taal van lang; "" = geen datum
    header   gele bovenbalk "‹ Notities" met deel- en meer-icoon
    """
    if theme == "dark":
        theme = "invert"
    c = THEMES[theme]
    L = LABELS.get(lang, LABELS["en"])
    k = scale * SS * PT
    s = {key: v * k for key, v in BASE_PT.items()}
    if width:
        s["width"] = width * scale * SS
    W = s["width"]
    date = _default_date(lang) if date is None else date
    text_w = W - 2 * s["pad_x"]

    f_date = ios_font(BASE_PT["date"], "Regular", k)
    f_title = ios_font(BASE_PT["title"], "Bold", k)
    f_body = ios_font(BASE_PT["body"], "Regular", k)
    f_h2 = ios_font(BASE_PT["h2"], "Bold", k)
    f_h3 = ios_font(BASE_PT["h3"], "Semibold", k)
    f_head = ios_font(17, "Regular", k)

    # opbouw: lijst van tekenopdrachten (soort, x, baseline, tekst, font)
    ops = []
    y = s["header_h"] if header else 0
    y += s["pad_top"]
    if date:
        y += s["date"]
        ops.append(("date", W / 2, y, date, f_date))
        y += s["date_gap"]
    if title.strip():
        for ln in _wrap_words(title.strip(), f_title, text_w):
            ops.append(("text", s["pad_x"], y + s["title_base"], ln, f_title))
            y += s["title_line"]
        y += s["title_after"]
    for kind, txt in _parse(body.strip("\n")) if body.strip() else []:
        if kind in ("check", "done"):
            tx = s["pad_x"] + s["check"] + s["check_gap"]
            lines = _wrap_words(txt, f_body, W - tx - s["pad_x"]) or [""]
            y += s["check_extra"] / 2
            ops.append((kind, s["pad_x"], y + (s["line"] - s["check"]) / 2, "", None))
            for ln in lines:
                ops.append(("text", tx, y + s["base"], ln, f_body))
                y += s["line"]
            y += s["check_extra"] / 2
        elif kind == "bullet":
            tx = s["pad_x"] + s["bullet_text"]
            ops.append(("text", s["pad_x"] + s["bullet_x"], y + s["base"], "•", f_body))
            for ln in _wrap_words(txt, f_body, W - tx - s["pad_x"]) or [""]:
                ops.append(("text", tx, y + s["base"], ln, f_body))
                y += s["line"]
        elif kind in ("h2", "h3"):
            f, line, base = (f_h2, s["h2_line"], s["h2_base"]) if kind == "h2" else (f_h3, s["h3_line"], s["h3_base"])
            for ln in _wrap_words(txt, f, text_w):
                ops.append(("text", s["pad_x"], y + base, ln, f))
                y += line
        else:
            for ln in _wrap_words(txt, f_body, text_w) or [""]:
                ops.append(("text", s["pad_x"], y + s["base"], ln, f_body))
                y += s["line"]
    H = y + s["pad_bottom"]

    canvas, m = _card(int(W), int(H), 0 if square else int(s["radius"]), k / PT, c["bg"], shadow)
    d = ImageDraw.Draw(canvas)

    if header:
        lw = max(1, int(1.7 * k))
        cy = m + s["header_h"] / 2
        _chevron(d, m + 9 * k, cy - 10 * k, 20 * k, c["accent"], max(1, int(2.6 * k)))
        f_head.draw(canvas, m + 25 * k, cy + 17 * k * 0.36, L["back"], c["accent"])
        _more_icon(d, m + W - 16 * k - 24 * k, cy - 12 * k, 24 * k, c["accent"], lw)
        _share_icon(d, m + W - 16 * k - 24 * k - 22 * k - 24 * k, cy - 13 * k, 24 * k, c["accent"], lw)

    for kind, x, b, txt, f in ops:
        if kind == "date":
            f.draw(canvas, m + x - f.width(txt) / 2, m + b, txt, c["date"])
        elif kind in ("check", "done"):
            _check_circle(d, m + x, m + b, s["check"], kind == "done", c, k / PT)
        else:
            f.draw(canvas, m + x, m + b, txt, c["text"])

    return canvas.resize((max(1, canvas.width // SS), max(1, canvas.height // SS)), Image.BOX)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="iPhone Notities-notitie renderen (PNG of over video).")
    p.add_argument("-t", "--title")
    p.add_argument("-b", "--body", help='tekst; \\n = nieuwe regel, "- [ ]" / "- [x]" = checklist, "- " = opsomming')
    p.add_argument("--body-file", help="tekst uit een bestand")
    p.add_argument("-o", "--out")
    p.add_argument("--date", help='datumregel; standaard vandaag, "" = geen datum')
    p.add_argument("--header", action="store_true", help='gele bovenbalk "‹ Notities"')
    p.add_argument("--lang", choices=list(LABELS), default="en")
    p.add_argument("--invert", action="store_true", help="donkere modus")
    p.add_argument("--no-shadow", action="store_true")
    p.add_argument("--square", action="store_true", help="vierkante hoeken, zoals een screenshot")
    p.add_argument("--scale", type=float, help="standaard: videobreedte/1080 × 0.92, of 1.0 zonder video")
    p.add_argument("--width", type=int, help="kaartbreedte in px bij schaal 1 (standaard 990)")
    p.add_argument("--video")
    p.add_argument("--start", type=float)
    p.add_argument("--end", type=float)
    p.add_argument("--position", choices=list(POSITIONS), default="top")
    p.add_argument("--batch")
    args = p.parse_args(argv)

    def unescape(v):
        return v.replace("\\n", "\n") if isinstance(v, str) else v

    if args.batch:
        jobs = json.loads(Path(args.batch).read_text())
    else:
        body = Path(args.body_file).read_text() if args.body_file else (args.body or "")
        if not ((args.title or body) and args.out):
            p.error("--title en/of --body, plus --out zijn verplicht (of gebruik --batch)")
        jobs = [{"title": args.title or "", "body": body, "out": args.out, "video": args.video,
                 "start": args.start, "end": args.end}]
    for job in jobs:
        video = Path(job["video"]) if job.get("video") else None
        scale = job.get("scale") or args.scale or (_video_width(video) / 1080 * 0.92 if video else 1.0)
        img = render_notes(
            unescape(job.get("title", "")), unescape(job.get("body", "")), date=job.get("date", args.date),
            header=job.get("header", args.header), lang=job.get("lang", args.lang), scale=scale,
            theme=job.get("theme", "invert" if args.invert else "light"), width=job.get("width", args.width),
            shadow=not job.get("no_shadow", args.no_shadow), square=job.get("square", args.square),
        )
        out = Path(job["out"])
        if video:
            png = out.with_suffix(".note.png")
            img.save(png)
            overlay_on_video(png, video, out, job.get("start"), job.get("end"), job.get("position", args.position))
            print(f"✓ {out}  (notitie: {png})")
        else:
            img.save(out)
            print(f"✓ {out}  ({img.width}×{img.height})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

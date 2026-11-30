#!/usr/bin/env python3
"""
E-mail in iPhone Mail — herbruikbaar component (iOS 17–18-look).

Twee weergaven:
- bericht (standaard): ronde avatar met initialen (grijs verloop, zoals iOS-contacten) of eigen foto,
  afzendernaam (vet), datum rechts, "Aan: mij", dunne lijn, onderwerp (vet) en de berichttekst.
- --inbox: één rij uit de inbox: blauwe ongelezen-stip, afzender (vet), tijd + ›, onderwerp en
  twee regels grijze voorvertoning.

Gebruik als module:
    from email_mail import render_mail
    render_mail("Sanne de Vries", "Je bestelling", "Hoi! Je pakket is onderweg.").save("mail.png")

Gebruik als CLI:
    python3 scripts/email_mail.py -n "Sanne de Vries" -s "Je bestelling is onderweg" -b "Hoi!\\n\\nJe pakket..." -o mail.png
    python3 scripts/email_mail.py -n "..." -s "..." -b "..." --lang nl --date "Gisteren om 21:14" -o mail.png
    python3 scripts/email_mail.py -n "..." -s "..." -b "..." --inbox --time "09:41" -o rij.png
    python3 scripts/email_mail.py -n "..." -s "..." -b "..." --avatar vrouw-28-auto --blur-name last --invert -o mail.png
    python3 scripts/email_mail.py -n "..." -s "..." -b "..." --video in.mp4 -o out.mp4 --start 0 --end 3
    python3 scripts/email_mail.py --batch mails.json   # lijst van {"name","subject","body","out",...}

Maten: uit iOS-metrics, niet gemeten (Mail is een app-UI). 1 pt = 3 px op 1080 px breed (schaal 1.0).
Lettertype: SF Pro van het systeem met automatische Inter-fallback (zelfde regelbreuken, zie
ios_notification.py); initialen in SF Pro Rounded als die er is.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from instagram_comment import _card  # noqa: E402
from ios_notification import PT, circle_photo, ellipsize, ios_font  # noqa: E402
from tiktok_comment import POSITIONS, SS, blur_name, _truncate, _video_width, _wrap_words, overlay_on_video  # noqa: E402

BLUE = (0, 122, 255, 255)
THEMES = {
    "light": {"bg": (255, 255, 255, 255), "text": (0, 0, 0, 255), "meta": (138, 138, 142, 255),
              "rule": (198, 198, 200, 255), "dot": BLUE, "av_top": (168, 173, 186), "av_bot": (133, 139, 153)},
    "invert": {"bg": (0, 0, 0, 255), "text": (255, 255, 255, 255), "meta": (142, 142, 147, 255),
               "rule": (56, 56, 58, 255), "dot": (10, 132, 255, 255), "av_top": (110, 114, 124),
               "av_bot": (82, 86, 96)},
}
LABELS = {
    "en": {"to": "To:", "me": "me", "date": "09:41"},
    "nl": {"to": "Aan:", "me": "mij", "date": "09:41"},
    "de": {"to": "An:", "me": "mich", "date": "09:41"},
    "fr": {"to": "À :", "me": "moi", "date": "09:41"},
}

# maten in pt (uit iOS-metrics, niet gemeten)
BASE_PT = {
    # bericht
    "width": 330, "radius": 20, "pad_x": 16, "pad_top": 14, "pad_bottom": 20,
    "avatar": 40, "avatar_gap": 12, "name": 17, "name_base": 17, "to": 15, "to_gap": 20,
    "rule_gap": 14, "subject": 20, "subject_line": 25, "subject_base": 20, "subject_gap": 12,
    "body": 17, "line": 22, "base": 16.5, "date": 15,
    # inbox-rij
    "i_pad_left": 32, "i_pad_right": 16, "i_pad_top": 10, "i_pad_bottom": 11, "dot": 10,
    "i_name": 17, "i_name_base": 19, "i_sub": 15, "i_line": 20, "i_time": 15, "chev": 7,
}


def _initials(name: str) -> str:
    parts = [p for p in name.replace("-", " ").split() if p[:1].isalpha()]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][:1].upper()
    return (parts[0][:1] + parts[-1][:1]).upper()


def _monogram(name: str, size: int, c: dict) -> Image.Image:
    """iOS-contactmonogram: grijs verloop van boven naar onder met witte initialen."""
    grad = Image.new("RGBA", (1, size))
    for y in range(size):
        t = y / max(1, size - 1)
        grad.putpixel((0, y), tuple(int(a + (b - a) * t) for a, b in zip(c["av_top"], c["av_bot"])) + (255,))
    img = grad.resize((size, size))
    f = ios_font(size / PT * 0.42, "Semibold", PT, rounded=True)
    ImageDraw.Draw(img).text((size / 2, size / 2), _initials(name), font=f.font, fill=(255, 255, 255, 255),
                             anchor="mm")
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    return out


def _chevron(d, x, y, h, col, w):
    d.line([(x, y), (x + h * 0.5, y + h / 2), (x, y + h)], fill=col, width=w, joint="curve")


def render_mail(
    name: str,
    subject: str,
    body: str,
    avatar: str | Path | None = None,
    *,
    inbox: bool = False,
    date: str | None = None,
    time: str = "09:41",
    to: str | None = None,
    unread: bool = True,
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
    name      afzendernaam
    subject   onderwerp (vet)
    body      berichttekst (\\n = nieuwe regel); in --inbox de voorvertoning (2 regels)
    avatar    foto of naam uit avatars/; zonder = initialen op grijs verloop
    inbox     True = één inbox-rij i.p.v. het geopende bericht
    date      datum rechts in het bericht (standaard "09:41"; bv. "Gisteren" of "28 nov.")
    time      tijd in de inbox-rij
    to        ontvanger na "Aan:" (standaard "mij"/"me")
    unread    blauwe stip in de inbox-rij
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
    name = name.strip()
    return (_inbox if inbox else _message)(name, subject.strip(), body.strip(), avatar, c, L, s, k, W, date, time,
                                           to, unread, max_lines, shadow, square, blur)


def _message(name, subject, body, avatar, c, L, s, k, W, date, time, to, unread, max_lines, shadow, square, blur):
    f_name = ios_font(BASE_PT["name"], "Semibold", k)
    f_meta = ios_font(BASE_PT["to"], "Regular", k)
    f_subj = ios_font(BASE_PT["subject"], "Semibold", k)
    f_body = ios_font(BASE_PT["body"], "Regular", k)
    date = date if date is not None else L["date"]

    nx = s["pad_x"] + s["avatar"] + s["avatar_gap"]
    date_w = f_meta.width(date)
    name_txt = ellipsize(name, f_name, W - nx - s["pad_x"] - date_w - 8 * k)
    y_name = s["pad_top"] + s["name_base"]
    y_to = y_name + s["to_gap"]
    y_rule = max(s["pad_top"] + s["avatar"], y_to + 5 * k) + s["rule_gap"]
    text_w = W - 2 * s["pad_x"]
    subj_lines = _wrap_words(subject, f_subj, text_w) if subject else []
    body_lines = _truncate(_wrap_words(body, f_body, text_w), f_body, text_w, max_lines) if body else []
    y = y_rule + s["subject_gap"]
    ops = []
    for ln in subj_lines:
        ops.append((y + s["subject_base"], ln, f_subj))
        y += s["subject_line"]
    y += s["subject_gap"] * 0.5 if subj_lines else 0
    for ln in body_lines:
        ops.append((y + s["base"], ln, f_body))
        y += s["line"]
    H = y + s["pad_bottom"]

    canvas, m = _card(int(W), int(H), 0 if square else int(s["radius"]), k / PT, c["bg"], shadow)
    d = ImageDraw.Draw(canvas)
    av = int(s["avatar"])
    canvas.alpha_composite(circle_photo(avatar, av) if avatar and circle_photo(avatar, av) else _monogram(name, av, c),
                           (int(m + s["pad_x"]), int(m + s["pad_top"])))
    f_name.draw(canvas, m + nx, m + y_name, name_txt, c["text"])
    if blur:
        blur_name(canvas, f_name, m + nx, m + y_name, name_txt, name, blur)
    f_meta.draw(canvas, m + W - s["pad_x"] - date_w, m + y_name, date, c["meta"])
    to_txt = f'{L["to"]} {to or L["me"]}'
    f_meta.draw(canvas, m + nx, m + y_to, to_txt, c["meta"])
    rw = max(1, int(0.34 * k))
    d.rectangle((m + s["pad_x"], m + y_rule, m + W, m + y_rule + rw), fill=c["rule"])
    for b, ln, f in ops:
        f.draw(canvas, m + s["pad_x"], m + b, ln, c["text"])
    return canvas.resize((max(1, canvas.width // SS), max(1, canvas.height // SS)), Image.BOX)


def _inbox(name, subject, body, avatar, c, L, s, k, W, date, time, to, unread, max_lines, shadow, square, blur):
    f_name = ios_font(BASE_PT["i_name"], "Semibold", k)
    f_sub = ios_font(BASE_PT["i_sub"], "Regular", k)
    f_time = ios_font(BASE_PT["i_time"], "Regular", k)
    tx = s["i_pad_left"]
    text_w = W - tx - s["i_pad_right"]
    time_w = f_time.width(time)
    chev_space = s["chev"] + 6 * k
    name_txt = ellipsize(name, f_name, text_w - time_w - chev_space - 8 * k)
    y_name = s["i_pad_top"] + s["i_name_base"]
    y_subj = y_name + s["i_line"] + 1 * k
    subj_txt = ellipsize(subject, f_sub, text_w)
    prev = _truncate(_wrap_words(body.replace("\n", " "), f_sub, text_w), f_sub, text_w, max_lines or 2)
    y_last = y_subj + len(prev) * s["i_line"]
    H = y_last + (s["i_line"] - 15.5 * k) + s["i_pad_bottom"]

    canvas, m = _card(int(W), int(H), 0 if square else int(s["radius"]), k / PT, c["bg"], shadow)
    d = ImageDraw.Draw(canvas)
    if unread:
        r = s["dot"] / 2
        cx, cy = m + tx / 2, m + y_name - BASE_PT["i_name"] * k * 0.36
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=c["dot"])
    f_name.draw(canvas, m + tx, m + y_name, name_txt, c["text"])
    if blur:
        blur_name(canvas, f_name, m + tx, m + y_name, name_txt, name, blur)
    tr = m + W - s["i_pad_right"]
    f_time.draw(canvas, tr - chev_space - time_w, m + y_name, time, c["meta"])
    ch = 12 * k
    _chevron(d, tr - s["chev"] * 0.75, m + y_name - BASE_PT["i_name"] * k * 0.36 - ch / 2, ch, c["meta"],
             max(1, int(2 * k)))
    f_sub.draw(canvas, m + tx, m + y_subj, subj_txt, c["text"])
    for n, ln in enumerate(prev):
        f_sub.draw(canvas, m + tx, m + y_subj + (n + 1) * s["i_line"], ln, c["meta"])
    return canvas.resize((max(1, canvas.width // SS), max(1, canvas.height // SS)), Image.BOX)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="E-mail in iPhone Mail renderen (bericht of inbox-rij; PNG of over video).")
    p.add_argument("-n", "--name", help="afzendernaam")
    p.add_argument("-s", "--subject")
    p.add_argument("-b", "--body", help="berichttekst; \\n = nieuwe regel")
    p.add_argument("--body-file")
    p.add_argument("-a", "--avatar", help="foto of naam uit avatars/; zonder = initialen")
    p.add_argument("-o", "--out")
    p.add_argument("--inbox", action="store_true", help="één inbox-rij i.p.v. het geopende bericht")
    p.add_argument("--date", help='datum in het bericht, bv. "Gisteren om 21:14"')
    p.add_argument("--time", default="09:41", help="tijd in de inbox-rij")
    p.add_argument("--to", help='ontvanger na "Aan:" (standaard "mij"/"me")')
    p.add_argument("--read", action="store_true", help="inbox-rij zonder blauwe stip")
    p.add_argument("--lang", choices=list(LABELS), default="en")
    p.add_argument("--invert", action="store_true", help="donkere modus")
    p.add_argument("--no-shadow", action="store_true")
    p.add_argument("--square", action="store_true", help="vierkante hoeken")
    p.add_argument("--blur-name", nargs="?", const="all", choices=["all", "last"])
    p.add_argument("--scale", type=float, help="standaard: videobreedte/1080 × 0.92, of 1.0 zonder video")
    p.add_argument("--width", type=int, help="kaartbreedte in px bij schaal 1 (standaard 990)")
    p.add_argument("--max-lines", type=int, help="tekst afkappen (inbox: standaard 2)")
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
        if not (args.name and args.out):
            p.error("--name en --out zijn verplicht (of gebruik --batch)")
        jobs = [{"name": args.name, "subject": args.subject or "", "body": body, "avatar": args.avatar,
                 "out": args.out, "video": args.video, "start": args.start, "end": args.end}]
    for job in jobs:
        video = Path(job["video"]) if job.get("video") else None
        scale = job.get("scale") or args.scale or (_video_width(video) / 1080 * 0.92 if video else 1.0)
        img = render_mail(
            job["name"], unescape(job.get("subject", "")), unescape(job.get("body", "")), job.get("avatar"),
            inbox=job.get("inbox", args.inbox), date=job.get("date", args.date), time=job.get("time", args.time),
            to=job.get("to", args.to), unread=not job.get("read", args.read), lang=job.get("lang", args.lang),
            scale=scale, theme=job.get("theme", "invert" if args.invert else "light"),
            width=job.get("width", args.width), max_lines=job.get("max_lines", args.max_lines),
            shadow=not job.get("no_shadow", args.no_shadow), square=job.get("square", args.square),
            blur=job.get("blur_name", args.blur_name),
        )
        out = Path(job["out"])
        if video:
            png = out.with_suffix(".mail.png")
            img.save(png)
            overlay_on_video(png, video, out, job.get("start"), job.get("end"), job.get("position", args.position))
            print(f"✓ {out}  (mail: {png})")
        else:
            img.save(out)
            print(f"✓ {out}  ({img.width}×{img.height})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

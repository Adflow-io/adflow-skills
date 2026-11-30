#!/usr/bin/env python3
"""
X-post — herbruikbaar component (post op X / Twitter in de tijdlijn, look van nov 2026).

Kaart met avatar (of X-standaard: grijs silhouet), weergavenaam (vet), optioneel blauw vinkje,
@handle · tijd, posttekst (emoji mag) en de actiebalk: reageren, reposten, liken, weergaven
(elk met aantal), bladwijzer en delen.

Gebruik als module:
    from x_post import render_x_post
    render_x_post("Sanne de Vries", "sannedevries", "Werkt dit ook bij krullend haar?", likes=1284).save("x.png")

Gebruik als CLI:
    python3 scripts/x_post.py -n "Sanne de Vries" -u sannedevries -c "Werkt dit ook bij krullend haar?" -o x.png
    python3 scripts/x_post.py -n "..." -u ... -c "..." --verified --time 2h --replies 12 --reposts 8 --likes 1284 --views 52000 -o x.png
    python3 scripts/x_post.py -n "..." -u ... -c "..." --invert -o x.png        # donkere modus (zwart)
    python3 scripts/x_post.py -n "..." -u ... -c "..." --video in.mp4 -o out.mp4 --start 0 --end 3
    python3 scripts/x_post.py --batch posts.json   # lijst van {"name","handle","text","out",...}

Maten, iconen (svg-paden) en donkere kleuren live gemeten in de DOM van x.com (publiek profiel,
zonder inloggen, 29-11-2026), omgerekend naar 1080 px breed (1 css-px = 2.625 px, schaal 1.0).
Lichte kleuren (#0f1419 / #536471) uit X' lichte thema, niet live gemeten.
Lettertype: X gebruikt "Chirp" (niet vrij). Wij: SF Pro (systeemfont Mac) met Apple-tracking, of
Inter als die er niet is. Gemeten: dezelfde zin is in Chirp 698 px en in system-ui 697 px breed
(15 px), dus de regels breken op dezelfde plek. Geen --lang: X toont hier geen vaste labels.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
from instagram_comment import _card  # noqa: E402
from tiktok_comment import POSITIONS, SS, blur_name, resolve_avatar, _truncate, _video_width, _wrap_words, overlay_on_video  # noqa: E402
from youtube_comment import apple_type, fmt_count, svg_icon  # noqa: E402

DP = 2.625

THEMES = {
    "light": {"card": (255, 255, 255, 255), "text": (15, 20, 25, 255), "meta": (83, 100, 113, 255),
              "avatar_bg": (207, 217, 222, 255), "avatar_fg": (255, 255, 255, 255)},
    "invert": {"card": (0, 0, 0, 255), "text": (255, 255, 255, 255), "meta": (153, 153, 153, 255),
               "avatar_bg": (51, 54, 57, 255), "avatar_fg": (113, 118, 123, 255)},
}
BLUE = (29, 155, 240, 255)

# svg-paden zoals op x.com (viewBox 24×24)
ICONS = {
    "reply": "M1.75 10a8 8 0 0 1 8-8h4.37a8.13 8.13 0 0 1 3.93 15.24L10 21.7V18h-.07a8 8 0 0 1-8.18-8m2 0a6 6 0 0 0 6.14 6H12v2.3l5.09-2.8A6.13 6.13 0 0 0 14.12 4H9.75a6 6 0 0 0-6 6",
    "repost": "M13.1 4q1.65-.01 2.71.06c.73.06 1.37.18 1.96.48a5 5 0 0 1 2.19 2.19 5 5 0 0 1 .48 1.96q.08 1.06.06 2.71v5.05l2.07-1.93 1.36 1.46-4.43 4.14-4.43-4.14 1.36-1.46 2.07 1.93V11.4c0-1.14 0-1.93-.05-2.55a3 3 0 0 0-.27-1.21 3 3 0 0 0-1.32-1.31 3 3 0 0 0-1.21-.28C15.03 6 14.24 6 13.1 6H11V4zM8.93 8.02 7.57 9.48 5.5 7.55v5.05c0 1.14 0 1.93.05 2.55.05.6.15.95.28 1.21a3 3 0 0 0 1.31 1.31c.26.14.61.23 1.22.28s1.4.05 2.54.05H13v2h-2.1q-1.64.02-2.7-.06a5 5 0 0 1-1.97-.48 5 5 0 0 1-2.18-2.19 5 5 0 0 1-.49-1.96q-.08-1.06-.06-2.7V7.54L1.43 9.48.07 8.02 4.5 3.88z",
    "like": "M17.06 3a5.7 5.7 0 0 1 4.81 3.16c.94 1.9.89 4.36-.54 6.98-1.42 2.61-4.2 5.4-8.83 8.09l-.5.29-.5-.3c-4.62-2.68-7.4-5.47-8.83-8.08S1.2 8.05 2.13 6.16a5.7 5.7 0 0 1 4.8-3.15c1.75-.09 3.56.6 5.07 2.15a6.6 6.6 0 0 1 5.06-2.15m-.1 2c-1.3-.06-2.86.55-4.15 2.3L12 8.4l-.81-1.1C9.9 5.55 8.35 4.94 7.04 5a3.7 3.7 0 0 0-3.12 2.05c-.6 1.2-.67 2.97.5 5.14 1.15 2.1 3.47 4.53 7.58 7 4.1-2.47 6.43-4.9 7.57-7 1.18-2.17 1.1-3.94.5-5.14A3.7 3.7 0 0 0 16.98 5",
    "views": "M6 21H4V11h2zm4.66 0h-2V3h2zm4.67 0h-2v-7h2zM20 21h-2V8h2z",
    "bookmark": "M18.5 7c0-.72 0-1.2-.03-1.56a2 2 0 0 0-.13-.62 1.5 1.5 0 0 0-.66-.66c-.1-.05-.26-.1-.62-.13S16.22 4 15.5 4h-7c-.72 0-1.2 0-1.56.03s-.52.08-.62.13a1.5 1.5 0 0 0-.66.66c-.05.1-.1.26-.13.62-.03.37-.03.84-.03 1.56v11.33l6.5-3.46 6.5 3.46zm2 14.67L12 17.13l-8.5 4.54V7q-.01-1.03.04-1.72c.04-.48.12-.94.34-1.37a3.5 3.5 0 0 1 1.53-1.53c.43-.22.89-.3 1.37-.34q.7-.05 1.72-.04h7q1.02-.01 1.72.04c.48.04.94.12 1.37.34.66.34 1.2.87 1.53 1.53.22.43.3.89.34 1.37q.05.7.04 1.72z",
    "share": ["M5 16c0 .72 0 1.2.03 1.56s.08.52.13.62q.23.43.66.66c.1.05.26.1.62.13.37.03.84.03 1.56.03h8c.72 0 1.2 0 1.56-.03s.52-.08.62-.13q.43-.23.66-.66c.05-.1.1-.26.13-.62.03-.37.03-.84.03-1.56v-2h2v2q.01 1.02-.04 1.72a4 4 0 0 1-.34 1.37 3.5 3.5 0 0 1-1.53 1.53c-.43.22-.89.3-1.37.34q-.7.05-1.72.04H8q-1.03.01-1.72-.04a4 4 0 0 1-1.37-.34 3.5 3.5 0 0 1-1.53-1.53 4 4 0 0 1-.34-1.37Q2.99 17.02 3 16v-2h2z",
              "m17.7 8.04-1.4 1.42-3.3-3.3V16h-2V6.16l-3.3 3.3-1.4-1.42 5.7-5.7z"],
    "verified": "M12 1.75c1.4 0 2.62.87 3.34 2.19 1.44-.43 2.92-.17 3.91.81s1.24 2.47.81 3.91c1.32.72 2.2 1.94 2.2 3.34s-.88 2.62-2.2 3.34c.43 1.44.18 2.92-.81 3.9-.99 1-2.47 1.25-3.91.82-.72 1.32-1.94 2.19-3.34 2.19s-2.62-.87-3.34-2.2c-1.44.44-2.92.18-3.9-.8-1-.99-1.24-2.47-.82-3.91-1.32-.72-2.19-1.95-2.19-3.34 0-1.4.87-2.62 2.2-3.34-.43-1.44-.18-2.92.8-3.9.99-1 2.47-1.25 3.91-.82.72-1.32 1.95-2.19 3.34-2.19M10.45 13.3l-2.23-2.25-1.42 1.4 3.7 3.75 6.24-6.77-1.47-1.36z",
    "more": "M14 12a2 2 0 1 1-4 0 2 2 0 0 1 4 0m7 0a2 2 0 1 1-4 0 2 2 0 0 1 4 0M7 12a2 2 0 1 1-4 0 2 2 0 0 1 4 0",
}

# maten in css-px, gemeten op x.com (tijdlijn, nov 2026)
BASE_DP = {
    "width": 380, "pad_x": 16, "pad_top": 12, "pad_bottom": 12, "radius": 16,
    "avatar": 40, "avatar_gap": 8,
    "size": 15, "lh": 20, "head_baseline": 15.7,   # 15/20: baseline 15,7 onder de bovenkant van de regel
    "badge": 15, "badge_gap": 4, "dot_pad": 4,
    "text_top": 22, "text_baseline": 15.6,          # eerste tekstregel begint 22 onder de kop
    "bar_gap": 12.6, "icon": 18.8, "count": 13, "count_gap": 4, "more": 16,
}
# posities van de iconen in de actiebalk, als fractie van de tekstbreedte (gemeten op 518 px)
BAR_X = {"reply": 2 / 518, "repost": 116.1 / 518, "like": 230.3 / 518, "views": 344.4 / 518,
         "bookmark": 458.5 / 518, "share": 497.3 / 518}


def _avatar(source, size: int, colors: dict) -> Image.Image:
    source = resolve_avatar(source)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    if source:
        img = ImageOps.fit(Image.open(source).convert("RGBA"), (size, size), Image.LANCZOS)
    else:  # X-standaard: silhouet op grijsblauw
        img = Image.new("RGBA", (size, size), colors["avatar_bg"])
        d = ImageDraw.Draw(img)
        u = size / 100
        d.ellipse((33 * u, 20 * u, 67 * u, 56 * u), fill=colors["avatar_fg"])
        d.ellipse((17 * u, 62 * u, 83 * u, 122 * u), fill=colors["avatar_fg"])
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    return out


def render_x_post(
    name: str,
    handle: str,
    text: str,
    avatar: str | Path | None = None,
    *,
    time: str = "2h",
    verified: bool = False,
    replies: int | str | None = None,
    reposts: int | str | None = None,
    likes: int | str | None = None,
    views: int | str | None = None,
    actions: bool = True,
    more: bool = True,
    scale: float = 1.0,
    theme: str = "light",
    width: int | None = None,
    max_lines: int | None = None,
    shadow: bool = True,
    square: bool = False,
    blur: bool | str = False,
) -> Image.Image:
    """
    name      weergavenaam (vet)
    handle    gebruikersnaam, met of zonder @
    time      "2h", "27 nov", ...
    replies, reposts, likes, views   getal (1284 -> "1.3K") of eigen tekst; None/0 = alleen het icoon
    actions   False = zonder actiebalk
    """
    if theme == "dark":
        theme = "invert"
    c = THEMES[theme]
    k = scale * SS * DP
    s = {key: v * k for key, v in BASE_DP.items()}
    if width:
        s["width"] = width * scale * SS
    css_k = scale * SS * DP

    f_name = apple_type(15, css_k, 700)
    f_meta = apple_type(15, css_k, 400)
    f_text = apple_type(15, css_k, 400)
    f_count = apple_type(13, css_k, 400)

    handle = "@" + handle.strip().lstrip("@")
    W = s["width"]
    tx = s["pad_x"] + s["avatar"] + s["avatar_gap"]
    text_w = W - tx - s["pad_x"]
    lines = _truncate(_wrap_words(text.strip(), f_text, text_w), f_text, text_w, max_lines) if text.strip() else []

    y_text_end = s["text_top"] + len(lines) * s["lh"] if lines else s["lh"]
    y_bar = y_text_end + s["bar_gap"]
    body_h = (y_bar + s["icon"]) if actions else y_text_end
    H = s["pad_top"] + max(body_h, s["avatar"]) + s["pad_bottom"] + (0.6 * k if actions else 0)

    canvas, m = _card(int(W), int(H), 0 if square else int(s["radius"]), scale * SS, c["card"], shadow)
    d = ImageDraw.Draw(canvas)
    ox, oy = m, m + s["pad_top"]
    canvas.alpha_composite(_avatar(avatar, int(s["avatar"]), c), (int(ox + s["pad_x"]), int(oy)))

    # kop: naam, vinkje, @handle · tijd, drie puntjes
    x = ox + tx
    hb = oy + s["head_baseline"]
    right = ox + W - s["pad_x"] - (s["more"] + 8 * k if more else 0)
    f_name.draw(canvas, x, hb, name, c["text"])
    if blur:
        blur_name(canvas, f_name, x, hb, name, name, blur)
    x += f_name.width(name)
    if verified:
        x += s["badge_gap"]
        canvas.alpha_composite(svg_icon(ICONS["verified"], s["badge"], BLUE), (int(x), int(oy + 2.5 * k)))
        x += s["badge"]
    x += s["badge_gap"]
    tail = f" · {time}" if time else ""
    hw = f_meta.width(handle)
    # past de handle niet, dan afkappen met … (zoals X)
    room = right - x - f_meta.width(tail)
    h_draw = handle
    while hw > room and len(h_draw) > 2:
        h_draw = h_draw[:-1]
        hw = f_meta.width(h_draw + "…")
    if h_draw != handle:
        h_draw += "…"
    f_meta.draw(canvas, x, hb, h_draw, c["meta"])
    if blur:
        blur_name(canvas, f_meta, x, hb, h_draw, h_draw, "all")
    x += f_meta.width(h_draw)
    if time:
        x += s["dot_pad"]
        f_meta.draw(canvas, x, hb, "·", c["meta"])
        x += f_meta.width("·") + s["dot_pad"]
        f_meta.draw(canvas, x, hb, time, c["meta"])
    if more:
        canvas.alpha_composite(svg_icon(ICONS["more"], s["more"], c["meta"]),
                               (int(ox + W - s["pad_x"] - s["more"] - 2 * k), int(oy)))

    # posttekst
    for n, line in enumerate(lines):
        f_text.draw(canvas, ox + tx, oy + s["text_top"] + s["text_baseline"] + n * s["lh"], line, c["text"])

    # actiebalk
    if actions:
        by = oy + y_bar
        counts = {"reply": replies, "repost": reposts, "like": likes, "views": views}
        for key, frac in BAR_X.items():
            ix = ox + tx + frac * text_w
            canvas.alpha_composite(svg_icon(ICONS[key], s["icon"], c["meta"]), (int(ix), int(by)))
            val = counts.get(key)
            if val:
                f_count.draw(canvas, ix + s["icon"] + s["count_gap"], by + s["icon"] / 2 + 13 * css_k * 0.36,
                             fmt_count(val), c["meta"])

    return canvas.resize((max(1, canvas.width // SS), max(1, canvas.height // SS)), Image.BOX)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="X-post renderen (PNG of over video).")
    p.add_argument("-n", "--name", help="weergavenaam")
    p.add_argument("-u", "--handle", help="gebruikersnaam (met of zonder @)")
    p.add_argument("-c", "--text", "--comment", dest="text")
    p.add_argument("-a", "--avatar", help="foto of naam uit avatars/; zonder = grijs silhouet")
    p.add_argument("-o", "--out")
    p.add_argument("--time", default="2h")
    p.add_argument("--verified", action="store_true", help="blauw vinkje")
    p.add_argument("--replies")
    p.add_argument("--reposts")
    p.add_argument("--likes")
    p.add_argument("--views")
    p.add_argument("--no-actions", action="store_true", help="zonder actiebalk")
    p.add_argument("--invert", action="store_true", help="donkere modus (zwart)")
    p.add_argument("--no-shadow", action="store_true")
    p.add_argument("--square", action="store_true", help="vierkante hoeken, zoals een screenshot")
    p.add_argument("--blur-name", nargs="?", const="all", choices=["all", "last"],
                   help="naam vervagen ('last' = alleen achternaam); de @handle wordt dan ook vervaagd")
    p.add_argument("--scale", type=float, help="standaard: videobreedte/1080 × 0.92, of 1.0 zonder video")
    p.add_argument("--width", type=int, help="kaartbreedte in px bij schaal 1 (standaard 998)")
    p.add_argument("--max-lines", type=int)
    p.add_argument("--video")
    p.add_argument("--start", type=float)
    p.add_argument("--end", type=float)
    p.add_argument("--position", choices=list(POSITIONS), default="top")
    p.add_argument("--batch")
    args = p.parse_args(argv)

    def num(v):
        return int(v) if isinstance(v, str) and v.isdigit() else v

    if args.batch:
        jobs = json.loads(Path(args.batch).read_text())
    else:
        if not (args.name and args.handle and args.text and args.out):
            p.error("--name, --handle, --text en --out zijn verplicht (of gebruik --batch)")
        jobs = [{"name": args.name, "handle": args.handle, "text": args.text, "avatar": args.avatar,
                 "out": args.out, "video": args.video, "start": args.start, "end": args.end}]
    for job in jobs:
        video = Path(job["video"]) if job.get("video") else None
        scale = job.get("scale") or args.scale or (_video_width(video) / 1080 * 0.92 if video else 1.0)
        img = render_x_post(
            job["name"], job["handle"], job.get("text") or job.get("comment", ""), job.get("avatar"),
            time=job.get("time", args.time), verified=job.get("verified", args.verified),
            replies=num(job.get("replies", args.replies)), reposts=num(job.get("reposts", args.reposts)),
            likes=num(job.get("likes", args.likes)), views=num(job.get("views", args.views)),
            actions=not job.get("no_actions", args.no_actions), scale=scale,
            theme=job.get("theme", "invert" if args.invert else "light"), width=job.get("width", args.width),
            max_lines=job.get("max_lines", args.max_lines), shadow=not job.get("no_shadow", args.no_shadow),
            square=job.get("square", args.square), blur=job.get("blur_name", args.blur_name),
        )
        out = Path(job["out"])
        if video:
            png = out.with_suffix(".post.png")
            img.save(png)
            overlay_on_video(png, video, out, job.get("start"), job.get("end"), job.get("position", args.position))
            print(f"✓ {out}  (post: {png})")
        else:
            img.save(out)
            print(f"✓ {out}  ({img.width}×{img.height})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

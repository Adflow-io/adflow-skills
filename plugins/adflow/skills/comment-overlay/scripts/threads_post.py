#!/usr/bin/env python3
"""
Threads-post — herbruikbaar component (post op Threads, look van nov 2026).

Kaart met avatar (met dun randje; zonder foto: grijs silhouet), gebruikersnaam (semibold), optioneel
blauw vinkje, tijd ("5 d"), drie puntjes, posttekst (emoji mag, lege regel = nieuwe alinea) en de
actierij: hartje, reactie, repost en delen, elk met aantal.

Gebruik als module:
    from threads_post import render_threads_post
    render_threads_post("sannedevries", "Werkt dit ook bij krullend haar?", likes=1284).save("th.png")

Gebruik als CLI:
    python3 scripts/threads_post.py -u sannedevries -c "Werkt dit ook bij krullend haar?" -o th.png
    python3 scripts/threads_post.py -u ... -c "..." --verified --time 2u --likes 1284 --replies 32 --reposts 5 --shares 3 -o th.png
    python3 scripts/threads_post.py -u ... -c "..." --invert -o th.png        # donkere modus
    python3 scripts/threads_post.py -u ... -c "..." --video in.mp4 -o out.mp4 --start 0 --end 3
    python3 scripts/threads_post.py --batch posts.json   # lijst van {"username","text","out",...}

Maten, kleuren (licht én donker) en iconen (svg-paden) live gemeten in de DOM van threads.com
(publiek profiel, zonder inloggen, 29-11-2026), omgerekend naar 1080 px breed (1 css-px = 2.625 px,
schaal 1.0). Threads gebruikt het systeemfont: SF Pro op Apple, met Apple-tracking; zonder SF Pro
(Linux/Windows) Inter, die bij dezelfde maat even breed is (regels breken op dezelfde plek).
Niet gemeten: de afstand tekst -> actierij bij een post zonder foto (geschat op 6 css-px).
Geen --lang: Threads toont hier alleen getallen.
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

THEMES = {  # beide gemeten
    "light": {"card": (255, 255, 255, 255), "text": (0, 0, 0, 255), "meta": (153, 153, 153, 255),
              "action": (66, 66, 66, 255), "outline": (0, 0, 0, 38),
              "avatar_bg": (219, 219, 219, 255), "avatar_fg": (255, 255, 255, 255)},
    "invert": {"card": (16, 16, 16, 255), "text": (243, 245, 247, 255), "meta": (119, 119, 119, 255),
               "action": (204, 204, 204, 255), "outline": (255, 255, 255, 38),
               "avatar_bg": (51, 51, 51, 255), "avatar_fg": (119, 119, 119, 255)},
}
BLUE = (0, 149, 246, 255)

# svg-paden zoals op threads.com (viewBox 24×24)
ICONS = {
    "like": "M16.5 2c-1.666 0-3.278.707-4.5 1.937C10.778 2.707 9.166 2 7.5 2c-4.122 0-7 3.084-7 7.5 0 4.628 4.345 9.962 10.811 13.272a1.507 1.507 0 0 0 1.378 0C19.155 19.462 23.5 14.128 23.5 9.5c0-4.416-2.878-7.5-7-7.5zM12 20.876c-5.692-2.98-9.5-7.53-9.5-11.376 0-3.341 1.963-5.5 5-5.5 2 0 3.75 1.75 4.5 3.5.75-1.75 2.5-3.5 4.5-3.5 3.038 0 5 2.159 5 5.5 0 3.847-3.808 8.396-9.5 11.376z",
    "reply": "M12 3a9 9 0 0 0 0 18c1.414 0 2.75-.325 3.937-.904a1 1 0 0 1 .614-.086l4.206.752-.764-4.17a1 1 0 0 1 .086-.621C20.67 14.774 21 13.427 21 12a9 9 0 0 0-9-9zM1 12C1 5.925 5.925 1 12 1s11 4.925 11 11c0 1.62-.351 3.162-.982 4.549l.966 5.27a1 1 0 0 1-1.16 1.165l-5.312-.95C15.134 22.656 13.606 23 12 23 5.925 23 1 18.075 1 12z",
    "repost": "M4.516 6.999a8.99 8.99 0 0 1 7.483-4 9.002 9.002 0 0 1 8.294 5.498 1 1 0 0 0 1.842-.78A11.002 11.002 0 0 0 11.999 1C8.278 1 4.99 2.848 3 5.674V3a1 1 0 1 0-2 0v5a1 1 0 0 0 1 1h5a1 1 0 0 0 0-2H4.517zM2.396 14.971a1 1 0 0 1 1.31.532A9.002 9.002 0 0 0 12 21 8.99 8.99 0 0 0 19.483 17h-2.484a1 1 0 1 1 0-2h5a1 1 0 0 1 1 1v5a1 1 0 1 1-2 0v-2.675A10.986 10.986 0 0 1 12 23a11.002 11.002 0 0 1-10.135-6.718 1 1 0 0 1 .532-1.31z",
    "share": "M7.247 1.499C4.183-.187.6 2.643 1.53 6.014L3.182 12 1.53 17.986c-.93 3.37 2.653 6.201 5.717 4.515l13.578-7.468c2.39-1.315 2.39-4.75 0-6.066L7.246 1.5zM3.458 5.482c-.46-1.666 1.311-3.064 2.825-2.231L19.86 10.72c.142.077.263.172.365.28H4.98L3.458 5.482zM4.981 13l-1.523 5.518c-.46 1.665 1.311 3.064 2.825 2.231l13.577-7.468c.142-.078.263-.173.365-.281H4.98z",
    "verified": "m21.884 12 1.458-2.274a.997.997 0 0 0-.383-1.428l-2.4-1.24.126-2.698a1.001 1.001 0 0 0-.292-.754.967.967 0 0 0-.753-.292l-2.698.126-1.24-2.4a.997.997 0 0 0-1.428-.382L12 2.116 9.726.658a1 1 0 0 0-1.428.383l-1.24 2.4-2.698-.127a.968.968 0 0 0-.754.292 1 1 0 0 0-.292.754l.126 2.698-2.4 1.24a1.002 1.002 0 0 0-.382 1.428L2.116 12 .658 14.273a1.002 1.002 0 0 0 .382 1.429l2.4 1.24-.126 2.698a1 1 0 0 0 .292.753c.2.2.473.31.754.292l2.698-.125 1.24 2.399a.997.997 0 0 0 1.428.383L12 21.884l2.274 1.458a.997.997 0 0 0 1.427-.383l1.24-2.4 2.698.126a1.001 1.001 0 0 0 1.046-1.046l-.126-2.697 2.4-1.24a1.001 1.001 0 0 0 .383-1.429L21.884 12zm-4.677-2.293-6 6a.996.996 0 0 1-1.414 0l-3-3a1 1 0 1 1 1.414-1.414l2.293 2.293 5.293-5.293a1 1 0 1 1 1.414 1.414z",
    "more": "M4 14a2 2 0 1 0 0-4 2 2 0 0 0 0 4zm10-2a2 2 0 1 1-4 0 2 2 0 0 1 4 0zm8 0a2 2 0 1 1-4 0 2 2 0 0 1 4 0z",
}

# maten in css-px, gemeten op threads.com (nov 2026); x/y t.o.v. linksboven van de post
BASE_DP = {
    "width": 380, "pad_x": 24, "radius": 16,
    "avatar": 36, "avatar_top": 16, "text_x": 72,
    "size": 15, "lh": 21, "baseline": 16.2,      # 15/21: baseline 16,2 onder de bovenkant van de regel
    "head_top": 12, "badge": 12, "badge_gap": 4, "time_gap": 7, "more": 20,
    "text_top": 35.9, "para_gap": 10,            # eerste tekstregel (regelbox 21) begint op 35,9; alinea +10
    "act_gap": 6, "act_h": 36, "act_pad": 12, "icon": 20, "icon_gap": 4, "count": 13, "act_next": 26,
    "pad_bottom": 8,
}
ACTIONS = ("like", "reply", "repost", "share")


def _avatar(source, size: int, colors: dict, k: float) -> Image.Image:
    source = resolve_avatar(source)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    if source:
        img = ImageOps.fit(Image.open(source).convert("RGBA"), (size, size), Image.LANCZOS)
    else:
        img = Image.new("RGBA", (size, size), colors["avatar_bg"])
        d = ImageDraw.Draw(img)
        u = size / 100
        d.ellipse((32 * u, 18 * u, 68 * u, 56 * u), fill=colors["avatar_fg"])
        d.ellipse((14 * u, 62 * u, 86 * u, 126 * u), fill=colors["avatar_fg"])
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    # gemeten: outline 0,5 px rgba(0,0,0,0.15)
    ring = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse((0, 0, size - 1, size - 1), outline=colors["outline"], width=max(1, int(0.5 * k)))
    out.alpha_composite(ring)
    return out


def render_threads_post(
    username: str,
    text: str,
    avatar: str | Path | None = None,
    *,
    time: str = "2h",
    verified: bool = False,
    likes: int | str | None = None,
    replies: int | str | None = None,
    reposts: int | str | None = None,
    shares: int | str | None = None,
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
    username  gebruikersnaam (zonder @, zoals Threads hem toont)
    time      "2h", "5 d", "2u" ...
    likes, replies, reposts, shares   getal (1284 -> "1.3K") of eigen tekst; None/0 = alleen het icoon
    """
    if theme == "dark":
        theme = "invert"
    c = THEMES[theme]
    k = scale * SS * DP
    s = {key: v * k for key, v in BASE_DP.items()}
    if width:
        s["width"] = width * scale * SS

    f_name = apple_type(15, k, 600)
    f_text = apple_type(15, k, 400)
    f_count = apple_type(13, k, 400)

    user = username.strip().lstrip("@")
    W = s["width"]
    text_w = W - s["text_x"] - s["pad_x"]

    # alinea's (lege regel) krijgen 10 css-px extra ruimte, zoals Threads
    paras = [p.strip() for p in text.strip().split("\n\n")] if text.strip() else []
    rows: list[tuple[str, float]] = []  # (regel, y-bovenkant)
    y = s["text_top"]
    for pi, para in enumerate(paras):
        for line in _wrap_words(para, f_text, text_w):
            rows.append((line, y))
            y += s["lh"]
        y += s["para_gap"]
    if max_lines and len(rows) > max_lines:
        kept = _truncate([r[0] for r in rows], f_text, text_w, max_lines)
        rows = [(kept[i], rows[i][1]) for i in range(max_lines)]
    y_text_end = (rows[-1][1] + s["lh"]) if rows else s["text_top"]
    y_act = y_text_end + s["act_gap"]
    H = (y_act + s["act_h"] if actions else y_text_end + 8 * k) + s["pad_bottom"]
    H = max(H, s["avatar_top"] * 2 + s["avatar"])

    canvas, m = _card(int(W), int(H), 0 if square else int(s["radius"]), scale * SS, c["card"], shadow)
    d = ImageDraw.Draw(canvas)
    ox, oy = m, m
    canvas.alpha_composite(_avatar(avatar, int(s["avatar"]), c, k), (int(ox + s["pad_x"]), int(oy + s["avatar_top"])))

    # kop: naam, vinkje, tijd, drie puntjes
    x = ox + s["text_x"]
    hb = oy + s["head_top"] + s["baseline"]
    f_name.draw(canvas, x, hb, user, c["text"])
    if blur:
        blur_name(canvas, f_name, x, hb, user, user, blur)
    x += f_name.width(user)
    if verified:
        x += s["badge_gap"]
        badge = svg_icon(ICONS["verified"], s["badge"], BLUE)
        dot = Image.new("RGBA", badge.size, (0, 0, 0, 0))  # wit vinkje: wit rondje onder het gat
        ImageDraw.Draw(dot).ellipse((badge.width * 0.2, badge.height * 0.2, badge.width * 0.8, badge.height * 0.8),
                                    fill=(255, 255, 255, 255))
        dot.alpha_composite(badge)
        canvas.alpha_composite(dot, (int(x), int(oy + 17 * k)))
        x += s["badge"]
    if time:
        f_text.draw(canvas, x + s["time_gap"], hb, time, c["meta"])
    if more:
        canvas.alpha_composite(svg_icon(ICONS["more"], s["more"], c["meta"]),
                               (int(ox + W - s["pad_x"] - s["more"]), int(oy + 13 * k)))

    # posttekst
    for line, ty in rows:
        f_text.draw(canvas, ox + s["text_x"], oy + ty + s["baseline"], line, c["text"])

    # actierij: hartje, reactie, repost, delen (elk een knop met 12 css-px padding)
    if actions:
        counts = {"like": likes, "reply": replies, "repost": reposts, "share": shares}
        x = ox + s["text_x"]
        by = oy + y_act
        for key in ACTIONS:
            ic = s["icon"] if key != "share" else 18 * k  # deelicoon is 18 px
            canvas.alpha_composite(svg_icon(ICONS[key], ic, c["action"]),
                                   (int(x + (s["icon"] - ic) / 2), int(by + (s["act_h"] - ic) / 2)))
            x += s["icon"]
            val = counts[key]
            if val:
                label = fmt_count(val)
                f_count.draw(canvas, x + s["icon_gap"], by + s["act_h"] / 2 + 13 * k * 0.36, label, c["action"])
                x += s["icon_gap"] + f_count.width(label)
            x += s["act_next"]

    return canvas.resize((max(1, canvas.width // SS), max(1, canvas.height // SS)), Image.BOX)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Threads-post renderen (PNG of over video).")
    p.add_argument("-u", "--username")
    p.add_argument("-c", "--text", "--comment", dest="text")
    p.add_argument("-a", "--avatar", help="foto of naam uit avatars/; zonder = grijs silhouet")
    p.add_argument("-o", "--out")
    p.add_argument("--time", default="2h")
    p.add_argument("--verified", action="store_true", help="blauw vinkje")
    p.add_argument("--likes")
    p.add_argument("--replies")
    p.add_argument("--reposts")
    p.add_argument("--shares")
    p.add_argument("--no-actions", action="store_true", help="zonder actierij")
    p.add_argument("--invert", action="store_true", help="donkere modus")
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

    def num(v):
        return int(v) if isinstance(v, str) and v.isdigit() else v

    if args.batch:
        jobs = json.loads(Path(args.batch).read_text())
    else:
        if not (args.username and args.text and args.out):
            p.error("--username, --text en --out zijn verplicht (of gebruik --batch)")
        jobs = [{"username": args.username, "text": args.text, "avatar": args.avatar, "out": args.out,
                 "video": args.video, "start": args.start, "end": args.end}]
    for job in jobs:
        video = Path(job["video"]) if job.get("video") else None
        scale = job.get("scale") or args.scale or (_video_width(video) / 1080 * 0.92 if video else 1.0)
        img = render_threads_post(
            job["username"], job.get("text") or job.get("comment", ""), job.get("avatar"),
            time=job.get("time", args.time), verified=job.get("verified", args.verified),
            likes=num(job.get("likes", args.likes)), replies=num(job.get("replies", args.replies)),
            reposts=num(job.get("reposts", args.reposts)), shares=num(job.get("shares", args.shares)),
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

#!/usr/bin/env python3
"""
Reddit comment / post — herbruikbaar component (nieuwe Reddit-look, 2025-2026).

Reactie: avatar, u/naam (vet) · tijd, reactietekst, actierij (pijl omhoog, score, pijl omlaag,
"Reply", "Share", ···). Met --post een post: r/subreddit-icoon, r/subreddit · tijd, u/naam, vette titel,
tekst en de pil-knoppen (stemmen, reacties, delen).

Gebruik als CLI:
    python3 scripts/reddit_comment.py -n "sannedevries" -c "Werkt dit ook bij krullend haar?" --score 128 -o r.png
    python3 scripts/reddit_comment.py -n "..." -c "..." --time "5h" --op --lang nl -o r.png
    python3 scripts/reddit_comment.py --post --sub "curlyhair" -n "..." -t "Titel" -c "Tekst" --score 1234 --comments 56 -o p.png
    python3 scripts/reddit_comment.py -n "..." -c "..." --video in.mp4 -o out.mp4 --start 0 --end 3
    python3 scripts/reddit_comment.py --batch comments.json

NIET live gemeten: reddit.com was in de browser geblokkeerd. Maten en kleuren uit kennis van de
nieuwe Reddit-webweergave (css-px × 2.625 = px bij 1080 breed). Reddit gebruikt Reddit Sans; wij Inter.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
from instagram_comment import _IGType, _card  # noqa: E402
from tiktok_comment import POSITIONS, SS, blur_name, resolve_avatar, _truncate, _video_width, _wrap_words, overlay_on_video  # noqa: E402
from youtube_comment import fmt_count  # noqa: E402

INTER = Path(__file__).resolve().parent / "fonts" / "Inter.ttf"
DP = 2.625

THEMES = {
    "light": {"card": (255, 255, 255, 255), "text": (15, 26, 28, 255), "meta": (87, 111, 118, 255),
              "pill": (229, 235, 238, 255), "icon": (15, 26, 28, 255), "op": (0, 101, 219, 255)},
    "invert": {"card": (11, 20, 22, 255), "text": (238, 241, 243, 255), "meta": (139, 162, 173, 255),
               "pill": (42, 60, 66, 255), "icon": (238, 241, 243, 255), "op": (100, 170, 255, 255)},
}
AVATAR_COLORS = [(255, 69, 0), (0, 121, 211), (70, 209, 96), (255, 176, 0), (148, 224, 68), (0, 166, 165),
                 (255, 102, 172), (124, 67, 255)]
LABELS = {
    "en": {"reply": "Reply", "share": "Share", "time": "5h", "op": "OP"},
    "nl": {"reply": "Beantwoorden", "share": "Delen", "time": "5 u", "op": "OP"},
    "de": {"reply": "Antworten", "share": "Teilen", "time": "vor 5 Std.", "op": "OP"},
    "fr": {"reply": "Répondre", "share": "Partager", "time": "il y a 5 h", "op": "OP"},
}

BASE = {
    "width": 380, "pad": 16, "radius": 16,
    "avatar": 32, "avatar_gap": 8, "head": 12, "text": 14, "line": 20, "action": 12,
    "text_top": 40,          # bovenkant -> bovenkant tekst (onder de kopregel)
    "action_gap": 8, "action_h": 32, "icon": 16,
    "title": 18, "title_line": 24, "pill_h": 32,
}


def _font(size: float, weight: int) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(INTER), size)
    try:
        f.set_variation_by_axes([14, weight])
    except Exception:
        pass
    return f


def _baseline(top, lh, size):
    return top + (lh - size * 1.21) / 2 + size * 0.97


def _snoo(size: int, color, bg) -> Image.Image:
    """Reddit-standaardavatar: gekleurd rondje met een eenvoudige witte Snoo-kop."""
    im = Image.new("RGBA", (size, size), color + (255,))
    d = ImageDraw.Draw(im)
    u = size / 100
    w = (255, 255, 255, 255)
    d.ellipse((22 * u, 40 * u, 78 * u, 82 * u), fill=w)                 # kop
    d.ellipse((60 * u, 14 * u, 72 * u, 26 * u), fill=w)                 # antennebolletje
    d.line([(52 * u, 40 * u), (56 * u, 22 * u), (64 * u, 20 * u)], fill=w, width=max(1, int(4 * u)))
    for ex in (38, 62):                                                   # ogen
        d.ellipse(((ex - 5) * u, 54 * u, (ex + 5) * u, 64 * u), fill=color + (255,))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    return out


def _avatar(source, name, size):
    source = resolve_avatar(source)
    if not source:
        col = AVATAR_COLORS[int(hashlib.md5(name.encode()).hexdigest(), 16) % len(AVATAR_COLORS)]
        return _snoo(size, col, None)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    img = ImageOps.fit(Image.open(source).convert("RGBA"), (size, size), Image.LANCZOS)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    return out


def _arrow(d, x, y, s, col, w, down=False):
    """Reddit-stempijl (outline), in een vak van s×s."""
    u = s / 16
    pts = [(8, 1.5), (14.5, 8.5), (10.5, 8.5), (10.5, 14.5), (5.5, 14.5), (5.5, 8.5), (1.5, 8.5), (8, 1.5)]
    if down:
        pts = [(px, 16 - py) for px, py in pts]
    d.line([(x + px * u, y + py * u) for px, py in pts], fill=col, width=w, joint="curve")


def _bubble(d, x, y, s, col, w):
    u = s / 16
    d.rounded_rectangle((x + 1.5 * u, y + 2 * u, x + 14.5 * u, y + 12 * u), radius=5 * u, outline=col, width=w)
    d.line([(x + 4 * u, y + 11.5 * u), (x + 3 * u, y + 15 * u), (x + 7 * u, y + 12 * u)], fill=col, width=w)


def _share(d, x, y, s, col, w):
    u = s / 16
    d.line([(x + 8 * u, y + 2 * u), (x + 8 * u, y + 10 * u)], fill=col, width=w)
    d.line([(x + 4.5 * u, y + 5.5 * u), (x + 8 * u, y + 2 * u), (x + 11.5 * u, y + 5.5 * u)], fill=col, width=w)
    d.line([(x + 2 * u, y + 9 * u), (x + 2 * u, y + 14.5 * u), (x + 14 * u, y + 14.5 * u), (x + 14 * u, y + 9 * u)],
           fill=col, width=w)


def render_reddit(
    name: str,
    comment: str,
    avatar: str | Path | None = None,
    *,
    post: bool = False,
    sub: str = "AskReddit",
    title: str | None = None,
    time: str | None = None,
    score: int | str | None = 1,
    comments: int | str | None = None,
    op: bool = False,
    lang: str = "en",
    scale: float = 1.0,
    theme: str = "light",
    width: int | None = None,
    max_lines: int | None = None,
    shadow: bool = True,
    square: bool = False,
    blur: bool | str = False,
) -> Image.Image:
    if theme == "dark":
        theme = "invert"
    c = THEMES[theme]
    L = LABELS.get(lang, LABELS["en"])
    k = scale * SS * DP
    s = {key: v * k for key, v in BASE.items()}
    if width:
        s["width"] = width * scale * SS
    time = time if time is not None else L["time"]
    user = name.strip().lstrip("u/").lstrip("@")

    f_head_b = _IGType(_font(s["head"], 600), s["head"])
    f_head = _font(s["head"], 400)
    f_text = _IGType(_font(s["text"], 400), s["text"])
    f_title = _IGType(_font(s["title"], 600), s["title"])
    f_act = _font(s["action"], 600)
    f_op = _font(s["head"], 700)

    W, P = s["width"], s["pad"]
    tx_rel = 0 if post else s["avatar"] + s["avatar_gap"]
    tw = W - 2 * P - tx_rel
    tlines = _wrap_words(title.strip(), f_title, tw) if (post and title) else []
    lines = _truncate(_wrap_words(comment.strip(), f_text, tw), f_text, tw, max_lines) if comment.strip() else []

    y = s["text_top"] if not post else 44 * k
    y_title = []
    for _ in tlines:
        y_title.append(y)
        y += s["title_line"]
    if tlines:
        y += 6 * k
    y_text = []
    for _ in lines:
        y_text.append(y)
        y += s["line"]
    y_act = y + s["action_gap"]
    H = y_act + (s["pill_h"] if post else s["action_h"]) + 2 * P

    canvas, m = _card(int(W), int(H), 0 if square else int(s["radius"]), scale * SS, c["card"], shadow)
    d = ImageDraw.Draw(canvas)
    ox, oy = m + P, m + P
    lw = max(1, int(1.4 * k))

    # kop
    if post:
        av = int(24 * k)
        canvas.alpha_composite(_avatar(avatar, sub, av), (int(ox), int(oy)))
        hx = ox + av + 8 * k
        hb = oy + 11 * k
        subtxt = f"r/{sub.lstrip('r/')}"
        f_head_b.draw(canvas, hx, hb, subtxt, c["text"])
        d.text((hx + f_head_b.width(subtxt) + 4 * k, hb), f"· {time}", font=f_head, fill=c["meta"], anchor="ls")
        utxt = f"u/{user}"
        d.text((hx, hb + 16 * k), utxt, font=f_head, fill=c["meta"], anchor="ls")
        if blur:
            blur_name(canvas, _IGType(f_head, s["head"]), hx, hb + 16 * k, utxt, user, blur)
    else:
        av = int(s["avatar"])
        canvas.alpha_composite(_avatar(avatar, user, av), (int(ox), int(oy)))
        hx = ox + av + s["avatar_gap"]
        hb = oy + av / 2 + s["head"] * 0.36
        f_head_b.draw(canvas, hx, hb, user, c["text"])
        if blur:
            blur_name(canvas, f_head_b, hx, hb, user, user, blur)
        x = hx + f_head_b.width(user) + 4 * k
        if op:
            d.text((x, hb), L["op"], font=f_op, fill=c["op"], anchor="ls")
            x += f_op.getlength(L["op"]) + 4 * k
        d.text((x, hb), f"· {time}", font=f_head, fill=c["meta"], anchor="ls")

    tx = ox + tx_rel
    for top, line in zip(y_title, tlines):
        f_title.draw(canvas, tx, oy + _baseline(top, s["title_line"], s["title"]), line, c["text"])
    for top, line in zip(y_text, lines):
        f_text.draw(canvas, tx, oy + _baseline(top, s["line"], s["text"]), line, c["text"])

    # acties
    ic = s["icon"]
    sc = fmt_count(score, lang) if score not in (None, "") else "Vote"
    if post:
        ph = s["pill_h"]
        py = oy + y_act
        base = py + ph / 2 + s["action"] * 0.36
        x = ox

        def pill(wd):
            d.rounded_rectangle((x, py, x + wd, py + ph), radius=ph / 2, fill=c["pill"])

        wv = 8 * k + ic + 6 * k + f_act.getlength(sc) + 6 * k + ic + 8 * k
        pill(wv)
        _arrow(d, x + 8 * k, py + (ph - ic) / 2, ic, c["icon"], lw)
        d.text((x + 8 * k + ic + 6 * k, base), sc, font=f_act, fill=c["text"], anchor="ls")
        _arrow(d, x + wv - 8 * k - ic, py + (ph - ic) / 2, ic, c["icon"], lw, down=True)
        x += wv + 8 * k
        cc = fmt_count(comments, lang) if comments not in (None, "") else "0"
        wc = 10 * k + ic + 6 * k + f_act.getlength(cc) + 12 * k
        pill(wc)
        _bubble(d, x + 10 * k, py + (ph - ic) / 2, ic, c["icon"], lw)
        d.text((x + 10 * k + ic + 6 * k, base), cc, font=f_act, fill=c["text"], anchor="ls")
        x += wc + 8 * k
        ws = 10 * k + ic + 6 * k + f_act.getlength(L["share"]) + 12 * k
        pill(ws)
        _share(d, x + 10 * k, py + (ph - ic) / 2, ic, c["icon"], lw)
        d.text((x + 10 * k + ic + 6 * k, base), L["share"], font=f_act, fill=c["text"], anchor="ls")
    else:
        py = oy + y_act
        iy = py + (s["action_h"] - ic) / 2
        base = py + s["action_h"] / 2 + s["action"] * 0.36
        x = tx - 4 * k
        _arrow(d, x + 4 * k, iy, ic, c["icon"], lw)
        x += ic + 10 * k
        d.text((x, base), sc, font=f_act, fill=c["text"], anchor="ls")
        x += f_act.getlength(sc) + 6 * k
        _arrow(d, x, iy, ic, c["icon"], lw, down=True)
        x += ic + 18 * k
        _bubble(d, x, iy, ic, c["icon"], lw)
        x += ic + 6 * k
        d.text((x, base), L["reply"], font=f_act, fill=c["meta"], anchor="ls")
        x += f_act.getlength(L["reply"]) + 18 * k
        _share(d, x, iy, ic, c["icon"], lw)
        x += ic + 6 * k
        d.text((x, base), L["share"], font=f_act, fill=c["meta"], anchor="ls")
        x += f_act.getlength(L["share"]) + 18 * k
        for i in range(3):
            d.ellipse((x + i * 5 * k, base - 4 * k, x + i * 5 * k + 3 * k, base - 1 * k), fill=c["meta"])

    return canvas.resize((max(1, canvas.width // SS), max(1, canvas.height // SS)), Image.BOX)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Reddit-reactie of -post renderen (PNG of over video).")
    p.add_argument("-n", "--name", help="gebruikersnaam (zonder u/)")
    p.add_argument("-c", "--comment", default="", help="reactietekst, of de tekst van de post")
    p.add_argument("-t", "--title", help="titel (alleen --post)")
    p.add_argument("-a", "--avatar", help="foto of naam uit avatars/; zonder = Reddit-standaardavatar")
    p.add_argument("-o", "--out")
    p.add_argument("--post", action="store_true", help="post i.p.v. reactie")
    p.add_argument("--sub", default="AskReddit", help="subreddit (zonder r/)")
    p.add_argument("--time", help='bv. "5h" / "5 u" (standaard per --lang)')
    p.add_argument("--score", default="1", help="score (1234 -> 1.2K) of eigen tekst")
    p.add_argument("--comments", help="aantal reacties (alleen --post)")
    p.add_argument("--op", action="store_true", help="blauw OP-label achter de naam")
    p.add_argument("--lang", choices=list(LABELS), default="en")
    p.add_argument("--invert", action="store_true", help="donkere modus")
    p.add_argument("--no-shadow", action="store_true")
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
        if not (args.name and args.out and (args.comment or args.title)):
            p.error("--name, --out en --comment (of --title bij --post) zijn verplicht (of gebruik --batch)")
        jobs = [{"name": args.name, "comment": args.comment, "out": args.out}]
    for job in jobs:
        g = lambda key: job.get(key, getattr(args, key, None))  # noqa: E731
        video = Path(g("video")) if g("video") else None
        scale = job.get("scale") or args.scale or (_video_width(video) / 1080 * 0.92 if video else 1.0)
        score = g("score")
        if isinstance(score, str) and score.isdigit():
            score = int(score)
        comments = g("comments")
        if isinstance(comments, str) and comments.isdigit():
            comments = int(comments)
        img = render_reddit(
            job["name"], job.get("comment", ""), g("avatar"), post=g("post"), sub=g("sub"), title=g("title"),
            time=g("time"), score=score, comments=comments, op=g("op"), lang=g("lang"), scale=scale,
            theme=job.get("theme", "invert" if args.invert else "light"), width=g("width"),
            max_lines=g("max_lines"), shadow=not g("no_shadow"), square=g("square"), blur=g("blur_name"),
        )
        out = Path(job["out"])
        if video:
            png = out.with_suffix(".reddit.png")
            img.save(png)
            overlay_on_video(png, video, out, g("start"), g("end"), g("position") or "top")
            print(f"✓ {out}  (overlay: {png})")
        else:
            img.save(out)
            print(f"✓ {out}  ({img.width}×{img.height})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

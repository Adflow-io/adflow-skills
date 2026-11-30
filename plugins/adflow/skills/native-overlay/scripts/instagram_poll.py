#!/usr/bin/env python3
"""
Instagram story-stickers met uitslag — herbruikbaar component (zusje van instagram_question.py).

Drie soorten:
- poll (standaard): witte kaart met vraag (vet, gecentreerd) en 2–4 opties als afgeronde balken.
  Na het stemmen loopt elke balk vol tot zijn percentage; de gekozen optie in de stickerkleur met
  een vinkje, percentages rechts. Met --no-results: de sticker vóór het stemmen.
- --quiz: gekleurde kop met de vraag (zoals de vraag-sticker), daaronder 2–4 antwoorden met
  letterrondje A/B/C/D. Uitslag: het goede antwoord groen met vinkje, een fout gekozen antwoord
  rood met kruisje, de rest grijs met percentagebalk.
- --slider: witte kaart met vraag en een emoji-schuif. Uitslag: balk gevuld tot jouw stand, de
  emoji op jouw stand en een rondje op het gemiddelde.

Gebruik als module:
    from instagram_poll import render_instagram_poll, render_instagram_quiz, render_instagram_slider
    render_instagram_poll("Welke geur?", ["Vanille", "Kokos"], votes=[64, 36], chosen=0).save("p.png")

Gebruik als CLI:
    python3 scripts/instagram_poll.py -q "Werkt dit ook bij krullend haar?" --options "Ja!" "Nee" --votes 72 28 -o p.png
    python3 scripts/instagram_poll.py -q "..." --options "A" "B" --no-results -o p.png       # vóór het stemmen
    python3 scripts/instagram_poll.py --quiz -q "Hoeveel liter water per dag?" --options "1" "2" "3" \\
        --correct 1 --chosen 1 --votes 20 65 15 --style purple -o quiz.png
    python3 scripts/instagram_poll.py --slider -q "Hoe blij ben je ermee?" --emoji "😍" --value 0.85 --average 0.7 -o s.png
    python3 scripts/instagram_poll.py -q "..." --options "Ja" "Nee" --video in.mp4 -o out.mp4 --start 0 --end 3
    python3 scripts/instagram_poll.py --batch polls.json   # lijst van {"kind": "poll|quiz|slider", "question", "out", ...}

Stijl (lettertype Inter SemiBold/Bold, radius 30, schaduw, schaal ×1.43) overgenomen van
instagram_question.py voor een consistente look. Indeling en maten komen uit de Instagram-app
(iOS, pt × 3 = px op een 1080 brede screenshot) en zijn NIET live gemeten: de stickers bestaan
alleen in de app. Kleuren voor goed/fout (groen #58C322, rood #ED4956) zijn Instagrams eigen
systeemkleuren.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from instagram_comment import INTER, _IGType, _card  # noqa: E402
from instagram_question import STYLES, VIDEO_SCALE, _centered_block, _gradient  # noqa: E402
from tiktok_comment import EMOJI_FONT, EMOJI_NATIVE, POSITIONS, SS, _video_width, _wrap_words, overlay_on_video  # noqa: E402

GREEN = (88, 195, 34)
RED = (237, 73, 86)
# stickerkleur van de gekozen poll-optie / sliderbalk (Instagram-verlopen)
ACCENTS = {
    "purple": [(122, 52, 234), (226, 82, 114)],
    "blue": [(0, 149, 246), (88, 81, 219)],
    "rainbow": [(131, 58, 180), (253, 29, 29), (252, 176, 69)],  # Instagram-verloop (slider)
    "black": [(38, 38, 38)],
}

THEMES = {
    "light": {"card": (255, 255, 255, 255), "text": (38, 38, 38, 255), "sub": (142, 142, 142, 255),
              "track": (239, 239, 239, 255), "fill": (219, 219, 219, 255), "on_accent": (255, 255, 255, 255)},
    "invert": {"card": (38, 38, 38, 255), "text": (255, 255, 255, 255), "sub": (168, 168, 168, 255),
               "track": (64, 64, 64, 255), "fill": (88, 88, 88, 255), "on_accent": (255, 255, 255, 255)},
}

# maten in vraag-sticker-eenheden (kaart 600 breed; ×1.43 = px op 1080), uit iOS-metrics geschat
BASE = {
    "width": 600, "radius": 30,
    "pad_x": 36, "pad_top": 44, "pad_bottom": 36,
    "q_size": 31, "q_line": 40, "q_box": 520, "q_gap": 30,     # vraag (Inter Bold)
    "opt_h": 78, "opt_r": 22, "opt_gap": 14,                    # optiebalken
    "opt_size": 27, "opt_pad": 26, "pct_size": 27,              # optietekst (SemiBold) en percentage (Bold)
    "check": 30, "check_gap": 12,
    "head_pad": 26.5,                                            # quiz-kop (zoals vraag-sticker)
    "letter": 40, "letter_size": 22, "letter_gap": 16,           # quiz: letterrondje
    "slider_h": 10, "emoji": 64, "slider_gap": 46, "avg": 28,    # slider
}


def _font(size: float, weight: int) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(INTER), size)
    f.set_variation_by_axes([14, weight])  # tekst-optiek, zoals instagram_question.py
    return f


def _percentages(votes, n: int) -> list[float]:
    if not votes:
        return [0.0] * n
    votes = [float(v) for v in votes][:n] + [0.0] * max(0, n - len(votes))
    total = sum(votes) or 1.0
    return [100 * v / total for v in votes]


def _round_pcts(pcts: list[float]) -> list[int]:
    """Afronden zodat het samen 100 is (grootste-rest-methode), zoals Instagram toont."""
    if not any(pcts):
        return [0] * len(pcts)
    floors = [int(p) for p in pcts]
    rest = 100 - sum(floors)
    for i in sorted(range(len(pcts)), key=lambda i: pcts[i] - floors[i], reverse=True)[:rest]:
        floors[i] += 1
    return floors


def _accent_fill(w: int, h: int, colors) -> Image.Image:
    if len(colors) <= 2:
        return _gradient(max(1, w), max(1, h), colors)
    # drie kleuren: twee verlopen naast elkaar
    half = max(1, w // 2)
    im = Image.new("RGBA", (max(1, w), max(1, h)))
    im.paste(_gradient(half, max(1, h), colors[:2]), (0, 0))
    im.paste(_gradient(max(1, w - half), max(1, h), colors[1:]), (half, 0))
    return im


def _rounded_mask(w: int, h: int, r: float) -> Image.Image:
    m = Image.new("L", (max(1, w), max(1, h)), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, max(1, w) - 1, max(1, h) - 1), radius=int(r), fill=255)
    return m


def _check(d, cx, cy, size, col, bg=None):
    """Vinkje in een rondje (rondje = bg; None = alleen het vinkje)."""
    r = size / 2
    if bg:
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=bg)
    w = max(1, int(size * 0.11))
    d.line([(cx - r * 0.42, cy + r * 0.02), (cx - r * 0.1, cy + r * 0.34), (cx + r * 0.46, cy - r * 0.3)],
           fill=col, width=w, joint="curve")


def _cross(d, cx, cy, size, col, bg=None):
    r = size / 2
    if bg:
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=bg)
    w, a = max(1, int(size * 0.11)), r * 0.34
    d.line([(cx - a, cy - a), (cx + a, cy + a)], fill=col, width=w)
    d.line([(cx + a, cy - a), (cx - a, cy + a)], fill=col, width=w)


def _bar_row(canvas, x, y, w, h, s, label_parts, pct, fill_frac, fill_colors, c, *, text_col, text_col_on_fill,
             icon=None, show_pct=True, bg=None):
    """Eén afgeronde optiebalk: achtergrond, vulling tot fill_frac, tekst links, percentage rechts.
    Tekst die over de vulling valt krijgt text_col_on_fill (via masker), de rest text_col."""
    W, H = int(w), int(h)
    row = Image.new("RGBA", (W, H), bg or c["track"])
    if fill_frac > 0:
        fw = max(int(H), int(W * min(1.0, fill_frac)))  # vulling minstens zo breed als hoog (ronde kop)
        fill = _accent_fill(fw, H, fill_colors) if isinstance(fill_colors, list) else Image.new("RGBA", (fw, H), fill_colors)
        row.paste(fill, (0, 0), _rounded_mask(fw, H, s["opt_r"]))
        fill_w = fw
    else:
        fill_w = 0

    def draw_text(img, col):
        d = ImageDraw.Draw(img)
        tx = s["opt_pad"]
        base = H / 2 + s["opt_size"] * 0.36
        for kind, val in label_parts:
            if kind == "letter":
                r = s["letter"] / 2
                d.ellipse((tx, H / 2 - r, tx + 2 * r, H / 2 + r), outline=col, width=max(1, int(s["letter"] * 0.06)))
                d.text((tx + r, H / 2), val, font=_font(s["letter_size"], 700), fill=col, anchor="mm")
                tx += 2 * r + s["letter_gap"]
            else:
                t = _IGType(_font(s["opt_size"], 600), s["opt_size"])
                t.draw(img, tx, base, val, col)
                tx += t.width(val)
        if icon:
            kind, colr, bgc = icon
            ic = s["check"]
            (_check if kind == "check" else _cross)(d, tx + s["check_gap"] + ic / 2, H / 2, ic, colr, bgc)
        if show_pct:
            d.text((W - s["opt_pad"], base), f"{pct}%", font=_font(s["pct_size"], 700), fill=col, anchor="rs")

    a = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_text(a, text_col)
    if fill_w:
        b = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw_text(b, text_col_on_fill)
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).rectangle((0, 0, fill_w, H), fill=255)
        a.paste(b, (0, 0), m)
    row.alpha_composite(a)
    canvas.paste(row, (int(x), int(y)), _rounded_mask(W, H, s["opt_r"]))


def _setup(scale, theme):
    if theme == "dark":
        theme = "invert"
    k = scale * VIDEO_SCALE * SS
    return THEMES[theme], {key: v * k for key, v in BASE.items()}, k


def render_instagram_poll(
    question: str,
    options: list[str],
    *,
    votes: list[float] | None = None,
    chosen: int | None = 0,
    results: bool = True,
    accent: str = "purple",
    scale: float = 1.0,
    theme: str = "light",
    shadow: bool = True,
    square: bool = False,
) -> Image.Image:
    """
    options  2–4 antwoorden
    votes    stemmen of percentages per optie (wordt naar 100% omgerekend)
    chosen   index van jouw stem (vinkje + stickerkleur); None = niet zelf gestemd
    results  False = de sticker vóór het stemmen (lege balken, geen percentages)
    """
    c, s, k = _setup(scale, theme)
    options = options[:4]
    tq = _IGType(_font(s["q_size"], 700), s["q_size"])
    q_lines = _wrap_words(question.strip(), tq, s["q_box"]) if question.strip() else []
    q_h = len(q_lines) * s["q_line"]
    n = len(options)
    H = s["pad_top"] + q_h + (s["q_gap"] if q_lines else 0) + n * s["opt_h"] + (n - 1) * s["opt_gap"] + s["pad_bottom"]
    W = s["width"]
    canvas, m = _card(int(W), int(H), 0 if square else int(s["radius"]), k, c["card"], shadow)
    _centered_block(canvas, tq, q_lines, m + W / 2, m + s["pad_top"], s["q_line"], c["text"])

    pcts = _round_pcts(_percentages(votes, n)) if results else [0] * n
    acc = ACCENTS.get(accent, ACCENTS["purple"])
    y = m + s["pad_top"] + q_h + (s["q_gap"] if q_lines else 0)
    for i, opt in enumerate(options):
        mine = results and chosen == i
        _bar_row(canvas, m + s["pad_x"], y, W - 2 * s["pad_x"], s["opt_h"], s, [("text", opt)], pcts[i],
                 pcts[i] / 100 if results else 0, acc if mine else c["fill"], c,
                 text_col=c["text"], text_col_on_fill=c["on_accent"] if mine else c["text"],
                 icon=("check", c["on_accent"], None) if mine else None, show_pct=results)
        y += s["opt_h"] + s["opt_gap"]
    return canvas.resize((max(1, canvas.width // SS), max(1, canvas.height // SS)), Image.BOX)


def render_instagram_quiz(
    question: str,
    options: list[str],
    *,
    correct: int = 0,
    chosen: int | None = None,
    votes: list[float] | None = None,
    results: bool = True,
    style: str = "purple",
    scale: float = 1.0,
    theme: str = "light",
    shadow: bool = True,
    square: bool = False,
) -> Image.Image:
    """
    correct  index van het goede antwoord (groen + vinkje)
    chosen   index van jouw antwoord; fout gekozen = rood + kruisje. None = gelijk aan correct
    style    kopkleur: black, grey, purple, blue (zelfde als de vraag-sticker)
    """
    c, s, k = _setup(scale, theme)
    st = STYLES.get(style, STYLES["purple"])
    options = options[:4]
    n = len(options)
    chosen = correct if chosen is None else chosen
    tq = _IGType(_font(s["q_size"] * 0.93, 600), s["q_size"] * 0.93)
    q_lines = _wrap_words(question.strip(), tq, s["q_box"])
    head_h = 2 * s["head_pad"] + len(q_lines) * s["q_line"]
    body_h = s["pad_x"] + n * s["opt_h"] + (n - 1) * s["opt_gap"] + s["pad_x"]
    W, H = s["width"], head_h + body_h
    radius = 0 if square else int(s["radius"])
    canvas, m = _card(int(W), int(H), radius, k, c["card"], shadow)
    head = _gradient(int(W), int(head_h), st["head"])
    mask = Image.new("L", (int(W), int(head_h)), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, int(W) - 1, int(H) - 1), radius=radius, fill=255)
    canvas.paste(head, (m, m), mask)
    _centered_block(canvas, tq, q_lines, m + W / 2, m + s["head_pad"], s["q_line"], st["q"] + (255,))

    pcts = _round_pcts(_percentages(votes, n)) if (results and votes) else [0] * n
    y = m + head_h + s["pad_x"]
    for i, opt in enumerate(options):
        label = [("letter", "ABCD"[i]), ("text", opt)]
        if results and i == correct:
            fill, frac, icon, oncol = [GREEN], 1.0, ("check", GREEN + (255,), (255, 255, 255, 255)), c["on_accent"]
        elif results and i == chosen:
            fill, frac, icon, oncol = [RED], 1.0, ("cross", RED + (255,), (255, 255, 255, 255)), c["on_accent"]
        else:
            fill, frac, icon, oncol = c["fill"], (pcts[i] / 100 if results else 0), None, c["text"]
        _bar_row(canvas, m + s["pad_x"], y, W - 2 * s["pad_x"], s["opt_h"], s, label, pcts[i], frac,
                 fill,
                 c, text_col=c["text"], text_col_on_fill=oncol, icon=icon, show_pct=bool(results and votes))
        y += s["opt_h"] + s["opt_gap"]
    return canvas.resize((max(1, canvas.width // SS), max(1, canvas.height // SS)), Image.BOX)


def _emoji(e: str, size: int) -> Image.Image:
    n = EMOJI_NATIVE
    try:
        f = ImageFont.truetype(EMOJI_FONT, n)
    except OSError:
        return Image.new("RGBA", (size, size), (0, 0, 0, 0))
    im = Image.new("RGBA", (int(n * 1.3), int(n * 1.3)), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((0, 0), e, font=f, embedded_color=True)
    im = im.crop(im.getbbox() or (0, 0, n, n))
    return im.resize((size, max(1, int(size * im.height / max(1, im.width)))), Image.LANCZOS)


def render_instagram_slider(
    question: str,
    emoji: str = "😍",
    *,
    value: float = 0.8,
    average: float | None = 0.65,
    results: bool = True,
    accent: str = "rainbow",
    scale: float = 1.0,
    theme: str = "light",
    shadow: bool = True,
    square: bool = False,
) -> Image.Image:
    """
    value    jouw stand op de schuif (0–1); de emoji staat hier
    average  gemiddelde van alle stemmen (0–1), als rondje op de balk; None = niet tonen
    results  False = de sticker vóór het schuiven (emoji links, lege balk)
    """
    c, s, k = _setup(scale, theme)
    tq = _IGType(_font(s["q_size"], 700), s["q_size"])
    q_lines = _wrap_words(question.strip(), tq, s["q_box"]) if question.strip() else []
    q_h = len(q_lines) * s["q_line"]
    W = s["width"]
    track_y = s["pad_top"] + q_h + (s["slider_gap"] if q_lines else 0) + s["emoji"] / 2
    H = track_y + s["emoji"] / 2 + s["pad_bottom"] + 6 * k
    canvas, m = _card(int(W), int(H), 0 if square else int(s["radius"]), k, c["card"], shadow)
    _centered_block(canvas, tq, q_lines, m + W / 2, m + s["pad_top"], s["q_line"], c["text"])

    x0, x1 = m + s["pad_x"] + s["emoji"] / 2 * 0.6, m + W - s["pad_x"] - s["emoji"] / 2 * 0.6
    ty, th = m + track_y, s["slider_h"]
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((x0, ty - th / 2, x1, ty + th / 2), radius=th / 2, fill=c["track"])
    v = max(0.0, min(1.0, value)) if results else 0.0
    vx = x0 + (x1 - x0) * v
    if results and v > 0:
        fw = max(int(th), int(vx - x0))
        fill = _accent_fill(int(x1 - x0), int(th), ACCENTS.get(accent, ACCENTS["rainbow"])).crop((0, 0, fw, int(th)))
        canvas.paste(fill, (int(x0), int(ty - th / 2)), _rounded_mask(fw, int(th), th / 2))
    if results and average is not None:
        ax = x0 + (x1 - x0) * max(0.0, min(1.0, average))
        r = s["avg"] / 2
        ring = r + 3 * k
        d.ellipse((ax - ring, ty - ring, ax + ring, ty + ring), fill=c["card"])
        avg = _accent_fill(int(2 * r), int(2 * r), ACCENTS.get(accent, ACCENTS["rainbow"]))
        mk = Image.new("L", avg.size, 0)
        ImageDraw.Draw(mk).ellipse((0, 0, avg.width - 1, avg.height - 1), fill=255)
        canvas.paste(avg, (int(ax - r), int(ty - r)), mk)
    em = _emoji(emoji, int(s["emoji"]))
    canvas.alpha_composite(em, (int(vx - em.width / 2), int(ty - em.height / 2)))
    return canvas.resize((max(1, canvas.width // SS), max(1, canvas.height // SS)), Image.BOX)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Instagram poll-, quiz- of slider-sticker renderen (PNG of over video).")
    p.add_argument("-q", "--question", default="")
    p.add_argument("--options", nargs="*", default=[], help="2–4 antwoorden (poll en quiz)")
    p.add_argument("--votes", nargs="*", type=float, help="stemmen of percentages per optie")
    p.add_argument("--chosen", type=int, help="index van jouw stem (poll: standaard 0; quiz: standaard = --correct)")
    p.add_argument("--no-results", action="store_true", help="sticker vóór het stemmen")
    p.add_argument("--quiz", action="store_true", help="quiz-sticker")
    p.add_argument("--correct", type=int, default=0, help="quiz: index van het goede antwoord")
    p.add_argument("--slider", action="store_true", help="emoji-slider")
    p.add_argument("--emoji", default="😍")
    p.add_argument("--value", type=float, default=0.8, help="slider: jouw stand 0–1")
    p.add_argument("--average", type=float, default=0.65, help="slider: gemiddelde 0–1 (negatief = niet tonen)")
    p.add_argument("--style", choices=list(STYLES), default="purple", help="quiz: kopkleur")
    p.add_argument("--accent", choices=list(ACCENTS), help="poll: kleur gekozen balk (purple); slider: balk (rainbow)")
    p.add_argument("-o", "--out")
    p.add_argument("--invert", action="store_true", help="donkere sticker")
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
        if not args.out:
            p.error("--out is verplicht (of gebruik --batch)")
        kind = "quiz" if args.quiz else "slider" if args.slider else "poll"
        if kind != "slider" and len(args.options) < 2:
            p.error("geef minstens 2 --options")
        jobs = [{"kind": kind, "question": args.question, "options": args.options, "out": args.out,
                 "video": args.video, "start": args.start, "end": args.end}]
    for job in jobs:
        g = lambda key: job.get(key, getattr(args, key, None))  # noqa: E731
        video = Path(job["video"]) if job.get("video") else None
        scale = job.get("scale") or args.scale or (_video_width(video) / 1080 * 0.92 if video else 1.0)
        common = dict(scale=scale, theme=job.get("theme", "invert" if args.invert else "light"),
                      shadow=not g("no_shadow"), square=g("square"))
        kind = job.get("kind", "poll")
        results = not g("no_results")
        if kind == "quiz":
            img = render_instagram_quiz(job["question"], job["options"], correct=g("correct") or 0,
                                        chosen=g("chosen"), votes=g("votes"), results=results,
                                        style=g("style") or "purple", **common)
        elif kind == "slider":
            avg = g("average")
            img = render_instagram_slider(job.get("question", ""), g("emoji") or "😍", value=g("value"),
                                          average=None if (avg is None or avg < 0) else avg, results=results,
                                          accent=g("accent") or "rainbow", **common)
        else:
            ch = g("chosen")
            img = render_instagram_poll(job["question"], job["options"], votes=g("votes"),
                                        chosen=0 if ch is None else (None if ch < 0 else ch), results=results,
                                        accent=g("accent") or "purple", **common)
        out = Path(job["out"])
        if video:
            png = out.with_suffix(".sticker.png")
            img.save(png)
            overlay_on_video(png, video, out, job.get("start"), job.get("end"), job.get("position", args.position))
            print(f"✓ {out}  (sticker: {png})")
        else:
            img.save(out)
            print(f"✓ {out}  ({img.width}×{img.height})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

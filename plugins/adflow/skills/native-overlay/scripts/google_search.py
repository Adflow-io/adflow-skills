#!/usr/bin/env python3
"""
Google-zoekbalk met autocomplete — herbruikbaar component (google.com op een telefoon).

Afgeronde zoekbalk met "+" links, de getypte zoekopdracht (met knipperende cursor) en het kruisje
rechts, en daaronder de lijst met suggesties: per regel een vergrootglas, de suggestie (het getypte
deel normaal, de aanvulling vet, zoals Google dat doet) en rechts het pijltje "invoegen".
Lange suggesties lopen door op een tweede regel, net als op google.com.

De suggesties komen altijd van de gebruiker. Vet = alles na het getypte deel. Begint een suggestie
niet met de zoekopdracht, dan worden de woorden vet die niet in de zoekopdracht staan. Eigen
keuze kan ook: zet het vette deel tussen ** **, bv. "hoe maak je **wentelteefjes**".

Gebruik als module:
    from google_search import render_google_search
    render_google_search("hoe maak je", ["hoe maak je wentelteefjes", "hoe maak je jus"]).save("g.png")

Gebruik als CLI:
    python3 scripts/google_search.py --query "beste shampoo voor" \\
        --suggestions "beste shampoo voor krullend haar" "beste shampoo voor blond haar" -o g.png
    python3 scripts/google_search.py --query "..." --suggestions "..." --invert -o g.png      # donker thema
    python3 scripts/google_search.py --query "..." --suggestions "..." --square --no-cursor -o g.png
    python3 scripts/google_search.py --query "..." --video in.mp4 -o out.mp4 --start 0 --end 3 --blink
    python3 scripts/google_search.py --batch zoek.json   # lijst van {"query","suggestions","out",...}

Maten, kleuren en lettergroottes gemeten in de DOM van google.com (mobiel, 375 css-px breed,
licht en donker thema, 29-11-2026), omgerekend naar 1080 px breed (1 css-px = 2.625 px, schaal 1.0).
Google gebruikt Google Sans (niet vrij). Wij: Roboto Regular (Width-as 96) voor het normale deel en
Inter Bold (opsz 20) voor de vette aanvulling; zo zijn de regelbreedtes gelijk aan Google Sans
(gemeten: "hoe maak je " 86,5 css-px, " wentelteefjes" vet 109,1 css-px) en breken lange
suggesties op dezelfde plek af. Iconen nagetekend (Material-vormen), niet de echte sprites.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from instagram_comment import _IGType, _card  # noqa: E402
from tiktok_comment import POSITIONS, SS, _video_width, overlay_on_video  # noqa: E402

FONT_DIR = Path(__file__).resolve().parent / "fonts"
ROBOTO = FONT_DIR / "Roboto.ttf"
INTER = FONT_DIR / "Inter.ttf"
DP = 2.625

# kleuren gemeten op google.com (licht = standaard, invert = Googles donkere thema)
THEMES = {
    "light": {"page": (255, 255, 255, 255), "box": (255, 255, 255, 255), "border": (218, 220, 224, 255),
              "text": (32, 33, 36, 255), "plus": (22, 23, 26, 255), "clear": (101, 103, 115, 255),
              "sug": (32, 33, 36, 255), "mag": (154, 160, 166, 255), "arrow": (112, 117, 122, 255),
              "shadow": (60, 64, 67, 31)},
    "invert": {"page": (32, 33, 36, 255), "box": (54, 56, 64, 255), "border": (77, 81, 86, 255),
               "text": (232, 234, 237, 255), "plus": (232, 234, 242, 255), "clear": (167, 169, 178, 255),
               "sug": (189, 193, 198, 255), "mag": (175, 179, 182, 255), "arrow": (146, 147, 151, 255),
               "shadow": (23, 23, 23, 31)},
}

# maten in CSS-px, gemeten op google.com mobiel (paginabreedte 375)
BASE_DP = {
    "width": 375, "radius": 16,          # paneel (de pagina zelf; radius = onze keuze voor een losse overlay)
    "box_x": 8, "box_y": 8, "box_h": 52, "box_r": 26, "border": 1,
    "plus_x": 22, "icon": 24,            # "+"-icoon links in de balk
    "text_x": 55, "text": 16,            # getypte tekst
    "clear_right": 52,                   # rechterrand paneel -> linkerkant kruisje (kruisje op x 323)
    "list_y": 68,                        # bovenkant eerste suggestie
    "row": 48, "row_pad": 5, "line": 22, # rij min. 48; meerregelig: regels × 22 + 2 × 5
    "mag_x": 18, "sug_x": 54, "sug_w": 267,
    "arrow_x": 333,
    "pad_bottom": 8,
    "caret_w": 1.2, "caret_h": 22,
}

def _font_regular(size: float) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(ROBOTO), size)
    try:
        f.set_variation_by_axes([400, 96])  # Width 96: zelfde breedte als Google Sans Regular
    except Exception:
        pass
    return f


def _font_bold(size: float) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(INTER), size)
    try:
        f.set_variation_by_axes([20, 700])  # opsz 20, Bold: zelfde breedte als Google Sans Bold
    except Exception:
        pass
    return f


# ---------- suggestie opsplitsen in normaal / vet ----------
def _segments(suggestion: str, query: str) -> list[tuple[str, bool]]:
    """Geeft [(tekst, vet)] terug. ** ** = expliciet vet; anders vet = aanvulling na de zoekopdracht."""
    if "**" in suggestion:
        parts = suggestion.split("**")
        return [(p, i % 2 == 1) for i, p in enumerate(parts) if p]
    q = query.strip()
    if q and suggestion.lower().startswith(q.lower()):
        rest = suggestion[len(q):]
        return [(suggestion[:len(q)], False)] + ([(rest, True)] if rest else [])
    qwords = {w.lower() for w in re.findall(r"\w+", q)}
    out: list[tuple[str, bool]] = []
    for tok in re.split(r"(\s+)", suggestion):
        if not tok:
            continue
        bold = bool(tok.strip()) and tok.lower().strip(".,!?") not in qwords
        if out and (out[-1][1] == bold or not tok.strip()):
            out[-1] = (out[-1][0] + tok, out[-1][1])
        else:
            out.append((tok, bold))
    return out


def _wrap_segments(segs, t_reg: _IGType, t_bold: _IGType, max_w: float) -> list[list[tuple[str, bool]]]:
    """Woordomloop over normale en vette stukken heen; geeft regels als lijst van (tekst, vet)."""
    words: list[tuple[str, bool, bool]] = []  # (woord, vet, spatie ervoor)
    space_pending = False
    for text, bold in segs:
        for tok in re.split(r"(\s+)", text):
            if not tok:
                continue
            if not tok.strip():
                space_pending = True
                continue
            words.append((tok, bold, space_pending))
            space_pending = False

    def w_of(line):
        return sum((t_bold if b else t_reg).width(t) for t, b in line)

    lines: list[list[tuple[str, bool]]] = []
    cur: list[tuple[str, bool]] = []
    for word, bold, sp in words:
        piece = [(" ", bold)] if (sp and cur) else []
        piece.append((word, bold))
        if cur and w_of(cur + piece) > max_w:
            lines.append(cur)
            cur = [(word, bold)]
        else:
            cur += piece
    if cur:
        lines.append(cur)
    # samenvoegen van aangrenzende stukken met hetzelfde gewicht
    merged = []
    for line in lines:
        m: list[tuple[str, bool]] = []
        for t, b in line:
            if m and m[-1][1] == b:
                m[-1] = (m[-1][0] + t, b)
            else:
                m.append((t, b))
        merged.append(m)
    return merged


# ---------- iconen (Material-vormen, vak van 24×24 css-px) ----------
def _plus(d, x, y, s, col):
    u = s / 24
    d.rectangle((x + 5 * u, y + 11 * u, x + 19 * u, y + 13 * u), fill=col)
    d.rectangle((x + 11 * u, y + 5 * u, x + 13 * u, y + 19 * u), fill=col)


def _clear(d, x, y, s, col):
    u = s / 24
    w = max(1, int(1.9 * u))
    d.line([(x + 7.4 * u, y + 7.4 * u), (x + 16.6 * u, y + 16.6 * u)], fill=col, width=w)
    d.line([(x + 16.6 * u, y + 7.4 * u), (x + 7.4 * u, y + 16.6 * u)], fill=col, width=w)


def _magnifier(d, x, y, s, col):
    u = s / 24
    w = max(1, int(2.0 * u))
    cx, cy, r = x + 9.5 * u, y + 9.5 * u, 5.5 * u
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=col, width=w)
    d.line([(x + 13.4 * u, y + 13.4 * u), (x + 20 * u, y + 20 * u)], fill=col, width=int(2.2 * u))


def _north_west(d, x, y, s, col):
    """Material 'north_west': M5 15h2V8.41L18.59 20 20 18.59 8.41 7H15V5H5v10z"""
    u = s / 24
    pts = [(5, 15), (7, 15), (7, 8.41), (18.59, 20), (20, 18.59), (8.41, 7), (15, 7), (15, 5), (5, 5)]
    d.polygon([(x + px * u, y + py * u) for px, py in pts], fill=col)


def render_google_search(
    query: str,
    suggestions: list[str] | None = None,
    *,
    cursor: bool = True,
    scale: float = 1.0,
    theme: str = "light",
    shadow: bool = True,
    square: bool = False,
    max_suggestions: int | None = None,
) -> Image.Image:
    """
    query        de getypte tekst in de zoekbalk
    suggestions  lijst met suggesties (van de gebruiker); leeg = alleen de zoekbalk
    cursor       False = zonder tekstcursor achter de zoekopdracht
    """
    if theme == "dark":
        theme = "invert"
    c = THEMES[theme]
    k = scale * SS * DP
    s = {key: v * k for key, v in BASE_DP.items()}
    sugs = list(suggestions or [])[: max_suggestions or None]

    t_reg = _IGType(_font_regular(s["text"]), s["text"])
    t_bold = _IGType(_font_bold(s["text"]), s["text"])

    rows = []
    for sug in sugs:
        lines = _wrap_segments(_segments(sug.strip(), query), t_reg, t_bold, s["sug_w"])
        h = max(s["row"], len(lines) * s["line"] + 2 * s["row_pad"])
        rows.append((lines, h))

    W = s["width"]
    if rows:
        H = s["list_y"] + sum(h for _, h in rows) + s["pad_bottom"]
    else:
        H = s["box_y"] * 2 + s["box_h"]

    canvas, m = _card(int(W), int(H), 0 if square else int(s["radius"]), scale * SS, c["page"], shadow)
    d = ImageDraw.Draw(canvas)
    ox, oy = m, m

    # zoekbalk: zachte schaduw (0 2px 8px), rand van 1 css-px, volledig rond
    bx0, by0 = ox + s["box_x"], oy + s["box_y"]
    bx1, by1 = ox + W - s["box_x"], by0 + s["box_h"]
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((bx0, by0 + 2 * k, bx1, by1 + 2 * k), radius=s["box_r"], fill=c["shadow"])
    sh = sh.filter(ImageFilter.GaussianBlur(4 * k))
    canvas.alpha_composite(sh)
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((bx0, by0, bx1, by1), radius=s["box_r"], fill=c["border"])
    bw = s["border"]
    d.rounded_rectangle((bx0 + bw, by0 + bw, bx1 - bw, by1 - bw), radius=s["box_r"] - bw, fill=c["box"])

    cy = by0 + s["box_h"] / 2
    _plus(d, ox + s["plus_x"], cy - s["icon"] / 2, s["icon"], c["plus"])
    _clear(d, ox + W - s["clear_right"], cy - s["icon"] / 2, s["icon"], c["clear"])

    # getypte tekst (regelbox 24 hoog, midden van de balk), afkappen als hij te lang is
    tx = ox + s["text_x"]
    max_tw = W - s["clear_right"] - 12 * k - s["text_x"]  # tekstvak 256 breed (55 → 311)
    q = query
    while q and t_reg.width(q) > max_tw:
        q = q[1:]  # zoals een invoerveld: het begin schuift weg, het eind (met cursor) blijft zichtbaar
    asc, desc = t_reg.font.getmetrics()
    base = cy - (asc + desc) / 2 + asc
    t_reg.draw(canvas, tx, base, q, c["text"])
    if cursor:
        cx = tx + t_reg.width(q) + 0.5 * k
        d.rectangle((cx, cy - s["caret_h"] / 2, cx + s["caret_w"], cy + s["caret_h"] / 2), fill=c["text"])

    # suggesties
    y = oy + s["list_y"]
    for lines, h in rows:
        rcy = y + h / 2
        _magnifier(d, ox + s["mag_x"], rcy - s["icon"] / 2, s["icon"], c["mag"])
        _north_west(d, ox + s["arrow_x"], rcy - s["icon"] / 2, s["icon"], c["arrow"])
        top = y + (h - len(lines) * s["line"]) / 2
        for n, line in enumerate(lines):
            lb = top + n * s["line"] + (s["line"] - (asc + desc)) / 2 + asc
            x = ox + s["sug_x"]
            for text, bold in line:
                ts = t_bold if bold else t_reg
                ts.draw(canvas, x, lb, text, c["sug"])
                x += ts.width(text)
        y += h

    return canvas.resize((max(1, canvas.width // SS), max(1, canvas.height // SS)), Image.BOX)


def _blink_on_video(png_on: Path, png_off: Path, video: Path, out: Path, start, end, position: str) -> None:
    """Zoekbalk over de video met knipperende cursor (530 ms aan / 530 ms uit, zoals Chrome)."""
    x, y = POSITIONS.get(position, POSITIONS["top"])
    a, b = start or 0, end if end is not None else 1e9
    on = f"between(t,{a},{b})*lt(mod(t-{a},1.06),0.53)"
    off = f"between(t,{a},{b})*gte(mod(t-{a},1.06),0.53)"
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", str(png_on), "-i", str(png_off),
        "-filter_complex", f"[0:v][1:v]overlay={x}:{y}:enable='{on}'[a];[a][2:v]overlay={x}:{y}:enable='{off}'[v]",
        "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-crf", "18", "-preset", "medium",
        "-c:a", "copy", "-movflags", "+faststart", str(out),
    ], check=True)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Google-zoekbalk met suggesties renderen (PNG of over video).")
    p.add_argument("-q", "--query")
    p.add_argument("-s", "--suggestions", nargs="*", default=[], help="suggesties; vet deel eventueel tussen ** **")
    p.add_argument("-o", "--out")
    p.add_argument("--max-suggestions", type=int)
    p.add_argument("--no-cursor", action="store_true", help="zonder tekstcursor")
    p.add_argument("--blink", action="store_true", help="met --video: cursor knippert")
    p.add_argument("--invert", action="store_true", help="donker thema")
    p.add_argument("--no-shadow", action="store_true")
    p.add_argument("--square", action="store_true", help="vierkante hoeken, zoals een screenshot")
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
        if args.query is None or not args.out:
            p.error("--query en --out zijn verplicht (of gebruik --batch)")
        jobs = [{"query": args.query, "suggestions": args.suggestions, "out": args.out,
                 "video": args.video, "start": args.start, "end": args.end}]
    for job in jobs:
        g = lambda key, d=None: job.get(key, getattr(args, key, d))  # noqa: E731
        video = Path(job["video"]) if job.get("video") else None
        scale = job.get("scale") or args.scale or (_video_width(video) / 1080 * 0.92 if video else 1.0)
        kw = dict(scale=scale, theme=job.get("theme", "invert" if args.invert else "light"),
                  shadow=not g("no_shadow"), square=g("square"), max_suggestions=g("max_suggestions"))
        cursor = not g("no_cursor")
        img = render_google_search(job["query"], job.get("suggestions") or [], cursor=cursor, **kw)
        out = Path(job["out"])
        if video:
            png = out.with_suffix(".search.png")
            img.save(png)
            if g("blink") and cursor:
                png_off = out.with_suffix(".search-nocursor.png")
                render_google_search(job["query"], job.get("suggestions") or [], cursor=False, **kw).save(png_off)
                _blink_on_video(png, png_off, video, out, job.get("start"), job.get("end"),
                                job.get("position", args.position))
            else:
                overlay_on_video(png, video, out, job.get("start"), job.get("end"), job.get("position", args.position))
            print(f"✓ {out}  (zoekbalk: {png})")
        else:
            img.save(out)
            print(f"✓ {out}  ({img.width}×{img.height})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

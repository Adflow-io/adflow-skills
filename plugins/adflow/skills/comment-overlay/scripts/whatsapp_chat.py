#!/usr/bin/env python3
"""
WhatsApp-chat (iOS) — herbruikbaar component: een heel gesprek als transparante PNG of over een video.

Groene uitgaande bubbels, witte inkomende, tijd + blauwe dubbele vinkjes ín de uitgaande bubbel,
emoji-reacties onder de bubbel. Opeenvolgende berichten van dezelfde kant vormen een groep zoals in
de app: alleen het laatste bericht van de groep heeft een staartje, en binnen de groep staan de
bubbels dichter op elkaar. Alleen emoji (1–3) = grote emoji zonder bubbel.
Optioneel: --header (bovenbalk met naam, avatar, status), --background (effen beige
WhatsApp-achtergrond, zonder doodles), --day (datumpil "Today" bovenaan), --invert (donkere modus).

Dit bestand bevat ook de gedeelde chat-kern (fonts, berichten inlezen, groeperen, bubbelvormen,
avatars, CLI) die imessage_chat.py en instagram_dm.py importeren.

Gebruik als module:
    from whatsapp_chat import render_whatsapp_chat
    render_whatsapp_chat([{"side": "in", "text": "Hoi! Is deze nog leverbaar?", "time": "10:41"},
                          {"side": "out", "text": "Ja hoor 😊", "time": "10:42"}]).save("wa.png")

Gebruik als CLI (elk bericht: -m KANT TEKST [TIJD] [REACTIE ...]; KANT = in of out; TIJD "-" = geen):
    python3 scripts/whatsapp_chat.py -m in "Werkt dit ook bij krullend haar?" 10:41 -m out "Zeker! 😊" 10:42 "❤️" -o wa.png
    python3 scripts/whatsapp_chat.py --chat gesprek.json --header --contact "Sanne de Vries" --status online -o wa.png
    python3 scripts/whatsapp_chat.py --chat gesprek.json --background --day Today --invert -o wa.png
    python3 scripts/whatsapp_chat.py --chat gesprek.json --video in.mp4 -o out.mp4 --start 0 --end 3
    python3 scripts/whatsapp_chat.py --batch chats.json   # lijst van {"messages": [...], "out": ..., ...}

gesprek.json: een lijst berichten, of {"contact": ..., "status": ..., "avatar": ..., "messages": [...]}.
Bericht: {"side": "in"|"out", "text": ..., "time": "10:42", "reactions": ["❤️", "😂"], "status": "read"}
(status alleen bij out: "read" = blauwe vinkjes (standaard), "delivered" = grijze, "sent" = één grijs vinkje).

Maten: uit de iOS-metrics van WhatsApp (pt × 3 = px op een 1080 px breed iPhone-screenshot, 360 pt breed;
SF Pro 17 pt tekst, 11 pt tijd). NIET live gemeten: WhatsApp bestaat alleen als app (from iOS metrics,
not measured). Kleuren: #D9FDD3 uit, #FFFFFF in, #EFEAE2 achtergrond, #53BDEB gelezen-vinkjes.
Lettertype: SF Pro (/System/Library/Fonts/SFNS.ttf, variabel) zoals op de iPhone; ontbreekt dat bestand
(Linux/Windows), dan Inter (scripts/fonts/Inter.ttf, opsz 14) op een maat die even breed loopt als SF Pro
Text 17 pt (gemeten: Regular 1,00×, Semibold 1,026×), zodat regels op dezelfde plek afbreken.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
from instagram_comment import _IGType, _card  # noqa: E402
from tiktok_comment import (  # noqa: E402  gedeelde helpers
    EMOJI_FONT, EMOJI_NATIVE, POSITIONS, SS, blur_name, resolve_avatar, _runs, _truncate, _video_width, _wrap_words,
    overlay_on_video,
)

# =====================================================================================================
# gedeelde chat-kern (ook gebruikt door imessage_chat.py en instagram_dm.py)
# =====================================================================================================
FONT_DIR = Path(__file__).resolve().parent / "fonts"
SFNS = Path("/System/Library/Fonts/SFNS.ttf")             # SF Pro, variabel (alleen op een Mac)
SFNS_ROUNDED = Path("/System/Library/Fonts/SFNSRounded.ttf")
INTER = FONT_DIR / "Inter.ttf"
PT = 3.0          # 1 pt = 3 px op een 1080 px breed iPhone-screenshot (@3x, 360 pt breed)
SCREEN_PT = 360   # schermbreedte in pt bij schaal 1.0 (= 1080 px)


def sf_font(pt: float, u: float, weight: int = 400, rounded: bool = False) -> ImageFont.FreeTypeFont:
    """SF Pro op `pt` punt (u = px per pt incl. supersampling). Zonder SF Pro: Inter, breedte-gelijk."""
    path = SFNS_ROUNDED if rounded and SFNS_ROUNDED.exists() else SFNS
    if path.exists():
        f = ImageFont.truetype(str(path), pt * u)
        try:
            vals = []
            for ax in f.get_variation_axes():
                n = ax["name"].decode() if isinstance(ax["name"], bytes) else ax["name"]
                vals.append({"Width": 100, "Optical Size": min(max(pt, ax["minimum"]), ax["maximum"]), "GRAD": 400,
                             "Weight": weight}.get(n, ax["default"]))
            f.set_variation_by_axes(vals)
        except Exception:
            pass
        return f
    # fallback: Inter opsz 14 loopt bij Regular even breed als SF Pro Text, bij Semibold 2,6% smaller
    fit = 1.0 + max(0, weight - 400) / 200 * 0.026
    f = ImageFont.truetype(str(INTER), pt * u * fit)
    try:
        f.set_variation_by_axes([14, weight])
    except Exception:
        pass
    return f


def sf_type(pt: float, u: float, weight: int = 400) -> _IGType:
    """Tekst + Apple-emoji op één baseline."""
    return _IGType(sf_font(pt, u, weight), pt * u)


SIDES = {"in": "in", "them": "in", "left": "in", "received": "in", "ontvangen": "in",
         "out": "out", "me": "out", "right": "out", "sent": "out", "ik": "out", "verzonden": "out"}
_TIME_RE = re.compile(r"^\d{1,2}[:.]\d{2}(\s?[AaPp][Mm])?$")


def normalize_messages(messages) -> list[dict]:
    """Maakt van elk bericht een dict met side/text/time/reactions/status (accepteert ook tuples)."""
    out = []
    for m in messages:
        if isinstance(m, (list, tuple)):
            m = {"side": m[0], "text": m[1], "time": m[2] if len(m) > 2 else None,
                 "reactions": list(m[3:]) if len(m) > 3 else []}
        side = SIDES.get(str(m.get("side", "in")).lower())
        if not side:
            raise ValueError(f"onbekende kant '{m.get('side')}': gebruik in of out")
        r = m.get("reactions") or m.get("reaction") or []
        if isinstance(r, str):
            r = [r]
        t = m.get("time")
        out.append({**m, "side": side, "text": str(m.get("text", "")).strip(),
                    "time": None if t in (None, "", "-") else str(t), "reactions": [x for x in r if x]})
    return out


def group_flags(msgs: list[dict], break_on_time: bool = False) -> list[dict]:
    """Zet first/last per bericht: een groep = opeenvolgende berichten van dezelfde kant.
    break_on_time: een gecentreerde tijdregel boven een bericht begint een nieuwe groep (iMessage, Instagram)."""
    n = len(msgs)
    for i, m in enumerate(msgs):
        prev = msgs[i - 1] if i else None
        nxt = msgs[i + 1] if i + 1 < n else None
        m["first"] = prev is None or prev["side"] != m["side"] or (break_on_time and bool(m.get("time")))
        m["last"] = nxt is None or nxt["side"] != m["side"] or (break_on_time and bool(nxt.get("time")))
    return msgs


def is_jumbo(text: str) -> bool:
    """Alleen 1–3 emoji (spaties mogen) = grote emoji zonder bubbel, zoals iOS."""
    runs = [(e, p) for e, p in _runs(text) if e or p.strip()]
    return bool(runs) and all(e for e, _ in runs) and len(runs) <= 3


def rrect(d: ImageDraw.ImageDraw, box, radii, fill=255) -> None:
    """Afgeronde rechthoek met per hoek een eigen straal (lb, rb, ro, lo) op een L-masker."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=fill)
    for (cx, cy, sx, sy), r in zip(((x0, y0, 1, 1), (x1, y0, -1, 1), (x1, y1, -1, -1), (x0, y1, 1, -1)), radii):
        r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
        if r <= 0:
            continue
        xa, xb = sorted((cx, cx + sx * r))
        ya, yb = sorted((cy, cy + sy * r))
        d.rectangle((xa, ya, xb, yb), fill=0)
        ea, eb = sorted((cx, cx + sx * 2 * r))
        fa, fb = sorted((cy, cy + sy * 2 * r))
        d.ellipse((ea, fa, eb, fb), fill=fill)


def _corner_poly(x0, y0, x1, y1, rx, ry, n=24):
    """Rechthoek met alleen linksonder een elliptische hoek (rx × ry)."""
    pts = [(x0, y0), (x1, y0), (x1, y1), (x0 + rx, y1)]
    cx, cy = x0 + rx, y1 - ry
    for i in range(1, n):
        a = math.pi / 2 + i * (math.pi / 2) / n
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    pts.append((x0, y1 - ry))
    return pts


def bubble_mask(bw: float, bh: float, radii, tail: str | None, tail_spec: dict | None, u: float) -> tuple[Image.Image, int]:
    """Masker van één bubbel; tail = "left"/"right"/None. Geeft (masker, linker-opvulling) terug.
    Het staartje is de bekende iOS-vorm: een blok met een ronde hoek, waar een tweede blok met een
    kleinere ronde hoek weer uit wordt weggesneden (de holle kromming)."""
    pad = int((tail_spec["out"] + 2) * u) if tail and tail_spec else 0
    W, H = int(bw) + 2 * pad + 2, int(bh) + 2
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    rrect(d, (pad, 0, pad + bw, bh), radii)
    if tail and tail_spec:
        t = {k: v * u for k, v in tail_spec.items()}
        B = bh
        before = _corner_poly(t["out"] - t["w"], B - t["h"], t["out"], B, t["rx"], t["ry"])
        after = _corner_poly(t["a_out"] - t["a_w"], B - t["h"] - 2 * u, t["a_out"], B + 2 * u, t["ar"], t["ar"])
        if tail == "right":
            edge = pad + bw
            tf = lambda pts: [(edge + x, y) for x, y in pts]  # noqa: E731
        else:
            edge = pad
            tf = lambda pts: [(edge - x, y) for x, y in pts]  # noqa: E731
        d.polygon(tf(before), fill=255)
        d.polygon(tf(after), fill=0)
    return m, pad


def paste_bubble(layer: Image.Image, x: float, y: float, mask: Image.Image, pad: int, fill) -> None:
    """Bubbel op de laag zetten; fill = kleur of een RGBA-beeld zo groot als de laag (verloop)."""
    X, Y = int(round(x)) - pad, int(round(y))
    if isinstance(fill, Image.Image):
        src = fill.crop((X, Y, X + mask.width, Y + mask.height))
    else:
        src = Image.new("RGBA", mask.size, fill)
    tmp = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    tmp.paste(src, (X, Y), mask)
    layer.alpha_composite(tmp)


def soft_shadow(layer: Image.Image, u: float, alpha: float, blur_pt: float, dy_pt: float) -> Image.Image:
    """Zachte schaduw onder alles wat op de laag staat (voor gebruik zonder achtergrond, over video)."""
    a = layer.getchannel("A").point(lambda p: int(p * alpha))
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    sh.putalpha(a)
    sh = sh.filter(ImageFilter.GaussianBlur(blur_pt * u))
    out = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    out.alpha_composite(sh, (0, int(dy_pt * u)))
    return out


def chat_avatar(source, name: str, size: int, style: str, bg=(199, 199, 204, 255), fg=(255, 255, 255, 255),
                u: float = 3.0) -> Image.Image:
    """Ronde avatar: foto (pad of naam uit avatars/), anders het standaard-icoon van de app.
    style "initials" = iOS-contact (grijs verloop met initialen), "silhouette" = grijs poppetje."""
    source = resolve_avatar(source)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    if source:
        img = ImageOps.fit(Image.open(source).convert("RGBA"), (size, size), Image.LANCZOS)
    elif style == "initials":
        img = Image.new("RGBA", (size, size))
        top, bot = (166, 171, 184), (133, 137, 148)
        grad = Image.linear_gradient("L").resize((size, size))
        img = Image.composite(Image.new("RGBA", (size, size), bot + (255,)), Image.new("RGBA", (size, size), top + (255,)), grad)
        parts = [p for p in re.split(r"\s+", name.strip()) if p]
        ini = ((parts[0][:1] + (parts[-1][:1] if len(parts) > 1 else "")) if parts else "?").upper()
        f = sf_font(size / u * 0.42, u, 600, rounded=True)
        ImageDraw.Draw(img).text((size / 2, size / 2), ini, font=f, fill=(255, 255, 255, 255), anchor="mm")
    else:
        img = Image.new("RGBA", (size, size), bg)
        d = ImageDraw.Draw(img)
        q = size / 56
        d.ellipse(((28 - 10.5) * q, (22 - 10.5) * q, (28 + 10.5) * q, (22 + 10.5) * q), fill=fg)
        d.ellipse(((28 - 21) * q, 37 * q, (28 + 21) * q, 82 * q), fill=fg)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    return out


# ---------- iconen (vectoren in een 24-raster) ----------
def icon_chevron(d, x, cy, h, col, w):
    """Terug-pijl '<' met de punt op x."""
    d.line([(x + h * 0.5, cy - h / 2), (x, cy), (x + h * 0.5, cy + h / 2)], fill=col, width=w, joint="curve")
    for px, py in ((x + h * 0.5, cy - h / 2), (x, cy), (x + h * 0.5, cy + h / 2)):
        d.ellipse((px - w / 2, py - w / 2, px + w / 2, py + w / 2), fill=col)


def icon_video(d, x, y, s, col, w, filled=False):
    q = s / 24
    box = (x + 1 * q, y + 5.5 * q, x + 15.5 * q, y + 18.5 * q)
    tri = [(x + 16.5 * q, y + 10 * q), (x + 23 * q, y + 6.5 * q), (x + 23 * q, y + 17.5 * q), (x + 16.5 * q, y + 14 * q)]
    if filled:
        d.rounded_rectangle(box, radius=3.5 * q, fill=col)
        d.polygon(tri, fill=col)
    else:
        d.rounded_rectangle(box, radius=3.5 * q, outline=col, width=w)
        d.line(tri + [tri[0]], fill=col, width=w, joint="curve")


def icon_phone(d, x, y, s, col, w):
    """Telefoonhoorn (outline), naar het Material 'call'-pad."""
    q = s / 24
    pts = [(6.62, 10.79), (8.3, 13.7), (10.4, 15.9), (13.21, 17.38), (15.41, 15.18), (16.43, 14.94),
           (20, 15.51), (21, 16.5), (21, 20), (20, 21)]
    for i in range(1, 12):  # boog van (20,21) naar (3,4) rond (20,4)
        a = math.pi / 2 + i * (math.pi / 2) / 12
        pts.append((20 + 17 * math.cos(a), 4 + 17 * math.sin(a)))
    pts += [(3, 4), (4, 3), (7.5, 3), (8.5, 4), (9.07, 7.57), (8.82, 8.59), (6.62, 10.79)]
    d.line([(x + px * q, y + py * q) for px, py in pts], fill=col, width=w, joint="curve")


# ---------- gedeelde CLI ----------
def add_chat_args(p: argparse.ArgumentParser, langs) -> None:
    p.add_argument("-m", "--msg", nargs="+", action="append", metavar="ARG",
                   help='bericht: KANT TEKST [TIJD] [REACTIE ...]; KANT = in/out; TIJD "-" = geen. Herhaalbaar')
    p.add_argument("--chat", help="JSON met berichten (lijst, of object met contact/status/avatar/messages)")
    p.add_argument("-o", "--out")
    p.add_argument("--header", action="store_true", help="bovenbalk met naam, avatar en status tonen")
    p.add_argument("--contact", default="Contact", help="naam in de bovenbalk")
    p.add_argument("--status", help="regel onder de naam in de bovenbalk")
    p.add_argument("-a", "--avatar", help="foto of naam uit avatars/ (bovenbalk en inkomende berichten)")
    p.add_argument("--background", action="store_true", help="effen app-achtergrond achter de bubbels")
    p.add_argument("--lang", choices=list(langs), default="en", help="taal van vaste UI-teksten")
    p.add_argument("--invert", action="store_true", help="donkere modus")
    p.add_argument("--no-shadow", action="store_true")
    p.add_argument("--square", action="store_true", help="vierkante hoeken van het paneel, zoals een screenshot")
    p.add_argument("--blur-name", nargs="?", const="all", choices=["all", "last"],
                   help="naam in de bovenbalk vervagen: zonder waarde de hele naam, 'last' = alleen de achternaam")
    p.add_argument("--scale", type=float, help="standaard: videobreedte/1080 × 0.92, of 1.0 zonder video")
    p.add_argument("--width", type=int, help="breedte in px op schaal 1.0 (standaard 1080 = iPhone-scherm)")
    p.add_argument("--max-lines", type=int, help="berichten afkappen met … na zoveel regels")
    p.add_argument("--video")
    p.add_argument("--start", type=float)
    p.add_argument("--end", type=float)
    p.add_argument("--position", choices=list(POSITIONS), default="top")
    p.add_argument("--batch", help="JSON-bestand met een lijst gesprekken")


def run_chat_cli(p: argparse.ArgumentParser, args, render, extra) -> int:
    """Gedeelde main: jobs opbouwen (CLI, --chat of --batch), renderen, opslaan of over video leggen.
    extra(job, args) -> dict met de app-specifieke opties."""
    if args.batch:
        jobs = json.loads(Path(args.batch).read_text())
    else:
        if not ((args.msg or args.chat) and args.out):
            p.error("geef berichten met -m of --chat, en --out (of gebruik --batch)")
        jobs = [{"out": args.out, "video": args.video, "start": args.start, "end": args.end}]
    for job in jobs:
        chat = job.get("chat") or (None if args.batch else args.chat)
        meta = {}
        if job.get("messages") is not None:
            msgs = job["messages"]
        elif chat:
            data = json.loads(Path(chat).read_text())
            meta = data if isinstance(data, dict) else {}
            msgs = data.get("messages", []) if isinstance(data, dict) else data
        else:
            msgs = []
            for m in args.msg or []:
                if len(m) < 2:
                    p.error("-m heeft minstens KANT en TEKST nodig")
                msgs.append(tuple(m))
        get = lambda key, default=None: job.get(key, meta.get(key, default))  # noqa: E731
        video = Path(job["video"]) if job.get("video") else None
        scale = job.get("scale") or args.scale or (_video_width(video) / 1080 * 0.92 if video else 1.0)
        img = render(
            msgs, contact=get("contact", args.contact), status=get("status", args.status),
            avatar=get("avatar", args.avatar), header=get("header", args.header),
            background=get("background", args.background), lang=get("lang", args.lang), scale=scale,
            theme=get("theme", "invert" if args.invert else "light"), width=get("width", args.width),
            shadow=not get("no_shadow", args.no_shadow), square=get("square", args.square),
            blur=get("blur_name", args.blur_name), max_lines=get("max_lines", args.max_lines),
            **extra(get, args),
        )
        out = Path(job["out"])
        if video:
            png = out.with_suffix(".chat.png")
            img.save(png)
            overlay_on_video(png, video, out, job.get("start"), job.get("end"), job.get("position", args.position))
            print(f"✓ {out}  (chat: {png})")
        else:
            img.save(out)
            print(f"✓ {out}  ({img.width}×{img.height})")
    return 0


def finish(canvas: Image.Image) -> Image.Image:
    # BOX: geen overshoot, zodat de vlakke kleuren exact blijven
    return canvas.resize((max(1, canvas.width // SS), max(1, canvas.height // SS)), Image.BOX)


# =====================================================================================================
# WhatsApp
# =====================================================================================================
THEMES = {
    "light": {"bg": (239, 234, 226, 255), "out": (217, 253, 211, 255), "in": (255, 255, 255, 255),
              "text": (17, 27, 33, 255), "time": (102, 119, 129, 255), "time_out": (102, 119, 129, 255),
              "tick": (102, 119, 129, 255), "read": (83, 189, 235, 255),
              "bar": (246, 246, 246, 255), "bar_rule": (214, 214, 214, 255), "name": (0, 0, 0, 255),
              "status": (134, 150, 160, 255), "icon": (0, 0, 0, 255), "day": (255, 255, 255, 255),
              "day_text": (84, 101, 111, 255), "av_bg": (223, 229, 231, 255), "av_fg": (255, 255, 255, 255)},
    "invert": {"bg": (11, 20, 26, 255), "out": (0, 92, 75, 255), "in": (32, 44, 51, 255),
               "text": (233, 237, 239, 255), "time": (134, 150, 160, 255), "time_out": (174, 205, 198, 255),
               "tick": (174, 205, 198, 255), "read": (83, 189, 235, 255),
               "bar": (31, 44, 52, 255), "bar_rule": (42, 57, 66, 255), "name": (233, 237, 239, 255),
               "status": (134, 150, 160, 255), "icon": (233, 237, 239, 255), "day": (24, 34, 41, 255),
               "day_text": (134, 150, 160, 255), "av_bg": (106, 123, 133, 255), "av_fg": (207, 212, 214, 255)},
}

LABELS = {"en": {"online": "online"}, "nl": {"online": "online"}, "de": {"online": "online"}, "fr": {"online": "en ligne"}}

# maten in pt (iOS-metrics, niet live gemeten); × 3 = px op schaal 1.0
BASE_PT = {
    "edge": 14,          # schermrand -> bubbel (zonder staartje)
    "max_frac": 0.80,    # maximale bubbelbreedte als deel van het scherm
    "pad_l": 8, "pad_r": 8, "pad_t": 6, "pad_b": 7.5,
    "text": 17, "line": 22, "asc": 16.5,       # baseline eerste regel = bovenkant + pad_t + asc
    "time": 11, "time_gap": 8, "time_base": 6,  # tijd-baseline = onderkant bubbel - time_base
    "tick_w": 16, "tick_h": 11, "tick_gap": 3, "time_row": 14,
    "radius": 8.5, "group_gap": 2, "gap": 8, "top": 10, "bottom": 12,
    "header": 58, "avatar": 38,
    "react_h": 24, "react_pad": 6, "react_emoji": 15, "react_up": 5, "react_x": 9,
    "jumbo": 50,
    "day_h": 22, "day_pad": 9, "day_text": 12.5, "day_gap": 10,
}
TAIL_PT = {"w": 17, "h": 18, "out": 6.5, "rx": 14, "ry": 13, "a_w": 22, "a_out": 22, "ar": 10}


def _ticks(d, x, y, w, h, col, lw, status: str) -> None:
    """Vinkjes in een vak van w×h (status read/delivered = dubbel, sent = enkel)."""
    q = w / 16
    if status == "sent":
        d.line([(x + 3 * q, y + 6 * q), (x + 6.2 * q, y + 9.3 * q), (x + 12.5 * q, y + 1.6 * q)], fill=col, width=lw, joint="curve")
        return
    d.line([(x + 0.8 * q, y + 6 * q), (x + 4 * q, y + 9.3 * q), (x + 10.3 * q, y + 1.6 * q)], fill=col, width=lw, joint="curve")
    d.line([(x + 7.2 * q, y + 8.2 * q), (x + 8.3 * q, y + 9.3 * q), (x + 14.8 * q, y + 1.6 * q)], fill=col, width=lw, joint="curve")


def render_whatsapp_chat(
    messages,
    *,
    contact: str = "Contact",
    status: str | None = None,
    avatar: str | Path | None = None,
    header: bool = False,
    background: bool = False,
    day: str | None = None,
    ticks: str = "read",
    lang: str = "en",
    scale: float = 1.0,
    theme: str = "light",
    width: int | None = None,
    shadow: bool = True,
    square: bool = False,
    blur: bool | str = False,
    max_lines: int | None = None,
) -> Image.Image:
    """
    messages    lijst van dicts {"side","text","time","reactions","status"} of tuples (side, text, time, *reacties)
    header      bovenbalk met avatar, contact en status
    background  effen beige achtergrond (zonder: transparant, met zachte schaduw onder de bubbels)
    day         datumpil bovenaan, bv. "Today" / "Vandaag"
    ticks       standaard-vinkjes voor uitgaande berichten: read / delivered / sent
    """
    if theme == "dark":
        theme = "invert"
    c = THEMES[theme]
    u = scale * SS * PT
    s = {k: v * u for k, v in BASE_PT.items() if k != "max_frac"}
    W = (width * scale * SS) if width else SCREEN_PT * u
    msgs = group_flags(normalize_messages(messages))

    f_text = sf_type(BASE_PT["text"], u)
    f_jumbo = _IGType(f_text.font, s["jumbo"] / 0.95)
    f_time = sf_font(BASE_PT["time"], u)
    f_react = sf_type(BASE_PT["react_emoji"], u)
    f_count = sf_font(12, u)
    max_text = W * BASE_PT["max_frac"] - s["pad_l"] - s["pad_r"]

    # ---------- opmaak per bericht ----------
    y = s["top"]
    if day:
        y_day = y
        y += s["day_h"] + s["day_gap"]
    for i, m in enumerate(msgs):
        m["status"] = m.get("status") or ticks
        if not m["first"]:
            y += s["group_gap"] - s["gap"]
        if i:
            y += s["gap"]
        tw = f_time.getlength(m["time"]) if m["time"] else 0
        tb = tw + ((s["tick_gap"] if tw else 0) + s["tick_w"] if m["side"] == "out" else 0)
        m["tb"] = tb
        if is_jumbo(m["text"]):
            m["jumbo"] = True
            m["w"] = f_jumbo.width(m["text"])
            m["h"] = s["jumbo"] * 1.08 + (s["day_h"] * 0.85 + 2 * u if tb else 0)
        else:
            m["jumbo"] = False
            lines = _truncate(_wrap_words(m["text"], f_text, max_text), f_text, max_text, max_lines)
            m["lines"] = lines
            widths = [f_text.width(l) for l in lines]
            inner = max(widths)
            h = s["pad_t"] + len(lines) * s["line"] + s["pad_b"]
            if tb:
                if widths[-1] + s["time_gap"] + tb <= max_text:
                    inner = max(inner, widths[-1] + s["time_gap"] + tb)
                else:
                    inner = max(inner, tb)
                    h += s["time_row"]
            m["w"] = inner + s["pad_l"] + s["pad_r"]
            m["h"] = h
        m["y"] = y
        y += m["h"]
        if m["reactions"]:
            y += s["react_h"] - s["react_up"]
    content_h = y + s["bottom"]
    head_h = s["header"] if header else 0
    H = head_h + content_h

    # ---------- doek ----------
    panel = background or header
    if panel:
        canvas, mg = _card(int(W), int(H), 0 if square else int(10 * u), scale * SS,
                           c["bg"] if background else (0, 0, 0, 0), shadow)
        if not background:  # alleen een bovenbalk: kaart-schaduw zou onder de transparante chat doorlopen
            canvas, mg = Image.new("RGBA", (int(W) + 2 * SS, int(H) + 2 * SS), (0, 0, 0, 0)), SS
    else:
        mg = int(14 * u) if shadow else SS
        canvas = Image.new("RGBA", (int(W) + 2 * mg, int(H) + 2 * mg), (0, 0, 0, 0))
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    ox, oy = mg, mg + head_h

    if day:
        f_day = sf_font(BASE_PT["day_text"], u, 500)
        tw = f_day.getlength(day)
        pw = tw + 2 * s["day_pad"]
        x0 = ox + (W - pw) / 2
        d.rounded_rectangle((x0, oy + y_day, x0 + pw, oy + y_day + s["day_h"]), radius=7 * u, fill=c["day"])
        d.text((x0 + pw / 2, oy + y_day + s["day_h"] / 2), day, font=f_day, fill=c["day_text"], anchor="mm")

    lw = max(1, int(1.35 * u))
    for m in msgs:
        out = m["side"] == "out"
        bw, bh = m["w"], m["h"]
        bx = ox + (W - s["edge"] - bw if out else s["edge"])
        by = oy + m["y"]
        fill = c["out"] if out else c["in"]
        tcol = c["time_out"] if out else c["time"]
        if m["jumbo"]:
            ex = bx + (bw - m["w"]) if out else bx
            f_jumbo.draw(layer, ex - f_jumbo.lead, by + s["jumbo"] * 0.86, m["text"], c["text"])
            if m["tb"]:  # tijdpil onder de emoji, zoals de app
                ph = s["day_h"] * 0.85
                pw = m["tb"] + 2 * 6 * u
                px = (bx + bw - pw) if out else bx
                py = by + s["jumbo"] * 1.08 + 2 * u
                d.rounded_rectangle((px, py, px + pw, py + ph), radius=ph / 2, fill=fill)
                base = py + ph / 2 + 3.8 * u
                _draw_time(d, px + 6 * u, base, m, f_time, tcol, c, u, lw, out)
        else:
            tail = ("right" if out else "left") if m["last"] else None
            mask, pad = bubble_mask(bw, bh, [s["radius"]] * 4, tail, TAIL_PT, u)
            paste_bubble(layer, bx, by, mask, pad, fill)
            d = ImageDraw.Draw(layer)
            tx = bx + s["pad_l"]
            for n, line in enumerate(m["lines"]):
                f_text.draw(layer, tx, by + s["pad_t"] + s["asc"] + n * s["line"], line, c["text"])
            if m["tb"]:
                _draw_time(d, bx + bw - s["pad_r"] - m["tb"], by + bh - s["time_base"], m, f_time, tcol, c, u, lw, out)
        if m["reactions"]:
            _reaction(layer, m, bx, by + m["h"], bw, out, s, c, f_react, f_count, u, background)
            d = ImageDraw.Draw(layer)

    # ---------- samenstellen ----------
    if shadow:
        if not background:
            canvas.alpha_composite(soft_shadow(layer, u, 0.28, 4, 1.5))
        else:  # WhatsApp: heel lichte schaduw onder elke bubbel
            canvas.alpha_composite(soft_shadow(layer, u, 0.10, 0.4, 0.6))
    canvas.alpha_composite(layer)
    if header:
        _header(canvas, mg, mg, W, s, c, contact, status, avatar, blur, u, square)
    return finish(canvas)


def _draw_time(d, x, base, m, f_time, tcol, c, u, lw, out) -> None:
    if m["time"]:
        d.text((x, base), m["time"], font=f_time, fill=tcol, anchor="ls")
        x += f_time.getlength(m["time"]) + BASE_PT["tick_gap"] * u
    if out:
        st = m.get("status", "read")
        col = c["read"] if st == "read" else c["tick"]
        tw, th = BASE_PT["tick_w"] * u, BASE_PT["tick_h"] * u
        _ticks(d, x, base - th * 0.86, tw, th, col, lw, st)


def _reaction(layer, m, bx, bottom, bw, out, s, c, f_react, f_count, u, ring) -> None:
    d = ImageDraw.Draw(layer)
    uniq = list(dict.fromkeys(m["reactions"]))[:3]
    count = len(m["reactions"])
    ew = sum(f_react.width(e) for e in uniq)
    cnt = str(count) if count > 1 else ""
    cw = f_count.getlength(cnt) + 3 * u if cnt else 0
    pw = max(s["react_h"], ew + cw + 2 * s["react_pad"] - (f_react.lead if uniq else 0))
    ph = s["react_h"]
    px = bx + s["react_x"]  # WhatsApp iOS: reactie linksonder, ook bij uitgaand (de tijd staat rechts)
    py = bottom - s["react_up"]
    r = 2 * u
    if ring:
        d.rounded_rectangle((px - r, py - r, px + pw + r, py + ph + r), radius=ph / 2 + r, fill=c["bg"])
    d.rounded_rectangle((px, py, px + pw, py + ph), radius=ph / 2, fill=c["in"])
    x = px + (pw - ew - cw) / 2 - f_react.lead
    base = py + ph / 2 + s["react_emoji"] * 0.33
    for e in uniq:
        f_react.draw(layer, x, base, e, c["text"])
        x += f_react.width(e)
    if cnt:
        d.text((x + 3 * u, base - 0.5 * u), cnt, font=f_count, fill=c["time"], anchor="ls")


def _header(canvas, ox, oy, W, s, c, contact, status, avatar, blur, u, square) -> None:
    hh = s["header"]
    bar = Image.new("RGBA", (int(W), int(hh)), (0, 0, 0, 0))
    m = Image.new("L", bar.size, 0)
    r = 0 if square else 10 * u
    rrect(ImageDraw.Draw(m), (0, 0, W - 1, hh + r), [r, r, 0, 0])
    bar.paste(Image.new("RGBA", bar.size, c["bar"]), (0, 0), m)
    canvas.alpha_composite(bar, (int(ox), int(oy)))
    d = ImageDraw.Draw(canvas)
    d.line([(ox, oy + hh - 0.33 * u), (ox + W, oy + hh - 0.33 * u)], fill=c["bar_rule"], width=max(1, int(0.33 * u)))
    cy = oy + hh / 2
    icon_chevron(d, ox + 10 * u, cy, 19 * u, c["icon"], max(1, int(2.6 * u)))
    av = int(s["avatar"])
    canvas.alpha_composite(chat_avatar(avatar, contact, av, "silhouette", c["av_bg"], c["av_fg"], u),
                           (int(ox + 30 * u), int(cy - av / 2)))
    nx = ox + 30 * u + av + 10 * u
    f_name = sf_type(17, u, 600)
    nb = cy - 1.5 * u if status else cy + 6 * u
    f_name.draw(canvas, nx, nb, contact, c["name"])
    if blur:
        blur_name(canvas, f_name, nx, nb, contact, contact, blur)
    if status:
        ImageDraw.Draw(canvas).text((nx, cy + 14.5 * u), status, font=sf_font(12.5, u), fill=c["status"], anchor="ls")
    d = ImageDraw.Draw(canvas)
    iw = max(1, int(1.7 * u))
    icon_phone(d, ox + W - 38 * u, cy - 11 * u, 22 * u, c["icon"], iw)
    icon_video(d, ox + W - 86 * u, cy - 13 * u, 26 * u, c["icon"], iw)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="WhatsApp-gesprek (iOS) renderen (PNG of over video).")
    add_chat_args(p, LABELS)
    p.add_argument("--day", help='datumpil bovenaan, bv. "Today" of "Vandaag"')
    p.add_argument("--ticks", choices=["read", "delivered", "sent"], default="read",
                   help="vinkjes bij uitgaande berichten (per bericht te overschrijven met status)")
    args = p.parse_args(argv)
    if args.status == "online":
        args.status = LABELS[args.lang]["online"]
    return run_chat_cli(p, args, render_whatsapp_chat,
                        lambda get, a: {"day": get("day", a.day), "ticks": get("ticks", a.ticks)})


if __name__ == "__main__":
    sys.exit(main())

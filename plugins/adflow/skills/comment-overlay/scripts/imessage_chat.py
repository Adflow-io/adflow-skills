#!/usr/bin/env python3
"""
iMessage-chat (iOS) — herbruikbaar component: een heel gesprek als transparante PNG of over een video.

Blauwe uitgaande bubbels met witte tekst, grijze inkomende, het bekende iOS-staartje alleen bij het
laatste bericht van een groep (binnen een groep staan de bubbels dichter op elkaar), "Delivered" of
"Read 10:42" onder het laatste uitgaande bericht, tapbacks (emoji-reacties) als rondje op de bovenhoek.
Een tijd bij een bericht wordt de gecentreerde grijze tijdregel erboven ("Today 10:41"; het eerste
woord vet), zoals in Berichten. Alleen emoji (1–3) = grote emoji zonder bubbel.
Optioneel: --header (bovenbalk met avatar in het midden en naam), --background (wit / zwart),
--invert (donkere modus), --lang (Delivered/Bezorgd/Zugestellt/Distribué).

Gebruik als module:
    from imessage_chat import render_imessage_chat
    render_imessage_chat([("in", "Werkt dit ook bij krullend haar?", "Today 10:41"),
                          ("out", "Zeker! 😊")], receipt="delivered").save("im.png")

Gebruik als CLI (elk bericht: -m KANT TEKST [TIJD] [REACTIE ...]; KANT = in of out; TIJD "-" = geen):
    python3 scripts/imessage_chat.py -m in "Werkt dit ook bij krullend haar?" "Today 10:41" -m out "Zeker! 😊" - "❤️" -o im.png
    python3 scripts/imessage_chat.py --chat gesprek.json --header --contact "Sanne de Vries" --lang nl -o im.png
    python3 scripts/imessage_chat.py --chat gesprek.json --receipt read --read-time 10:44 --invert -o im.png
    python3 scripts/imessage_chat.py --chat gesprek.json --video in.mp4 -o out.mp4 --start 0 --end 3
    python3 scripts/imessage_chat.py --batch chats.json   # lijst van {"messages": [...], "out": ..., ...}

gesprek.json: een lijst berichten, of {"contact": ..., "avatar": ..., "messages": [...]}.
Bericht: {"side": "in"|"out", "text": ..., "time": "Today 10:41", "reactions": ["❤️"]}

Maten: uit de iOS-metrics van Berichten (pt × 3 = px op een 1080 px breed iPhone-screenshot, 360 pt
breed; SF Pro 17 pt tekst, regel 22 pt, bubbelhoek 18 pt, 11 pt "Delivered"). NIET live gemeten:
iMessage bestaat alleen als app (from iOS metrics, not measured). Kleuren: #0B84FE uit, #E9E9EB in.
Lettertype: SF Pro (systeemfont op de Mac); zonder SF Pro: Inter op breedte-gelijke maat, zodat
regels op dezelfde plek afbreken (zie whatsapp_chat.sf_font).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from instagram_comment import _IGType, _card  # noqa: E402
from tiktok_comment import SS, blur_name, _truncate, _wrap_words  # noqa: E402
from whatsapp_chat import (  # noqa: E402  gedeelde chat-kern
    PT, SCREEN_PT, add_chat_args, bubble_mask, chat_avatar, finish, group_flags, icon_chevron, icon_video, is_jumbo,
    normalize_messages, paste_bubble, rrect, run_chat_cli, sf_font, sf_type, soft_shadow,
)

THEMES = {
    "light": {"bg": (255, 255, 255, 255), "out": (11, 132, 254, 255), "in": (233, 233, 235, 255),
              "text_out": (255, 255, 255, 255), "text_in": (0, 0, 0, 255), "meta": (142, 142, 147, 255),
              "bar": (246, 246, 246, 255), "bar_rule": (204, 204, 208, 255), "name": (0, 0, 0, 255),
              "tint": (0, 122, 255, 255), "tap_in": (233, 233, 235, 255)},
    "invert": {"bg": (0, 0, 0, 255), "out": (11, 132, 254, 255), "in": (38, 38, 40, 255),
               "text_out": (255, 255, 255, 255), "text_in": (255, 255, 255, 255), "meta": (142, 142, 147, 255),
               "bar": (22, 22, 24, 255), "bar_rule": (56, 56, 58, 255), "name": (255, 255, 255, 255),
               "tint": (10, 132, 255, 255), "tap_in": (38, 38, 40, 255)},
}

LABELS = {
    "en": {"delivered": "Delivered", "read": "Read"},
    "nl": {"delivered": "Bezorgd", "read": "Gelezen"},
    "de": {"delivered": "Zugestellt", "read": "Gelesen"},
    "fr": {"delivered": "Distribué", "read": "Lu"},
}

# maten in pt (iOS-metrics, niet live gemeten); × 3 = px op schaal 1.0
BASE_PT = {
    "edge": 18,          # schermrand -> bubbel (het staartje steekt hier ~6 pt uit)
    "max_frac": 0.72,    # maximale bubbelbreedte als deel van het scherm
    "pad_x": 12, "pad_t": 7, "pad_b": 7.5,
    "text": 17, "line": 22, "asc": 16.5,
    "radius": 18, "group_gap": 2, "gap": 9, "top": 12, "bottom": 12,
    "stamp": 11, "stamp_above": 12, "stamp_below": 10,   # gecentreerde tijdregel
    "receipt": 11, "receipt_gap": 3, "receipt_h": 14,
    "tap": 30, "tap_emoji": 15, "tap_up": 19, "tap_low": 6,  # tapback-rondje: onderkant 6 pt over de bubbel
    "jumbo": 48,
    "header": 100, "avatar": 50,
}
TAIL_PT = {"w": 20, "h": 25, "out": 6, "rx": 16, "ry": 14, "a_w": 26, "a_out": 26, "ar": 10}


def render_imessage_chat(
    messages,
    *,
    contact: str = "Contact",
    status: str | None = None,
    avatar: str | Path | None = None,
    header: bool = False,
    background: bool = False,
    receipt: str | None = "delivered",
    read_time: str | None = None,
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
    messages    lijst van dicts {"side","text","time","reactions"} of tuples (side, text, time, *reacties)
    receipt     "delivered" (standaard), "read" of None, onder het laatste uitgaande bericht
    read_time   tijd achter "Read", bv. "10:44"
    header      bovenbalk met avatar en naam (status wordt niet getoond: Berichten heeft geen statusregel)
    background  effen wit/zwart achter de bubbels (zonder: transparant, met zachte schaduw)
    """
    if theme == "dark":
        theme = "invert"
    c = THEMES[theme]
    L = LABELS.get(lang, LABELS["en"])
    u = scale * SS * PT
    s = {k: v * u for k, v in BASE_PT.items() if k != "max_frac"}
    W = (width * scale * SS) if width else SCREEN_PT * u
    msgs = group_flags(normalize_messages(messages), break_on_time=True)

    f_text = sf_type(BASE_PT["text"], u)
    f_jumbo = _IGType(f_text.font, s["jumbo"] / 0.95)
    f_stamp_b, f_stamp = sf_font(BASE_PT["stamp"], u, 600), sf_font(BASE_PT["stamp"], u)
    f_rec = sf_font(BASE_PT["receipt"], u, 500)
    f_tap = sf_type(BASE_PT["tap_emoji"], u)
    max_text = W * BASE_PT["max_frac"] - 2 * s["pad_x"]
    last_out = max((i for i, m in enumerate(msgs) if m["side"] == "out"), default=None)

    # ---------- opmaak ----------
    y = s["top"]
    for i, m in enumerate(msgs):
        if m["time"]:
            y += s["stamp_above"] if i else 0
            m["stamp_y"] = y + s["stamp"]
            y += s["stamp"] + s["stamp_below"]
        elif i:
            y += s["group_gap"] if not m["first"] else s["gap"]
        if m["reactions"]:
            y += s["tap_up"]
        if is_jumbo(m["text"]):
            m["jumbo"] = True
            m["w"], m["h"] = f_jumbo.width(m["text"]), s["jumbo"] * 1.12
        else:
            m["jumbo"] = False
            m["lines"] = _truncate(_wrap_words(m["text"], f_text, max_text), f_text, max_text, max_lines)
            m["w"] = max(f_text.width(l) for l in m["lines"]) + 2 * s["pad_x"]
            m["h"] = s["pad_t"] + len(m["lines"]) * s["line"] + s["pad_b"]
            m["w"] = max(m["w"], m["h"])  # korte berichten blijven rond
        m["y"] = y
        y += m["h"]
        if i == last_out and receipt:
            m["receipt_y"] = y + s["receipt_gap"] + s["receipt"]
            y += s["receipt_gap"] + s["receipt_h"]
    content_h = y + s["bottom"]
    head_h = s["header"] if header else 0
    H = head_h + content_h

    # ---------- doek ----------
    if background:
        canvas, mg = _card(int(W), int(H), 0 if square else int(10 * u), scale * SS, c["bg"], shadow)
    else:
        mg = int(14 * u) if shadow else SS
        canvas = Image.new("RGBA", (int(W) + 2 * mg, int(H) + 2 * mg), (0, 0, 0, 0))
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ox, oy = mg, mg + head_h

    for i, m in enumerate(msgs):
        out = m["side"] == "out"
        d = ImageDraw.Draw(layer)
        if m["time"]:
            parts = m["time"].split(" ", 1)
            bold, rest = (parts[0], " " + parts[1]) if len(parts) > 1 else ("", parts[0])
            tw = f_stamp_b.getlength(bold) + f_stamp.getlength(rest)
            x = ox + (W - tw) / 2
            d.text((x, oy + m["stamp_y"]), bold, font=f_stamp_b, fill=c["meta"], anchor="ls")
            d.text((x + f_stamp_b.getlength(bold), oy + m["stamp_y"]), rest, font=f_stamp, fill=c["meta"], anchor="ls")
        bw, bh = m["w"], m["h"]
        bx = ox + (W - s["edge"] - bw if out else s["edge"])
        by = oy + m["y"]
        if m["jumbo"]:
            f_jumbo.draw(layer, bx - f_jumbo.lead, by + s["jumbo"] * 0.92, m["text"], c["text_in"])
        else:
            tail = ("right" if out else "left") if m["last"] else None
            mask, pad = bubble_mask(bw, bh, [s["radius"]] * 4, tail, TAIL_PT, u)
            paste_bubble(layer, bx, by, mask, pad, c["out"] if out else c["in"])
            for n, line in enumerate(m["lines"]):
                f_text.draw(layer, bx + s["pad_x"], by + s["pad_t"] + s["asc"] + n * s["line"], line,
                            c["text_out"] if out else c["text_in"])
        if m["reactions"]:
            _tapbacks(layer, m, bx, by, bw, out, s, c, f_tap, u)
        if m.get("receipt_y"):
            d = ImageDraw.Draw(layer)
            label = L["read"] if receipt == "read" else L["delivered"]
            rb = oy + m["receipt_y"]
            right = ox + W - s["edge"]
            if receipt == "read" and read_time:
                tail_txt = " " + read_time
                tw = f_rec.getlength(label) + f_stamp.getlength(tail_txt)
                d.text((right - tw, rb), label, font=f_rec, fill=c["meta"], anchor="ls")
                d.text((right - f_stamp.getlength(tail_txt), rb), tail_txt, font=f_stamp, fill=c["meta"], anchor="ls")
            else:
                d.text((right, rb), label, font=f_rec, fill=c["meta"], anchor="rs")

    if shadow and not background:
        canvas.alpha_composite(soft_shadow(layer, u, 0.28, 4, 1.5))
    canvas.alpha_composite(layer)
    if header:
        _header(canvas, mg, mg, W, s, c, contact, avatar, blur, u, square, background)
    return finish(canvas)


def _tapbacks(layer, m, bx, by, bw, out, s, c, f_tap, u) -> None:
    """Tapback-rondje(s) op de bovenhoek aan de binnenkant: links boven bij uit, rechts boven bij in.
    Op mijn bericht reageert de ander (grijs); op hun bericht reageer ik (blauw)."""
    d = ImageDraw.Draw(layer)
    D = s["tap"]
    ring = 2 * u
    fill = c["tap_in"] if out else c["out"]
    uniq = list(dict.fromkeys(m["reactions"]))[:3]
    for j, e in enumerate(reversed(uniq)):
        off = j * D * 0.45
        cx = (bx - 1 * u - off) if out else (bx + bw + 1 * u + off)
        cy = by + s["tap_low"] - D / 2
        sx = 1 if out else -1  # staartbolletjes wijzen naar de bubbel
        for (dx, dy, r) in ((D * 0.32, D * 0.36, D * 0.12), (D * 0.50, D * 0.52, D * 0.06)):
            px, py = cx + sx * dx, cy + dy
            d.ellipse((px - r - ring, py - r - ring, px + r + ring, py + r + ring), fill=c["bg"])
            d.ellipse((px - r, py - r, px + r, py + r), fill=fill)
        d.ellipse((cx - D / 2 - ring, cy - D / 2 - ring, cx + D / 2 + ring, cy + D / 2 + ring), fill=c["bg"])
        d.ellipse((cx - D / 2, cy - D / 2, cx + D / 2, cy + D / 2), fill=fill)
        ew = f_tap.width(e)
        f_tap.draw(layer, cx - ew / 2 - f_tap.lead / 2, cy + s["tap_emoji"] * 0.36, e, (0, 0, 0, 255))
        d = ImageDraw.Draw(layer)


def _header(canvas, ox, oy, W, s, c, contact, avatar, blur, u, square, background) -> None:
    hh = s["header"]
    bar = Image.new("RGBA", (int(W), int(hh)), (0, 0, 0, 0))
    mk = Image.new("L", bar.size, 0)
    r = 0 if square else 10 * u
    rrect(ImageDraw.Draw(mk), (0, 0, W - 1, hh + r), [r, r, 0, 0])
    bar.paste(Image.new("RGBA", bar.size, c["bar"]), (0, 0), mk)
    canvas.alpha_composite(bar, (int(ox), int(oy)))
    d = ImageDraw.Draw(canvas)
    d.line([(ox, oy + hh - 0.33 * u), (ox + W, oy + hh - 0.33 * u)], fill=c["bar_rule"], width=max(1, int(0.33 * u)))
    av = int(s["avatar"])
    ay = oy + 12 * u
    canvas.alpha_composite(chat_avatar(avatar, contact, av, "initials", u=u), (int(ox + (W - av) / 2), int(ay)))
    f_name = sf_type(11.5, u)
    nb = ay + av + 18 * u
    nw = f_name.width(contact)
    chev = 7 * u
    nx = ox + (W - nw - chev - 3 * u) / 2
    f_name.draw(canvas, nx, nb, contact, c["name"])
    if blur:
        blur_name(canvas, f_name, nx, nb, contact, contact, blur)
    d = ImageDraw.Draw(canvas)
    # klein '>' achter de naam
    cx, cyy, hh2 = nx + nw + 4 * u, nb - 4 * u, 7 * u
    d.line([(cx, cyy - hh2 / 2), (cx + hh2 * 0.45, cyy), (cx, cyy + hh2 / 2)], fill=c["meta"], width=max(1, int(1.4 * u)))
    cy = ay + av / 2
    icon_chevron(d, ox + 10 * u, cy, 21 * u, c["tint"], max(1, int(2.8 * u)))
    icon_video(d, ox + W - 42 * u, cy - 13 * u, 28 * u, c["tint"], max(1, int(1.8 * u)))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="iMessage-gesprek (iOS) renderen (PNG of over video).")
    add_chat_args(p, LABELS)
    p.add_argument("--receipt", choices=["delivered", "read", "none"], default="delivered",
                   help="regel onder het laatste uitgaande bericht")
    p.add_argument("--read-time", help='tijd achter "Read", bv. 10:44')
    args = p.parse_args(argv)

    def extra(get, a):
        rc = get("receipt", a.receipt)
        return {"receipt": None if rc in (None, "none") else rc, "read_time": get("read_time", a.read_time)}
    return run_chat_cli(p, args, render_imessage_chat, extra)


if __name__ == "__main__":
    sys.exit(main())

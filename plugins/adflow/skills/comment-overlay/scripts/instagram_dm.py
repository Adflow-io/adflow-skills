#!/usr/bin/env python3
"""
Instagram DM (iOS) — herbruikbaar component: een heel gesprek als transparante PNG of over een video.

Uitgaande bubbels met het paars-blauwe verloop (het verloop loopt over het hele scherm, zoals in de
app: bovenaan paarser, onderaan blauwer), grijze inkomende, een kleine avatar naast het laatste
bericht van elke inkomende groep. Geen staartjes: binnen een groep worden de hoeken aan de kant van
de groep kleiner, zoals in de app. Een tijd bij een bericht wordt de gecentreerde grijze tijdregel
erboven. Reacties als pilletje onder de bubbel. Alleen emoji (1–3) = grote emoji zonder bubbel.
--story-reply image.jpg: "Replied to your story"-regel + klein story-thumbnail boven het eerste bericht.
Optioneel: --header (terug-pijl, avatar, naam, statusregel, bel-/video-icoon), --background (wit /
zwart), --seen (onder het laatste uitgaande bericht), --invert (donkere modus), --lang.

Gebruik als module:
    from instagram_dm import render_instagram_dm
    render_instagram_dm([("in", "Werkt dit ook bij krullend haar?"), ("out", "Zeker! 😊")],
                        story_reply="story.jpg").save("dm.png")

Gebruik als CLI (elk bericht: -m KANT TEKST [TIJD] [REACTIE ...]; KANT = in of out; TIJD "-" = geen):
    python3 scripts/instagram_dm.py -m in "Waar is deze jurk van?? 😍" -m out "Van ons! Link staat in bio" - "❤️" -o dm.png
    python3 scripts/instagram_dm.py --chat gesprek.json --story-reply story.jpg --header --contact sanne.devries --status "Active now" -o dm.png
    python3 scripts/instagram_dm.py --chat gesprek.json --seen --invert --lang nl -o dm.png
    python3 scripts/instagram_dm.py --chat gesprek.json --video in.mp4 -o out.mp4 --start 0 --end 3
    python3 scripts/instagram_dm.py --batch chats.json   # lijst van {"messages": [...], "out": ..., ...}

gesprek.json: een lijst berichten, of {"contact": ..., "status": ..., "avatar": ..., "story_reply": ..., "messages": [...]}.

Maten: uit iOS-metrics van de Instagram-app (pt × 3 = px op een 1080 px breed iPhone-screenshot, 360 pt
breed; SF Pro 17 pt tekst, bubbelhoek 20 pt, groepshoek 5 pt, avatar 28 pt). NIET live gemeten:
Instagram DM bestaat alleen in de app / achter een login (from iOS metrics, not measured).
Verloopkleuren en de plek van het verticale streepje naast het story-thumbnail zijn een schatting.
Lettertype: SF Pro (systeemfont op de Mac); zonder SF Pro: Inter op breedte-gelijke maat, zodat
regels op dezelfde plek afbreken (zie whatsapp_chat.sf_font).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
from instagram_comment import _IGType, _card  # noqa: E402
from tiktok_comment import SS, blur_name, _truncate, _wrap_words  # noqa: E402
from whatsapp_chat import (  # noqa: E402  gedeelde chat-kern
    PT, SCREEN_PT, add_chat_args, bubble_mask, chat_avatar, finish, group_flags, icon_chevron, icon_phone, icon_video,
    is_jumbo, normalize_messages, paste_bubble, rrect, run_chat_cli, sf_font, sf_type, soft_shadow,
)

THEMES = {
    "light": {"bg": (255, 255, 255, 255), "in": (239, 239, 239, 255), "text_in": (0, 0, 0, 255),
              "text_out": (255, 255, 255, 255), "meta": (115, 115, 115, 255), "name": (0, 0, 0, 255),
              "icon": (0, 0, 0, 255), "rule": (239, 239, 239, 255), "bar": (219, 219, 219, 255),
              "av_bg": (219, 219, 219, 255), "av_fg": (255, 255, 255, 255)},
    "invert": {"bg": (0, 0, 0, 255), "in": (38, 38, 38, 255), "text_in": (255, 255, 255, 255),
               "text_out": (255, 255, 255, 255), "meta": (168, 168, 168, 255), "name": (255, 255, 255, 255),
               "icon": (255, 255, 255, 255), "rule": (38, 38, 38, 255), "bar": (54, 54, 54, 255),
               "av_bg": (54, 54, 54, 255), "av_fg": (120, 120, 120, 255)},
}
GRAD_TOP = (139, 58, 255)   # paars (bovenaan het scherm)
GRAD_BOT = (55, 120, 246)   # blauw (onderaan)

LABELS = {
    "en": {"seen": "Seen", "story_in": "Replied to your story", "story_out": "You replied to their story",
           "active": "Active now"},
    "nl": {"seen": "Gezien", "story_in": "Heeft gereageerd op je verhaal", "story_out": "Je hebt gereageerd op hun verhaal",
           "active": "Nu actief"},
    "de": {"seen": "Gesehen", "story_in": "Hat auf deine Story geantwortet", "story_out": "Du hast auf die Story geantwortet",
           "active": "Jetzt aktiv"},
    "fr": {"seen": "Vu", "story_in": "A répondu à votre story", "story_out": "Vous avez répondu à sa story",
           "active": "En ligne"},
}

# maten in pt (iOS-metrics, niet live gemeten); × 3 = px op schaal 1.0
BASE_PT = {
    "edge": 12, "avatar": 28, "avatar_gap": 8,
    "max_frac": 0.70,
    "pad_x": 13, "pad_t": 9, "pad_b": 9.5,
    "text": 17, "line": 21.5, "asc": 16,
    "radius": 20, "radius_group": 5, "group_gap": 2, "gap": 10, "top": 12, "bottom": 12,
    "stamp": 12, "stamp_above": 14, "stamp_below": 10,
    "seen": 12, "seen_gap": 4, "seen_h": 15,
    "react_h": 26, "react_pad": 7, "react_emoji": 15, "react_up": 6, "react_x": 8,
    "jumbo": 46,
    "story_label": 12, "story_w": 96, "story_h": 170, "story_r": 12, "story_bar": 3, "story_bar_gap": 6, "story_gap": 4,
    "header": 56, "head_avatar": 32,
}


def render_instagram_dm(
    messages,
    *,
    contact: str = "Contact",
    status: str | None = None,
    avatar: str | Path | None = None,
    header: bool = False,
    background: bool = False,
    story_reply: str | Path | None = None,
    story_label: str | None = None,
    seen: bool = False,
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
    messages     lijst van dicts {"side","text","time","reactions"} of tuples (side, text, time, *reacties)
    story_reply  pad naar een afbeelding: story-thumbnail boven het eerste bericht
    story_label  eigen tekst boven het thumbnail (standaard volgens --lang en de kant van het eerste bericht)
    seen         "Seen" onder het laatste uitgaande bericht
    avatar       foto (pad of naam uit avatars/) voor de bovenbalk en naast inkomende berichten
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
    f_stamp = sf_font(BASE_PT["stamp"], u, 500)
    f_meta = sf_font(BASE_PT["seen"], u)
    f_react = sf_type(BASE_PT["react_emoji"], u)
    f_count = sf_font(12, u)
    max_text = W * BASE_PT["max_frac"] - 2 * s["pad_x"]
    in_x = s["edge"] + s["avatar"] + s["avatar_gap"]
    last_out = max((i for i, m in enumerate(msgs) if m["side"] == "out"), default=None)

    # ---------- opmaak ----------
    y = s["top"]
    story = None
    if story_reply and msgs:
        side = msgs[0]["side"]
        story = {"side": side, "label": story_label or (L["story_out"] if side == "out" else L["story_in"])}
        story["label_y"] = y + s["story_label"]
        y += s["story_label"] + 6 * u
        story["y"] = y
        y += s["story_h"] + s["story_gap"]
    for i, m in enumerate(msgs):
        if m["time"]:
            y += s["stamp_above"] if (i or story) else 0
            m["stamp_y"] = y + s["stamp"]
            y += s["stamp"] + s["stamp_below"]
        elif i:
            y += s["group_gap"] if not m["first"] else s["gap"]
        if is_jumbo(m["text"]):
            m["jumbo"] = True
            m["w"], m["h"] = f_jumbo.width(m["text"]), s["jumbo"] * 1.12
        else:
            m["jumbo"] = False
            m["lines"] = _truncate(_wrap_words(m["text"], f_text, max_text), f_text, max_text, max_lines)
            m["h"] = s["pad_t"] + len(m["lines"]) * s["line"] + s["pad_b"]
            m["w"] = max(max(f_text.width(l) for l in m["lines"]) + 2 * s["pad_x"], m["h"])
        m["y"] = y
        y += m["h"]
        if m["reactions"]:
            y += s["react_h"] - s["react_up"]
        if seen and i == last_out:
            m["seen_y"] = y + s["seen_gap"] + s["seen"]
            y += s["seen_gap"] + s["seen_h"]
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
    # verloop over de hoogte van het (zichtbare) scherm, zoals de app
    grad = Image.linear_gradient("L").resize((layer.width, max(1, int(H))))
    g = Image.composite(Image.new("RGBA", grad.size, GRAD_BOT + (255,)), Image.new("RGBA", grad.size, GRAD_TOP + (255,)), grad)
    gradient = Image.new("RGBA", layer.size, GRAD_TOP + (255,))
    gradient.paste(g, (0, int(mg)))
    gradient.paste(Image.new("RGBA", (layer.width, layer.height - int(mg + H)), GRAD_BOT + (255,)), (0, int(mg + H)))

    d = ImageDraw.Draw(layer)
    if story:
        out = story["side"] == "out"
        sw, sh, bar = s["story_w"], s["story_h"], s["story_bar"]
        if out:
            sx = ox + W - s["edge"] - bar - s["story_bar_gap"] - sw
            bx = sx + sw + s["story_bar_gap"]
            d.text((ox + W - s["edge"], oy + story["label_y"]), story["label"], font=f_meta, fill=c["meta"], anchor="rs")
        else:
            bx = ox + in_x
            sx = bx + bar + s["story_bar_gap"]
            d.text((ox + in_x, oy + story["label_y"]), story["label"], font=f_meta, fill=c["meta"], anchor="ls")
        sy = oy + story["y"]
        d.rounded_rectangle((bx, sy, bx + bar, sy + sh), radius=bar / 2, fill=c["bar"])
        thumb = ImageOps.fit(Image.open(story_reply).convert("RGBA"), (int(sw), int(sh)), Image.LANCZOS)
        mk = Image.new("L", thumb.size, 0)
        ImageDraw.Draw(mk).rounded_rectangle((0, 0, thumb.width - 1, thumb.height - 1), radius=s["story_r"], fill=255)
        layer.paste(thumb, (int(sx), int(sy)), mk)

    for i, m in enumerate(msgs):
        out = m["side"] == "out"
        d = ImageDraw.Draw(layer)
        if m["time"]:
            d.text((ox + W / 2, oy + m["stamp_y"]), m["time"], font=f_stamp, fill=c["meta"], anchor="ms")
        bw, bh = m["w"], m["h"]
        bx = ox + (W - s["edge"] - bw if out else in_x)
        by = oy + m["y"]
        if m["jumbo"]:
            f_jumbo.draw(layer, bx - f_jumbo.lead, by + s["jumbo"] * 0.92, m["text"], c["text_in"])
        else:
            R, r = s["radius"], s["radius_group"]
            top_small, bot_small = not m["first"], not m["last"]
            if out:
                radii = [R, r if top_small else R, r if bot_small else R, R]
            else:
                radii = [r if top_small else R, R, R, r if bot_small else R]
            mask, pad = bubble_mask(bw, bh, radii, None, None, u)
            paste_bubble(layer, bx, by, mask, pad, gradient if out else c["in"])
            for n, line in enumerate(m["lines"]):
                f_text.draw(layer, bx + s["pad_x"], by + s["pad_t"] + s["asc"] + n * s["line"], line,
                            c["text_out"] if out else c["text_in"])
        if not out and m["last"]:
            av = int(s["avatar"])
            layer.alpha_composite(chat_avatar(avatar, contact, av, "silhouette", c["av_bg"], c["av_fg"], u),
                                  (int(ox + s["edge"]), int(by + bh - av)))
        if m["reactions"]:
            _reaction(layer, m, bx, by + bh, bw, out, s, c, f_react, f_count, u)
        if m.get("seen_y"):
            ImageDraw.Draw(layer).text((ox + W - s["edge"], oy + m["seen_y"]), L["seen"], font=f_meta,
                                       fill=c["meta"], anchor="rs")

    if shadow and not background:
        canvas.alpha_composite(soft_shadow(layer, u, 0.28, 4, 1.5))
    canvas.alpha_composite(layer)
    if header:
        _header(canvas, mg, mg, W, s, c, contact, status, avatar, blur, u, square)
    return finish(canvas)


def _reaction(layer, m, bx, bottom, bw, out, s, c, f_react, f_count, u) -> None:
    d = ImageDraw.Draw(layer)
    uniq = list(dict.fromkeys(m["reactions"]))[:3]
    count = len(m["reactions"])
    ew = sum(f_react.width(e) for e in uniq)
    cnt = str(count) if count > 1 else ""
    cw = f_count.getlength(cnt) + 3 * u if cnt else 0
    ph = s["react_h"]
    pw = max(ph, ew + cw + 2 * s["react_pad"] - f_react.lead)
    px = (bx + bw - s["react_x"] - pw) if out else (bx + s["react_x"])
    py = bottom - s["react_up"]
    r = 2.5 * u
    d.rounded_rectangle((px - r, py - r, px + pw + r, py + ph + r), radius=ph / 2 + r, fill=c["bg"])
    d.rounded_rectangle((px, py, px + pw, py + ph), radius=ph / 2, fill=c["in"])
    x = px + (pw - ew - cw) / 2 - f_react.lead
    base = py + ph / 2 + s["react_emoji"] * 0.33
    for e in uniq:
        f_react.draw(layer, x, base, e, c["text_in"])
        x += f_react.width(e)
    if cnt:
        d.text((x + 3 * u, base - 0.5 * u), cnt, font=f_count, fill=c["meta"], anchor="ls")


def _header(canvas, ox, oy, W, s, c, contact, status, avatar, blur, u, square) -> None:
    hh = s["header"]
    bar = Image.new("RGBA", (int(W), int(hh)), (0, 0, 0, 0))
    mk = Image.new("L", bar.size, 0)
    r = 0 if square else 10 * u
    rrect(ImageDraw.Draw(mk), (0, 0, W - 1, hh + r), [r, r, 0, 0])
    bar.paste(Image.new("RGBA", bar.size, c["bg"]), (0, 0), mk)
    canvas.alpha_composite(bar, (int(ox), int(oy)))
    d = ImageDraw.Draw(canvas)
    d.line([(ox, oy + hh - 0.33 * u), (ox + W, oy + hh - 0.33 * u)], fill=c["rule"], width=max(1, int(0.33 * u)))
    cy = oy + hh / 2
    icon_chevron(d, ox + 12 * u, cy, 19 * u, c["icon"], max(1, int(2.4 * u)))
    av = int(s["head_avatar"])
    canvas.alpha_composite(chat_avatar(avatar, contact, av, "silhouette", c["av_bg"], c["av_fg"], u),
                           (int(ox + 36 * u), int(cy - av / 2)))
    nx = ox + 36 * u + av + 10 * u
    f_name = sf_type(16, u, 600)
    nb = cy - 1.5 * u if status else cy + 5.5 * u
    f_name.draw(canvas, nx, nb, contact, c["name"])
    if blur:
        blur_name(canvas, f_name, nx, nb, contact, contact, blur)
    if status:
        ImageDraw.Draw(canvas).text((nx, cy + 13.5 * u), status, font=sf_font(12, u), fill=c["meta"], anchor="ls")
    d = ImageDraw.Draw(canvas)
    iw = max(1, int(1.8 * u))
    icon_phone(d, ox + W - 84 * u, cy - 12 * u, 24 * u, c["icon"], iw)
    icon_video(d, ox + W - 42 * u, cy - 13 * u, 27 * u, c["icon"], iw)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Instagram DM (iOS) renderen (PNG of over video).")
    add_chat_args(p, LABELS)
    p.add_argument("--story-reply", help="afbeelding: story-thumbnail boven het eerste bericht")
    p.add_argument("--story-label", help='eigen tekst boven het thumbnail, bv. "Replied to your story"')
    p.add_argument("--seen", action="store_true", help='"Seen" onder het laatste uitgaande bericht')
    args = p.parse_args(argv)
    if args.status and args.status.lower() in ("active", "active now"):
        args.status = LABELS[args.lang]["active"]
    return run_chat_cli(p, args, render_instagram_dm, lambda get, a: {
        "story_reply": get("story_reply", a.story_reply), "story_label": get("story_label", a.story_label),
        "seen": get("seen", a.seen)})


if __name__ == "__main__":
    sys.exit(main())

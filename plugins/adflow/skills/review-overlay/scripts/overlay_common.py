"""
Gedeelde helpers voor de review-overlays (overgenomen uit comment-overlay, zodat deze skill op zichzelf draait):
emoji-font, tekst + emoji op één baseline, woordafbreking, naam vervagen, avatars, kaart met schaduw, video-overlay.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

EMOJI_CANDIDATES = [
    ("/System/Library/Fonts/Apple Color Emoji.ttc", 160),
    ("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109),
    ("/usr/share/fonts/noto/NotoColorEmoji.ttf", 109),
    ("/usr/share/fonts/google-noto-emoji/NotoColorEmoji.ttf", 109),
    ("/usr/share/fonts/noto-emoji/NotoColorEmoji.ttf", 109),
    ("C:/Windows/Fonts/seguiemj.ttf", 160),
]
EMOJI_FONT, EMOJI_NATIVE = next(((p, n) for p, n in EMOJI_CANDIDATES if Path(p).exists()), EMOJI_CANDIDATES[0])


SS = 3  # supersampling voor strakke randen


def _is_emoji_start(ch: str) -> bool:
    o = ord(ch)
    return (0x1F000 <= o <= 0x1FAFF or 0x2600 <= o <= 0x27BF or 0x2300 <= o <= 0x23FF
            or 0x2B00 <= o <= 0x2BFF or o in (0x00A9, 0x00AE, 0x203C, 0x2049, 0x2122, 0x2139, 0x3030, 0x303D))


def _is_emoji_cont(ch: str) -> bool:
    o = ord(ch)
    return o in (0xFE0F, 0x20E3, 0x200D) or 0x1F3FB <= o <= 0x1F3FF or 0xE0020 <= o <= 0xE007F


def _runs(text: str) -> list[tuple[bool, str]]:
    """Splits tekst in (is_emoji, stuk)-runs."""
    runs: list[tuple[bool, str]] = []
    i = 0
    while i < len(text):
        ch = text[i]
        if _is_emoji_start(ch):
            j = i + 1
            while j < len(text) and (_is_emoji_cont(text[j]) or (text[j - 1] == "‍" and _is_emoji_start(text[j]))):
                j += 1
            runs.append((True, text[i:j]))
            i = j
        else:
            j = i
            while j < len(text) and not _is_emoji_start(text[j]):
                j += 1
            runs.append((False, text[i:j]))
            i = j
    return runs


def blur_name(canvas: Image.Image, tset, x: float, baseline: float, line: str, name: str, part="all") -> None:
    """Vervaagt de naam in een al getekende regel (privacy). part: "all" (hele naam) of "last" (alleen
    de achternaam, alles na de eerste spatie). Een naam zonder spatie (gebruikersnaam) wordt altijd
    helemaal vervaagd. Een regel die alleen uit (een deel van) de naam bestaat, wordt helemaal vervaagd."""
    if not name or not line.strip():
        return
    if part != "last":
        part = "all"
    first, _, last = name.partition(" ")
    target, offset = name, 0
    if last and part == "last":
        target, offset = last, len(first) + 1
    i = line.find(name)
    if i >= 0:
        x1, w = x + tset.width(line[:i + offset]), tset.width(target)
    elif line.strip() in name:
        x1, w = x, tset.width(line)
    else:
        return
    asc, desc = tset.font.getmetrics()
    pad = tset.size * 0.12
    box = (int(x1 - pad), int(baseline - asc * 0.9 - pad), int(x1 + w + pad), int(baseline + desc * 0.6 + pad))
    canvas.paste(canvas.crop(box).filter(ImageFilter.GaussianBlur(tset.size * 0.2)), box)


def _wrap_words(text: str, ts: _Typesetter, max_w: float) -> list[str]:
    lines: list[str] = []
    for paragraph in text.split("\n"):
        words = paragraph.split()
        if not words:
            lines.append("")
            continue
        cur = ""
        for w in words:
            trial = f"{cur} {w}" if cur else w
            if ts.width(trial) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
    # te lange losse woorden hard breken
    out: list[str] = []
    for line in lines:
        while ts.width(line) > max_w and len(line) > 1:
            cut = len(line) - 1
            while cut > 1 and ts.width(line[:cut]) > max_w:
                cut -= 1
            out.append(line[:cut])
            line = line[cut:]
        out.append(line)
    return out


def _truncate(lines: list[str], ts: _Typesetter, max_w: float, max_lines: int | None) -> list[str]:
    if not max_lines or len(lines) <= max_lines:
        return lines
    lines = lines[:max_lines]
    last = lines[-1]
    while last and ts.width(last + "…") > max_w:
        last = last[:-1]
    lines[-1] = last.rstrip() + "…"
    return lines


# ---------- avatar ----------
AVATAR_DIR = Path(__file__).resolve().parent / "avatars"  # AI-gegenereerde profielfoto's (verzonnen mensen)


def resolve_avatar(source) -> Path | None:
    """Pad naar een foto, of een korte naam uit avatars/ (bv. "vrouw-72-bank"). Niets gevonden = None."""
    if not source:
        return None
    p = Path(source)
    if p.exists():
        return p
    for cand in (AVATAR_DIR / source, AVATAR_DIR / f"{source}.jpg"):
        if cand.exists():
            return cand
    print(f"let op: avatar '{source}' niet gevonden, standaard-icoon gebruikt. Keuze: "
          + ", ".join(sorted(f.stem for f in AVATAR_DIR.glob("*.jpg"))), file=sys.stderr)
    return None


POSITIONS = {
    "top": ("(W-w)/2", "H*0.16"),
    "center": ("(W-w)/2", "(H-h)/2"),
    "upper-left": ("W*0.06", "H*0.16"),
}


def overlay_on_video(png: Path, video: Path, out: Path, start: float | None, end: float | None, position: str) -> None:
    x, y = POSITIONS.get(position, POSITIONS["top"])
    enable = ""
    if start is not None or end is not None:
        enable = f":enable='between(t,{start or 0},{end if end is not None else 1e9})'"
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", str(png),
        "-filter_complex", f"[0:v][1:v]overlay={x}:{y}{enable}[v]",
        "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-crf", "18", "-preset", "medium",
        "-c:a", "copy", "-movflags", "+faststart", str(out),
    ], check=True)


def _video_width(video: Path) -> int:
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width",
                        "-of", "csv=p=0", str(video)], capture_output=True, text=True, check=True)
    return int(r.stdout.strip())


SHADOWS = [(2, 4, 0.06), (10, 20, 0.08)]


class _IGType:
    """Tekst + Apple-emoji op dezelfde baseline; emoji op em-maat (niet bijgesneden)."""

    def __init__(self, font: ImageFont.FreeTypeFont, size: float):
        self.font, self.size = font, size
        self.em = size * 0.95        # emoji-hoogte (voorbeeld: 28 px bij tekst 30.3)
        self.drop = size * 0.16      # emoji zakt iets onder de baseline
        self.lead = size * 0.06      # extra ruimte vóór een emoji
        try:
            self.efont = ImageFont.truetype(EMOJI_FONT, EMOJI_NATIVE)
        except OSError:
            self.efont = None

    def width(self, s: str) -> float:
        return sum((self.lead + self.em) if (e and self.efont) else self.font.getlength(p) for e, p in _runs(s))

    def draw(self, canvas: Image.Image, x: float, baseline: float, s: str, fill) -> None:
        d = ImageDraw.Draw(canvas)
        for e, part in _runs(s):
            if e and self.efont:
                n = EMOJI_NATIVE
                im = Image.new("RGBA", (int(n * 1.3), n), (0, 0, 0, 0))
                ImageDraw.Draw(im).text((0, n), part, font=self.efont, embedded_color=True, anchor="ls")
                im = im.crop((0, 0, n, n)).resize((max(1, int(self.em)), max(1, int(self.em))), Image.LANCZOS)
                canvas.alpha_composite(im, (int(x + self.lead), int(baseline + self.drop - self.em)))
                x += self.lead + self.em
            else:
                d.text((x, baseline), part, font=self.font, fill=fill, anchor="ls")
                x += self.font.getlength(part)


def _card(bw: int, bh: int, radius: int, k: float, fill, shadow: bool) -> tuple[Image.Image, int]:
    """Kaart met schaduw; geeft (canvas, marge) terug."""
    margin = int(60 * k) if shadow else SS
    W, H = bw + 2 * margin, bh + 2 * margin
    shape = Image.new("L", (W, H), 0)
    ImageDraw.Draw(shape).rounded_rectangle((margin, margin, margin + bw - 1, margin + bh - 1), radius=radius, fill=255)
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if shadow:
        for blur, oy, alpha in SHADOWS:
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            layer.putalpha(shape.point(lambda p, a=alpha: int(p * a)))
            layer = layer.filter(ImageFilter.GaussianBlur(blur * k))
            shifted = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            shifted.paste(layer, (0, int(oy * k)))
            canvas = Image.alpha_composite(canvas, shifted)
    canvas.paste(Image.new("RGBA", (W, H), fill), (0, 0), shape)
    return canvas, margin

#!/usr/bin/env python3
"""Rough ad edit from footage in Adflow, without downloading the source clips.

Usage:
  python3 -I montage.py <spec.json> frames [step]   # contact sheets from Adflow frame captures (1 frame/sec)
  python3 -I montage.py <spec.json> voice           # only with a voice-over: pauses per take + voice-<V>.m4a to listen to
  python3 -I montage.py <spec.json> storyboard      # 1 still per shot + on-screen text -> storyboard.jpg (get approval first!)
  python3 -I montage.py <spec.json> render [V1 V2]  # render variants straight from the transcode URLs
  python3 -I montage.py <spec.json> music <track>   # put music under every render (fade in/out, loudnorm; ducks under a voice-over)

spec.json:
{
  "name": "brand-concept",             # prefix for the exports
  "out_dir": "/path/to/work/folder",   # exports and storyboard go here; source clips do not
  "clips": {                           # short name -> Adflow quality transcode URL (+ frame key for 'frames')
    "Received": {"url": "https://cdn.adflow.io/public/transcoded/<key>_quality.mp4", "frames": "<key>", "duration": 17.4}
  },
  "hooks": {"V1": ["Received", 0.3, 2.2, "Hook text", "low"]},
  "body":  [["Received", 6.3, 1.4, null], ["Product", 4.0, 2.2, "On-screen text"]]
}
Shot = [clip, start_sec, duration_sec, text|null, pos, zoom] with pos "high" (22%, default) or "low" (60%, below faces).

Optional "text_style" in spec.json:
  "boxed"  (default) dark text on white rounded boxes, Avenir Next.
  "tiktok" white TikTok Sans (bold) with a dark outline, no box, centred like the TikTok/Reels "Classic" text.
           pos: "mid" (45%, default), "upper" (20%), "top" (30%), "low" (66%). "high" counts as "upper".
           Emoji are drawn in colour (Apple Color Emoji on macOS).
Both styles keep text inside the safe zone (see SAFE): lines that reach the lower right are wrapped narrower
(symmetrically, so text always stays centred on the frame); a warning is printed if a card still leaves the zone. Storyboard stills show the zone
as a red outline so product and faces can be checked too.
Optional zoom (6th shot field, e.g. 1.3): zooms in from the top edge, so the subject moves down in the frame. Use it
to make room above a product for text that must stay out of the top safe zone.

Optional voice-over (the speech sets the timing; without "voiceover" nothing below applies):
  "voices": {                          # short name -> one take: URL or local file, audio or video (picture is ignored)
    "HookA": {"url": "https://cdn.../hook-a.mp4", "lines": [[0.4, "First spoken line."]]},
    "Body":  {"url": "/path/body.wav", "start": 0.3, "end": 14.2, "lines": [[0.4, "Line one."], [3.1, "Line two."]]}
  },
  "voiceover": {"V1": ["HookA", "Body"], "V2": ["HookB", "Body"]}
  ["HookA", "Body"]  hook shots run on the first take, body shots on the second.
  ["Full"]           one take under the whole variant, hook and body shots together. Ends the hook on "line 1", then the
                     body shots up to line 1 are left out: a variant can open differently on the shared body take.
  [null, "Body"]     silent hook, the voice starts with the body.
"lines" = [start_sec in the source file, spoken text]. "start"/"end" (source seconds) are optional: by default the silence
before the first and after the last word is trimmed. Put them only in a pause; the script warns if they cut into speech.
With a voice-over a shot's duration is a number of seconds, or "line 2": the shot runs until line 2 is finished (= line 3
starts, or the end of the take). Line numbers count from 1 in each take. A hook may be a list of shots:
  "hooks": {"V1": [["Pour", 0.3, 1.5, "Hook text", "low"], ["Cup", 2.0, "line 1", null]]}
The last shot on a take always runs until the speech ends; a clip that is too short holds its last frame (with a warning).
Optional per take: "pause" (seconds of silence after it, for a line that is only text on screen between hook and body).
Optional subtitles per take: "subs" = [[start_sec, "short text"], ...], one line of about 1 to 5 words each, in source seconds.
Each one stays until the next, and disappears in a pause. White with a dark outline at 72% of the height, over the whole
voice-over. "subtitle_font" in the spec = path to a .ttf (default TikTok Sans). Keep the "low" position free for them.
Optional in the spec: "tail" (picture after the last word, default 0.5 s), "music_lufs" (music under the voice, default -26).
"""
import array, json, math, os, re, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))

W, H = 1080, 1920
FONT_PATH = "/System/Library/Fonts/Avenir Next.ttc"
BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"

def font(size=62):
    try: return ImageFont.truetype(FONT_PATH, size, index=2)  # Avenir Next Demi Bold (macOS); falls back to Arial Bold
    except Exception: return ImageFont.truetype(BOLD, size)

FONT = font()

def wrap(d, text, maxw=860):
    """Fewest lines; with 2 lines, split as evenly as possible (no orphan word)."""
    if d.textlength(text, font=FONT) <= maxw: return [text]
    w = text.split(); best = None
    for i in range(1, len(w)):
        a, b = " ".join(w[:i]), " ".join(w[i:])
        m = max(d.textlength(a, font=FONT), d.textlength(b, font=FONT))
        if m <= maxw and (best is None or m < best[0]): best = (m, [a, b])
    if best: return best[1]
    lines, cur = [], ""
    for x in w:
        t = (cur + " " + x).strip()
        if d.textlength(t, font=FONT) <= maxw: cur = t
        else: lines.append(cur); cur = x
    lines.append(cur)
    # Same number of lines, but balanced: minimise the widest line (no orphan word on the last line).
    k, n = len(lines), len(w)
    width = lambda i, j: d.textlength(" ".join(w[i:j]), font=FONT)
    from functools import lru_cache
    @lru_cache(None)
    def split(i, parts):
        if parts == 1: return (width(i, n), (n,))
        bestc = None
        for j in range(i + 1, n - parts + 2):
            m = max(width(i, j), split(j, parts - 1)[0])
            if bestc is None or m < bestc[0]: bestc = (m, (j,) + split(j, parts - 1)[1])
        return bestc
    for kk in range(2, k + 1):   # fewest lines that fit, then balanced
        m, cuts = split(0, kk)
        if m <= maxw: break
    if m > maxw: return lines
    out, i = [], 0
    for j in cuts: out.append(" ".join(w[i:j])); i = j
    return out

def card(text, path, pos="high"):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    y = int(H * (0.60 if pos == "low" else 0.22)); lh, pad = 84, 26
    lines = wrap(d, text)
    left, right = zone_for(y, y + len(lines) * (lh + 6))
    half = min(W / 2 - left, right + NOTCH_TOLERANCE - W / 2)   # stay centred on the frame
    if 2 * half < 860 + 2 * pad: lines = wrap(d, text, maxw=2 * half - 2 * pad - 10)
    cx = W / 2
    for ln in lines:
        tw = d.textlength(ln, font=FONT); x = cx - tw / 2
        d.rounded_rectangle([x - pad, y - 10, x + tw + pad, y + lh - 4], radius=18, fill=(255, 255, 255, 240))
        d.text((x, y), ln, font=FONT, fill=(20, 20, 20, 255)); y += lh + 6
    img.save(path); check_safe(path, text); return path

TT_FONT_PATH = os.path.join(HERE, "fonts", "TikTokSans.ttf")
EMOJI_PATH = "/System/Library/Fonts/Apple Color Emoji.ttc"
TT_POS = {"mid": 0.45, "upper": 0.20, "high": 0.20, "top": 0.30, "low": 0.66}
# Safe zone for 9:16 (Adflow template, scaled to 1080x1920). Important text and image stay inside:
# x 73-1029 and y 283-1533, except the lower right (y >= 862), where the platform buttons sit: there x stays <= 887.
SAFE = {"left": 73, "right": 1029, "top": 283, "bottom": 1533, "notch_y": 862, "notch_right": 887}
NOTCH_TOLERANCE = 90   # centred text may reach 90 px into the button column, so lines don't get too narrow

def zone_for(y0, y1):
    """Left/right limits for a text block between y0 and y1."""
    right = SAFE["notch_right"] if y1 > SAFE["notch_y"] else SAFE["right"]
    return SAFE["left"], right

def check_safe(path, text):
    a = Image.open(path).split()[3]; box = a.getbbox()
    if not box: return
    x0, y0, x1, y1 = box; px = a.load(); issues = []
    if y0 < SAFE["top"]: issues.append(f"top {y0} < {SAFE['top']}")
    if y1 > SAFE["bottom"]: issues.append(f"bottom {y1} > {SAFE['bottom']}")
    if x0 < SAFE["left"]: issues.append(f"left {x0} < {SAFE['left']}")
    for y in range(y0, y1):
        lim = SAFE["notch_right"] + NOTCH_TOLERANCE if y >= SAFE["notch_y"] else SAFE["right"]
        if any(px[x, y] for x in range(lim + 1, x1)): issues.append(f"right edge past {lim} at y {y}"); break
    if issues: print(f"WARNING: text '{text}' leaves the safe zone: " + "; ".join(issues))

def draw_safe(path):
    """Thin outline of the safe zone on a storyboard still (not on renders)."""
    im = Image.open(path).convert("RGB"); d = ImageDraw.Draw(im); c = (255, 60, 60)
    L, R, T, B, NY, NR = SAFE["left"], SAFE["right"], SAFE["top"], SAFE["bottom"], SAFE["notch_y"], SAFE["notch_right"]
    d.line([(L, T), (R, T), (R, NY), (NR, NY), (NR, B), (L, B), (L, T)], fill=c, width=4)
    im.save(path, quality=92)

def tt_font(size=84):
    f = ImageFont.truetype(TT_FONT_PATH, size)
    f.set_variation_by_axes([36, 100, 740, 0])   # opsz, width, weight (bold), slant
    return f

def is_emoji(ch): return ord(ch) >= 0x1F000 or 0x2190 <= ord(ch) <= 0x2BFF

def tt_card(text, path, pos="mid"):
    """White TikTok Sans with a 4 px dark outline, centred, colour emoji; same wrapping as the boxed style."""
    global FONT
    f = tt_font(); old = FONT; FONT = f
    text = text.replace("\ufe0f", "")
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    lh = 92; yc = int(H * TT_POS.get(pos, 0.45))
    try:
        lines = wrap(d, text, maxw=880)
        left, right = zone_for(yc - len(lines) * lh // 2, yc + len(lines) * lh // 2 + 10)
        half = min(W / 2 - left, right + NOTCH_TOLERANCE - W / 2)   # stay centred: narrow lines symmetrically
        if 2 * half - 30 < 880: lines = wrap(d, text, maxw=2 * half - 30)
    finally: FONT = old
    try: emo_font = ImageFont.truetype(EMOJI_PATH, 160)
    except Exception: emo_font = None
    y0 = yc - len(lines) * lh // 2
    cx = W / 2
    emw = 80
    def width(s): return sum(emw if is_emoji(c) else d.textlength(c, font=f) for c in s)
    for i, ln in enumerate(lines):
        x = cx - width(ln) / 2; y = y0 + i * lh
        for ch in ln:
            if is_emoji(ch):
                if emo_font:
                    e = Image.new("RGBA", (180, 180), (0, 0, 0, 0))
                    ImageDraw.Draw(e).text((0, 0), ch, font=emo_font, embedded_color=True)
                    if e.getbbox(): img.alpha_composite(e.crop(e.getbbox()).resize((72, 72)), (int(x + 6), int(y + 12)))
                x += emw
            else:
                d.text((x, y), ch, font=f, fill=(255, 255, 255, 255), stroke_width=4, stroke_fill=(30, 30, 30, 255))
                x += d.textlength(ch, font=f)
    img.save(path); check_safe(path, text); return path

VF = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps=30,setsar=1"

def zoom_vf(z):
    w, h = int(W * z) // 2 * 2, int(H * z) // 2 * 2
    return f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={W}:{H}:(iw-{W})/2:0,fps=30,setsar=1"

def seg(spec, tmp, tag, shot, still=False, frames=None):
    """frames: exact length in frames (voice-over edits); a clip that runs out holds its last frame."""
    clip, ss, dur, text = shot[:4]
    tiktok = spec.get("text_style") == "tiktok"
    pos = shot[4] if len(shot) > 4 and shot[4] else ("mid" if tiktok else "high")
    vf = zoom_vf(float(shot[5])) if len(shot) > 5 and shot[5] else VF
    if frames: vf += ",tpad=stop_mode=clone:stop=-1"
    make_card = tt_card if tiktok else card
    url = spec["clips"][clip]["url"]
    t = ss + dur * 0.6 if still else ss
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", str(t)] + ([] if still else ["-t", str(dur)]) + ["-i", url]
    if text:
        cmd += ["-i", make_card(text, f"{tmp}/{tag}.png", pos), "-filter_complex",
                f"[0:v]{vf}[v];[v][1:v]overlay=0:0,format=yuv420p[o]", "-map", "[o]"]
    else:
        cmd += ["-vf", vf + ",format=yuv420p"]
    out = f"{tmp}/{tag}.{'jpg' if still else 'mp4'}"
    cmd += (["-frames:v", "1", "-update", "1"] if still else ["-an", "-c:v", "libx264", "-preset", "medium", "-crf", "18"]
                                                              + (["-frames:v", str(frames)] if frames else [])) + [out]
    subprocess.run(cmd, check=True); return out

def label_sheet(items, cols, title, path, cw=290):
    f = ImageFont.truetype(BOLD, 17); probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    spoken = [para(probe, it[2], f, cw - 25) if len(it) > 2 and it[2] else [] for it in items]
    ch = 545 + 21 * max(map(len, spoken)); rows = (len(items) + cols - 1) // cols
    img = Image.new("RGB", (cols * cw + 10, rows * ch + 50), "white"); d = ImageDraw.Draw(img)
    d.text((10, 12), title, fill="black", font=ImageFont.truetype(BOLD, 22))
    for k, (p, lab) in enumerate(it[:2] for it in items):
        im = Image.open(p).convert("RGB").resize((270, 480)); x = 10 + (k % cols) * cw; y = 50 + (k // cols) * ch
        img.paste(im, (x, y)); d.text((x, y + 486), f"{k+1}. {lab}", fill="black", font=f)
        for j, ln in enumerate(spoken[k]): d.text((x, y + 510 + j * 21), ln, fill=(0, 80, 170), font=f)
    img.save(path, quality=88); return path

# ---------------------------------------------------------------- voice-over
FPS = 30
VOICE_LUFS = -16

def ff(*args): subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], check=True)

def para(d, text, f, maxw):
    lines = [""]
    for w in text.split():
        t = (lines[-1] + " " + w).strip()
        if lines[-1] and d.textlength(t, font=f) > maxw: lines.append(w)
        else: lines[-1] = t
    return lines

def duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    try: return float(r.stdout)
    except ValueError: sys.exit(f"Cannot read {path}: {r.stderr.strip()}")

def sound_length(path):
    """Length of the sound as the file states it, 0 when it does not say."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=duration",
                        "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()
    try: return float(r)
    except ValueError: return 0.0

def has_audio(path):
    return bool(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                                "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip())

def lufs(path, af=""):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn", "-af", af + "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    return float(m[-1]) if m else -70.0

def speech(wav):
    """Stretches of speech [(start, end)] split on pauses of 0.25 s and longer, from the level per 20 ms."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", wav, "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    a = array.array("h", raw[:len(raw) // 2 * 2]); n = 160
    if sys.byteorder == "big": a.byteswap()
    db = [20 * math.log10(max(1, math.sqrt(sum(x * x for x in a[i:i + n]) / n)) / 32768) for i in range(0, len(a) - n + 1, n)]
    if not db: return []
    q = sorted(db); loud, floor = q[int(len(q) * 0.95)], q[int(len(q) * 0.05)]
    if loud < -65: return []
    limit = max(loud - 30, min(floor + 6, loud - 12))   # background noise lifts the limit
    out = []
    for i, v in enumerate(db):
        if v <= limit: continue
        t = i * 0.02
        if out and t - out[-1][1] < 0.25: out[-1][1] = t + 0.02
        else: out.append([t, t + 0.02])
    return [(x, y) for x, y in out if y - x >= 0.06]   # drop clicks

def load_voices(spec, tmp, need_shots=True):
    """Take name -> wav, used start/end, speech stretches and lines, for every take a variant uses."""
    takes = {}
    for v, names in spec["voiceover"].items():
        if need_shots and v not in spec["hooks"]: sys.exit(f"voiceover {v}: there is no hook {v}")
        if not 1 <= len(names) <= 2 or names[-1] is None: sys.exit(f"voiceover {v}: use [take], [hook take, body take] or [null, body take]")
        for nm in names:
            if nm is None or nm in takes: continue
            if nm not in spec.get("voices", {}): sys.exit(f"voiceover {v}: take '{nm}' is not in voices")
            info = spec["voices"][nm]; wav = f"{tmp}/voice-{nm}.wav"; src = os.path.expanduser(info["url"])
            if not has_audio(src): sys.exit(f"Take '{nm}' cannot be read or has no sound: {src}")
            ff("-i", src, "-map", "0:a:0", "-vn", "-ac", 1, "-ar", 48000, wav)
            full = sound_length(src)
            total = duration(wav); st = speech(wav)
            if total < full - 0.3:   # a dropped connection gives a shorter file without an error
                sys.exit(f"Take '{nm}' came in incomplete ({total:.1f} of {full:.1f}s); run it again")
            if not st: sys.exit(f"Take '{nm}' is silent")
            a = float(info["start"]) if info.get("start") is not None else max(0, st[0][0] - 0.08)
            b = float(info["end"]) if info.get("end") is not None else min(total, st[-1][1] + 0.25)
            if not 0 <= a < b: sys.exit(f"Take '{nm}': start {a} and end {b} do not fit")
            if b > total + 0.05: print(f"WARNING: take '{nm}' ends at {total:.2f}s, before its end {b}")
            b = min(b, total)
            for what, t in (("start", a), ("end", b)):
                for x, y in st:
                    if info.get(what) is not None and x + 0.03 < t < y - 0.03:
                        print(f"WARNING: {what} {t:.2f} of take '{nm}' cuts into speech ({x:.2f}-{y:.2f}s); move it to a pause")
            lines = [(float(t), txt) for t, txt in info.get("lines", [])]
            if lines != sorted(lines, key=lambda l: l[0]): sys.exit(f"Take '{nm}': lines are not in order")
            for t, txt in lines:
                if not a - 0.3 <= t < b: print(f"WARNING: line '{txt}' of take '{nm}' starts at {t}s, outside {a:.2f}-{b:.2f}s")
            subs = [(float(t), txt) for t, txt in info.get("subs", [])]
            if subs != sorted(subs, key=lambda l: l[0]): sys.exit(f"Take '{nm}': subs are not in order")
            takes[nm] = {"subs": subs, "wav": wav, "a": a, "b": b, "pause": float(info.get("pause", 0)), "total": total, "speech": st, "lines": lines}
    return takes

def as_shots(h): return h if not h or isinstance(h[0], list) else [h]

def line_no(dur):
    m = re.fullmatch(r"line (\d+)", dur.strip()) if isinstance(dur, str) else None
    return int(m[1]) if m else None

def blocks(spec, takes, v):
    """[(take or None, length in frames or None, shots)]: the pieces of a variant that each run on their own take."""
    names = spec["voiceover"].get(v, [None]); hook, body = as_shots(spec.get("hooks", {}).get(v, [])), spec.get("body", [])
    if len(names) == 1 and names[0] and hook:   # the hook shots replace the body shots on the same lines
        last = line_no(hook[-1][2]) or 0
        body = body[max([i + 1 for i, s in enumerate(body) if 0 < (line_no(s[2]) or 0) <= last], default=0):]
    parts = [(names[0], hook + body)] if len(names) == 1 else [(names[0], hook), (names[1], body)]
    out = []
    for i, (nm, shots) in enumerate(parts):
        n = None
        if nm:
            n = math.ceil((takes[nm]["b"] - takes[nm]["a"] + takes[nm]["pause"] + (float(spec.get("tail", 0.5)) if i == len(parts) - 1 else 0)) * FPS)
        out.append((nm, n, shots))
    return out

def plan(spec, takes, v, warned):
    """Shots of a variant with their exact length in frames and the words spoken during each shot."""
    def warn(msg):
        if msg not in warned: warned.add(msg); print("WARNING: " + msg)
    out = []; nhook = len(as_shots(spec["hooks"][v])); count = 0
    for nm, total, shots in blocks(spec, takes, v):
        tk = takes.get(nm); lines = tk["lines"] if tk else []
        starts = [max(0.0, t - tk["a"]) for t, _ in lines] if tk else []
        where = f"take '{nm}'" if nm else f"silent part of {v}"
        if not shots: sys.exit(f"{v}: no shots for {where}")
        pos = 0.0; done = 0   # position in seconds, and the frames already used
        for k, shot in enumerate(shots):
            clip, ss, dur = shot[:3]; label = f"{where}, shot {k + 1} ({clip})"; count += 1
            if clip not in spec["clips"]: sys.exit(f"{label}: clip is not in clips")
            if isinstance(dur, str):
                n = line_no(dur)
                if not n or n > len(lines): sys.exit(f"{label}: '{dur}' is not a line of this take")
                end = starts[n] if n < len(lines) else tk["b"] - tk["a"]
                if end - pos < 0.1: sys.exit(f"{label}: '{dur}' is already over at {pos:.2f}s")
            else: end = pos + dur
            stop = round(end * FPS)
            if total:
                if done >= total: warn(f"{where}: the speech is over before shot {k + 1} ({clip}); it is left out"); continue
                if stop > total: stop = total
                if k == len(shots) - 1 and stop < total:
                    if total - stop > 0.6 * FPS:
                        warn(f"{where}: {(total - stop) / FPS:.1f}s too little picture; the last shot ({clip}) is stretched to "
                             f"{(total - done) / FPS:.1f}s. Add a shot or make shots longer")
                    stop = total
            frames = stop - done
            if frames < 1: sys.exit(f"{label}: too short")
            info = spec["clips"][clip]
            if "duration" not in info: info["duration"] = duration(info["url"])
            left = info["duration"] - ss
            if left <= 0.1: sys.exit(f"{label}: starts at {ss}s, but the clip is {info['duration']:.1f}s long")
            if frames / FPS > left + 0.05:
                warn(f"{label}: too little picture, the clip has {left:.1f}s left and the shot needs {frames / FPS:.1f}s; "
                     f"the last frame freezes")
            t0, t1 = done / FPS, stop / FPS
            said = " ".join(txt for i, (_, txt) in enumerate(lines)
                            if min(t1, (starts + [tk["b"] - tk["a"]])[i + 1]) - max(t0, starts[i]) > 0.15)
            real = list(shot); real[2] = min(frames / FPS, left)
            out.append({"shot": real, "frames": frames, "said": said, "hook": count <= nhook})
            pos, done = end, stop
    return out

def voice_track(spec, takes, v, path):
    """The voice of a variant: takes at the same loudness, one after the other, padded to the picture length."""
    args, fc, labels = [], [], []
    for i, (nm, n, shots) in enumerate(blocks(spec, takes, v)):
        if nm:
            tk = takes[nm]; d = tk["b"] - tk["a"]
            gain = VOICE_LUFS - lufs(tk["wav"], f"atrim={tk['a']}:{tk['b']},")
            args += ["-i", tk["wav"]]
            src = (f"atrim={tk['a']}:{tk['b']},asetpts=PTS-STARTPTS,volume={gain:.2f}dB,afade=t=in:d=0.02,"
                   f"afade=t=out:st={max(0, d - 0.05):.3f}:d=0.05,")
        else:
            n = round(sum(s[2] for s in shots) * FPS); src = ""
            if not n: continue   # voice mode before the hook shots are chosen
            args += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono"]
        fc.append(f"[{len(labels)}:a]{src}apad,atrim=end_sample={n * 48000 // FPS}[a{i}]"); labels.append(f"[a{i}]")
    fc.append("".join(labels) + f"concat=n={len(labels)}:v=0:a=1,alimiter=limit=0.84:level=disabled[o]")
    ff(*args, "-filter_complex", ";".join(fc), "-map", "[o]", "-ac", 2, path); return path

def sub_card(spec, text, path):
    """One subtitle: a single centred line, smaller than the on-screen text. No text gives an empty card."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img); size = 60
    if text:
        custom = spec.get("subtitle_font")
        load = lambda n: ImageFont.truetype(os.path.expanduser(custom), n) if custom else tt_font(n)
        room = 2 * (SAFE["notch_right"] + NOTCH_TOLERANCE - W / 2) - 12
        while d.textlength(text, font=load(size)) > room and size > 44: size -= 2
        d.text((W / 2, H * 0.72), text, font=load(size), anchor="mm", fill="white", stroke_width=4, stroke_fill=(30, 30, 30))
    img.save(path)
    if text: check_safe(path, text)
    return path

def subtitles(spec, takes, v):
    """[(first frame, end frame, text)] on the timeline of the variant."""
    out, base = [], 0
    for nm, n, shots in blocks(spec, takes, v):
        if n is None: n = round(sum(s[2] for s in shots) * FPS)
        tk = takes.get(nm); subs = tk["subs"] if tk else []
        for i, (t, text) in enumerate(subs):
            stop = next((y for x, y in tk["speech"] if y > t + 0.1), tk["b"]) + 0.15   # gone in a pause
            if i + 1 < len(subs): stop = min(stop, subs[i + 1][0])
            f0, f1 = (base + round((max(tk["a"], min(q, tk["b"])) - tk["a"]) * FPS) for q in (t, stop))
            if f1 > f0: out.append((f0, f1, text))
        base += n
    return out

def burn_subtitles(spec, tmp, v, subs, total, video, sound, o):
    """Subtitles run on across the cuts, so they go over the finished picture in one pass."""
    cards, at = [], 0
    for f0, f1, text in subs + [(total, total, "")]:
        if f0 > at: cards.append(("", f0 - at))
        if f1 > f0: cards.append((text, f1 - f0))
        at = f1
    blank = sub_card(spec, "", f"{tmp}/sub-blank.png"); lst = f"{tmp}/subs-{v}.txt"
    with open(lst, "w") as f:
        f.write("ffconcat version 1.0\n")
        for i, (text, n) in enumerate(cards):
            f.write(f"file '{sub_card(spec, text, f'{tmp}/sub-{v}-{i:03d}.png') if text else blank}'\nduration {n / FPS:.6f}\n")
        f.write(f"file '{blank}'\n")
    ff("-f", "concat", "-safe", 0, "-i", video, *sound[:2], "-f", "concat", "-safe", 0, "-i", lst, "-filter_complex",
       "[0:v][2:v]overlay=0:0:eof_action=pass,format=yuv420p[o]", "-map", "[o]", "-map", "1:a", "-frames:v", total, "-c:v", "libx264",
       "-preset", "medium", "-crf", "18", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", o)

def voice_main(spec, mode, rest, out, tmp, name):
    """storyboard, render and voice for a spec with a voice-over."""
    takes = load_voices(spec, tmp, mode != "voice"); warned = set()   # voice comes before the shots are chosen
    variants = [v for v in (spec["voiceover"] if mode == "voice" else spec["hooks"]) if not rest or v in rest]
    if mode == "voice":
        for nm, tk in takes.items():
            print(f"\n{nm}: {tk['total']:.2f}s, used {tk['a']:.2f}-{tk['b']:.2f}s ({tk['b'] - tk['a']:.1f}s). Speech between pauses:")
            for x, y in tk["speech"]: print(f"  {x:6.2f} - {y:6.2f}")
            if not tk["lines"]: print("  no lines yet: add [start, spoken text] per sentence")
        for v in variants:
            print(voice_track(spec, takes, v, f"{out}/voice-{v}.m4a"))
        return
    if mode == "storyboard":
        items, seen, totals = [], set(), []
        for v in variants:
            pl = plan(spec, takes, v, warned); totals.append(f"{v} {sum(p['frames'] for p in pl) / FPS:.1f}s")
            subs, at = subtitles(spec, takes, v), 0
            for p in pl:
                mid = at + int(p["frames"] * 0.6); at += p["frames"]
                key = json.dumps([p["shot"], p["said"], p["hook"] and v])
                if key in seen: continue   # shared body: show it once
                seen.add(key); still = seg(spec, tmp, f"vo-still{len(items):02d}", p["shot"], still=True)
                now = next((t for f0, f1, t in subs if f0 <= mid < f1), None)
                if now:   # show a subtitle, to check it against the text and the product
                    im = Image.open(still).convert("RGBA")
                    im.alpha_composite(Image.open(sub_card(spec, now, f"{tmp}/sub-still.png"))); im.convert("RGB").save(still, quality=92)
                draw_safe(still)
                items.append((still, (f"HOOK {v} · " if p["hook"] else "") + f"{p['shot'][0]} · {p['frames'] / FPS:.1f}s", p["said"]))
        print(label_sheet(items, 6, f"Storyboard · {' · '.join(totals)} · blue = spoken during the shot", f"{out}/storyboard.jpg"))
        return
    os.makedirs(f"{out}/exports", exist_ok=True); done = {}
    for v in variants:
        parts = []; pl = plan(spec, takes, v, warned); subs = subtitles(spec, takes, v)
        for p in pl:
            key = json.dumps([p["shot"], p["frames"]])
            if key not in done: done[key] = seg(spec, tmp, f"vo{len(done):03d}", p["shot"], frames=p["frames"])
            parts.append(done[key])
        lst = f"{tmp}/{v}.txt"
        with open(lst, "w") as f:
            for p in parts: f.write(f"file '{p}'\n")
        o = f"{out}/exports/{name}-{v}.mp4"
        sound = ["-i", voice_track(spec, takes, v, f"{tmp}/track-{v}.wav"), "-map", "0:v", "-map", "1:a",
                 "-c:a", "aac", "-b:a", "192k"] if v in spec["voiceover"] else []
        if subs: burn_subtitles(spec, tmp, v, subs, sum(p["frames"] for p in pl), lst, sound, o)
        else: ff("-f", "concat", "-safe", 0, "-i", lst, *sound, "-c:v", "copy", "-movflags", "+faststart", o)
        print(o)

def music_under_voice(spec, i, track, d, o):
    """Music at a soft fixed level, ducked further while someone speaks; the voice itself is not touched."""
    gain = float(spec.get("music_lufs", -26)) - lufs(track)
    fc = (f"[0:a]asplit[v][key];[1:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{d},asetpts=PTS-STARTPTS,"
          f"volume={gain:.2f}dB,afade=t=in:d=0.15,afade=t=out:st={max(0, d - 1.2):.2f}:d=1.2[m];"
          f"[m][key]sidechaincompress=threshold=0.03:ratio=2:attack=20:release=400[duck];"
          f"[v][duck]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.84:level=disabled[a]")
    ff("-i", i, "-stream_loop", -1, "-i", track, "-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-c:v", "copy",
       "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", o)

def main():
    spec = json.load(open(sys.argv[1])); mode = sys.argv[2]; rest = sys.argv[3:]
    out = spec["out_dir"]; tmp = f"{out}/tmp"; os.makedirs(tmp, exist_ok=True)
    name = spec["name"]

    if mode == "frames":
        # Adflow frame captures: 1 per second, frame N = second N. curl, because Python SSL can fail on the CDN certs.
        cfg = f"{tmp}/frames.cfg"
        with open(cfg, "w") as c:
            for clip, info in spec["clips"].items():
                os.makedirs(f"{tmp}/frames/{clip}", exist_ok=True)
                n = int(info["duration"]) + 1
                for i in range(n):
                    c.write(f'url = "https://cdn.adflow.io/public/thumbnails/{info["frames"]}_thumb.{i:07d}.jpg"\n'
                            f'output = "{tmp}/frames/{clip}/{i:03d}.jpg"\n')
        subprocess.run(["curl", "-sS", "--parallel", "--parallel-max", "16", "-K", cfg])
        step = int(rest[0]) if rest else 1   # for long clips start coarse, e.g. 3 = every 3rd second
        fnt = ImageFont.truetype(BOLD, 16)
        for clip in spec["clips"]:
            fs = sorted(f for f in os.listdir(f"{tmp}/frames/{clip}") if f.endswith(".jpg"))[::step]
            w, h = 120, 213; cols = min(12, len(fs)); rows = (len(fs) + cols - 1) // cols
            s = Image.new("RGB", (cols * w, rows * (h + 20)), "white"); d = ImageDraw.Draw(s)
            for k, fn in enumerate(fs):
                x = (k % cols) * w; y = (k // cols) * (h + 20)
                s.paste(Image.open(f"{tmp}/frames/{clip}/{fn}").convert("RGB").resize((w, h)), (x, y))
                d.text((x + 3, y + h + 1), f"{int(fn[:3])}s", fill="black", font=fnt)
            s.save(f"{out}/frames-{clip}.jpg", quality=85); print(f"{out}/frames-{clip}.jpg")
        return

    if mode == "voice" and not spec.get("voiceover"): sys.exit("This spec has no voiceover")
    if spec.get("voiceover") and mode in ("voice", "storyboard", "render"):
        return voice_main(spec, mode, rest, out, tmp, name)

    if mode == "storyboard":
        items = [(seg(spec, tmp, f"hook{v}", h, still=True), f"HOOK {v} · {h[2]}s") for v, h in spec["hooks"].items()]
        items += [(seg(spec, tmp, f"b{i:02d}", b, still=True), f"{b[0]} · {b[2]}s") for i, b in enumerate(spec["body"])]
        for p, _ in items: draw_safe(p)   # red outline = safe zone for text, product and faces
        total = list(spec["hooks"].values())[0][2] + sum(b[2] for b in spec["body"])
        p = label_sheet(items, 6, f"Storyboard · ±{total:.1f}s · hooks first, then the shared body", f"{out}/storyboard.jpg")
        print(p); return

    if mode == "render":
        os.makedirs(f"{out}/exports", exist_ok=True)
        body = [seg(spec, tmp, f"b{i:02d}", b) for i, b in enumerate(spec["body"])]
        for v, h in spec["hooks"].items():
            if rest and v not in rest: continue
            lst = f"{tmp}/{v}.txt"
            with open(lst, "w") as f:
                for p in [seg(spec, tmp, f"hook{v}", h)] + body: f.write(f"file '{p}'\n")
            o = f"{out}/exports/{name}-{v}.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                            "-movflags", "+faststart", o], check=True); print(o)
        return

    if mode == "music":
        track = rest[0]
        for fn in sorted(os.listdir(f"{out}/exports")):
            if not fn.endswith(".mp4") or fn.endswith("-music.mp4"): continue
            i = f"{out}/exports/{fn}"
            d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", i],
                                     capture_output=True, text=True).stdout)
            o = i[:-4] + "-music.mp4"
            if fn[:-4] in [f"{name}-{v}" for v in spec.get("voiceover", {})]:
                if not has_audio(i): sys.exit(f"{fn} has no voice yet: render it again first")
                music_under_voice(spec, i, track, d, o); print(o); continue
            af = f"[1:a]atrim=0:{d},asetpts=PTS-STARTPTS,afade=t=in:d=0.15,afade=t=out:st={d-1.2:.2f}:d=1.2,loudnorm=I=-16:TP=-1.5:LRA=11[a]"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", i, "-i", track, "-filter_complex", af, "-map", "0:v",
                            "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                            "-movflags", "+faststart", o], check=True); print(o)
        return
    sys.exit(__doc__)

if __name__ == "__main__":
    main()

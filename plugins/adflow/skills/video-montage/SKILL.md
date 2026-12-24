---
name: video-montage
description: Edit rough video ad variants yourself (9:16, on-screen text, voice-over and music) from creator footage that is in Adflow, without downloading the source clips. Finds moments in the per-second analysis, judges the image on the frame captures, places shots on the spoken lines when there is a voice-over (a separate hook take plus a shared body take works), gets a storyboard approved first, renders with ffmpeg straight from the Adflow video URLs, adds royalty-free music that ducks under the voice and uploads to the brief board after approval. Use for "generate the videos", "edit this yourself", "make the edit", "render the variants", "put the voice-over under the b-roll", or when the user wants Claude to produce the videos after an editor brief. Existing footage only; not for ads where someone talks to camera (the clips' own sound is dropped), not for writing the brief (use video-brief) or a shotlist for new footage (use broll-shotlist).
---

# Video montage (after S6, video)

After the **editor brief** (S6, `video-brief`) Claude edits the variants itself from the footage on the brief board.
The result is a **rough edit that can launch**; an editor can still polish timing, typography and colour. Pipeline:
[ad-pipeline.md](../../references/ad-pipeline.md).

> **Core:** don't download source clips. For each video Adflow has a **per-second analysis** (visual description and
> on-screen text with timestamps, plus cuts), a light transcode (1080×1920) and **frame captures at 1 per second
> (frame N = second N)**. Find moments in the analysis, judge the image on the frames, render with ffmpeg straight
> from the URL. Only the exports are stored locally.

Two kinds of ad:
- **Text and music:** on-screen text carries the ad, the clips are silent. Shot lengths set the timing.
- **Voice-over:** a recorded voice carries the ad, with b-roll on top. The speech sets the timing. Follow the steps
  below plus [Voice-over](#voice-over).

Not for someone talking to camera: the script always drops the sound of the clips, so lips and voice would not match.
That goes to an editor.

Requires on the machine: `ffmpeg`, `curl` and Python with Pillow. The script is
[scripts/montage.py](scripts/montage.py).

## Input (read first)
- **The editor brief under the concept, when the video is an ad.** An ad always goes through an editor brief: its board
  is where the finished video goes. Not an ad (for example an organic post or an internal video)? Then no editor brief is
  needed: ask where the video should go. Not clear which it is? Ask. For an ad, read the
  briefs of the concept first. Is there only a creator brief, or none? Tell the user, and after the user approved the
  storyboard make a short editor brief with `video-brief` (lean: variant names, script, on-screen text, voice, music). No concept
  yet? Make that first with `concept`.
- **Approved script and on-screen text** per hook and the shared body (from the editor brief or the concept).
- **Footage:** the board of the creator brief, plus any extra assets the user adds to the brief. For shots beyond the
  brief, start from the brand's sorted B-roll boards (sorted with `broll-sort`); they are the source for new edits.
- **Voice-over (when there is one):** the approved takes, as an Adflow URL or a local file. Audio or video, also a video
  with a black picture.
- **The brand's editing rules:** the video editing section in the brand's AI instructions in Adflow, when there is one
  (voice, pace, text style, which clips to use or avoid). They win over the defaults in this skill.
- **Work folder:** a folder in the user's project (ask if unclear; never `/tmp`). Only exports and storyboards go
  there; source clips stay in Adflow.

## Steps (one step per turn, stop at every choice)

1. **Map the footage.** List the assets on the board and read each asset's details: transcode URL, duration and
   frame captures (the frame key is the part before `_thumb.` in the frame URL). Don't trust the asset's summary
   description or tags at the top: they are often wrong (wrong occasion, "speaks" on silent clips). The audio
   check on the asset (speech or only music) is reliable. Put the clips in a `spec.json` (format in the script).

2. **Find moments in the per-second analysis (first).** Read each clip's segments: per second a visual description
   and on-screen text, plus the detected cuts. You can also search within one clip ("hand pours"). Pick candidate
   moments to the second. This works without a terminal too.
   - **Search the whole library before you settle.** Try several words per line, in English and in the brand's language,
     and look at file names too: a good clip can have a poor description. Prefer the brand's own footage; use stock only
     when nothing of its own fits, and ask whether it may run in ads.
   - Status **missing** (shot scan pending) means the clip was not analysed, and there is no way to start that from
     Claude. Fall back to the frames.
   - Cut detection can miss a cut within the same setting; check it on the frames.

3. **Judge the image on the frames.** The analysis says nothing about sharpness, composition or light. Look at the
   candidates: `python3 -I scripts/montage.py spec.json frames [step]` gives a contact sheet per clip with second
   labels. For many or long clips start with step 3, then only the relevant parts.
   - Judge at **full frame size (320×568)**: text, text versus faces, composition and obvious blur are visible there.
     At ±120 px wide they are not. For slight blur or small print, grab a bigger frame from the video
     (`ffmpeg -ss <t> -i <url> -frames:v 1`).
   - Claude scales large images down by itself, so several small sheets work better than one huge grid.

4. **Choose shots** (rules from earlier edits):
   - **Pace with a voice-over:** start at 1 to 1.5 s per shot on average, also in the hook. A text card may stay on
     screen across several shots. The brand's own rule or the user's feedback wins.
   - **Show what the line means, literally.** "Turn it around" about a label is the back of the pack, not the pack upside
     down. Check every line for this before the storyboard.
   - Length ±15–17 s (with a voice-over: the length of the speech); shots up to ±2 s, up to ±3 s under a voice-over; a shot with text at least ±2 s so it can be read.
   - **Never text over a face:** on shots with a person use `pos: "low"` (60%, on the torso), otherwise `"high"` (22%).
   - **Text style.** Default is dark text on white boxes. For a **TikTok-native edit** (text in the style of the
     TikTok/Reels "Classic" text: white TikTok Sans, dark outline, no box, centred) set `"text_style": "tiktok"` in
     the spec. Positions are then `mid` (45%, default), `upper`, `top` and `low`. Ask which style the user wants when
     the brief or reference does not make it clear.
   - **Safe zone (9:16, 1080×1920).** Important text **and** image (product, face, payoff) stay inside
     x 73–1029 and y 283–1533; in the lower right (from y 862) the platform buttons sit, so there x stays ≤ 887 (centred text may reach 90 px further so lines stay wide).
     Top and bottom matter most. Text always stays centred on the frame; the script wraps it narrower where needed to stay inside the zone, warns when a card still leaves
     it, and draws the zone as a red outline on storyboard stills. No room above a product? Give the shot a 6th
     field `zoom` (for example `1.3`): it zooms in from the top so the product moves down and the text fits above it.
   - **No clip twice** in one variant, and repeat the same setting (the same stand or table) as little as possible.
   - **Hooks differ in image too.** Only use a hook that promises a reaction if the reaction is really on screen.
   - **No blurred shots under important text.** Prefer a sharp detail or close-up.
   - **Text fits the image:** put the payoff on the image that proves it (for example "every morning" on morning
     light with the product in use).

5. **Storyboard and approval (always before rendering).**
   `python3 -I scripts/montage.py spec.json storyboard` gives one still per shot with text, source clip and duration,
   and with a voice-over the spoken line under it in blue.
   Before you show it, check it at full size for blur, text over faces and repeated settings. Send it and stop.
   - A storyboard does not show pace. Say how many shots there are and how long they last on average.
   - If the user dislikes a shot: make an options sheet with 3–4 alternatives, text already on them, and give your
     pick. Point out duplicate shots and repeats across variants yourself.
   - When the user changes text, change it in the editor brief too.

6. **Render.** `python3 -I scripts/montage.py spec.json render` gives `exports/<name>-V1.mp4` and so on, straight
   from the URLs (±1.5 s per shot). With a voice-over: only after the user has listened to the voice track. Spot-check frames from the export (text, faces, order) before you send it.
   Black bars the user sees usually come from the player; check the file (1080×1920, square pixels) before you
   change anything.

7. **Music.** Adflow usually only holds voice-overs, and commercial songs may not run under paid ads. Ask: generate
   or supplied by the user (a library with an ad licence, or the platform's own sound collection).
   - Generate an instrumental track of the video length plus 1 s (for example ElevenLabs Music). **Check the cost
     first.** Let the user listen to the track.
   - `python3 -I scripts/montage.py spec.json music <track.mp3>` gives `-music.mp4` files with fade in, a 1.2 s fade
     out and loudness at −16 LUFS. With a voice-over the voice stays at −16 LUFS and the music goes softly under it, and
     softer still while someone speaks. Too loud or too soft: set `music_lufs` in the spec (default `-26`).

8. **Deliver (only after approval).** Name each file exactly after its variant: take the name from the brief (its
   name or variant list). Does the brief give none, follow the brand's AI instructions in Adflow, and otherwise the
   default file name rule in [bronnen.md](../../references/bronnen.md). No extra prefix or suffix such as the brand,
   `-music` or `-V1`. Upload the exports of an ad to the **board of the editor brief**, never only to the
   concept's own board: there it does not show up as a new ad. The creator brief's board is for the raw footage. No editor brief yet?
   Make it now, before you upload. Check that the exports are there with the right size and name, and that they show up as
   new ads for the concept. Note the asset IDs. A later round goes over the same asset as a new version, not next to it.
   Update the statuses of the editor brief and the concept as in
   [statuses.md](../../references/statuses.md): In progress when you start on the edit, Review while someone, such as the
   client, still has to approve, Ready for the brief once every variant is approved and on the board. Give the user the
   link to the brief. Clean up locally only when the user says so. Launching is a
   separate step, only on explicit request.

9. **Suggest brand rules (once, after the user approved the final video).** Look back at the feedback rounds of this edit
   and pick what will also hold for the next video of this brand. Offer to save it in the brand's AI instructions in
   Adflow, where every colleague's Claude reads it.
   - **Fits:** voice and speed, pace, text style and position, a clip to use or avoid for a certain line, how to show a
     recurring product moment, what may not be in the picture.
   - **Does not fit:** choices for this one script, open approvals, and results you did not measure. Something that
     holds for every brand is not a brand rule either: tell the user it belongs in this skill.
   - **Read the AI instructions first.** Leave out what is already there. Does a new rule clash with an existing one?
     Show both and let the user choose.
   - **Show the exact text and stop:** at most 6 bullets, each a bold label and one sentence, under one heading for video
     editing, in the language of the instructions. Say when a rule comes from one video only.
   - **Write only after a clear yes.** Add to the existing video editing section, or make one, leave the rest as it is,
     and read it back.
   - Nothing new learned? Say nothing and skip this step.

## Voice-over
The script puts the takes one after the other at the same loudness and makes the picture exactly as long as the speech.
Do this after step 1, before you choose shots:

1. **Put the takes in the spec** and name them per variant:
   ```json
   "voices": {
     "HookA": {"url": "https://<adflow video url>", "lines": [ [0.6, "First spoken line."] ]},
     "Body":  {"url": "/path/body.wav", "lines": [ [0.4, "Line one."], [2.9, "Line two."] ]}
   },
   "voiceover": {"V1": ["HookA", "Body"], "V2": ["HookB", "Body"]}
   ```
   `["HookA", "Body"]` runs the hook shots on the first take and the body shots on the second. `["Full"]` is one take
   under the whole variant. `[null, "Body"]` keeps the hook silent, so the voice starts with the body.
   - A variant without its own hook take: `["Body"]`, with a hook shot that ends on `"line 1"`. It replaces the body shots on
     that line, so the variant opens differently on the same voice.
   - A line between hook and body that is only text on screen: give the hook take `"pause": 1.6` (seconds of silence after
     it) and end the hook with a shot of that length with the text.
2. **Find the lines.** `python3 -I scripts/montage.py spec.json voice` prints the stretches of speech and the pauses per
   take. Take the words from the transcript in Adflow, or transcribe locally (for example with Whisper), and write one
   `[start second, spoken text]` per sentence or clause. Transcript times are rough: use the
   start of the matching stretch, and word times (Whisper can give them) for a line that starts inside a stretch.
3. **Let the user listen and stop.** The same command writes `voice-V1.m4a` and so on: the voice track exactly as it goes
   under the video. Send them and ask about the words, the tone and the join between hook and body. A transcript is not
   enough to approve a take. Go on only when the user agrees.
4. **Place the shots on the lines.** A shot's duration is a number of seconds, or `"line 2"`: the shot runs until line 2 is
   finished. Two shots on one line: give the first one seconds and the second `"line 2"`. A hook can be a list of shots.
   ```json
   "hooks": {"V1": [["Pour", 0.3, 1.5, "Hook text", "low"], ["Cup", 2.0, "line 1", null]]},
   "body":  [["Table", 1.0, "line 1", null], ["Ice", 2.0, "line 2", "Only add ice"]]
   ```
   Show what is being said, and change shots at the end of a sentence or in a natural pause, not in the middle of a phrase.
5. **Add subtitles, unless the brief or the user says no.** Put them on the take, so every variant that uses it gets them:
   ```json
   "Body": {"url": "...", "lines": [ ... ], "subs": [ [0.4, "Every single day"], [1.1, "one small cup."] ]}
   ```
   One line of about 1 to 5 words, starting at the second the first word is spoken (word times from a local transcription).
   Each one stays until the next and disappears in a pause. Write exactly what is said, correct the spelling of brand and
   product names, and ask the user about any word the transcript is unsure of. Look at an earlier ad of the brand for the
   style; `"subtitle_font"` in the spec takes a `.ttf`. Subtitles sit at 72% of the height: put other text `upper` or
   `mid` while someone speaks. The storyboard shows one subtitle per shot, so check there that none covers the product.

Rules:
- **Never cut the voice-over mid-sentence.** By default only the silence before and after a take is trimmed. Set `start` or
  `end` only in a pause; fix it when the script warns that it cuts into speech. A sentence has to go? The user decides, and
  only a sentence at the start or end of a take can go this way. Never cut a take into pieces or speed up parts of it.
- **Solve every "too little picture" warning before you render.** The script keeps the voice whole and stretches the last
  shot, or freezes its last frame. That is a safety net, not an edit. Add a shot, or tell the user which line has no footage.
- **Text on screen supports the voice.** Use a few key words per shot. It does not replace subtitles.
- The picture runs 0.5 s past the last word (`tail` in the spec).

## Honest about the gain
The per-second analysis makes finding moments easiest: image and text per second, without fetching anything. Frames
and cutting straight from the URL also save **downloading, disk space, storage questions and clean-up**. The job
does **not get noticeably faster in minutes**: most time goes into feedback rounds on shots and text. Don't claim a
speed-up factor.

## Known pitfalls
- A new brief document can drop the paragraph directly after a heading. Read the brief back and restore missing lines.
- A voice-over with music already in it has no pauses to find, and new music would clash. Ask for the clean take.
- Python `urllib` can fail on the CDN certificates. Use `curl` for frames and downloads.
- Homebrew `ffmpeg` has no `drawtext`. Text cards are PNG overlays (built into the script).
- The written hook in the hook analysis can be "unknown" while the segments do contain the text; use the segments.
- Workspace search does not find moments (it sorts by date); search within one clip's segments instead.
- Frame and transcode URLs carry a version code (`?v=`). Fetch them again after a new upload.

## Output
Per step: the image or file sent to the user with a short note, then stop for approval. No long explanations.
After step 8 the user can launch the variants from the concept. Step 9 only adds a short proposal for the brand's AI
instructions, when the edit taught something new.

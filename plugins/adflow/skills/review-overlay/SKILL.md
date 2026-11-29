---
name: review-overlay
description: Render a real customer review as a card that looks like the platform itself, as a transparent PNG or straight onto a video, for social-proof moments in ads. Covers the Google review (Google Maps card with stars, date, Local Guide line, like count and owner reply) and the Trustpilot review (score-coloured star boxes, title, experience-date and Verified labels, Useful/Share row and company reply). Use for "make a Google review screenshot", "Trustpilot review card", "put this review on the video", "review overlay", "review sticker for the static", or when a script or brief shows a customer review on screen. Not for comments or question stickers (use `comment-overlay`), not for finding or choosing the reviews (use `review-research`), and not for cutting the video (use `video-montage`).
---

# Review overlay

Turns a real customer review into a card that looks like the platform UI: same layout, font sizes, spacing, colours
and labels, measured on the live Google Maps and Trustpilot pages. Output is a transparent PNG for the editor or the
designer, or a finished video with the card burned in. It serves the production step of the
[ad pipeline](../../references/ad-pipeline.md): after the script or brief, when a video or static shows a review as
social proof.

Everything runs locally with the scripts in [scripts/](scripts/). The fonts ship with the skill in
[scripts/fonts/](scripts/fonts/) (Roboto and Inter, both OFL). Google and Trustpilot use their own fonts, which are not
free; the scripts size Roboto and Inter so that lines break where the real page breaks them, so the letters look very
close but not identical. Emoji come from the computer's own emoji font (Apple Color Emoji on a Mac; render on a Mac
when the iPhone look matters).

## Steps

1. **Get the review.** Ask for what is missing:
   - platform: Google or Trustpilot
   - the name as it appears on the review, the star rating, and the review text exactly as written (keep the
     customer's spelling); for Trustpilot also the title if there is one
   - optional: date, country and review count (Trustpilot), Local Guide line (Google), experience date, owner or
     company reply, a profile photo, the language of the labels, a video and when the card appears (for example 0 to
     3 s)
   Take real reviews from the brand's Google or Trustpilot page or from the review research in Adflow (see
   `review-research`). Never invent a review and present it as real: a fake review in the look of Google or
   Trustpilot is misleading. If the user wants an invented example for a mock-up, say it is invented and keep it out
   of live ads.

2. **Check the environment once.** `python3 -c "import PIL"` must work (else `pip3 install pillow`); for video also
   `ffmpeg -version`. Run the scripts from this skill's folder.

3. **Render.** Without `--video` you get a PNG; with `--video in.mp4` the video with the card burned in, plus the PNG
   next to it. Size scales to the video width automatically (designed for 1080 px wide).

   ```bash
   python3 scripts/google_review.py -n "Sanne de Vries" -c "Super friendly shop!" --stars 5 --date "2 weeks ago" -o google.png
   python3 scripts/google_review.py -n "..." -c "..." --meta "Local Guide · 54 reviews · 12 photos" --likes 3 --lang nl -o google.png
   python3 scripts/trustpilot_review.py -n "Sanne de Vries" -t "Highly recommended" -c "Great product!" \
       --country NL --reviews 3 --date "2 days ago" --experience "26 November 2026" --verified -o tp.png
   python3 scripts/trustpilot_review.py -n "..." -c "..." --reply "Thank you!" --company "Brand" --company-logo logo.png -o tp.png
   python3 scripts/trustpilot_review.py -n "..." -c "..." --video in.mp4 -o out.mp4 --start 0 --end 3
   ```

4. **Show the result** to the user (open the PNG or a frame of the video) and adjust on their feedback with the
   options below. Do not change the measured sizes in the scripts to "improve" the look; re-measure on the live page
   instead if the platform changes its design.

5. **Hand over.** Put the PNG or video where the editor, designer or brief needs it (for example the brief board in
   Adflow, after the user agrees).

## Platforms and options

| Platform | Script | Default | Options |
|---|---|---|---|
| Google review | `google_review.py` | white card, 5 stars, "2 weeks ago", Like and Share row, letter avatar | `--stars`, `--date`, `--meta "Local Guide · …"`, `--likes`, `--owner "…" --owner-date`, `--no-actions`, `--lang en\|nl\|de\|fr`, `--invert` |
| Trustpilot review | `trustpilot_review.py` | card with initials avatar, star colour by score (1 red … 5 green), Useful, Share and flag row | `--title`, `--stars`, `--date`, `--country`, `--reviews`, `--experience`, `--label "…"` or `--verified`, `--useful`, `--reply --company --company-logo --reply-date`, `--no-actions`, `--border`, `--lang en\|nl\|de\|fr`, `--invert` |

Shared options: `--avatar` (a photo path or a name from [scripts/avatars/](scripts/avatars/), AI-generated invented
people: fine as a stand-in, never to make an invented review look real), `--blur-name` or `--blur-name last` (for real
reviews without consent to show the name), `--max-lines`, `--width`, `--scale`, `--no-shadow`, `--square` (square corners, so the card looks like a cropped screenshot; not on by default), `--video`, `--start`,
`--end`, `--position top|center|upper-left`, and `--batch file.json` for many at once: a JSON list of objects with the
same fields (`name`, `comment`, `out`, optional `title`, `stars`, `date`, `video`, `start`, `end`, `theme`, …).

Dates and the Local Guide line are typed as they should appear, in the language of the card; `--lang` only translates
the fixed labels (Like, Share, Useful, Verified, owner and company reply headers).

## Output

One PNG per review (transparent background around the card, ready for any editor or design tool) or an `.mp4` with the
card burned in, plus a short line to the user with the file paths and what to check: the review text against the
source, the name (or the blur), the star rating and the timing on the video. Next step: the editor or designer places
the PNG, or the video goes to review.

---
name: native-overlay
description: Render a familiar phone or platform screen as a transparent PNG or straight onto a video, as a native-looking hook in ads. Covers the iPhone notification (single or stacked), an iPhone Notes note with checklist, an email in iPhone Mail (opened or as an inbox row), the Google search box with autocomplete suggestions, Instagram poll, quiz and emoji-slider stickers with results, and the TikTok search bar or "Others searched for" line. Use for "make an iPhone notification", "push notification overlay", "Notes app screenshot", "email screenshot", "Google search bar with suggestions", "Instagram poll sticker", "TikTok search hook", or when a script or brief opens with one of these screens. Not for comments, posts or chats (use `comment-overlay`), not for reviews or rating badges (use `review-overlay`), and not for cutting the video (use `video-montage`).
---

# Native overlay

Turns a short piece of content into a screen people recognise from their own phone: a notification, a note, an email,
a Google search, an Instagram poll or a TikTok search. Output is a transparent PNG for the editor or designer, or a
finished video with the overlay burned in. It serves the production step of the
[ad pipeline](../../references/ad-pipeline.md): after the script or brief, when a video or static opens with a native
screen as the hook.

Everything runs locally with the scripts in [scripts/](scripts/). The fonts ship with the skill in
[scripts/fonts/](scripts/fonts/) (Inter, Roboto, TikTok Sans, all OFL). The iPhone screens use the Mac's own SF Pro
when it is there and fall back to Inter elsewhere, sized so lines break in the same places. Emoji come from the
computer's own emoji font; render on a Mac when the iPhone look matters. `tiktok_comment.py`, `instagram_comment.py`
and `instagram_question.py` in the scripts folder are shared helpers; for those overlays use `comment-overlay`.

## Steps

1. **Get the content.** Ask for what is missing:
   - which screen: iPhone notification, Notes, Mail, Google search, Instagram poll/quiz/slider, TikTok search
   - the exact text: notification title and body, note title and items, email sender, subject and body, the typed
     search query and the suggestions, the poll question, options and percentages, the TikTok search term
   - optional: app name and icon (only the brand's own or one the user supplies), time, language, dark mode, a video
     and when the overlay appears (for example 0 to 3 s)
   Use real data only. A notification, order, email or poll result that looks like proof (an order, a delivery, a
   sales number, a vote) must match something that really happened. Suggestions in a search box must be phrased as
   real searches, not as claims about the brand. Never put another company's logo or app icon on the overlay.

2. **Check the environment once.** `python3 -c "import PIL"` must work (else `pip3 install pillow`); for video also
   `ffmpeg -version`. Run the scripts from this skill's folder.

3. **Render.** Without `--video` you get a PNG; with `--video in.mp4` the video with the overlay burned in, plus the
   PNG next to it. Size scales to the video width automatically (designed for 1080 px wide).

   ```bash
   python3 scripts/ios_notification.py --app "Brand" -t "Your order is on its way" -b "..." --icon icon.png -o notification.png
   python3 scripts/ios_notification.py --app "Brand" -t "..." -b "..." --stack 3 --lang nl -o stack.png
   python3 scripts/notes_app.py -t "Things I wish I knew" -b "- [x] First\n- [ ] Second\n- Third" --header --lang nl -o note.png
   python3 scripts/email_mail.py -n "First Last" -s "Subject" -b "..." --lang nl -o mail.png
   python3 scripts/email_mail.py -n "First Last" -s "Subject" -b "..." --inbox -o inbox.png
   python3 scripts/google_search.py -q "best shampoo for" -s "best shampoo for curly hair" "best shampoo for dry hair" -o search.png
   python3 scripts/instagram_poll.py -q "Does this work on curly hair?" --options "Yes!" "No" --votes 72 28 -o poll.png
   python3 scripts/instagram_poll.py --quiz -q "..." --options "A" "B" "C" --correct 1 --chosen 1 --votes 20 70 10 -o quiz.png
   python3 scripts/instagram_poll.py --slider -q "..." --emoji 😍 --value 0.85 --average 0.7 -o slider.png
   python3 scripts/tiktok_search.py --term "shampoo for curly hair" --lang nl -o tiktok_line.png
   python3 scripts/tiktok_search.py --search -q "shampoo for" -s "shampoo for curly hair" "shampoo for dry hair" -o tiktok_search.png
   python3 scripts/ios_notification.py --app "Brand" -t "..." -b "..." --video in.mp4 -o out.mp4 --start 0 --end 3
   ```

4. **Show the result** to the user (open the PNG or a frame of the video) and adjust on their feedback with the
   options below. Do not change the measured sizes in the scripts to "improve" the look.

5. **Hand over.** Put the PNG or video where the editor, designer or brief needs it (for example the brief board in
   Adflow, after the user agrees).

## Screens and options

| Screen | Script | Default | Options |
|---|---|---|---|
| iPhone notification | `ios_notification.py` | frosted card, letter icon, title, body, "now" | `--app`, `-t`, `-b`, `--icon`, `--avatar` (messaging look), `--time`, `--layout modern\|classic`, `--stack 1-3`, `--opacity`, `--no-frost` (video), `--max-lines`, `--lang`, `--invert` |
| iPhone Notes | `notes_app.py` | white note, date, bold title, body | `-t`, `-b` (`- [ ]`/`- [x]` checklist, `- ` bullets, `## ` headings), `--body-file`, `--date`, `--header` (yellow "< Notes" bar), `--lang`, `--invert` |
| iPhone Mail | `email_mail.py` | opened message with initials avatar, "To: me", subject, body | `-n`, `-s`, `-b`, `--body-file`, `--avatar`, `--inbox` (one unread row), `--date`, `--time`, `--to`, `--read`, `--lang`, `--invert` |
| Google search | `google_search.py` | search box with typed query and cursor, suggestions with the completion in bold | `-q`, `-s` (list), `**bold**` marking, `--max-suggestions`, `--no-cursor`, `--blink` (video), `--invert` |
| Instagram poll, quiz, slider | `instagram_poll.py` | poll with results | `--quiz` (`--correct`, `--chosen`), `--slider` (`--emoji`, `--value`, `--average`), `--options`, `--votes`, `--no-results`, `--style`, `--accent`, `--invert` |
| TikTok search | `tiktok_search.py` | "Others searched for" bar under the video | `--term`, `--style feed\|comments`, `--search` (search page with `-q`, `-s`), `--label`, `--max-suggestions`, `--no-cursor`, `--lang`, `--invert` |

Shared options: `--video`, `--start`, `--end`, `--position top|center|upper-left`, `--scale`, `--width`,
`--no-shadow`, `--square` (square corners, so it looks like a cropped screenshot), `--blur-name` where a name is
shown, and `--batch file.json` for many at once (a JSON list of objects with the same fields and `out`).

The iPhone, Instagram and TikTok screens only exist inside the apps, so their sizes come from the apps' design metrics,
not from a measured page; the Google search box was measured on google.com.

## Output

One PNG per overlay (transparent background, ready for any editor or design tool) or an `.mp4` with the overlay burned
in, plus a short line to the user with the file paths and what to check: the text against the source, that any proof
(order, delivery, result) is real, and the timing on the video. Next step: the editor or designer places the PNG, or
the video goes to review.

---
name: comment-overlay
description: Render a realistic social comment, post or chat as a transparent PNG or straight onto a video, for "reply to comment" ads, objection handling and word-of-mouth hooks. Covers the TikTok reply bubble, Instagram comment and question sticker, Facebook comment, YouTube comment, Reddit comment or post, X post, Threads post, and whole chats in WhatsApp, iMessage and Instagram DM (also a story reply). Use for "make a TikTok comment bubble", "reply to comment sticker", "Instagram comment overlay", "Facebook comment", "YouTube comment", "Reddit post", "tweet", "WhatsApp chat", "iMessage conversation", "Instagram DM", "put this comment on the video", or when a script or brief opens with a comment or message on screen. Not for reviews (use `review-overlay`), not for notifications, notes, search bars or polls (use `native-overlay`), not for writing the comment or the hook itself (use `video-voorzet` or `title-hook-written`) and not for cutting the video (use `video-montage`).
---

# Comment overlay

Turns a comment, a post, a chat (or a question and answer) into an overlay that looks like the real platform UI: same font, sizes,
line breaks, colours and shadow, calibrated pixel by pixel on screenshots of the apps. Output is a transparent PNG for
the editor, or a finished video with the overlay burned in. It serves the production step of the
[ad pipeline](../../references/ad-pipeline.md): after the script or brief, when a video opens with a customer comment.

Everything runs locally with the scripts in [scripts/](scripts/). The fonts ship with the skill in
[scripts/fonts/](scripts/fonts/) (TikTok Sans, Inter, Roboto, all OFL). X, Threads and the chats use the Mac's own SF Pro
when it is there and fall back to Inter elsewhere, sized so lines break in the same places. Emoji come from the computer's own emoji
font: Apple Color Emoji on a Mac (the iPhone look), Noto Color Emoji on Linux (install `fonts-noto-color-emoji` if it
is missing), Segoe UI Emoji on Windows. On Linux and Windows the emoji therefore look like Android or Windows emoji,
not like iPhone emoji; render on a Mac when the iPhone look matters.

## Steps

1. **Get the content.** Ask for what is missing:
   - platform: TikTok, Instagram comment, Instagram question, Facebook, YouTube, Reddit, X, Threads, or a chat in
     WhatsApp, iMessage or Instagram DM (then the whole conversation: who says what, in order)
   - the username (or name), and the comment text exactly as it should appear (keep the customer's spelling)
   - for a question sticker: the question and the answer, and a style
   - optional: a profile photo, a video to put it on, and when it appears and disappears (for example 0 to 3 s)
   Take real comments from the brand's research in Adflow or from the brief; never invent a "customer" comment and
   present it as real. If the user wants an invented one, say it is invented.

2. **Check the environment once.** `python3 -c "import PIL"` must work (else `pip3 install pillow`); for video also
   `ffmpeg -version`. Run the scripts from this skill's folder.

3. **Render.** Pick the script for the platform (table below). Without `--video` you get a PNG; with `--video in.mp4`
   you get the video with the overlay burned in, plus the PNG next to it. Size scales to the video width
   automatically (designed for 1080 px wide; 1080x1920 and 1080x1080 both work).

   ```bash
   python3 scripts/tiktok_comment.py -u "username" -c "Does this work on curly hair? 😊" -o comment.png
   python3 scripts/instagram_comment.py -u "username" -c "Does this work on curly hair? 🔥" -o comment.png
   python3 scripts/instagram_question.py -q "Does this work on curly hair?" -a "Yes, it does!" -o question.png
   python3 scripts/facebook_comment.py -n "First Last" -c "Does this work on curly hair?" --time 9h -o comment.png
   python3 scripts/tiktok_comment.py -u "username" -c "..." --video in.mp4 -o out.mp4 --start 0 --end 3
   python3 scripts/youtube_comment.py -n "@username" -c "..." --likes 128 --replies 12 --lang nl -o yt.png
   python3 scripts/reddit_comment.py -n "username" -c "..." --score 128 -o reddit.png
   python3 scripts/x_post.py -n "First Last" -u username -c "..." --likes 87 --views 2400 -o x.png
   python3 scripts/threads_post.py -u username -c "..." --likes 87 -o threads.png
   python3 scripts/whatsapp_chat.py -m in "Does this work on curly hair?" 10:41 -m out "Yes! 😊" 10:43 --header --contact "First Last" --background -o wa.png
   python3 scripts/imessage_chat.py --chat chat.json --lang nl -o imessage.png
   python3 scripts/instagram_dm.py --chat chat.json --story-reply story.jpg --seen -o dm.png
   ```

4. **Show the result** to the user (open the PNG or a frame of the video) and adjust on their feedback with the
   options below. Do not change the calibrated sizes in the scripts to "improve" the look.

5. **Hand over.** Put the PNG or video where the editor or the brief needs it (for example the brief board in
   Adflow, after the user agrees).

## Platforms and options

| Platform | Script | Default | Options |
|---|---|---|---|
| TikTok reply bubble | `tiktok_comment.py` | white, fixed width, text flows down | `--invert` (black), `--avatar`, `--header "..."` (own header line, `{user}` = name), `--max-lines`, `--fit` (shrink for short text) |
| Instagram comment | `instagram_comment.py` | white, shrinks to fit, full width once the text wraps | `--invert`, `--avatar`, `--sub "..."` (own "Replying to" line), `--fixed`, `--max-lines` |
| Instagram question sticker | `instagram_question.py` | style `black` | `--style black\|grey\|purple\|blue` |
| YouTube comment | `youtube_comment.py` | letter avatar, @handle, time, text, likes, Reply | `--likes`, `--replies` ("12 replies" with thread line), `--verified`, `--time`, `--no-reply`, `--lang`, `--invert` |
| Reddit comment or post | `reddit_comment.py` | Snoo avatar, name · time, text, vote arrows, Reply, Share | `--post` (with `--sub`, `-t` title, `--comments`), `--score`, `--op`, `--time`, `--lang`, `--invert` |
| X post | `x_post.py` | grey avatar, name, @handle · time, text, reply/repost/like/views | `-u` handle, `--verified`, `--replies`, `--reposts`, `--likes`, `--views`, `--no-actions`, `--invert` |
| Threads post | `threads_post.py` | grey avatar, username, time, text, like/reply/repost/share | `--verified`, `--likes`, `--replies`, `--reposts`, `--shares`, `--no-actions`, `--invert` |
| WhatsApp chat | `whatsapp_chat.py` | bubbles only, grouped like the app, time and ticks in the bubble | messages via `-m SIDE TEXT [TIME] [REACTION]` or `--chat file.json`; `--header --contact --status`, `--background`, `--day`, `--ticks`, `--invert`, `--lang` |
| iMessage chat | `imessage_chat.py` | blue/grey bubbles with tails, "Delivered" | same message input; `--header`, `--receipt delivered\|read\|none`, `--read-time`, `--invert`, `--lang` |
| Instagram DM | `instagram_dm.py` | gradient/grey bubbles, avatar at incoming groups | same message input; `--story-reply image.jpg`, `--seen`, `--header --status`, `--invert`, `--lang` |
| Facebook comment | `facebook_comment.py` | with like (1 and blue thumb), shrinks to fit; on a video it gets a white card behind it so "Like · Reply" stays readable | `--no-like`, `--likes 12`, `--time 45m`, `--avatar`, `--invert` (dark mode), `--background` (white card on a PNG too), `--transparent` (no card on video) |

Shared options: `--blur-name` (blurs the whole name or username) or `--blur-name last` (blurs only the last name; a
username without a space is blurred completely), for real comments without consent to show the name,
`--video`, `--start`, `--end`, `--position top|center|upper-left`, `--scale`, `--no-shadow` (all but the TikTok bubble), `--square` (square corners, so the card looks like a cropped screenshot; on Facebook it also adds the card behind the comment; the TikTok bubble and the question sticker keep their own shape), and `--batch file.json` for many at once: a JSON list of objects with the same fields
(`username`/`name`, `comment` or `question`/`answer`, `out`, optional `video`, `start`, `end`, `theme`, `style`).

Without `--avatar` every platform shows its own grey default profile icon. `--avatar` takes a path to a photo or a
short name from [scripts/avatars/](scripts/avatars/): 13 realistic profile photos of men and women aged 21 to 72
(`man-24-straat`, `man-30-hond`, `man-35-vakantie`, `man-35-vakantie-b`, `man-45-fiets`, `man-67-tuin`,
`vrouw-21-spiegelselfie`, `vrouw-28-auto`, `vrouw-32-bruiloft`, `vrouw-40-met-dochter`, `vrouw-50-verjaardag`,
`vrouw-58-terras`, `vrouw-72-bank`). These are AI-generated, invented people: fine as a stand-in avatar, but never use
one to make an invented comment look like it came from a real customer.

## Output

One PNG per comment (transparent background, ready for any editor) or an `.mp4` with the overlay burned in, plus a
short line to the user with the file paths and what to check: spelling of the comment, the name, and the timing on
the video. Next step: the editor places the PNG, or the video goes to review.

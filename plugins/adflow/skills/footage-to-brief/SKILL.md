---
name: footage-to-brief
description: "Turn what a creator delivered into an editor brief. Starts from the creator brief in Adflow, reads and watches every delivered file (voice-overs, talking head, b-roll), compares it with the script and shots that were asked for, shows what is there and what is missing, and after approval writes a short editor brief under the same concept with the clips embedded. Use for 'maak een editor brief van deze bestanden', 'de creator heeft geleverd', 'editor brief op basis van wat is aangeleverd', 'is alles goed aangeleverd', 'wat mist er in de levering', 'the creator delivered, make the editor brief', 'check this delivery against the brief', or when the user pastes a link to a creator brief with delivered files. Not for a brief without delivered footage (use video-brief), not for sorting footage into boards (use broll-sort) and not for editing the video itself (use video-montage)."
---

# Footage to brief (S6, from creator delivery to editor brief)

Takes a creator brief with delivered files and brings it to an **editor brief** in Adflow. It serves the second half of
S6 in the [ad pipeline](../../references/ad-pipeline.md): the creator brief is done, the footage is in, and an editor
has to be able to start. The value is in the comparison: what was asked, what came in, and what to do about the gap.

## Two ways to use it
- **Check and brief** (default): all steps.
- **Check only:** the user just wants to know whether the delivery is complete ("is alles goed aangeleverd?"). Do
  steps 1 to 5 without the proposed variants, end with the verdict, and write no brief. Offer the editor brief in one line.

## Rules
- **The creator brief is the starting point.** Only the brief and the files together show what is missing.
- **Watch and listen, never guess.** Never judge a file from its name, thumbnail or summary description. Rules:
  [judging-video.md](../../references/judging-video.md).
- **One stop before writing.** The user sees the delivery check and decides how to fill the gaps. No brief before that.
- **The approved script stays as it is.** Changing lines, or adding ones the creator did not say, is the user's call.
- **The brand's handbook wins** over the layout in this skill. Only for names of files and variants it does not: those
  follow the brand's AI instructions, else [bronnen.md](../../references/bronnen.md#bestandsnamen-voor-elk-merk). Name a clash.
- **No half data.** Does Adflow fail to load something, try again; still failing, stop and say so.
- **Never change the text of the creator brief** or the files on its board. Only its status moves along (next rule).
- **Keep the statuses up to date** as in [statuses.md](../../references/statuses.md): creator brief In progress while
  something is missing, Review while the user judges a complete delivery, Done when they accept it; the concept In
  progress.
- **No brand data in this skill.** Brand rules come from the brand's AI instructions in Adflow and its handbook in Drive.

## Steps

1. **Find the creator brief.** What the user gives decides the route:
   - **A creator brief** (link, name or number): start.
   - **A concept:** look at the creator briefs under it. One with delivered files: take it and say so. Several: ask which.
   - **A board, folder or loose files:** ask which concept or creator brief they belong to. Is there no creator brief,
     compare with the script in the concept document and say that you did.
   - **Nothing delivered yet:** say so and stop. A brief without footage is `video-brief`.

2. **Read what was asked.** From the creator brief: the hooks, the body, the call to action, the shot list, and the
   number and kind of files. From the concept above it: number, dims (product, persona, angle, awareness, offer),
   key message, reference and pillar agreements. Read the comments on the brief too: a change agreed there counts.
   Then read the brand's AI instructions and its briefing handbook in Drive: they decide which variants you may propose.
   Is there already an editor brief under the concept, note it for the check in step 5; do not stop for it here.

3. **Go through every delivered file.** List them all with name, length and kind (voice-over, talking to camera,
   b-roll, photo), so nothing is skipped.
   - **Speech:** write out what is really said, from the transcript in Adflow. No transcript (common for a voice-over
     delivered as audio, or as a video with a black picture): transcribe it locally, for example with Whisper. An outside
     service only after the user's OK. Tone, accent and noise stay **not checked**.
   - **A transcript is a hint, not proof.** It mishears words, brand names and numbers, and can skip or invent a line. Use it
     to see which hooks and lines are there, never to reject a take on a single word. Before you call a line missing,
     check that no stretch of speech is left without text, and transcribe that file a second time. Do the two versions
     differ, or does a word matter (price, claim, product name), give the user the file and the seconds to listen to.
   - **Picture:** clips up to about 30 seconds: frame captures first (one per second), the per-second analysis only when in
     doubt. Longer clips: the analysis first, then frames of the moments that matter. Use the captures in Adflow, else grab
     them from the video link with ffmpeg. Look at sharpness, light, framing, text in the picture and whether the product
     is clearly visible. No frames possible: say the image quality was not checked.
   - **One clip can hold several shots.** Note the seconds per shot.
   - **Several takes** of the same line or shot: pick the best one and say why.
   - **Technical:** the number of files, aspect ratio and resolution against what the brief asks, sound present and
     clear where someone speaks, and no burned-in text, watermark or music the editor cannot remove.

4. **Compare, part by part.** Put every hook, every script line and every shot from the creator brief next to the files.
   Look for:
   - **Missing:** a hook, line or shot that is not there. First ask whether everything was uploaded; a number in a file
     name ("take 2") can point to a forgotten file.
   - **Different:** other words than the script. Does the brief allow own words, report only a changed meaning.
     Always as "sounds like", with the seconds, until the user has listened.
   - **Too short:** a clip that does not cover the spoken line it belongs to (compare the seconds). Check the total
     too: is there enough usable b-roll for the whole voice-over, without the parts where the creator looks at the camera?
   - **Not usable:** blurry, wrong format, noise, an old product or packaging, or another brand's name or
     logo large in the picture.
   - **Extra:** useful material nobody asked for.
   - **Claims to check:** a price, discount, number or health claim that is said in the footage. Compare it with the
     product page and the brand's rules. Does it clash with the concept (its offer, persona or pillar), name that too.

5. **Show the delivery check and stop.** One screen, in the user's language:

   ```
   Delivery: <n> files (<n> voice-over, <n> b-roll) for <concept number and name>

   | Asked | Delivered | Status |
   |---|---|---|
   | Hook A | voice-over 1, 0–6 s | ✅ |
   | Hook B | – | ❌ not recorded |
   | Shots: shaking, pouring | clip 3, 0–3 s and 4–8 s | ⚠️ hand covers the label while pouring |

   Verdict: <complete · usable with gaps · creator has to redo something>

   Please listen: <file, seconds, what it sounds like, what the script says>
   Not checked: <files, lines or qualities, with the reason>
   To check: <the 3 most important claims or clashes, and how many more there are>
   Existing editor brief: <link; add to it or make a new one? Leave out when there is none>

   Proposed variants:
   1. <which hook + body, how it opens>
   2. <...>

   Gaps, with my pick first:
   - Hook B: 1. as text on screen · 2. creator records it again · 3. leave this variant out
   ```

   Only list the lines that matter; put everything that is fine in one row. Propose only variants that can be made with
   what is there, plus the chosen fix. Wait for the user's choice. Offer a message to the creator in one line, and write it
   only when the user chooses to record or film again: exactly the missing lines or shots. Send nothing yourself.

6. **Write the editor brief** after approval, as an editor brief under the same concept, in the layout of the brand's
   editor briefing handbook. **Only without a handbook**, use these sections and keep it to what the editor needs:
   - **Assignment:** one or two sentences, number of videos, format, length, language.
   - **Example:** the reference from the concept, as an embed.
   - **Variants:** per variant its code, the voice-over or spoken take as embed, the text on screen, and the clips as
     embeds **in the order of the script**. No timestamps, no backup clips. Variants differ visibly in the first seconds.
   - **Script:** what is really said in the files, not the planned script. Lines nobody has listened to yet are marked `[check]`.
   - **Look out for:** only the gaps and how to solve them, and the lines to cut.
   - **Deliver:** file names, format and where to upload.

   Write it the way [adflow-documents.md](../../references/adflow-documents.md) says: headings and lists, no tables, no
   slash in the text. A title card for the first seconds: `title-hook-written`. New text you wrote yourself is marked
   as new in your message to the user.

7. **Read it back.** Open the brief again and check that all headings and lines are there and that every embed shows
   the right file. Fix what dropped out. Then set the statuses of the creator brief, the new editor brief and the concept.

8. **Ask what happens next, and stop.** Give the link to the editor brief, then one question:

   ```
   How do we go on?
   1. Hand it to an editor: I assign the brief, set it to to do and add a due date
   2. Claude makes a rough edit first (`video-montage`)
   3. Leave it as it is
   ```

   Put the option that fits best first and say why in one line. A rough edit fits an ad carried by b-roll with
   text on screen, music or a voice-over (with subtitles), as long as there is enough usable b-roll for the whole voice-over. An editor fits
   an ad with someone talking to camera, because `video-montage` drops the sound of the clips, and an ad that needs
   a voice-over cut in the middle.
   - **Hand over:** ask who, and by when. Show the person, state and due date in one line, and change them only after
     the user's OK. Set the person and the date on the editor brief only, never on the concept or the creator brief. Use the state name the
     brand's other briefs use for to do. Adflow may give only an ID for a person: match it through a brief
     you know is theirs, and when you are not sure, let the user pick the assignee in the brief. Never guess a person.
     Someone outside the Adflow account cannot be assigned: the user shares the brief with the Share button.
   - **Rough edit:** go on with `video-montage`, with this editor brief as the approved input. With a
     voice-over the user first listens to the voice track; then comes a storyboard. Nothing is uploaded without
     approval. The brief stays, so an editor can still finish the edit.

## Output
First the delivery check from step 5. After approval a short message: the link to the editor brief, the variants in one
line each, what is still missing or not checked, the text you wrote yourself, and the question from step 8.

Reusable b-roll from the delivery can go into the library with `broll-sort`; mention it only when there is some.

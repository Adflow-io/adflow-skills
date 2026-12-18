---
name: broll-sort
description: "Sort a brand's raw creator footage in Adflow into B-roll boards, so the right shots are easy to find for new ads (b-roll mashups, voice-over ads, edits). Reads the brand's existing boards first and reuses a B-roll structure if there is one, otherwise proposes one; classifies each video from its per-second analysis (never the thumbnail or file name), skips talking-to-camera footage, shows the plan as a table and only adds assets to boards after approval. Use for 'sorteer de b-roll', 'zet de creator footage in boards', 'orden de nieuwe footage', 'sort this footage into boards', 'organise the b-roll', 'sorteer de uploads van deze brief', or after a new batch of creator footage is uploaded or delivered on a brief. Not for editing videos (use video-montage), not for a shotlist of footage still to film (use broll-shotlist) and not for inspiration videos (use instagram-save or instagram-research)."
metadata:
  adbase: "true"
---

# B-roll sort (footage library, feeds S6 and after)

Sorts raw creator footage that is already in Adflow into **B-roll boards**, one board per kind of shot, so Claude and
the team can find the right shots for a new edit (`video-montage`, a b-roll mashup, a voice-over ad) without
watching everything again. It serves the footage side of the [ad pipeline](../../references/ad-pipeline.md): the
sorted boards are the source for briefs and edits from S6 on. It only adds assets to boards; it never edits, deletes
or renames footage. Run it again for every new batch.

## Rules
- **Stop at every decision.** Board structure, new boards and the final plan each wait for the user's OK.
- **Judge from the per-second analysis, never the thumbnail or file name.** Adflow keeps, per video, a visual
  description and transcript per second. The summary description, tags and thumbnail at the top of an asset are often
  wrong; the check on the audio (speech or only music) is reliable.
- **Only B-roll goes in.** Someone talking to camera (a testimonial, a talking head, a review) is spoken footage:
  skip it and list it separately. A video with a talking part and usable B-roll moments: add it, and name the seconds
  of the B-roll in the plan.
- **Adding is additive and has no undo.** An asset can sit on several boards, and adding it to one keeps its other
  boards. Check what is already on a board before adding, and never add without approval. Removing an asset from a
  board never deletes the asset.
- **Sort for reuse.** The point of the boards is that a shot is used again in a later ad. A board holds shots an
  editor can drop into any ad of that kind; footage that only fits one moment gets its own board, so the evergreen
  boards stay clean.
- **Names after what you see,** never after the creator, the shoot date or the file name.
- **The automatic B-Roll view is not a board.** Under Libraries Adbase fills a few views itself (B-Roll, A-Roll,
  Hooks, Raw footage). Use the B-Roll view to find candidate clips if you like, but never sort into it: boards cannot
  go under it. The root is a board the brand made itself.
- **No brand data in this skill.** Board names and structures live in the brand's Adflow workspace.

## Steps

1. **Brand and footage.** Ask for the brand, then which footage:
   - **a brief** (creator brief or editor brief, by link, name or number): read the assets delivered on that brief's
     board. They stay on the brief board; sorting only adds them to the B-roll boards as well. An editor brief's
     board often holds only the finished edits; then ask where the raw footage was uploaded (often an upload or
     import board next to it);
   - a board (for example an upload board or a creator's board);
   - an upload period ("everything uploaded this week");
   - specific assets (links or names).

   List the videos it covers with name and length, and say how many there are. Images are left out unless the user
   wants them sorted too.

2. **Read the brand's existing boards.** Look among the boards the brand made itself for one named B-roll (or
   similar) and the boards under it, and how many assets each holds. That board is the root: sort into it and under
   it, and never make a second one next to it. None yet: propose creating a board called B-roll (with the + next to
   Libraries) as the root, and wait for approval.
   - **A B-roll structure exists:** reuse it. Show it as a short tree and say you will sort into these boards. New
     boards are only proposed in step 4 when a group of shots really fits nowhere.
   - **None yet:** propose a structure, based on the brand's products (the Product dimension) and on what its ads
     need. Offer the ways to split, with the default first:

     ```
     How do we split the B-roll?
     1. Type of shot (default): holding, pouring, applying, product close-up, result, packaging
     2. Product first, then type of shot (for a brand with several products that look different)
     3. Moment in the ad: problem, use, result, proof
     4. Situation or pain point: morning routine, on the go, before bed
     5. Location: kitchen, bathroom, outdoors, car
     ```

     Then show the proposed tree for the chosen split, for example (made-up):

     ```
     B-roll
     └─ Bottle
        ├─ Holding (no face)
        ├─ Reaction (with face)
        ├─ Pouring
        ├─ Product close-up
        └─ Packaging
     ```

   - **Structure rules:** one B-roll board as the root (the existing one), under it at most 2 levels; 5 to 10 boards per level; names
     after what you see; never a board per creator. A board you expect to stay under 3 clips is better merged into a
     neighbour.
   - **Wait for approval, then create the new boards** (sub-boards under their parent). Create nothing else.

3. **Classify each video from its segments.** Read the per-second analysis of every video: the visual description and
   transcript per second.
   - **Use the analysis's own label per stretch first:** b-roll versus a-roll (someone talking to camera). It is
     usually right; check it against the visual description.
   - **Spoken footage** (someone talks to camera for most of the clip): skip, note it for the report.
   - **Finished edits** (an exported ad or hook variant with cuts, voice-over and text on screen): not raw B-roll,
     skip and note them.
   - **Proxies and audio files** (a low-resolution copy next to the original, a voice memo): skip; sort the original.
   - **Ignore stray transcript words on silent clips.** A clip without speech can still show a word or two in the
     transcript, often in another language; that is noise, not speech.
   - **B-roll:** pick the board or boards it fits. One asset may go into several boards when it shows several kinds of
     shot (for example pouring and a close-up); name the seconds for each.
   - **Judge reuse per clip.** A shot is reusable when it is not tied to one moment, one language or one person:
     - **Evergreen:** hands-only or product shots in a neutral setting, no text burned in, sound that can be muted.
       These go on the type-of-shot boards.
     - **Bound to a season or offer:** a holiday setting (Christmas tree, gift wrap), a bundle or promo pack, a sale
       sticker. Reusable only in that period or for that offer: a separate board named after the moment
       (for example Gifting / holidays, Bundle), not mixed into the evergreen boards.
     - **Bound to a language:** readable text in one language (a booklet page, a label, a sign). Note the language.
     - **Bound to a person:** a recognisable face. Usable only within the creator's usage rights; note it.
     - **Not reusable as B-roll:** text or graphics burned in, an old packaging or product version, shaky or too
       short (under about 2 s of steady image). Skip and note.
   - **Several takes of the same shot:** say which one looks best and why (sharper, steadier, better light, product
     clearly visible). Judge that on the frame captures, not on the analysis, which says nothing about sharpness.
   - **No analysis** (missing, pending or failed): never judge from the summary description or the thumbnail alone;
     in a test 4 of 16 such verdicts were wrong. Look at frame captures (about one per second) together with the
     description, and say in the plan that these clips were judged that way. Can't capture frames: leave the video
     out of this round and list it.

4. **Show the plan and get approval.** First check, for each target board, which of the assets are already on it;
   those rows are marked and not added again. Then show one table:

   | Asset | Board | Why (what is seen, seconds) | Reuse |
   |---|---|---|---|
   | clip name (link) | B-roll > Bottle > Pouring | pours into a glass, 0–6 s; best take of three | evergreen |

   Below the table: the skipped videos with their reason (spoken, no analysis, unusable), and any new board you
   suggest with the clips that would go in it. When most of the batch lands on one board that is already big, suggest
   splitting that board into sub-boards (by type of shot, with season- or offer-bound footage apart), so the editor can
   still find a shot there. Stop and wait. Change the plan as the user says.

5. **Add after approval.** Add the assets to their boards, in batches per board. Then read each board back and check
   that the assets are there. A board the user did not approve gets nothing.

6. **Report.** Short, per board: how many assets were added and which. Then what was skipped and why, and the new
   boards you suggest for a next round (with the clips that would go in them). Say that the boards are now the source
   for new edits with `video-montage` or a b-roll brief with `video-brief`.

## Output
Step by step: the footage list, the board tree (existing or proposed), the plan table, then the report. One screen
per step, no long explanations. After the report the user can ask for an edit from the sorted boards.

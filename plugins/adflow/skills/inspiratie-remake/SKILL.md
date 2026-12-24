---
name: inspiratie-remake
description: Turn one inspiration video (a viral organic reel, a competitor ad or a swipe, usually saved under Inspiration in Adflow) into an ad for a brand, fast, in three stops - a short breakdown with slot, product and one voorzet that stays close to the inspiration; the full script; then a lean concept and creator brief in Adflow. Use for "neem deze inspo over", "inspiratie overnemen", "remake deze video", "maak hier een ad van voor <merk>", or when the user pastes an Adflow link of an inspiration video (a saved item or an asset) and asks to use it. Not for several voorzetjes on a slot without an inspiration (use video-voorzet), not for finding inspiration videos (see organic-research) and not for editing footage (use video-montage).
---

# Inspiratie remake (S4 to S6, video)

Takes one inspiration video and brings it to a creator brief in Adflow with as few rounds as possible. It runs the
[ad pipeline](../../references/ad-pipeline.md) from the voorzet (S4) through the script (S5), the concept and the brief
(S6), but with defaults instead of menus: one slot, one product, one voorzet that stays close to the inspiration. The
user approves at three stops. It reuses the method of `video-voorzet`, `concept` and `video-brief`; this skill only
decides what to do by default and what to skip.

## Stop 1: breakdown, slot, product and voorzet [I]

1. **Read the inspiration.** Only an Instagram link? Save it first with `instagram-save`; it lands under
   Research > Inspiration. Do not upload it to a board as well. From an asset: read what is said (the transcript) and the caption first, and the per-second analysis only
   for the picture: the first three seconds and the moments that carry the proof. The full analysis is large; filter
   it instead of reading it whole. From a saved inspiration item: read its caption, transcript and findings (hook,
   message, offer, each with a timestamp); for the picture and the text on screen, look at frames from its video. The
   transcript can stop early: compare it with the length of the video, and say so when speech is missing. Rules: [judging-video.md](../../references/judging-video.md).
2. **Short breakdown**, one line each (section 2 of
   [inspiration-breakdown.md](../../references/inspiration-breakdown.md)):
   - **Hook:** what picture, text on screen and voice do in the first seconds.
   - **Proof:** what makes it concrete or believable.
   - **Pull:** what makes people react, save or buy.
   Name the angle the inspiration expresses, in your own words.
3. **Find the slot in what exists.** Read the brand's live values for Angle, Persona and Awareness in Adflow, and the
   pillars with their slot shortlists. Match the inspiration's angle to an existing angle value first; look under
   other wordings too (for example "restock", "back in stock", "sold out", "scarcity"). Never say an angle is missing
   before you have read the full list.
   - **Match:** use it, and pick the pillar whose shortlist holds the slot.
   - **No match:** pick the closest existing angle and say why. You may propose a new angle value next to it, as a
     suggestion. Never create a dimension value yourself.
4. **Pick one product with evidence.** Search the brand's research for the inspiration's angle: the research
   documents in Adflow and the brand's Research folder in Drive (see [bronnen.md](../../references/bronnen.md)), plus
   live performance when the angle is about sales. Pick the one product the evidence points to and give the evidence
   in one line with its source. Several equal candidates? Name two and ask. No evidence? Say so and ask the user which
   product.
5. **Check the product facts on the product page**: what it is, material, colour or variant, price. Never take a fact
   from the product name or from memory. A fact you cannot check gets `[check]`.
6. **Spoken language:** from the brand instructions in Adflow (languages, subtitles, markets). Nothing there? Use the
   language of the inspiration and say so.
7. **Write voorzet 0 [I]** with the rules of `video-voorzet` (*Inspiratievideo als basis*): it keeps the build of the
   hook per channel, takes over what was essential, and adapts what clashes with the brand. A number or claim taken
   over gets *verify before launch*. Do not write the four P and L voorzetjes; write them only when the user asks.

Show the output and **stop**. The user picks or corrects.

```
inspiratie: <account or asset name>  ·  angle in video: <angle>
hook: <one line>  ·  proof: <one line>  ·  pull: <one line>

slot: <persona> × <angle> × <awareness>  ·  pillar: <pillar>  ·  format: <format value>
angle: <existing value> (match | closest: <why>; new value proposed: <name>, not created)
product: <product, variant>  ·  evidence: <one line, source>
facts checked: <what the product page says>  ·  language: <spoken> (<source>)

0. [I] Hook: <text on screen and voice>
   Body: <3 to 5 beats>
   overgenomen: <what> · aangepast: <what into what> · verifiëren: <claim, if any>
```

## Stop 2: the full script

After the user picks or corrects the voorzet, write the full script: spoken lines only, in the spoken language, with
the humanizer pass of [humanizer-passes.md](../../references/humanizer-passes.md) and the persona friend test. No
picture or text on screen unless the user asks. Keep only the product facts the user kept; a line the user removed
stays out. Show the script and **stop**.

## Stop 3: lean concept and creator brief in Adflow

After the user approves the script, make both in one go, in the lean mode of `concept` and `video-brief`:

1. **Concept** under the pillar, with the existing dims from stop 1 (persona, angle, awareness, product, format and
   the others the pillar uses). Name: the idea in words, then the persona in brackets. The document holds only:
   - **Hypothesis:** one sentence.
   - **Reference:** the inspiration as an embed (a saved item embeds as it is, see
     [adflow-documents.md](../../references/adflow-documents.md)), with one line on what it is.
   - **Key message:** the core line of the script.
   - **Launch proposal:** from the brand instructions in Adflow and the pillar's adset plan.
   The brand's own concept format wins over this list when it has one.
2. **Creator brief** as a child of the concept, holding only:
   - **The brand's fixed header block** from its briefing handbook in Drive or its brand instructions in Adflow (for
     example type, deliverable, production, format, languages, naming, watch-outs), filled for this concept.
   - **Product:** name, variant and the checked facts, with the product page link.
   - **Example:** the inspiration as an embed.
   - **Script:** the approved script, unchanged.
3. Follow [adflow-documents.md](../../references/adflow-documents.md): no `/` in the text, headings and lists, write
   after the concept exists, and read both documents back.
4. **Set the statuses** of the concept and the brief as in [statuses.md](../../references/statuses.md). The user approved
   the script, not the brief: the brief is Backlog until they say the brief is good, then Todo.

## Output

After stop 3, a short chat summary: the concept number and name, the brief name, the dims attached, and the open
`[check]` points (for example the creator, a claim to verify before launch, a variant link). Next step for the user:
check the brief in Adflow and assign the creator. Ad copy is a separate step (`meta-copy`).

## Rules

- **Three stops, no more.** Do not ask questions the defaults answer; ask only when the evidence is missing or two
  options are equal.
- **Existing Adflow values first.** Angle, persona, product, format and pillar come from the live lists. Propose a new
  value at most; never create one.
- **Facts from the source.** Product facts from the product page, evidence from the research with its source,
  numbers from live data. Never from a product name or memory.
- **The angle of the slot stays leading.** The inspiration lends form and proof, not a new angle.
- **Lean.** No analysis, tags or alternatives in the concept or the brief. Detail the user did not ask for stays out.
- **No brand rules in this skill.** Language, naming and header blocks come from the brand's instructions and
  handbooks.

---
name: dimensions
description: "Manage a brand's dimensions and their values in Adflow: add, adjust, retire or clean up a value, and judge when a new value or dimension is worth it. Runs the dimension-hygiene checks (reuse, repeat, definition, owner) first, then makes the change additively. Use for 'voeg een persona/angle/offer toe', 'nieuwe dim-waarde', 'maak deze waarde aan', 'mijn dims opschonen', 'dubbele angles samenvoegen'. Not for the Format dimension (use format-audit and format-tag) and not for tagging ads."
metadata:
  adbase: "true"
---

# Dimensions

The dims are the building blocks the rest of the pipeline reads: `slots` plans with them and `concept` tags with them,
so a clean set of dimensions and values keeps the data worth steering on. This skill adds, adjusts, retires or cleans
up a value (or, rarely, a dimension), judged against [dimension-hygiene.md](../../references/dimension-hygiene.md), and
makes the change additively in Adflow. It does not tag ads.

## Steps
1. **Understand the change.** Add a value, adjust one, retire one, clean up a dimension, or add a dimension. Ask, do
   not guess which.
2. **Read first.** The brand's dimensions and their current values, and the brand's AI instructions (the owner and the
   brand's own definitions), see [bronnen.md](../../references/bronnen.md). Never guess what already exists.
3. **Adding a value — run the four checks** from [dimension-hygiene.md](../../references/dimension-hygiene.md): does it
   already exist under another name or spelling (then reuse it), will you make about five creatives with it, is there a
   short definition with what not to confuse it with, and has the owner agreed. A no on the first means reuse; a no
   elsewhere means hold and say what is missing. Create nothing on your own initiative.
4. **Make the change additively.**
   - **New value:** create it with its short definition (each value has its own document for this).
   - **Adjust a value:** change the name or the description, and warn that this changes every concept and ad already
     tagged with it. Keep the wording the owner chose where you can.
   - Never remove or rename a value another person relies on without the owner's say.
5. **Retire instead of delete.** A value that is no longer used: set its validity so it is no longer offered, rather
   than deleting it, so the history on tagged ads stays intact.
6. **Clean up.** On request, run the periodic tests from the reference (spread, volume, agreement): point out values
   that overlap, barely differ, or are too small, and propose which to keep and which to merge or retire. Where Adflow
   has no merge, say which value to keep and let the owner merge the rest by hand.
7. **A new dimension?** Walk the six tests in the reference first. Most ideas are a tag, a note or a field in the
   concept document, not a dimension. Only propose one when all six are a yes, and let the owner decide.

## Rules
- **Reuse before you create.** A value under another name or spelling is the same value.
- **Additive only.** Create, or adjust with care; never delete or overwrite what others made. The owner decides the
  doubtful cases.
- **No client data in this skill.** The brand's own definitions, its owner and its decisions live in the brand's AI
  instructions in Adflow, not here. The hygiene rules themselves live in
  [dimension-hygiene.md](../../references/dimension-hygiene.md); this skill points to them.
- **Not the Format dimension.** `format-audit` and `format-tag` own Format.
- **Every dimension needs a fallback and an owner** (see the reference). Flag when one is missing.

## Output
The change made in Adflow (a value created, adjusted or retired, or a dimension proposal), with its definition, plus a
short chat summary: what changed, what still needs the owner's call, and anything left to merge by hand. The values
flow on to `slots` and `concept`.

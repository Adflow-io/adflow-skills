---
name: pillar
description: Decide whether a theme or action should be a pillar in Adflow, and create it. First weighs when a pillar helps and when it does not, then picks the type (ongoing, or a time-boxed action with dates) and the dim value(s) that define it, and creates the pillar additively. Use for "maak een pillar", "nieuwe pillar voor X", "moet dit een pillar worden", "waar zet ik deze ads onder", or at the start of a new theme or action. Not for creating dim values (that is dim hygiene) and not for the adset plan (use meta-adset-plan).
metadata:
  adbase: "true"
---

# Pillar

A pillar groups everything of one theme or action in Adflow. It is defined by one or more **dim values**, and
everything carrying those values falls under it automatically, so you see the theme together, how much is done, and
how it performs. In the [pipeline](../../references/ad-pipeline.md) the pillar is the container that sits around the
work: the concepts and ads made with `slots` and `concept` live under it. This skill first decides whether a pillar
is the right move, and only then creates it. When the user names no theme, it proposes pillar candidates from the
brand's dims, concepts and winners first, so the user picks from what already exists instead of starting from a blank
page.

## What a pillar is
A pillar is a theme or action, set by one or more values from the brand's dims (the main values). Concepts, briefs,
ads, assets and results that carry those values fall under it on their own. The defining dim differs per brand: a
campaign or action, a persona, an angle, an offer, a category, a creator or a location, or a combination. The scope
is free: a pillar can be broad (a whole campaign) or a slice (a campaign for one location).

Two types:
- **Ongoing (always-on):** a fixed persona, angle, offer or category you keep making ads for. No dates.
- **Time-boxed action:** a promo or season with a start and an end date.

## When to make a pillar
Make one when:
- several concepts or ads fall under one theme and you want to plan and measure them together
- you want to set the agreements for the theme once, for everyone who works under it
- you want to see progress and performance per theme

Do **not** make one when:
- it is one standalone ad or test → make a plain concept with `concept`, no pillar
- the theme is already covered by a pillar → it falls under that one through the dims, so do not duplicate
- there is no clear defining dim yet → settle that first

On a "do not" case, create nothing: say why and propose the alternative.

## Steps
1. **Understand the theme — or suggest one.**
   - The user names a theme or action → use it, and whether it is ongoing or time-boxed with a start and end. Go to
     step 2.
   - No theme named → do not guess one. Read the dims and their values, the concepts, and the live winners (see
     [bronnen.md](../../references/bronnen.md)), and propose a short list of pillar candidates (see *Suggesting a
     pillar*). Let the user pick before you go on.
2. **Read first.** The existing pillars and the dims in Adflow (see [bronnen.md](../../references/bronnen.md)). If a
   pillar already covers the chosen theme, stop and point to it instead of making a new one.
3. **Judge when wel / when not** with the rules above. On a "do not" case, propose the alternative (a plain concept,
   or the existing pillar) and stop here.
4. **Pick the type.** Ongoing (no dates) or a time-boxed action. For an action, set the start and end in the brand's
   local time (follow the brand's rules, see [bronnen.md](../../references/bronnen.md)). Say so when the dates are
   missing or look wrong.
5. **Pick the defining dim value(s).** Reuse values that already exist. A value that does not exist yet is flagged and
   only created after the user confirms the name — additive, see
   [dimension-hygiene.md](../../references/dimension-hygiene.md). Never remove or replace values on other pillars or
   concepts.
6. **Create the pillar** additively: a clear name (the theme in words), the type and its dates, and the defining dim
   value(s). Leave the shortlist, the messaging and the launch structure empty unless the brand works that way or the
   user asks for it — they are optional and brand-specific. Brand launch rules (campaign and adset names, markets,
   languages) live in the brand's AI instructions, not here.
7. **Show the user** what was created: the name, the type, the dates, the dim value(s) it is defined by, and anything
   still to confirm. Next step: concepts under it with `slots` and `concept`, and an adset plan with `meta-adset-plan`.

## Suggesting a pillar
When the user names no theme, propose candidates instead of asking an open question. A good candidate is work that
already exists but is not grouped yet, or a push that is coming up. Read before you propose, never guess. Sources:
- **Dims.** A dim value (an angle, a persona, an offer or a campaign) that already carries several concepts or ads but
  sits under no pillar. Grouping it is the quickest win.
- **Concepts.** A cluster of concepts that share a value or a theme with no pillar around them.
- **Winners.** A value that carries live winners (judged on spend first, per creative family, not one ad or one
  country) is worth a pillar to scale.
- **Upcoming actions.** An offer with dates, or a seasonal angle such as a sale, is a time-boxed pillar waiting to
  happen.

Show at most ~6, as a table, sorted by how much is already there. Mark the type, and flag a value that would still
have to be created. Create nothing: the user picks one (or names their own theme), and only then you go to step 2.
Suggesting is not deciding — like `slots`, this proposes and the user chooses.

| Suggested pillar | Type | Defining dim value | Already there | Why |
|---|---|---|---|---|
| … | ongoing / action | … | e.g. 5 concepts, 12 ads, carries a winner | one line |

## Rules
- **Additive only.** Create; never rename, delete or overwrite a pillar, a dim or a value someone else made.
- **No client data in this skill.** Client knowledge lives in Adflow and the brand handbooks.
- **The defining dim differs per brand.** Do not force one dimension; use what marks the theme for that brand.
- **Optional parts stay optional.** Shortlist, messaging and launch structure are not required, and are brand-specific.
- **Brand launch rules live in the brand's AI instructions**, not in this skill.

## Output
A pillar in Adflow (name, type, dates, and the dim value(s) that define it), or — on a "do not" case — no pillar and a
clear alternative. Plus a short chat summary and the next step for the user: concepts with `slots` and `concept`, and
the adset plan with `meta-adset-plan`.

---
name: document-research
description: "Save research for a brand as a document in Adflow, in one fixed format and in the brand's own language, and tag it with the brand's dimensions so it shows up as Research on the matching pillars and concepts. Use for 'zet dit in een research doc', 'maak hier een research doc van', 'documenteer deze research', 'leg deze research vast', or when research was done (web, reviews, prices, data from the team) that has to be kept. Not for the concept itself (use concept) and not for analysing customer reviews (use review-research). Lean output."
---

# Document research

Research that we do for a brand (web research, reviews, prices, data from the team) has to be findable for the whole
team. This skill puts that research in one fixed format in a document in Adflow and tags it with the brand's
dimensions, so it shows up as Research on the pillars and concepts it belongs to. It serves the research stage that
comes before `slots` in the [ad pipeline](../../references/ad-pipeline.md).

The doc is written in the brand's research language (step 2), in the format below. Clients can have access to the brand in Adflow, so write as if the
client reads everything in the doc.

## What does and does not belong in a research doc
- **Yes:** the research itself and what we take from it (angles, messaging, ideas, claims that can or cannot be made).
- **No:** sparring about one specific concept or one specific ad (for example headlines for one static, feedback on an
  image the user uploads). That stays in the chat or goes to the concept in Adflow (see `concept`).
- Not sure? Ask briefly.
- **One topic per doc.** Does the chat cover several topics (for example discolouration and prices)? Make several
  docs.

## Steps
1. **Look for what is already there.** Find the brand in Adflow and search its documents for research on the same topic.
   - Same topic found? Ask whether to add to that doc or make a new one. When adding, edit in place, put the new
     findings under their own date and leave the rest as it is.
   - Look at where the earlier research docs are. Is there a board for research? Put the new doc there. Several boards
     that could fit? Ask once and use the answer for the rest of the chat. No such board? Put the doc in the library
     without a board and say so in the report. Never create a board without asking.
2. **Choose the language of the doc.** Take the first source that gives an answer:
   1. What the user asks for in this chat.
   2. A line in the brand's AI instructions in Adflow that literally says in which language research or internal
      documents are written. The language of the ads, the markets, the briefs or the instructions themselves is not an
      answer.
   3. The language of the brand's earlier research docs.
   4. Nothing found? Ask once in which language the team wants its research, and offer to save the answer in the
      brand's AI instructions. After a yes, add one literal line there and leave the rest as it is:
      `Language for research and other internal documents: English`. Rules that are already there for one document type
      (for example concepts or briefs) keep going first. Then nobody has to be asked again.
3. **Write the doc** in the format below. Name: `Research – [Onderwerp] ([Naam], DD-MM-JJJJ)`.
   - Naam is who did the research. Does the data come from someone else (for example a sheet from a colleague)? Then
     it is that person.
   - Datum is the day the research was done.
   - Example: `Research – Prijzen in de markt (Anna, 26-11-2026)`
4. **Create it in Adflow** as a document of the brand, with real headings, lists, tables and links. Is an ad, asset or
   saved inspiration from Adflow part of the research? Embed it in the doc instead of only naming it.
   - Links can land as plain text (`[name](https://...)`) when the doc is created. Read the doc back right away. Is a
     link plain text? Insert that whole block again (list, paragraph or table) and delete the old one, then the link
     works. Replacing only the text does not fix it.
5. **Tag it with dimensions.** Read the brand's live dimensions and their values first, never guess them.
   - Choose only values the research is really about: the product, persona, angle or offer that is the subject of the
     doc. A value that is only mentioned in passing does not count. A few right values beat many loose ones, because
     every value makes the doc show up in more places.
   - Is the research made for one pillar? Tag it with that pillar's main values, so it falls under the pillar.
   - Clear match? Tag it and name the values in the report. In doubt between values? Ask.
   - General research (for example the whole market) can go without values. Say so in the report.
   - No fitting value? Leave it out and name it in the report as a suggestion. Never create a value here; that is
     what `dimensions` is for.
6. **Check and report.**
   1. Read the new doc back: is the format right, are the tables intact and the links clickable, are the right values on it, is
      there no concept sparring in it?
   2. Report in a few lines (see Output).

## Format of the doc
The headings below are the Dutch version. In another language, translate the headings and labels too. In English:
`By`, `Date`, `Insight`, `Translation to ads`, `Watch out`. The name always starts with `Research –`, so every doc
stays findable.

```
# Research: [onderwerp]

Door: [naam] (met Claude als Claude heeft meegeholpen; bij data van een collega: "[naam] (data), uitwerking [naam] (met Claude)")
Datum: [dag maand jaar]

## Inzicht
The research itself.
- Start with one or two sentences: what is the question and where does the info come from.
- Then the findings in themes (### per theme), with bullets.
- A link to the source at every point. Short customer quotes stay verbatim.
- Data from a sheet: copy the table (with links) and put "Wat valt op" under it.
- Say honestly what is missing (for example "Reddit kwam niet boven", "geen volledig onderzoek").

## Vertaling
Ideas for angles, messaging, etc.
- Per angle a ### heading, one sentence on why, and 2 to 3 example lines.
- A heading "Let op" for claims that still have to be checked or are not allowed.
```

## Writing rules
- The chosen language, simple (around age 10 reading level), short sentences. Customer quotes stay in their own
  language.
- No em dashes. No inflated sales talk. (The dash in the doc name is part of the naming pattern.)
- Only facts that are in the source. Own conclusions belong in Vertaling, not in Inzicht.
- Claims (for example "lasts longer", "waterproof", numbers sold): say in Vertaling whether they are on the website or
  in the data. If not, put them under "Let op".
- Refer to other research docs when they connect (for example "zie Research – Prijzen").

## Output
A short report to the user:
- the name of the doc, as a link to Adflow, the board it is in and the language (and where that choice came from);
- the dimension values on it, and any value that was missing;
- what is in it: Inzicht and Vertaling in a few bullets;
- what the user still has to check (claims under "Let op", missing sources, anything the client should not see).

Next step: `slots` to turn the angles from Vertaling into concept slots.

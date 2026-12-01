---
name: meta-launch-prep
description: "Prepare an Adflow launch for Meta: read the launch, fill the gaps per cell (creative, copy, url, target), with the ad set and the reference ad taken from the brand's AI instructions in Adflow. When those instructions say nothing yet about launching, first helps set up a launch section there (where the ad set comes from, one fixed reference ad per market, copy rules), and only then preps the launch. Use when someone says 'prep deze launch', 'zet de launch klaar', 'vul de targets in', 'prepare this launch', or shares an Adflow launch URL (…/launch/queue?launch=…) without saying what to do. Never publishes. Meta only. Not for creating new ad sets (use meta-adsets), writing ad copy (use meta-copy) or partnership ads after launch (use meta-partnership-ads)."
---

# Meta launch prep

A launch in Adflow is a set of cells: one ad per creative per market. Before it can go to Meta, every cell needs a
creative, copy, a url and a **target**: the ad set it lands in plus a **reference ad**, whose settings (identity,
url parameters, call to action, creative enhancements) the new ad copies. This skill fills those gaps, using the
brand's AI instructions in Adflow as the rulebook. It is the last step before live in the
[pipeline](../../references/ad-pipeline.md), after `meta-copy`.

> **Core:** the rules for launching differ per brand and live in the brand's **AI instructions** in Adflow, not in
> this skill (see [bronnen.md](../../references/bronnen.md)). Each brand has **its own** reference ad. Never reuse
> another brand's reference ad or ad set, and never guess one: when the instructions are empty, set them up first
> (step 2).

## Fixed rules
- **Never publish.** This skill stops when the launch is ready in Drafts. Sending to Meta is the user's call.
- **Say what you will set, then wait for the user's OK.** Show the plan per cell before writing anything.
- **Change the AI instructions only after the user approved the exact text.** They are shared by everyone working
  on the brand. Edit in place: add or update the launch section, never replace the whole document.
- **Only add to existing ad sets.** Is the ad set from the concept or the instructions missing in Meta? Stop for
  that cell and point to `meta-adset-plan` and `meta-adsets`.
- **Copy and url come from the concept.** A cell without copy: check the copy attached to the concept. None: point
  to `meta-copy`. Do not write copy in this skill.
- **Never guess a launch place.** It comes from the concept (its launch proposal or launch place section) or from
  the rules in the AI instructions. Both silent or in conflict: ask.

## Steps

### 0. Check the connections
- Adflow connection, and the brand of the launch is in the list of brands. Missing: stop and say so.
- Optional: the Meta Ads MCP, to check the reference ad's settings in step 2. Without it, say that you could not
  check them and go on.

### 1. Read the launch
1. Take the brand and launch ID from the URL (`…/brands/<brand>/launch/queue?launch=<launch>`).
2. Read the launch: its state, concepts and unsent cells, with per cell the market, dims, state and gaps
   (creative, copy, url, target). Note what was already sent.
3. Read each concept: its document (launch proposal or launch place section), attached copy and pillar
   agreements. A launch place that only says "follow the launch handbook" counts as no launch place: use the rules
   from step 2.
4. Show a short table: cell (ad name) → market → gaps. No gaps at all: say so and skip to step 5.

### 2. Check the brand's AI instructions
Read the brand's AI instructions (they come with every concept read). Look for a launch section that answers:

| Question | Example of a good answer |
|---|---|
| Which campaign per market? | One fixed sales campaign per region, named `AFL_<REGION>_Sales_CBO` |
| Which ad set? | The ad set from the concept's launch proposal; or a rule such as "no promo, offer or proven angle → the general test ad set" |
| Which reference ad? | One fixed ad per market (or one for all markets), by name and ID |
| What does the copy look like? | Languages per market, fallback language, naming of the copy |

**All answered:** use them and go to step 3.

**Missing or incomplete:** say which questions are open and help set them up before prepping:
1. **Look for existing rules first.** A launch handbook in the brand's Drive folder (`title contains '<Brand>'`
   and `title contains 'launch'`), the launch place in recent concepts, the campaigns and ad sets in the ad account.
   Rules you find there are the starting point; do not invent a structure.
2. **Pick a reference ad per market**, from the brand's own campaigns (the ones Adflow manages, usually prefixed
   `AFL`). A good reference ad:
   - is active and sits in the campaign the launches go into, preferably in the general test ad set;
   - was launched through Adflow (the brand's standard ad naming) and is recent;
   - is a plain brand ad: not a partnership ad, not a catalog ad, not a boosted post;
   - has the brand's url parameters and the right Page and Instagram identity (check with the Meta Ads MCP when it is
     there).
   Propose one with its name, ID and why, plus one alternative. The user picks. Show each with its
   reference ad card (below).
3. **Draft the launch section** in English, short, in this shape:

   ```
   Prep launch Meta
   Campaign: <campaign per market>
   Ad set: <where it comes from: the concept's launch proposal, and the fallback rule>
   Reference ad: <ad name> (ID <id>) for <markets>
   Copy: <languages per market, if the brand runs more than one>
   ```
4. Show the draft and wait for the user's OK. Then add it to the AI instructions and read them back.

**Reference ad card.** Every time you propose or use a reference ad (here and in step 3), show:
- a link to the ad in Ads Manager:
  `https://adsmanager.facebook.com/adsmanager/manage/ads?act=<ad account id>&selected_ad_ids=<ad id>`;
- what the new ads take over from it, read from its creative with the Meta Ads MCP:
  - identity: Facebook Page and Instagram account (by name), plain brand ad or partnership;
  - call to action;
  - url parameters, exactly as they are;
  - Advantage+ creative enhancements that are on (all others off);
- what it does **not** pass on: the creative, the copy, the link and the ad set come from the launch cell.

Flag every difference with the brand's rules (other url parameters than the launch handbook, enhancements the
brand does not want, another identity). Without the Meta Ads MCP, give the link and say the settings are unchecked.

### 3. Fill the gaps per cell
1. **Target:** ad set from the concept, else the rule from step 2; reference ad from step 2 (per market). Check that
   the ad set exists in the ad account and is active or scheduled; refresh the campaign list once if it is missing.
2. **Copy and url:** from the copy attached to the concept, in the cell's language. Missing: note it, point to
   `meta-copy`.
3. **Creative:** a cell without a creative: look for ready creatives on the concept's brief boards. None: note it.
4. Show the plan as a table, with the reference ad card under it, and wait for the OK:

   | Ad | Market | Ad set | Reference ad | Copy | Still open |
   |---|---|---|---|---|---|

### 4. Set and check
1. Set the targets (and creatives or copy where found) for the approved cells, with each cell's current revision.
2. Read the launch back. Every cell should be without gaps. Report the warnings per cell.
3. Launch still in preparation and all cells complete: ask whether to move it to Drafts. Do that only after a yes.

### 5. Output
- The table from step 3, now with the result per cell (set, or what is still open and which skill solves it).
- Whether the AI instructions changed, with the added text.
- Next step for the user: check the launch in Adflow and send it to Meta. If the brand needs approval before ads go
  live (see the AI instructions), say so.

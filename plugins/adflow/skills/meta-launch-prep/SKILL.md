---
name: meta-launch-prep
description: "Prepare an Adflow launch for Meta: read the launch, fill the gaps per cell (creative, copy, url, target) and pick the adset and reference ad per ad, following the brand's own adset mapping in its AI instructions in Adflow and the pillar's adset plan. When the instructions say nothing yet about launching, first helps write the brand's launch rules there (how ads map to adsets, one reference ad per market), and only then preps the launch. Use when someone says 'prep deze launch', 'zet de launch klaar', 'vul de targets in', 'prepare this launch', or shares an Adflow launch URL (…/launch/queue?launch=…) without saying what to do. Never publishes. Meta only. Not for planning or creating adsets (use meta-adset-plan and meta-adsets), writing ad copy (use meta-copy) or partnership ads after launch (use meta-partnership-ads)."
---

# Meta launch prep

A launch in Adflow is a set of cells: one ad per creative per market. Before it can go to Meta, every cell needs a
creative, copy, a url and a **target**: the adset it lands in plus a **reference ad**, whose settings (identity,
url parameters, call to action, creative enhancements) the new ad copies. This skill fills those gaps per ad. It is
the last step of the adset chain in the [pipeline](../../references/ad-pipeline.md): `meta-adset-plan` plans the
adsets, `meta-adsets` creates them, this skill puts the ads in. It runs after `meta-copy`.

> **Core:** how ads map to adsets **differs per brand**. One brand maps by pillar, another by offer or landing
> page, another by angle. That mapping lives in the brand's **AI instructions** in Adflow and in the pillar's
> **adset plan**, never in this skill (see [bronnen.md](../../references/bronnen.md)). The skill applies the
> brand's mapping to what each ad **actually is**: its link, its attached copy, its dims and its pillar.

## Two references, do not mix them up
| | What it is | Who uses it |
|---|---|---|
| **Reference adset** | The adset whose settings a new adset copies | `meta-adset-plan`, `meta-adsets` |
| **Reference ad** | The ad whose settings a new ad copies: identity, url parameters, call to action, enhancements | this skill |

Adflow also needs the adset the reference ad sits in. When the target adset is another one, pass the reference ad's
own adset as its reference adset; the ad still lands in the target adset.

## Fixed rules
- **Never publish.** This skill stops when the launch is ready in Drafts. Sending to Meta is the user's call.
- **Say what you will set, then wait for the user's OK.** Show the plan per ad before writing anything.
- **No defaults for the mapping.** `meta-adset-plan` may fall back to defaults for a plan, because a plan is checked
  before anything exists. Picking the adset per ad is the last step before live, so here a missing mapping means
  asking, never assuming a structure.
- **Change the AI instructions only after the user approved the exact text.** They are shared by everyone working
  on the brand. Edit in place: add or update the launch section, never replace the whole document.
- **Only existing adsets.** An adset that is missing in Meta, or still Concept or Akkoord in the pillar's adset
  plan, is not a target. Stop for those ads and point to `meta-adset-plan` or `meta-adsets`.
- **Copy and url come from the cell.** A cell without copy: check the copy attached to the concept. None: point to
  `meta-copy`. Do not write copy in this skill.
- **Stop on a conflict.** When the concept document and the ad disagree (another url, another offer, another
  product), or two sources point to different adsets, show both and ask.
- **Each brand its own reference ad.** Never reuse a reference ad or adset of another brand.

## Steps

### 0. Check the connections
- Adflow connection, and the brand of the launch is in the list of brands. Missing: stop and say so.
- Meta Ads MCP: needed to check the reference ad (step 2) and the adsets. Without it, say what stays unchecked and
  go on with the adset list from Adflow.

### 1. Read the launch
1. Take the brand and launch ID from the URL (`…/brands/<brand>/launch/queue?launch=<launch>`). No URL? Tell the user
   where to get it: the concept in Adflow → step 3 Launch → tab Drafts → the Copy link button next to the launch.
2. Read the launch: its state, concepts and unsent cells. Per cell note the market, the dims, the attached copy (name
   and url), the saved target and the gaps (creative, copy, url, target). Note what was already sent.
3. Read each concept: its document (launch proposal or launch place section), its pillar and the pillar agreements,
   including the `Adset plan` block when there is one.
4. Show a short table: ad → market → url → copy → gaps. No gaps at all: say so and skip to step 5.

### 2. Check the brand's launch rules
Read the brand's AI instructions (they come with every concept read). Look for a launch section that answers:

| Question | What a good answer looks like |
|---|---|
| Which campaign per market? | A campaign name or pattern per market |
| How does an ad map to an adset? | The brand's own rule: by pillar, by offer or landing page, by angle, a fixed order of types, or a mix |
| Which reference ad? | One fixed ad per market (or one for all), by name and ID, with the adset it sits in |
| What does the copy look like? | Languages per market, fallback language |

**All answered:** use them and go to step 3.

**Missing or incomplete:** say which questions are open and help write them down before prepping:
1. **Find how this brand already works.** A launch handbook in the brand's Drive folder (`title contains '<Brand>'`
   and `title contains 'launch'`), the adset plans in the pillars, the launch place in recent concepts, and how the
   live adsets are named and filled in the ad account. Describe the pattern you see (for example "one adset per
   pillar" or "one adset per offer plus a general test adset").
2. **Ask how the brand maps ads to adsets**, with that pattern as the proposal. Do not fill in a structure yourself.
3. **Pick a reference ad per market**, from the brand's own campaigns (the ones Adflow manages, usually prefixed
   `AFL`). A good reference ad:
   - is active and sits in the campaign the launches go into;
   - was launched through Adflow (the brand's standard ad naming) and is recent;
   - is a plain brand ad: not a partnership ad, not a catalog ad, not a boosted post;
   - has the brand's url parameters and the right Page and Instagram identity.
   Propose one plus one alternative, each with its reference ad card (below). The user picks.
4. **Draft the launch section** in English, short:

   ```
   Prep launch Meta
   Campaign: <campaign per market>
   Adset mapping: <the brand's rule, in the order the sources count>
   Reference ad: <ad name> (ID <id>, in adset <adset name>) for <markets>
   Copy: <languages per market, if the brand runs more than one>
   ```
5. Show the draft and wait for the user's OK. Then add it to the AI instructions and read them back.

**Reference ad card.** Every time you propose or use a reference ad (here and in step 3), show:
- a link to the ad in Ads Manager:
  `https://adsmanager.facebook.com/adsmanager/manage/ads?act=<ad account id>&selected_ad_ids=<ad id>`;
- the adset it sits in;
- what the new ads take over from it, read from its creative with the Meta Ads MCP:
  - identity: Facebook Page and Instagram account (by name), plain brand ad or partnership;
  - call to action;
  - url parameters, exactly as they are;
  - Advantage+ creative enhancements that are on (all others off);
- what it does **not** pass on: the creative, the copy, the link and the adset come from the launch cell.

Flag every difference with the brand's rules (other url parameters than its launch rules, enhancements the brand
does not want, another identity). Without the Meta Ads MCP, give the link and say the settings are unchecked.

### 3. Pick the adset and fill the gaps per ad
1. **Adset.** Collect what each source says, in this order:
   1. the brand's adset mapping (step 2);
   2. the pillar's adset plan;
   3. the concept's launch place;
   4. the ad itself: its url, its copy, its dims (offer, campaign, angle, product).
   Apply the brand's mapping to the ad itself. The concept document is a hint, not the answer: a launch place that
   only says "follow the handbook" adds nothing, and the url in the concept can be older than the copy on the cell.
   Sources that disagree: stop and ask (fixed rules).
2. **Check the adset.** It exists in the ad account, is active or scheduled, and sits in the campaign from step 2.
   Refresh the campaign list once if it is missing. In the pillar's adset plan its status must be Aangemaakt, or the
   adset must already be live. Otherwise: point to `meta-adsets` and leave the ad open.
3. **Reference ad** from step 2, for the ad's market, with its own adset as reference adset when that differs from
   the target.
4. **Copy and url:** from the copy on the cell or attached to the concept, in the cell's language. Missing: note it,
   point to `meta-copy`.
5. **Creative:** a cell without a creative: look for ready creatives on the concept's brief boards. None: note it.
6. Show the plan, with the reference ad card under it, and wait for the OK:

   | Ad | Market | Url | Copy | Dims that decide | Adset | Why | Still open |
   |---|---|---|---|---|---|---|---|

   *Why* names the rule from the mapping that picked the adset, for example "links to an offer page" or "pillar P2".

### 4. Set and check
1. Set the targets (and creatives or copy where found) for the approved cells, with each cell's current revision.
2. Read the cells back: adset, reference ad, reference adset, url and copy as planned, no gaps, and the warnings per
   cell.
3. Launch still in preparation and all cells complete: ask whether to move it to Drafts. Do that only after a yes.
4. When the user corrects an adset, ask whether the brand's mapping in the AI instructions should change too, and
   show the new text before you write it.
5. **Update the statuses** of the concept and its briefs as in [statuses.md](../../references/statuses.md). Prepared in
   Drafts is not live, so nothing goes to Done yet. Set the briefs and the concept to Done only when the launch shows that every planned
   ad arrived in Meta and no brief is open. The user sends the launch: when they say it is sent, or when step 1 shows
   ads that were already sent, read the launch again and update then.

### 5. Output
- The table from step 3, now with the result per ad (set, or what is still open and which skill solves it).
- Whether the AI instructions changed, with the added text.
- The status changes, in one line, and files that still need an approval in Adflow.
- Next step for the user: check the launch in Adflow and send it to Meta. If the brand needs approval before ads go
  live (see the AI instructions), say so.

---
name: meta-launch-prep
description: "Take an Adflow launch for Meta from uploaded creatives to live: fix the grouping, fill the dims, copy and url, pick the adset and reference ad per ad by the brand's own launch rules, and after an explicit yes launch the ads live or paused. Works for creatives from a brief and for loose files from an agency or head office. No launch rules for the brand yet? Helps write those first. Use when someone says 'prep deze launch', 'zet de launch klaar', 'groepeer deze ads', 'vul de dimensions in', 'vul de targets in', 'launch deze ads', 'prepare this launch', or shares an Adflow launch URL (…/launch/queue?launch=…) without saying what to do. Meta only. Not for planning or creating adsets (use meta-adset-plan and meta-adsets), writing ad copy (use meta-copy), managing dimension values (use dimensions) or partnership ads after launch (use meta-partnership-ads)."
---

# Meta launch prep

A launch in Adflow is a set of cells: one ad per creative per market. Before it can go to Meta, every cell needs a
creative, copy, a url and a **target**: the adset it lands in plus a **reference ad**, whose settings (identity,
url parameters, call to action, creative enhancements) the new ad copies. This skill checks the grouping, tags the
ads, fills those gaps and, when the user says so, launches. It is the last step of the adset chain in the
[pipeline](../../references/ad-pipeline.md): `meta-adset-plan` plans the adsets, `meta-adsets` creates them, this skill
puts the ads in.

It needs only the launch link. Creatives from a brief usually arrive grouped and tagged, so steps 2 and 3 are quick
checks. Loose files usually need both.

> **Core:** how ads map to adsets **differs per brand**. One brand maps by pillar, another by offer or landing
> page, another by angle. That mapping lives in the brand's **AI instructions** in Adflow and in the pillar's
> **adset plan**, never in this skill (see [bronnen.md](../../references/bronnen.md)). The skill applies the
> brand's mapping to what each ad **actually is**: its link, its attached copy, its dims and its pillar, if it has one.
> **A pillar is optional.** No pillar: skip that source and go on. Never ask for one just to launch.

## Two references, do not mix them up
| | What it is | Who uses it |
|---|---|---|
| **Reference adset** | The adset whose settings a new adset copies | `meta-adset-plan`, `meta-adsets` |
| **Reference ad** | The ad whose settings a new ad copies: identity, url parameters, call to action, enhancements | this skill |

Adflow also needs the adset the reference ad sits in. When the target adset is another one, pass the reference ad's
own adset as its reference adset; the ad still lands in the target adset.

## Fixed rules
- **Launch only after an explicit yes to the launch question** (step 7). An OK on the grouping or on the plan is not a
  yes to launch.
- **Say what you will set, then wait for the user's OK.** There are two of these: the grouping (step 2, only when
  something changes) and one plan for everything else (step 5).
- **Link everything you name.** Campaigns, adsets, ads, creatives and launches are clickable links that open in Meta
  or Adflow, in tables too. See [links.md](../../references/links.md).
- **Keep it short.** One table and one question at a time. Skip a step silently when there is nothing to fix.
- **Look, do not guess from file names.** Start with the description, language and size of each file in Adflow, then
  look at the image. Video: the transcript and a few frames, not the full video. Not sure: ask.
- **Fill only empty dims, with existing values.** A dim that already has a value stays; report it when you disagree.
  No value fits: leave it open and point to `dimensions`.
- **No defaults for the mapping.** `meta-adset-plan` may fall back to defaults for a plan, because a plan is checked
  before anything exists. Picking the adset per ad is the last step before live, so here a missing mapping means
  asking, never assuming a structure.
- **Change the AI instructions only after the user approved the exact text.** They are shared by everyone working
  on the brand. Edit in place: add or update the launch section, never replace the whole document.
- **Only existing adsets.** An adset that is missing in Meta, or still Concept or Akkoord in the pillar's adset
  plan, is not a target. Stop for those ads and point to `meta-adset-plan` or `meta-adsets`.
- **Existing copy only.** Use the copy on the cell, then the copy attached to the concept, then a fitting one from the
  Copy library. None: point to `meta-copy`. Do not write copy in this skill.
- **Stop on a conflict.** When the concept document and the ad disagree (another url, another offer, another
  product), or two sources point to different adsets, show both and ask.
- **Each brand its own reference ad.** Never reuse a reference ad or adset of another brand.

## Steps

### 0. Check the connections
- Adflow connection, and the brand of the launch is in the list of brands. Missing: stop and say so.
- Meta Ads MCP: needed to check the reference ad (step 4) and the adsets. Without it, say what stays unchecked and
  go on with the adset list from Adflow.
- Ad account of the brand in Adflow. Not connected or expired: give the user the link to connect it,
  `https://flow.adflow.io/brands/<brand>/settings/ads`, with the brand ID from the launch URL filled in. Go on with
  steps 2 and 3 and the copy; adsets and launching wait until it is connected. Check again when the user says it is.

### 1. Read the launch
1. Take the brand and launch ID from the URL (`…/brands/<brand>/launch/queue?launch=<launch>`). No URL? Tell the user
   where to get it: the concept in Adflow → step 3 Launch → tab Drafts → the Copy link button next to the launch.
2. Read the launch: its state, concepts and unsent cells. Per cell note the market, the dims, the attached copy (name
   and url), the saved target and the gaps (creative, copy, url, target). Note what was already sent.
3. Read each concept: its document (launch proposal or launch place section), its pillar and the pillar agreements,
   including the `Adset plan` block when there is one.
4. Show a short table: ad → market → url → copy → gaps. Nothing missing
   does not mean ready: the grouping and the dims are not in these gaps, so always check steps 2 and 3. All in order
   and every target set: go to step 7.

### 2. Check the grouping
One design is one ad, with every size and language in it. Each language runs in its own market.
1. Read the files of every ad in this launch (the launch itself does not list them). Compare them and find designs that are split over several ads, and files in the wrong market.
   Same picture with another text, offer or hook is another design, not another size. The same creative in another
   launch of the concept is not a duplicate: look at this launch only.
2. Nothing wrong: go to step 3 without asking.
3. Otherwise show the proposal and wait for the OK:

   | Ad | Files (size, language) | Market | Now | Change |
   |---|---|---|---|---|

4. Put the right files in one ad per design, for the markets that ad already has, with each cell's current revision, and read the cells back.
5. The ads whose files moved are now duplicates. You cannot remove them from a draft: list them and ask the user to
   remove them in Drafts (three dots → Remove from draft). Leave them out of every next step, the launch included.

A market that the ad does not have yet cannot be added this way (typical when each language is its own ad). Ask the user to drag that market to the right
ad in Drafts, then read the launch again.

### 3. Propose the dims
Before the adset, because a brand may map on a dim such as angle or offer.
1. Read the brand's dims with their values and definitions, and the dims each creative already has.
2. Per creative, propose a value for every empty dim, from what is shown and said in it. The concept counts only when
   it is about this creative; a concept that just holds an uploaded batch says nothing about the dims.
3. A dim without any values in Adflow stays open. Say it once for all ads, not per ad.
4. Do not write yet: the values go into the plan of step 5.

### 4. Check the brand's launch rules
Read the brand's AI instructions (they come with every concept read). Look for a launch section that answers:

| Question | What a good answer looks like |
|---|---|
| Which campaign per market? | A campaign name or pattern per market |
| How does an ad map to an adset? | The brand's own rule: by pillar, by offer or landing page, by angle, a fixed order of types, or a mix |
| Which reference ad? | One fixed ad per market (or one for all), by name and ID, with the adset it sits in |
| What does the copy look like? | Languages per market, fallback language |

**All answered:** use them and go to step 5.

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

**Reference ad card.** Every time you propose or use a reference ad (here and in step 5), show:
- a link to the ad in Ads Manager ([links.md](../../references/links.md));
- the adset it sits in;
- what the new ads take over from it, read from its creative with the Meta Ads MCP:
  - identity: Facebook Page and Instagram account (by name), plain brand ad or partnership;
  - call to action;
  - url parameters, exactly as they are;
  - Advantage+ creative enhancements that are on (all others off);
- what it does **not** pass on: the creative, the copy, the link and the adset come from the launch cell.

Flag every difference with the brand's rules (other url parameters than its launch rules, enhancements the brand
does not want, another identity). Without the Meta Ads MCP, give the link and say the settings are unchecked.

### 5. Pick the adset and fill the gaps per ad
1. **Adset.** Collect what each source says, in this order:
   1. the brand's adset mapping (step 4);
   2. the adset plan: with the pillar, or made in this chat;
   3. the concept's launch place;
   4. the ad itself: its url, its copy, its dims, the proposed ones included (offer, campaign, angle, product).
   Apply the brand's mapping to the ad itself. The concept document is a hint, not the answer: a launch place that
   only says "follow the handbook" adds nothing, and the url in the concept can be older than the copy on the cell.
   Sources that disagree: stop and ask (fixed rules).
2. **Check the adset.** It exists in the ad account, is active, scheduled or published on pause, and sits in the campaign
   from step 4. On pause: say that the ads will not run until the adset is switched on.
   Its location must cover the ad's market: Adflow does not warn when a German ad goes into an adset for the
   Netherlands. Location not readable without the Meta Ads MCP: say it is unchecked.
   Refresh the campaign list once if it is missing. An adset that was just published can take a few minutes to show up
   in Adflow: wait and refresh again before you call it missing. In the pillar's adset plan its status must be
   Aangemaakt, or the adset must already be live. Otherwise leave the ad open: no adset plan yet, point to
   `meta-adset-plan`; planned but not created, or created but not published, point to `meta-adsets`. Offer to go on with that skill now, and come back to this launch once the
   adset is published. Aangemaakt can also be an unpublished draft, and a draft is not a target yet.
3. **Reference ad** from step 4, for the ad's market, with its own adset as reference adset when that differs from
   the target.
4. **Copy and url:** from the copy on the cell or attached to the concept, in the cell's language. Read the text itself:
   Adflow does not report a Dutch copy on a German cell as a gap. Another language than the market: treat it as missing,
   unless the brand's fallback language allows it. A missing translation: point to `meta-copy`. Missing: propose a
   copy from the Copy library that fits the product, angle and offer of the ad, with its landing page. None fits: note
   it, point to `meta-copy`.
5. **Creative:** a cell without a creative: look for ready creatives on the concept's brief boards. None: note it.
6. Show the plan, with the reference ad card under it, and wait for the OK:

   | Ad | Market | Dims (new in bold) | Copy | Url | Adset | Why | Still open |
   |---|---|---|---|---|---|---|---|

   *Why* names the rule from the mapping that picked the adset, for example "links to an offer page" or "pillar P2".
   Say it when filling dims will change ad names: Adflow builds the name from the dims.

### 6. Set and check
1. Write the approved dims first. Files of one design that are still separate creatives in the library get the same dims.
2. Read the launch again, because the dims can change names and revisions. Then set the copy, creatives and targets for
   the approved cells, with each cell's current revision.
3. Read the cells back: dims, adset, reference ad, reference adset, url and copy as planned, no gaps, and the warnings
   per cell.
4. Launch still in preparation and all cells complete: ask whether to move it to Drafts. Do that only after a yes.
5. When the user corrects an adset, ask whether the brand's mapping in the AI instructions should change too, and
   show the new text before you write it.

### 7. Launch
1. Only complete cells with copy in the right language can launch. Show what is ready, and what stays behind and why:

   | Ads | Markets | Adsets | Landing pages |
   |---|---|---|---|

2. The brand needs approval before ads go live (see the AI instructions) and it is not there yet: say so and stop.
3. Ask one question, in the user's language, with the real number: **"24 ads ready. Launch live or paused? (default:
   live)"** Live ads can spend right away.
   - "Yes", "launch" or "live" as the answer: launch active.
   - "Paused": launch paused.
   - Unclear, or a question back: do not launch, ask again.
   The user already said live or paused earlier: still show the table, and ask only for the yes.
4. Launch exactly the cells in that table, into their saved targets, with the status the user chose. Always pass the
   status: Adflow launches paused when it is left out. A cell that changed after the table: show it again first.
5. Queued is not live. Read the launch again: its sent list shows per ad pending, arrived or failed with the reason.
   Still pending: normal for up to about five minutes, so check again, and otherwise report it as "still being sent". Never launch a cell
   again before you know that the first try failed.
   After a second try, Drafts can still show "Failed" from the first one. Look at the newest entry in the sent list and
   at the ad in Meta, and tell the user, so nobody launches it twice.
   Failed on missing advertiser and payer information: Meta requires both on adsets in the EU, and older adsets often
   lack them. Name the adset and ask the user to fill in advertiser and payer there in Ads Manager, or to pick another
   adset. Never fill in those names yourself. Then ask before you launch again.
6. No permission to launch, or the user says no: the launch stays ready in Drafts, and the user launches it there with
   the paper plane icon.
7. **Update the statuses** of the concept and its briefs as in [statuses.md](../../references/statuses.md). Done only
   when the sent list shows that every planned ad arrived in Meta, live or paused, and no brief is open. Ready in
   Drafts, still being sent or failed is not Done. The user launches it in Drafts themselves, or step 1 shows ads that
   were already sent: read the launch again and update then.

### 8. Output
- One table with the result per ad: live, paused, ready in Drafts, or what is still open and which skill solves it.
- Duplicates the user still has to remove from the draft.
- Whether the AI instructions changed, with the added text.
- Launched paused: say that Adflow cannot switch them on from here. The user does that in Meta Ads Manager, or through
  the Meta Ads MCP when it is connected.
- The status changes, in one line, and files that still need an approval in Adflow.

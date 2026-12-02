---
name: meta-scaling-dashboard
description: "Build a live media buying dashboard for one brand as a private claude.ai Artifact. It pulls Meta spend and ROAS over the last 3, 5 and 7 days, optionally adds shop revenue for a blended ROAS, and gives a green, grey or red scaling advice with a budget percentage per CBO campaign and per ABO adset, from ROAS tiers the user sets once on the page. Use when someone says 'maak een scaling dashboard', 'media buying dashboard', 'wanneer moet ik opschalen', 'scaling sheet', 'op- en afschalen per campagne', or asks for a dashboard to check budgets a few times a week. Meta only. Never changes budgets in Meta itself, and is not for creative performance (use the performance data in Adflow) or for planning adsets (use meta-adset-plan)."
---

# Meta scaling dashboard

This skill builds one page per brand that tells a media buyer, at a glance, which budgets to scale up, hold or scale
down, and by how much. It is a private Artifact on claude.ai with live data: Meta spend, purchases and ROAS over the
last 3, 5 and 7 days, an optional blended ROAS from the shop, and a scaling advice per budget based on ROAS tiers the
user sets once. It serves the feedback step **E** of the [pipeline](../../references/ad-pipeline.md): the user checks
it on fixed days and acts on it in Ads Manager. The page is built from
[dashboard-template.html](dashboard-template.html), styled in the Adflow design system (keep that styling; only the
config block changes per brand).

## Fixed rules
- **Read only.** The skill and the page never change a budget, status or setting in Meta. The user does that.
- **One budget, one advice.** CBO campaign: the advice is on the campaign. ABO campaign: the advice is per adset with
  its own budget. Never advise on an adset inside a CBO campaign.
- **The user owns the tiers.** Break-even, target, tiers, the advice window and check days are set on the page and
  saved there. The skill proposes defaults; it does not decide them.
- **No client data in the repo.** Account IDs, names and numbers go into the published page only, never into this
  skill or the template.
- **Never invent a connector shape.** Call a tool once in the session to see its real answer before the page relies
  on it.

## Steps

### 1. Find the ad account
1. Ask which brand, if it is not clear.
2. Find the brand's Meta ad account through the Meta Ads connector (the list of ad accounts). Pick the one whose name
   matches the brand. If two match, ask. If none is queryable, say why and stop.
3. Note the account ID and its currency.

### 2. Check the data once in the session
Call the Meta Ads connector's ad entities read for this account twice, at `campaign` and at `adset` level, for the
last 3 days, filtered to active entities, with the fields the template asks for (id, name, campaign id and name,
status, daily and lifetime budget, amount spent, purchases, purchase value). Check that:
- the answer has the entities under `ad_entities` (the template parses it as a list, or as a JSON string of a list);
- CBO campaigns carry a budget and their adsets do not; ABO adsets carry their own budget.
If the shape is different, adapt `parseEntities` and `meta` in the template copy before publishing, and say so.

### 3. Shop revenue (optional)
Look in the session for a shop connector (Shopify or another shop system) that the user has connected.
- **None:** leave `fetchShopRevenue` as it is. The page shows Meta ROAS and says no shop is connected.
- **One is connected:** read its tool schema, run one read for the last 3 full days, and write the body of
  `fetchShopRevenue(mcp, days, since, until)` so it returns total net revenue as a number. Use the connector's
  display name in `mcp.callTool`. Add the server and tool to the page's capabilities (step 5).
Ask the user once whether other paid channels (Google, marketplace ads) should count in blended ROAS. If yes, they
fill "Overige ad spend per dag" on the page.

### 4. Propose the tiers
Ask the user for break-even ROAS and target ROAS, or read them from the brand's AI instructions in Adflow if they are
written there (see [bronnen.md](../../references/bronnen.md)). If the user does not know them, explain in two lines
how to get break-even (1 ÷ contribution margin before ad spend) and propose the defaults below. They fill the page's
setup form, which the user confirms with Opslaan.

| From ROAS | Budget | Meaning |
|---|---|---|
| 0 | −30% | far below break-even, cut hard |
| 0.8 × break-even | −15% | just below break-even |
| break-even | 0% | hold |
| target | +20% | above target |
| 1.2 × target | +40% | far above target, push |

Default window: 3 days (the user can switch to 5 or 7 on the page). Default minimum spend for a verdict: about one day of the smallest budget. Default check
days: Monday, Wednesday, Friday. Tell the user to judge a change only after the attribution window has passed and
not to react to a single day.

### 5. Build and publish the page
1. Copy [dashboard-template.html](dashboard-template.html) to a scratch file. Replace `{{BRAND}}`,
   `{{META_SERVER}}` (the display name of the Meta Ads connector in this session, exactly as the session names it),
   `{{AD_ACCOUNT_ID}}` and `{{CURRENCY}}`. Fill `fetchShopRevenue` if step 3 found a shop.
2. Publish it as an Artifact with these capabilities:
   - `mcp` with the Meta Ads connector and its ad entities tool, plus the shop connector and its tool if used;
   - `db` (the saved settings live in the document `config/settings`) and `user`.
3. If the user gave tiers in step 4, write them to `config/settings` in the page's database after publishing
   (fields: `breakEven`, `target`, `window`, `minSpend`, `extraSpendPerDay`, `checkDays` as weekday numbers with
   Sunday 0, `tiers` as a list of `{min, pct}`). Read the document back once to confirm.
4. Tell the user the page asks once for permission to use the connectors.

### 6. Hand over
Give the link and a short reading of today's state: the account advice and the two or three budgets with the
strongest signal. Then say what the user does next.

## Output
A private Artifact link, plus in the chat:
- account: spend, Meta ROAS, blended ROAS (or "no shop connected"), advice;
- the budgets that need action today, each with its advice and new daily budget;
- what was not checked (for example: no shop connector, a campaign with a lifetime budget).

Next: the user opens the page on the check days, changes the budgets in Ads Manager, and adjusts the tiers on the page
when the plan no longer fits. To share it with a client, the user shares the Artifact; the client sees the data
through their own Meta connector.

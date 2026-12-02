---
name: meta-scaling-dashboard
description: "Build or update a live media buying dashboard for one brand as a private claude.ai Artifact. It pulls Meta spend with ROAS or CPA for yesterday and the last 3, 5 and 7 days, optionally adds shop revenue for a blended ROAS, and gives a scale up, hold, scale down or wait advice with the new daily budget per CBO campaign and per ABO adset, from tiers the user sets once on the page. Use when someone says 'maak een scaling dashboard', 'media buying dashboard', 'wanneer moet ik opschalen', 'scaling sheet', 'op- en afschalen per campagne', 'update mijn scaling dashboard', 'pas mijn scaling dashboard aan', or asks for a dashboard to check budgets a few times a week. Meta only. Never changes budgets in Meta itself, and is not for creative performance (use the performance data in Adflow) or for planning adsets (use meta-adset-plan)."
---

# Meta scaling dashboard

This skill builds one page per brand that tells a media buyer, at a glance, which budgets to scale up, hold, scale
down or leave alone for now, and by how much. It is a private Artifact on claude.ai with live data: Meta spend with
ROAS or CPA for yesterday and the last 3, 5 and 7 days, an optional blended ROAS from the shop, the last budget change
per budget, and an advice per budget from tiers the user sets once. It serves the feedback step **E** of the
[pipeline](../../references/ad-pipeline.md): the user checks it on fixed days and acts on it in Ads Manager. The page is
built from [dashboard-template.html](dashboard-template.html), styled in the Adflow design system. Keep that styling;
only the config block changes per brand. The basis stays simple on purpose: one screen, a few settings, one advice
per budget.

## Fixed rules
- **Read only.** The skill and the page never change a budget, status or setting in Meta. The user does that.
- **One budget, one advice.** CBO campaign: the advice is on the campaign. ABO campaign: the advice is per adset with
  its own budget. Never advise on an adset inside a CBO campaign.
- **The user owns the settings.** ROAS or CPA, break-even, target, tiers, window, minimum spend, minimum daily
  budget, waiting time and check days are set on the page and saved there. The skill proposes defaults.
- **No client data in the repo.** Account IDs, names and numbers go into the published page only, never into this
  skill or the template.
- **Never invent a connector shape.** Call a tool once in the session to see its real answer before the page relies
  on it.
- **Same link on an update.** An existing dashboard is updated in place, never replaced by a new one.

## First: new dashboard, update or change?
Look for an existing dashboard for this brand: the user's link, or the user's artifacts titled
"<Brand> Scaling Dashboard". Read it and find `<meta name="adflow-template" content="meta-scaling-dashboard vN">`.
A page without that tag but with the `/*SHOP_HOOK*/` marker is v1.
- **None:** build a new one (steps 1 to 6).
- **Found, N lower than `TEMPLATE_VERSION` in the template:** tell the user a newer version exists, say in one line
  what it adds (see *Versions*), and offer the update (*Update an existing dashboard*).
- **Found, current version:** no update needed. Help with the question at hand.
- **The user asks for a change:** first offer the update if the version is old, then follow *Adjust a dashboard*.

## Steps for a new dashboard

### 1. Find the ad account
1. Ask which brand, if it is not clear.
2. Find the brand's Meta ad account through the Meta Ads connector (the list of ad accounts). Pick the one whose name
   matches the brand. If two match, ask. If none is queryable, say why and stop.
3. Note the account ID and its currency.

### 2. Check the data once in the session
1. Call the Meta Ads connector's ad entities read at `campaign` and at `adset` level, last 3 days, active only, with
   the fields the template asks for (see `meta` in the template). Check that the entities come under `ad_entities`,
   that CBO campaigns carry a budget and their adsets do not, and that `results` holds a count.
2. Call the account's activity log once, category `budget`, last 30 days. Check that budget changes carry the
   campaign or adset id as `object_id` and a date in `datetime`.
If a shape differs, adapt `parseJsonField`, `meta` or `parseLogDate` in the copy before publishing, and say so.

### 3. Shop revenue (optional, ROAS only)
Look in the session for a shop connector (Shopify or another shop system).
- **None:** leave `fetchShopRevenue` as it is. The page shows Meta ROAS and says no shop is connected.
- **One is connected:** read its tool schema, run one read for the last 3 full days, and write the body of
  `fetchShopRevenue(mcp, days, since, until)` so it returns total net revenue as a number. Use the connector's
  display name in `mcp.callTool`, and add it to the capabilities (step 5).
Ask once whether other paid channels (Google, marketplace ads) count in blended ROAS. If yes, the user fills
"Overige ad spend per dag" on the page.

### 4. Propose the settings
Ask whether the brand steers on **ROAS** (shops) or **CPA** (leads, sign-ups; CPA uses Meta's results on each
campaign's optimisation goal). Ask for break-even and target, or read them from the brand's AI instructions in Adflow
if they are written there (see [bronnen.md](../../references/bronnen.md)). If the user does not know break-even,
explain it in two lines (ROAS: 1 ÷ contribution margin before ad spend; CPA: the margin on one result) and propose
these tiers:

| ROAS from | CPA up to | Budget |
|---|---|---|
| 1.2 × target | 0.8 × target | +40% |
| target | target | +20% |
| break-even | break-even | 0% (hold) |
| 0.8 × break-even | 1.25 × break-even | −15% |
| 0 | anything higher | −30% |

Other defaults: window 3 days (5 or 7 on the page), minimum spend about one day of the smallest budget, minimum daily
budget the lowest budget the user still wants to run, waiting time 3 days, check days Monday, Wednesday, Friday.
Tell the user not to react to a single day: yesterday is shown for information only.

### 5. Build and publish the page
1. Copy [dashboard-template.html](dashboard-template.html) to a scratch file. Replace `{{BRAND}}`,
   `{{META_SERVER}}` (the display name of the Meta Ads connector, exactly as the session names it),
   `{{AD_ACCOUNT_ID}}` and `{{CURRENCY}}`. Fill `fetchShopRevenue` if step 3 found a shop.
2. Publish it as an Artifact with these capabilities:
   - `mcp`: the Meta Ads connector with its ad entities tool and its activity log tool, plus the shop connector and
     its tool if used;
   - `db` (settings live in the document `config/settings`) and `user`.
3. Write the settings from step 4 to `config/settings`: `metric` (`roas` or `cpa`), `breakEven`, `target`,
   `breakEvenCpa`, `targetCpa`, `window`, `minSpend`, `minBudget`, `waitDays`, `extraSpendPerDay`, `checkDays`
   (weekday numbers, Sunday 0), `tiers` as `{min, pct}` and `cpaTiers` as `{max, pct}` (100000 for "anything
   higher"). Read the document back once.
4. Tell the user the page asks once for permission to use the connectors.

### 6. Hand over
Give the link and a short reading of today's state: the account advice and the two or three budgets with the
strongest signal, including any that wait because of a recent budget change. Then say what the user does next.

## Update an existing dashboard
The user's own changes always come along: the new version plus everything they changed, working together.
1. Read the live page in full. Note its version N, the four config values, the body of `fetchShopRevenue`, the
   `CUSTOM_CHANGES` list (from v5) and the page's capabilities.
2. Get the original template of version N from the public repo:
   `https://raw.githubusercontent.com/Adflow-io/adflow-skills/meta-scaling-dashboard-vN/plugins/adflow/skills/meta-scaling-dashboard/dashboard-template.html`.
   Fill it with the same config and shop hook, and compare it with the live page. Every other difference is an own
   change. Match each to an entry in `CUSTOM_CHANGES`; a difference without an entry is an own change too (made by
   hand or before v5): describe it in one line.
3. Merge. Start from the current template with the same config and shop hook, and rebuild every own change in it by
   its intent, so it works with the new code. Do not paste old lines over new code.
   - **The new version already does the same:** drop the own change and say so.
   - **The own change and the new version touch the same thing in different ways** (for example the user renamed a
     column that the new version removes): show both in one line each and ask which wins. Only these cases need a
     question.
   - **Everything else:** keep it, without asking.
4. Carry `CUSTOM_CHANGES` over, and add an entry for each own change found in step 2 that had none.
5. Check the merged page before publishing: the script parses, the config and shop hook are unchanged, and each own
   change is still there. Publish to the **same link**. Pass the capabilities again only when the new version or an
   own change needs a tool the old page did not have.
6. Open the page once and check that the new features and the own changes both show. Do not touch
   `config/settings`; new settings start at the template's defaults: say which ones and where to set them.
7. Report in three short lists: new in this version, own changes kept, choices made. Say if the page asks again
   for permission because a tool was added.

## Adjust a dashboard
For a change the user wants on their own dashboard (an extra column, another label, a different default).
1. Read the live page in full and make the change in a copy of it. Keep the config block, the shop hook and the
   Adflow styling. Never change the template in the repo for one brand's wish.
2. Check that the change only reads data. A change that would write to Meta is out of scope: say so.
3. If the change needs another connector tool, read its schema and call it once in the session first, and pass the
   capabilities again on publish.
4. Publish to the same link. Do not touch `config/settings`.
5. Add an entry to `CUSTOM_CHANGES` (date, the user's wish in their words, what changed) in the same publish.
6. Tell the user what changed, and that it stays when the dashboard is updated later.
If the wish would help every brand, say so and suggest it for the template instead.

## Versions
Each version is tagged in the repo as `meta-scaling-dashboard-vN`. When you change the template, raise
`TEMPLATE_VERSION` and the `adflow-template` meta tag together, add a line here, and tag the commit.
- **v1:** ROAS for 3, 5 and 7 days, optional blended ROAS, tiers, check days.
- **v2:** minimum daily budget, last budget change with a wait advice (adds the activity log tool), CPA as an
  alternative to ROAS, a column for yesterday, links to each campaign or adset in Ads Manager, the version label.
- **v3:** an Aanpassen field and a Check op updates button (replaced in v4).
- **v4:** the version and a Check op updates button in the header; the button copies a ready request for Claude and
  explains that the page cannot see new versions itself. No Aanpassen field on the page.
- **v5:** a `CUSTOM_CHANGES` list in the config that records own changes, shown next to the version; updates merge
  own changes into the new version. Dagbudget sits next to Advies and Nieuw.

## Output
A private Artifact link, plus in the chat:
- account: spend, Meta ROAS or CPA, blended ROAS (or "no shop connected"), advice;
- the budgets that need action today, each with its advice and new daily budget, and the ones that wait;
- what was not checked (for example: no shop connector, a campaign with a lifetime budget, an activity log that
  could not be read).

Next: the user opens the page on the check days, changes the budgets in Ads Manager, and adjusts the settings on the
page when the plan no longer fits. To share it, the user shares the Artifact; others see the data through their own
Meta connector.

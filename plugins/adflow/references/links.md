# Links to Meta and Adflow

Every ad, adset, campaign, creative, concept or launch you name in the chat is a clickable markdown link that opens
that object: `[name](url)`. In tables too: put the link on the name, not in a column of its own. No bare IDs, no bare
urls.

## Meta (Ads Manager)
Fill in the ad account ID (numbers only, without `act_`) and the object ID. One link per object. Keep `/edit` in it:
without it the user lands in the full list and has to search.

| Object | Link |
|---|---|
| Campaign | `https://adsmanager.facebook.com/adsmanager/manage/campaigns/edit?act=<account>&selected_campaign_ids=<id>` |
| Adset | `https://adsmanager.facebook.com/adsmanager/manage/adsets/edit?act=<account>&selected_adset_ids=<id>` |
| Ad | `https://adsmanager.facebook.com/adsmanager/manage/ads/edit?act=<account>&selected_ad_ids=<id>` |

A draft opens with the same link. Use the ID in Meta, not the ID of the ad in Adflow.

## Adflow
Use the link that Adflow returns with the object. Only these you may build yourself:

| Object | Link |
|---|---|
| Launch | `https://flow.adflow.io/brands/<brand>/launch/queue?launch=<launch>` |
| Creative | `https://flow.adflow.io/brands/<brand>/creatives/<creative>` |
| Ad account settings | `https://flow.adflow.io/brands/<brand>/settings/ads` |

## Which one
- Not launched yet: link to Adflow. Launched: the name links to the ad in Meta, with a short second link "Adflow".
- No ID or no link known: give the name without a link and say so. Never guess a url.

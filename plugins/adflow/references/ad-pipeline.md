# Ad-pijplijn (static + video) — rol → workflows → skills → keten

**Methode:** stap 4–5 uit de transcript van de bronvideo (niet in deze repo) (Personal Brand
Launch): één **rol** → breek af in **workflows** → **elke workflow = één skill (SOP)** → test op een echte taak &
verfijn tot ≥ jij → **koppel de handoffs** tot één lineaire keten. Aangescherpt met de kniplijn-principes uit
[workflow-map.md](workflow-map.md).
**Rol:** *Ad-creatie* (Creative Strategist + Designer/Editor). **Master-context = de brand guidelines in Adflow** (elke skill laadt die). **Per merk leidend = de Drive-handleidingen** (briefing, ad copy, launch), zie [bronnen.md](bronnen.md).
**Twee gouden regels:** ultra-specifiek (meetbaar), en niks vervangen tot AI het even goed doet als jij. Mens houdt
**ideation, prioritering, eindbeslissing en QC**.

> **Dit is de vaste werkwijze voor élke ad — static én video.** Het **vehicle wordt gekozen bij S2**. Voor **video**
> zijn er twee onafhankelijke pre-copy-assen: **S2 delivery/format** (het vehicle + hoe het gedragen wordt) en **S3 arc**
> (de verhaalstructuur). **S3 (arc) en S5 (script) zijn video-only**; static vouwt de structuur in zijn eigen format
> (`static-formats.md`) en slaat S3/S5 over. S1 (slots) en E (feedback) zijn gedeeld.

## De keten (output van elke stap = input van de volgende)

```
dimensions + gaps + winners
        │  S1 slots  [mens beslist · AI stelt voor]          ← gedeeld (vehicle-agnostisch)
        ▼
  concept-slots  (Persona × Angle × Awareness)
        │  S2 delivery/format  [AI + mens QC]                ← vehicle + uitvoering · kies ook static/video
        ▼
  slot + vehicle + delivery/format
        │  S3 arc  [VIDEO only · AI stelt menu voor · mens kiest]   ← verhaalstructuur (20 arcs)
        ▼
  slot + delivery/format + arc
        │  S4 voorzet  [AI · mens kiest]   ← voorzetjes-first (copy in delivery × arc)
        ▼
  goedgekeurde voorzetjes (static: headline+on-image · video: hook(s)+body)
        │  S5 script  [VIDEO only · AI schrijft · mens keurt goed]   ← volledig script + humanizer-pass
        ▼
  goedgekeurd volledig script (video)
        │  S5b verbeteren  [VIDEO only · menu · mens kiest]   ← optioneel: kies welke verbeteringen erop draaien
        ▼
  verbeterd script (video)
        │  S6 brief  [AI + mens QC]
        ▼
  producereerbare brief + variantcodes  →  meta-copy (copy + templates)  →  meta-launch-prep (groepering, dims, adset + referentie-ad per ad, launch na akkoord) → live
        │  E feedbackloop  [AI pullt · mens beslist]          ← gedeeld
        ▼
  winners (live uit Adflow of Meta)  ──(welke persona/angle/vehicle/delivery/arc wint)──► terug naar S1
```

## De workflows — per stap, per vehicle

| # | Stap | Static-skill | Video-skill | Wie |
|---|---|---|---|---|
| **S1** | slots | `slots` *(vehicle-agnostisch; dient beide)* | *idem* | **mens beslist**, AI stelt voor |
| **S2** | delivery/format | `static-format` (static formats uit `format-gallery.md`, messaging-wetten uit `static-formats.md`) | `video-format` (video formats uit `format-gallery.md`) | AI + mens QC |
| **S3** | arc *(video only)* | — *(structuur zit in static-format)* | **menu** van de 20 arcs (`script-frameworks.md`) met fit → mens kiest | AI stelt voor · **mens kiest** |
| **S4** | voorzet | `static-voorzet` (headline + on-image) | `video-voorzet` (hook(s) + body, via `hook-levers` + `power-hooks` + `body`) | AI · **mens kiest** |
| **S5** | script *(video only)* | — *(static: voorzet ís de copy)* | volledig script (arc-skelet in de gekozen delivery) → **humanizer-pass** (`humanizer-passes.md`) → mens keurt goed | AI schrijft · **mens keurt goed** |
| **S5b** | script verbeteren *(video only, optioneel)* | — | `script-verbeteren`: **menu** van verbeter-opties (inkorten · menselijker · scherper/concreter · kijker vasthouden · hook herschrijven · psychologische variatie · doelgroep-pass); elke gekozen optie draait apart met akkoord ertussen | mens kiest · AI draait |
| **S6** | brief | `designer-brief` (`designer-brief-static.md`) | `video-brief` (editor/creator-briefing) | AI + mens QC |
| **E** | feedback | Adflow of Meta MCP (live) → terug naar S1 | *idem* | AI pullt, mens beslist |

## Handoff per stap — wat een stap leest en wat hij afgeeft
Elke stap start pas als de velden die hij **leest** vastliggen, en sluit af met de velden die hij **afgeeft**.
Ontbreekt een veld (bv. een sessie die halverwege instapt), vraag het dan aan de gebruiker in plaats van te raden.
Alleen beslissingen, geen uitleg: de redenering blijft in de chat.

| # | Leest (moet vastliggen) | Geeft af (vaste velden) |
|---|---|---|
| **S1** | dimensions, coverage-gaps, winners, pillar (als die er is) | persona · angle · awareness · waarom deze slot |
| **S2** | S1 | vehicle (static/video) · delivery/format · rol (drager/verkenner) |
| **S3** *(video)* | S1–S2 | arc + beat-skelet |
| **S4** | S1–S3 (static: S1–S2) | video: gekozen hook(s) + body-richting · static: headline + on-image regels · afgewezen opties |
| **S5** *(video)* | S1–S4 | goedgekeurd volledig script |
| **S5b** *(video, optioneel)* | S5 | verbeterd script + welke verbeteringen gedraaid zijn |
| **S6** | alles hierboven | producereerbare brief + variantcodes |
| **E** | live performance (Adflow of Meta) | winnende persona/angle/vehicle/delivery/arc → input voor S1 |

**Afgewezen opties** (S4) gaan mee, zodat een latere stap of sessie ze niet opnieuw voorstelt. Ga je terug naar een
eerdere stap, dan vervalt de afgifte van elke stap daarna en moeten die stappen opnieuw.

**Klant-fit per stap:** welke slots/delivery/arcs/hooks bij déze klant passen → de format-fit van de klant (Adflow-document, zie `bronnen.md`),
de hookbank, de winners en de brand guidelines. De referenties (`references/*`) zijn klant-agnostisch.

**Status in Adflow:** elke skill die een concept, brief of launch verder brengt, werkt meteen de status bij volgens
[statuses.md](statuses.md), en meldt dat in één regel.

## De twee assen (video): delivery/format en arc
Een videoscript wordt bepaald door **twee onafhankelijke keuzes**, allebei vóór de copy:
- **S2 delivery/format** = het **vehicle + de uitvoering** (*hoe* het gefilmd/gedragen wordt).
- **S3 arc** = de **verhaalstructuur** (*wat* je vertelt, de beat-volgorde).

Ze zijn orthogonaal: dezelfde arc (bv. Before/After) kan als VO-over-broll, talking-head óf tekst-only; dezelfde
delivery (bv. talking-head) kan een PAS-, Myth→Truth- of Listicle-arc dragen. Apart gehouden om menu-explosie
(delivery × arc) te vermijden en om varianten te kunnen testen. De copy (S4/S5) hangt van beide af, dus beide liggen
vóór de voorzet vast. Volgorde: **delivery/format (S2) → arc (S3)**.

## S2 — Delivery/format (video)
De vehicle + uitvoering. De namen komen uit de Format-dimensie van het merk, of anders uit de
[format-gallery](format-gallery.md): 20 video-formats in drie families (een persoon in beeld, het product in beeld,
beeld met stem of tekst). Hoe je een bestaande ad een format geeft: [format-classification.md](format-classification.md).
Een idee als testimonial of founder is geen format; dat komt als idee naast een format te staan.

Constraint/weging = klant-fit (de format-fit, de winners) + de brand guidelines. De gekozen delivery gaat mee naar S3/S4/S5 en
staat in de S6-brief als productie-spec (bv. "VO over broll, rustige ouder-stem").

## S3 — Arc (video) — voorzetjes-menu
De verhaalstructuur, uit `script-frameworks.md` (20 arcs: PAS, Before/After, Objection Crusher, Listicle, Myth→Truth,
Founder Story, UGC Testimonial, Day-in-life, Curiosity/Open Loop…). Stel een **menu** voor met fit per slot/delivery,
mens kiest (mag meerdere → testvarianten). Heeft de arc een gevuld **Notion-format-template**, dan is dat het
beat-skelet voor S5; anders het arc-schema uit `script-frameworks.md` + de DR-laag (Deel B–E).

## Output-conventie (alle voorstel-stappen)
S1–S4 leveren **genummerde** opties, zodat de gebruiker met nummers kan kiezen ("ga verder met 1, 2, 5").
Voorstel-stappen **beslissen niet** — de gebruiker kiest. Voorzetjes-first: eerst korte voorzetjes (S4), pas ná
akkoord het volledige script (S5) en dán de brief (S6).

## S5 — Script-stap (video)
De delivery/format (S2) en arc (S3) liggen vast; hier schrijf je het **volledige script** uit in die delivery, met de
arc als beat-skelet (Notion-template als de arc er een heeft, anders `script-frameworks.md` + de DR-laag Deel B–E).
Draai er de **humanizer** overheen (`humanizer-passes.md` — 2 humanizers + `anti-ai-writing`), en lever het script
**puur** (geen beeld/tekst-op-scherm tenzij gevraagd). Bij typen waar de handleiding een script vraagt maak je de **brief (S6) pas als de gebruiker tevreden is met het
script**. Static heeft S3/S5 niet (daar is het voorzet al de on-image copy).

## Verhouding tot de losse copy-skills
`power-hooks` (hooks) en `body` (primary text / tekst-op-scherm) zijn de **video-copy-bouwstenen**; `video-voorzet`
(S4) orkestreert ze tot voorzetjes. `inspiratie-remake` is de snelle route vanuit één inspiratievideo: één slot, één product en voorzet [I], dan het script, dan een lean concept en creator-brief. `anti-ai-writing` is de gedeelde slop-eindcheck (beide vehicles). De
Meta-adnaam maakt Adflow bij het launchen uit de dims; `dimensions` houdt de dim-waardes schoon. `meta-copy` schrijft de ad copy en
zet de copy met een versie per taal in de Copy library, na de brief en vóór het launchen.

## Launchen (Meta)
De adset-keten: `meta-adset-plan` plant de adsets (van een pillar, of zonder pillar voor een launch) en zet het plan bij de pillar als die er is, `meta-adsets`
maakt ze leeg en op pauze aan als draft en publiceert ze alleen na een expliciete ja, `meta-launch-prep` checkt de groepering, vult de dims, zet per ad de adset en de referentie-ad en launcht na akkoord,
`meta-partnership-ads` zet na de launch de creator als partner. Hoe ads naar adsets mappen en welke referentie-ad
een merk gebruikt, verschilt per merk en staat in de AI-instructies van het merk in Adflow. Niets in deze keten
publiceert uit zichzelf: `meta-adsets` (adsets) en `meta-launch-prep` (ads) doen dat alleen na een expliciete ja op hun
eigen vraag, live of gepauzeerd.

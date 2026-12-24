---
name: designer-brief
description: Vul de static designer-brief in vanuit een goedgekeurd voorzet (S4) + gekozen format + slot. Levert een puur producereerbare brief met Dimensions-blok bovenaan (leesvolgorde/eye-flow, on-screen, visuele behandeling, QC). Adnaam staat NIET in de brief (die maakt Adflow bij het launchen). Stap S6 van de ad-pijplijn. Alleen statics. Gebruik bij "maak de designer-brief", "brief voor de designer", "static brief" of "designer brief". Niet voor video (gebruik video-brief) en niet voor de headline-opties zelf (gebruik static-voorzet). Lean output.
---

# Designer-brief (S6)

De laatste stap van de ad-pijplijn (`references/ad-pipeline.md`): zet een **goedgekeurd voorzet** (uit S4) om
in een **producereerbare designer-brief** die de designer zo kan bouwen. Format en velden staan in
`references/designer-brief-static.md` — deze skill vult dat in. Bestaat er een `<Merk> – Designer briefing handleiding` in Drive
(zie `references/bronnen.md`), dan is die leidend voor formaten en tekstregels. De naamgeving volgt de Adbase-regel, tenzij de AI-instructies van het merk afwijken.

## Input (lees eerst)
- **Goedgekeurd voorzet** uit S4: de headline(s) + on-image kernregels.
- **Slot + format** (uit S1/S2): Persona × Angle × Awareness × format.
- `references/designer-brief-static.md` — het brief-format + QC-lat.
- `references/static-formats.md` — messaging-wetten (om de brief tegen te checken).
- de brand guidelines (DON'Ts + verplichte elementen) + `reviews.md`/`comments.md` (exacte klantwoorden).

## Werkwijze
1. **Analyse in een losse notitie bóven de brief** (format, slot, waarom, messaging-keuze) — NIET in de brief zelf.
   De brief bevat alleen wat op de static komt (zelfde discipline als editor/creator-brief).
2. Begin met een **Dimensions**-blok bovenaan (Product · Persona · Angle · Awareness · Format · Taal) en vul dan de
   vaste velden uit `designer-brief-static.md`: **To do · Leesvolgorde/eye-flow (sizing/contrast/witruimte) ·
   Op scherm (headline · on-image copy · trust · offer/CTA) · Visuele behandeling · Assets · Swipe-ref**.
   **Ratio (vaste standaard, in To do — niet in Dimensions): elke static in 1:1 (1080×1080) én 9:16 (1080×1920)**,
   met een korte noot dat 9:16 verticaler stapelt.
3. **Meerdere tekstvarianten** (bv. 2 headlines) → **één brief**, gedeeld beeld/grid, maar elke variant is een
   **aparte static** met eigen headline **en eigen variantcode** (elke headline = eigen creative). Dus N varianten = **N
   statics**, niet 1. Met de vaste 2 ratio's: **N × 2 = aantal bestanden** — zet dat expliciet in "To do".
4. **Naamgeving volgt de bestandsnaamregel uit `references/bronnen.md`.** Check eerst of de AI-instructies van het
   merk afwijken; een nieuwe afwijking leg je daar vast, niet alleen in de brief. De variantcode (conceptnummer uit Adflow, nooit zelf verzinnen, plus
   variantnummer) staat in de brief en wordt de bestandsnaam, met taal en formaat altijd aan het eind
   (`C64_1-2_NL_1x1`), zodat Adbase de bestanden groepeert. De Meta-adnaam maakt Adflow bij het
   launchen uit de dims; die zet je niet in de brief. Komt er een nieuwe dim-waarde bovendrijven, bevestig die dan
   pas bij de keuze.
5. Loop de **QC-checklist** uit `designer-brief-static.md` en vink af.

## Output-format
De losse notitie (kort, in comment/kop) + daaronder de brief exact in het `designer-brief-static.md`-format, met de
`##` koppen en lijsten zoals daar (zie Layout in `references/adflow-documents.md`). Lean.
Zet de brief als eigen brief onder het concept in Adflow (niet in het conceptdocument zelf) als de gebruiker akkoord
geeft. Het conceptdocument bevat de hypothese, de referentie, de key message en het launchvoorstel, en eventueel de ad
copy. De dims hangen aan het concept zelf. Zie de skill `concept`.
Bestaat het concept nog niet, maak het dan eerst met `concept`. Staat er in een bestaande brief al tekst, overschrijf
niets en lever de brief in de chat. Gebruik lijsten, geen tabellen, en geen `/` in de tekst: de editor gebruikt dat
teken voor nodes. Zie `references/adflow-documents.md`.

**Status bijwerken.** Zet na akkoord de brief op Todo en het concept op In progress, volgens
[statuses.md](../../references/statuses.md). Meld het in één regel.

## QC-lat (uit designer-brief-static.md)
- [ ] Assume-no-one-knows op TOF-headline (of bewust BOF).
- [ ] Eén duidelijke eye-first (squint-test).
- [ ] Klantwoorden i.p.v. merktaal.
- [ ] Clarity of curiosity gekozen.
- [ ] Leesbaar op mobiel.
- [ ] Klopt met de brand guidelines (quote mág op testimonial-static; niet in broll/video).
- [ ] **Dimensions-blok bovenaan**; variantcodes volgens de bestandsnaamregel (of de afwijking in de AI-instructies); **geen Meta-adnaam** in de brief.
- [ ] Geen `/` in de tekst (alleen in links).

## Notes
- Workflow **S6** in `references/ad-pipeline.md`. In = goedgekeurd voorzet (S4) → Uit = producereerbare brief
  (Dimensions-blok bovenaan; variantcodes als bestandsnaam) → Adflow → live → de winners (E-loop).
- Beslist niet over de copy — die is in S4 al gekozen; deze skill maakt 'm producereerbaar.
- Analyse/tags nooit in de brief; alleen wat op de static komt.

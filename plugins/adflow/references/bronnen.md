# Bronnen: waar staat welke informatie

De skills lezen geen lokale klantmappen meer. Elke soort informatie heeft één bron. Haal de informatie op via de
connectors, per merk. Zet nooit merk-ID's of klantgegevens vast in een skill.

| Wat | Bron | Hoe ophalen |
|---|---|---|
| Merk, toon, do's en don'ts, verplichte elementen | Adflow-document "Brand guidelines — <merk>" | Zoek het document op naam in Adflow, dan lees het |
| Persona's, angles, producten, offers, creators, awareness, talen | Adflow-dims | `list_dimensions`, `list_dimension_values` |
| Concepten, briefs, status | Adflow-concepten | Zoek het concept op nummer (P12) of naam in Adflow, dan lees het |
| Research (reviews, comments, prijzen, markt, bewijs per dimensie) | Adflow-documenten: naam begint met `Research –`, of tag research | Zoek in Adflow op `Research` en op het onderwerp, en kijk welke documenten aan de dims van de slot hangen. Lees ze dan. Oudere research-docs en de ruwe CSV's staan in de Drive-klantmap |
| Winners en performance | Live, nooit uit een bestand | Adflow (performance per ad of per dimension, gesorteerd op spend; analyse van één ad) of de Meta Ads MCP |
| Ad copy die al bestaat | Adflow Copy library | Zoeken in de Copy library (op naam, dims of concept) |
| Hoe we briefen en copy schrijven voor dit merk | Drive-handleidingen, zie hieronder | Drive `search_files`, dan `read_file_content` |
| Hoe we launchen voor dit merk: campagne per markt, hoe ads naar adsets mappen, de referentie-ad per markt, namen van adset en copy, talen en regio's, landingspagina per taal, vertaalinstructies | De AI-instructies van het merk in Adflow | Komen mee met elke zoekopdracht in Adflow voor dat merk. Staat er niets over launchen in, zeg dat en stel voor om het daar eerst vast te leggen (`meta-launch-prep` helpt daarbij). Het adset plan van een pillar staat in de afspraken van de pillar |
| Namen van briefs, varianten en bestanden | De bestandsnaamregel hieronder, tenzij de AI-instructies van het merk in Adflow afwijken | Komen mee met elke zoekopdracht in Adflow voor dat merk |
| Format-fit en hookbank van de klant | Adflow-documenten "Format fit — <merk>" en "Hooks — <merk>" als ze bestaan | Zoals research. Bestaan ze niet, zeg dat dan en ga door zonder |
| Voorbeeldbriefs | De sectie Referentiebriefs in de briefing handleiding van het merk | Zoek de brief op titel in Adflow |

## Nieuwe research bewaren

Stel `document-research` alleen voor bij nieuwe research waar het team of agents later mogelijk iets aan hebben. Doe
dat in één regel, aan het eind van de stap, en alleen als alle drie kloppen:

- **Nieuw:** het staat nog niet in een research-document of ergens anders in Adflow.
- **Met een bron:** het komt van het web, uit data of van het team, niet uit een eigen idee of een schatting.
- **Bruikbaar voor anderen:** een collega of een agent kan er later iets mee, bijvoorbeeld voor een ander concept, een
  brief of ad copy. Heeft alleen de ad waar je nu aan werkt er iets aan, dan telt het niet.

Bijvoorbeeld: `Dit prijsonderzoek is ook handig voor andere concepten. Vastleggen als research-document?`

Twijfel je, of is die skill hier niet beschikbaar? Laat het voorstel dan weg. Stel het hooguit één keer per onderwerp
voor, onderbreek er geen stap voor en maak het document pas na een ja. Klantreviews en ad comments gaan naar
`review-research`.

## De Drive-handleidingen

Per merk staan er handleidingen in de Drive-map van het merk. De titel volgt dit patroon:

- `<Merk> – Briefing handleiding`, of gesplitst: `<Merk> – Editor briefing handleiding` en
  `<Merk> – Creator briefing handleiding`
- `<Merk> – Ad copy handleiding Meta`

Zoek ze op met `title contains '<Merk>'` en `title contains 'handleiding'`. **De handleiding is leidend** voor alles
wat per merk verschilt bij briefen en copy: concepttypes, soort brief, tekstregels. Naamgeving en alles over launchen
staan in de AI-instructies van het merk in Adflow, niet in Drive. De skills bevatten alleen de
generieke werkwijze.

Bestaat er voor een merk nog geen handleiding? Zeg dat. Gebruik dan de generieke voorbeelden in de skill als
vertrekpunt, en stel voor om de handleiding eerst op te zetten.

## Bestandsnamen (voor elk merk)

Het advies voor elk merk is de regel uit het Help Center-artikel
[How to name your files so Adbase groups them automatically](https://support.adflow.io/en/articles/18972967).
De regel is optioneel: Adbase groepeert ook zelf op tekst en beeld. Hij maakt het groeperen wel betrouwbaarder,
vooral bij veel creatives, meerdere formaten of meerdere talen. Stel hem in de brief voor, maar dwing hem niet af.

- **Taal en formaat aan het eind:** `Naam_Taal_Formaat`, bijvoorbeeld `C12_1-2_NL_9x16`. Daarna mag alleen nog een
  versie (`v2`) volgen.
- **De naam ervoor is exact gelijk** voor elk formaat en elke taal van hetzelfde ontwerp. Zo groepeert Adbase de
  formaten tot één ad en de talen tot één familie.
- **Naam:** `C<concept>_<sub>-<variant>`, met het conceptnummer uit Adflow (nooit zelf verzinnen).
- **Landen met meer talen:** `nl-BE` of `fr-BE`, nooit `BE`.
- **Formaten:** `1x1`, `4x5`, `9x16`. Statics standaard `1x1` en `9x16`, video `9x16`.

**Wijkt het merk af?** Check altijd eerst de AI-instructies van het merk in Adflow (Brand instructions). Staat daar
een eigen naamgeving, volg die. Wil de gebruiker afwijken en staat het er nog niet in, stel dan voor om de afwijking
eerst in de AI-instructies vast te leggen, zodat iedereen hem volgt. Volg nooit een afwijking die alleen in een
oudere brief of een Drive-handleiding staat. Zet een afwijking taal of formaat ergens anders dan aan het eind, meld
dan dat Adbase de bestanden zo minder betrouwbaar automatisch groepeert.

De Meta-adnaam maakt Adflow zelf bij het launchen, uit de dims. Die zet je nooit in een brief of bestandsnaam.

## Wat er niet meer is

- `clients/<klant>/brand.md`, `dimensions/`, `winners.md`, `reviews.md`, `comments.md`: vervangen door de bronnen hierboven.
- `clients/<klant>/ads/` met opgeslagen briefings: briefings leven in Adflow.
- Een lokale token-woordenlijst: de tokens zijn de waardes van de dims in Adflow.

# IFCX in Open BIM Studio

Volg bij wijzigingen aan IFCX en bij het voorbereiden van een build de
[IFCX-checklist](CONTRIBUTING.md#ifcx-changes). Houd
[issue #178](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/178)
open als terugkerende checklist.

- Als Studio een IFCX-definitie toevoegt, wijzigt of verwijdert, werk dan ook
  `parts/open-bim-studio.ifcx` in [ifcx-schema](https://github.com/OpenAEC-Foundation/ifcx-schema)
  bij. Hergebruik bestaande definities en voer daar
  `python scripts/harmonize.py --controle` uit. Een gewone build zonder
  definitiewijzigingen vereist geen wijziging in `parts`.
- Controleer welke gepubliceerde schemarelease volgens de weekregel geldt.
  Werk bij een versiewissel de centrale versie in
  [bim_openaec_schema.dl](exchange/ifcx/bim_openaec_schema.dl) en de
  bijbehorende tests bij. Controleer de versie op het startscherm.
- Bewaar een onbewerkt bestaand `.ifcx`-bestand byte voor byte, ook als het
  een oude schemaversie heeft. Werk bij de eerste echte bewerking de beide
  versievermeldingen samen bij. Gebruik `ifcx-save` en weiger bij conflicten.
- Controleer bij het opslaan van nieuwe of bewerkte bestanden in zowel `.ifcx` als `.ifcxb` dat
  `header.openaecSchema` en de release-URL in `imports` dezelfde vaste
  schemaversie vermelden.
- Controleer in de details van Openen en bij recente bestanden vóór het
  openen de versie uit het gekozen bestand. Test ook een afwijkende versie
  en een oud bestand zonder versie. Toon bij ontbrekende informatie geen
  veronderstelde versie. Laat het bestand bij alleen bekijken ongewijzigd.

## DynLex

Controleer vóór wijzigingen in DynLex de actuele voorbeelden op
[dynlex.com](https://dynlex.com/), de [taalhandleiding](https://github.com/OpenAEC-Foundation/dynlex/blob/master/docs/syntax-sugar.md)
en de compilerversie in de build. Gebruik de nieuwste ondersteunde syntaxis
voor nieuwe en gewijzigde declaraties. Gebruik `to` voor acties, `to get`
voor functies met een resultaat en `means` voor vervangingen met een waarde.
Behoud expliciete declaraties waar zichtbaarheid, metadata of de gegenereerde
interface dat vereist. Test met de compiler die de desktopbuild gebruikt.

## Issues All In Attack

Activeer deze werkwijze op verzoek, ook voor “start mode issues all in atack”.
Gebruik per ronde de actuele open issues van de oorspronkelijke repository.
De lijst uit de vorige ronde is alleen een beginpunt.

1. Lees de issues, reacties, recente merges en open PR’s. Controleer eerst of
   het probleem nog bestaat. Houd #68 en #178 open. Deel nieuwe of onbekende
   issues in en werk de indeling in [issue_groups.py](tools/issue_groups.py) bij.
2. Combineer issues die dezelfde code en acceptatiecriteria delen. Leg per
   groep de betrokken bestanden, afhankelijkheden en tests vast. Werk aan
   onafhankelijke groepen tegelijk in gescheiden werkmappen. Geef een gedeeld
   bestand of een gegenereerde interface per keer één eigenaar. Integreer
   wijzigingen aan een gedeeld contract vóór de afhankelijke groepen.
3. Maak per probleem een reproduceerbare test. Test na iedere wijziging en
   voer daarna de controles uit van alle groepen die de aangepaste code
   gebruiken. Gebruik voor gedeelde code de brede lijst. Voeg waar nodig
   echte gebruikersscenario’s toe. Een testlijst op zichzelf bewijst niets.
4. Controleer vóór integratie opnieuw de actuele main en andere open PR’s.
   Test de gecombineerde wijzigingen opnieuw als de basis intussen veranderde.
   Houd onvolledige wijzigingen apart. Meld een ontbrekend voorbeeld,
   toegangsrecht of testomgeving zodra dat de voortgang blokkeert en ga
   verder met de onafhankelijke groepen.
5. Registreer per issue de geteste commit, resultaten en beperkingen in het
   acceptatierapport. Sluit een issue na integratie alleen als alle
   acceptatiepunten aantoonbaar slagen en de gebruiker sluiten heeft toegestaan.
   Deze modus geeft op zichzelf geen toestemming om te publiceren.
   Start geen desktopbuild, workflow of release zonder uitdrukkelijk verzoek.

Onderstaande opdracht leest de open issues en toont de indeling en aanvullende
tests. Vervang het voorbeeldpad door de gewijzigde paden. De opdracht wijzigt
geen issues en start geen tests of builds.

```sh
gh issue list -R OpenAEC-Foundation/open-bim-studio --state open --limit 1000 --json number | python tools/issue_groups.py exchange/ifcx/bim_file.dl
```

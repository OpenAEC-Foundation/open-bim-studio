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

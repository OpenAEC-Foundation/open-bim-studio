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
- Controleer bij het opslaan van zowel `.ifcx` als `.ifcxb` dat de
  release-URL in `imports` de vaste schemaversie vermeldt. Alleen daar staat
  de versie: nieuwe bestanden hebben geen `header.openaecSchema`. Bij het
  lezen gaat `imports` voor; de header geldt alleen als `imports` geen
  versie noemt.
- Controleer in de details van Openen en bij recente bestanden vóór het
  openen de versie uit het gekozen bestand. Test ook een afwijkende versie
  en een oud bestand zonder versie. Toon bij ontbrekende informatie geen
  veronderstelde versie. Laat het bestand bij alleen bekijken ongewijzigd.

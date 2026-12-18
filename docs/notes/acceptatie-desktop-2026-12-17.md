# Acceptatierapport Open BIM Studio

17 december 2026 · Windows x64 en Linux x86-64

## Hertest op 18 december 2026

De [korte Windows-instructies](../../README.nl.md#windows-in-powershell) staan nu bovenaan. De downloadlinks in beide README’s verwijzen naar de pakketten van 53c5c771. De eerdere downloads en de momentopname van 17 december staan hieronder voor vergelijking.

| Controle | Resultaat |
|---|---|
| Start vanuit Verkenner | De oude exe van 7 december sloot vanuit de eigen map met exitcode 1 omdat build/shaders/screen_vertex.spv ontbrak. De nieuwe build plaatst shaders, fonts, iconen, DLL’s en vertalingen naast de exe. Het script controleert de shader voordat het de oude exe vervangt. |
| Windows-download 2026.51.0 | De SHA-256 van de portable ZIP en MSI komt overeen met de meegeleverde lijst. De uitgepakte app startte vanuit windows-app in 1,31 s. De MSI is niet geïnstalleerd. |
| Lokaal bouwen | PowerShell vond llvm-nm niet. Het script zoekt nu ook in de LLVM-map onder Program Files. Daarna slaagde `.\studio.ps1 build -NoStart` met de DynLex-compiler van 8df7b729 en de aanwezige afhankelijkheden. De automatische installatie op een lege pc is nog niet getest. |
| Lokaal starten | De exe in build/windows-app is bytegelijk aan de uitvoer in het pakket. Het venster van versie 2026.51 dev (0e589ae8) reageerde vanuit de eigen map na 1,217 s en sloot met exitcode 0. Ook `.\studio.ps1` opende een reagerend venster. |
| Regressies | 38/38 tests voor de buildhulpmiddelen geslaagd, inclusief foutafhandeling bij een mislukte build en een ontbrekende shader. |
| Linux | De nieuwe Ubuntu-download is op SHA-256 gecontroleerd en bevat de executable en de drie vertalingen. De grafische test blijft open. |

## Overdracht voor de praktijktest op 17 december

Gebruik de [download- en startinstructies](../../README.nl.md#download). De broncode op main bevat de wijzigingen van bim/desktop tot en met 53c5c771. Git haalt geen uitvoerbare bestanden op. De koppelingen in de README verwijzen naar afzonderlijk gecontroleerde previews. De Windows-installer en macOS vallen buiten deze overdracht.

- De Windows-download van 4ecdc052 heeft SHA-256 cacd09e20df8cac07f4ae6609553f37e3cf842f506f7e208001ef7f8d12c848b. De checksum klopt. Na uitpakken slaagde --self-test met een beperkt PATH. De paviljoenexport uit deze GitHub-download duurde 78,3 s en leverde twee leesbare SVG’s, twee PDF’s met geldige begin- en eindmarkeringen, IFCX en IFCXB op. De eerste vergelijking van de modelbestanden gaf verschillen door onveranderlijke CBOR-collecties en decimale getaltypen. Na omzetting naar dezelfde collecties en 64-bits drijvendekommagetallen kwamen alle 314 data-items, 3 imports en 26 schema’s overeen. De JSON-modelitems kwamen ook overeen met drie eerdere exports.
- De gedownloade Windows-ZIP van 6d168e13 is op SHA-256 gecontroleerd, tweemaal uitgepakt en gestart met alleen Windows en System32 in PATH. De zelftest eindigde met code 0.
- De Ubuntu-download van 4ecdc052 heeft SHA-256 cf0cc1767f54eafeaf5be6c29a07cc11ab1cd6dec780d95e00ca843c0315e8b2. Het tar-archief bevat een uitvoerbaar ELF-bestand voor x86-64, lettertypen en shaders. De verwijzing naar glfwInitVulkanLoader ontbreekt. De Ubuntu-runner voerde --self-test en ldd -r succesvol uit.
- Voor beide doelplatforms zijn de 33 modules en 1.659 DynLex-bestanden in een schone tijdelijke map voorbereid. De juiste venstermodule werd gekozen. De drie vertaalbestanden kwamen byte voor byte overeen met de bron.
- Bij de laatste lokale herhaling gaven alle 13 Windows-testprogramma’s de verwachte uitvoer. Ook de 44 MCP- en HTTP-adaptertests slaagden. De 456 DynLex-testbestanden met verwachte uitvoer buiten de kernel zijn geteld. De volledige set is niet uitgevoerd.
- Test op een tweede computer het voorbeeld in plattegrond en 3D, teken een wand, sla op onder een nieuwe naam en controleer die wand na heropenen. Noteer besturingssysteem, videokaart, driver en build bij afwijkingen.
- Controleer bij hervatting de hieronder gekoppelde runs van 53c5c771, de taalkeuze in het uitgepakte pakket en daarna de Windows-installatie en de resterende macOS-problemen. De statussen hieronder zijn een momentopname van 16.31 uur Nederlandse tijd.

## Laatste migratie op bim/desktop

De eerste succesvolle Windows- en Linux-archieven horen bij 6d168e13. Daarna is de schrijfwijze van [PR 170](https://github.com/OpenAEC-Foundation/open-bim-studio/pull/170) aangepast aan de Windows-branch, met behoud van de bestaande module-indeling. Commit [4ecdc052](https://github.com/majd652/open-bim-studio/commit/4ecdc052) wijzigt 1.254 DynLex-bestanden. De bron bevat 8.082 declaraties met `to` of `to get`. Het voorbeeld in tools/probes/type_menu_probe.dl heeft een eigen regressietest. Gewone functies hebben geen losse execute-sectie meer. Waar de taal dit vereist, zijn expliciete declaraties behouden, onder meer voor zichtbaarheid en de binaire interface.

De CI gebruikt [DynLex master 8df7b729](https://github.com/OpenAEC-Foundation/dynlex/commit/8df7b7292433046ad2126b4aabd5751ab9ce5204). Deze versie bevat al de correctie voor geneste flex-aanroepen. De laatste gepubliceerde release bij controle was 2026.49.0. De lokale Windows-tests gebruiken die release met patch. Bij het lokaal bouwen van master ontbraken jemalloc en specifieke LLVM-interfaces, waaronder IRDependencyObserver. De CI bouwt met de juiste LLVM-revisie.

| Controle | Resultaat |
|---|---|
| Generatoren en Windows-paden | Vier vergelijkingen faalden na het aanpassen van de codegeneratoren. De voorbeeldbestanden en gegenereerde clients zijn bijgewerkt. Alle 36 Python-tests en actionlint geslaagd na de controles op testimports en vertalingen. |
| Lokale compiler | Drie tests voor patroonherkenning en voorrang geslaagd. Proef met 600 klassen in 2,965 seconden bij een limiet van 30 seconden. |
| [Desktop-previews 4ecdc052](https://github.com/majd652/open-bim-studio/actions/runs/50073121551) | [Ubuntu x64](https://github.com/majd652/open-bim-studio/actions/runs/50073121551/artifacts/17129390451) en [Windows x64](https://github.com/majd652/open-bim-studio/actions/runs/50073121551/artifacts/17131972129) geslaagd met DynLex 8df7b729. De 42 latere DynLex-wijzigingen betreffen alleen testimports. De vertaalcatalogi ontbreken in deze archieven. De README legt uit hoe ze uit main te kopiëren. |
| Geometrie | Na de tweede bronmigratie opnieuw 6/6 geslaagd met de verwachte uitvoer. |
| Windows-regressies met de nieuwe bron | 13/13 geslaagd, inclusief platform, interface_language, lao_shaping en png_library. De volledige lijst bestaat uit de twaalf eerder vermelde controles plus platform. |
| Windows-export na migratie | Lokale ZIP build/desktop-sugar-win32/Open-BIM-Studio.zip met SHA-256 292d302a88a49ef639665f573a1138ce1efd97ab001d7d3b6fabcdb78c79b66e. De versie-informatie toont 56dff975 omdat de compilatie vóór commit 4ecdc052 is gestart. De werkmap bevatte de nieuwe syntaxis. |
| Paviljoen en heropenen | Eerste meting 111,2 s. Bij herhaling onder dezelfde omstandigheden duurde de eerdere build 107,354 s en de nieuwe 98,427 s. Beide leverden vier tekenbestanden. Dit volstaat niet voor een prestatieconclusie. Twee PDF’s en twee SVG’s met geldige bestandscontroles. IFCX en IFCXB bevatten dezelfde 314 data-items, imports en schema’s. Gelijk aan het eerdere model. Na heropenen gaf de editor identieke elementenlijsten voor beide bestanden. |
| [macOS 3e83d8eb](https://github.com/majd652/open-bim-studio/actions/runs/50075141667) | Uitgesteld voor de overdracht. HarfBuzz 14.2.0 wordt rechtstreeks met FreeType gebouwd. De SHA-256 van het bronarchief is gecontroleerd tegen het lokale vcpkg-archief. |
| [Windows-release 53c5c771](https://github.com/majd652/open-bim-studio/actions/runs/50083138302) | In uitvoering. Beide Windows-workflows delen nu de compiler en de stappen voor ZIP en MSI. |
| [Linux en macOS 53c5c771](https://github.com/majd652/open-bim-studio/actions/runs/50083138214) | De Linux-compiler wordt gebouwd. macOS is uitgesteld voor de overdracht. |

De eerste versie van de verkorte syntax verwees in acht tests naar niet-bestaande modulebestanden. Na het terugzetten van de 42 gewijzigde testimports is ui_layout opnieuw gecompileerd en vergeleken. Bij een los linkexperiment ontbrak obs_platform. De test slaagde met de platformmodule. De taaltest miste de Laotiaanse catalogus. Alle drie de JSON-catalogi worden nu meegenomen in zowel de testmap als de portable pakketten. De regressietest vergelijkt de bestanden byte voor byte.

## Eerdere testresultaten met DynLex 2026.49.0

De bestaande Windows-versie van de gebruiker komt uit de werkomgeving van [PR 171](https://github.com/OpenAEC-Foundation/open-bim-studio/pull/171). De lokale installatie is herkenbaar aan de appversie 2026.50.0 in de gegenereerde versiegegevens. De herkomst van de eerder gebouwde executable is niet met een buildmanifest bewezen. De ZIP bevat die executable byte voor byte.

De eerste migratie gebruikt DynLex [2026.49.0](https://github.com/OpenAEC-Foundation/dynlex/releases/tag/v2026.49.0), commit 470586b4, met de correctie voor geneste flex-aanroepen uit [PR 170](https://github.com/OpenAEC-Foundation/open-bim-studio/pull/170). De bronmigratie staat in 301e2b80. De drie oude patronen zijn in de bron omgezet naar mod, not en print line. Imports gebruiken schuine strepen. De eerste [CI-run](https://github.com/majd652/open-bim-studio/actions/runs/50036404010) test de eerdere tussenversie 68819de1 met compatibiliteitsaliassen.

De [build van de gemigreerde versie](https://github.com/majd652/open-bim-studio/actions/runs/50040751863) gebruikt commit 6d168e13. Alle drie de systemen zijn begonnen en hebben de Python-tests doorlopen.

| Platform | Preview en controle |
|---|---|
| Ubuntu 24.04 x64 | [Archief van 6d168e13](https://github.com/majd652/open-bim-studio/actions/runs/50040751863/artifacts/17111467498). Build, --self-test en ldd -r geslaagd. SHA-256 van het GitHub-archief is 0034ffccfe3b803b715a9ed47ca8b27c4dbf05a315e11305ad2d587436e7157f. |
| Windows x64 | Lokaal build/desktop-native-win32/Open-BIM-Studio.zip met bron 301e2b80 en verpakkingscode 6d168e13. SHA-256 is 06d4eeccf283b423d8e4d05b344017e1b04a00fdbc19ff200684797d1fade427. Ook de [tussenversie 68819de1](https://github.com/majd652/open-bim-studio/actions/runs/50036404010/artifacts/17110458192) is gebouwd. |
| Windows x64 op GitHub | [Archief van 6d168e13](https://github.com/majd652/open-bim-studio/actions/runs/50040751863/artifacts/17116875905). Build en --self-test geslaagd. SHA-256 van het GitHub-archief is 87a284d317e451c278cab1663f870c4685ba1f6f7023f8b85d2c51ee666b6a7c. De uitgebreide paviljoentest gebruikte de lokale ZIP. |
| macOS Intel | [Eerste Intel-poging](https://github.com/majd652/open-bim-studio/actions/runs/50040751863/job/154261977848) en [versie zonder extra LLVM-installatie](https://github.com/majd652/open-bim-studio/actions/runs/50057156000/job/154318229128) in eerdere configuraties. De tweede poging mislukte bij de installatie van gobject-introspection voor HarfBuzz. |
| macOS Apple Silicon | Zowel macos-15 als de [afzonderlijke poging op macos-26](https://github.com/majd652/open-bim-studio/actions/runs/50051590949) zijn na circa 15 minuten door GitHub geannuleerd. Volgens de annotaties was er onvoldoende runnercapaciteit. Geen compilatie of test uitgevoerd op arm64. |

## Uitgevoerde controles

| Onderdeel | Handeling en acceptatiecriterium | Vaststelling |
|---|---|---|
| Bestaande Windows-ZIP | Archief controleren, uitpakken en de executable vergelijken met het origineel | Geslaagd. SHA-256 van ZIP is 840beda5ee75bb745cca3b0708370d790701a6a1405eed62ad6fb57e0bcb2378. |
| Windows-start | Vanuit een tijdelijke map --self-test uitvoeren. Verwacht exitcode 0. | Geslaagd. Deze ingang sluit vóór het tekenen. De standaard zelftest bevat geen inhoudelijke controles. |
| Windows-regressies | Voer de twaalf bestaande testprogramma’s uit en vergelijk elke regel met het bijbehorende expected.txt-bestand. | 12/12 geslaagd. Zie lijst hieronder. |
| Paden en tools | Draai python -B -m unittest discover -s tools/tests. | Eerst 2 van 27 mislukt door backslashes. Na padcorrectie 27/27. Met de nieuwe buildtests 30/30. |
| CAD-kernel | Compileer met de officiële release. Controleer patroonfouten en waarschuwingen. | Aanvankelijk 90 patroonfouten. Met aliassen compileerde de kernel. De lokale naam count in area2.dl is hernoemd naar vertexCount. |
| Geheugenbeheer | Compileer de regressie nested_flex_managed_call_arguments en vergelijk de uitvoer. | De officiële release crashte bij zeven bibliotheekmodules en bij de hoofdapp met managed temporary storage is not registered. Na de compilerpatch gaf het kleine programma de vier verwachte vrijgaven. |
| Windows-koppeling | Link de negen objecten samen met de JSON-test en herhaal met een geïsoleerde vcpkg-installatie. | Beide keren 8/8 geslaagd. Het testarchief bevatte 12 shaders en 11 vcpkg-licentiebestanden. |
| Paviljoen in uitgepakte Windows-ZIP | Test de ZIP-integriteit, beperk PATH tot Windows en System32, start bin/open-bim-studio.exe --pavilion --export-sheets in een lege werkmap. | Gelukt. Tussenversie gereed na 62,7 s en gemigreerde versie na 59,1 s. De eerste frame kostte 57,8 s bij de gemigreerde build. Eén meting per build. Visuele kwaliteit en interactieve bediening blijven open. |
| Tekeningen en model | Verwacht twee SVG’s, twee PDF’s en twee modelbestanden. Parseer XML en JSON, controleer de PDF-markeringen en lees gzip/CBOR met cbor2 6.3.0. | Geslaagd. IFCX 35.735.378 bytes, IFCXB 6.282.211 bytes. Beide komen inhoudelijk overeen. Ook de modelgegevens van de tussenversie zijn gelijk aan de gemigreerde versie. |
| JSON en IFCX | Controleer groot document, aantal velden, laatste veld, Unicode, lege tekst, aanhalingstekens, surrogaatpaar en onvolledige invoer. | 8/8 geslaagd zonder aliassen, ook bij rechtstreeks linken met de Windows-bibliotheken. |
| Geometrie na migratie | Compileer angle, area2, area2_centroid, spline, triangulate2 en triangulate2_ownership en vergelijk met expected.txt. | 6/6 geslaagd. |
| Bibliotheken na migratie | Compileer de kernel, model, GPU, scene, views, files, IFC, IFC-write en drawing zonder aliassen. | 9/9 objectbestanden gemaakt. Er blijven waarschuwingen over de groepering van operanden, onder meer in triangulate2, trappen en bevestigingsmiddelen. |
| Bronmigratie | Vergelijk alle tekenreeksen vóór en na conversie en zoek oude uitvoerbare patronen. | 1.096 DynLex-bestanden gewijzigd. Tekenreeksen gelijk. Alleen een beschrijvende opmerking bevat nog een oude formulering. |
| Shaders | Bouw de vier eerder gecontroleerde shaders opnieuw op uit bron. | Open. De release mist shader sample en shader buffer read. De preview gebruikt de meegeleverde SPIR-V-bestanden. |
| macOS | Compileer de Cocoa-venstermodule en controleer de C-code voor Vulkan-portabiliteit tegen Vulkan-headers. | Gecontroleerd met Windows-hosttools. Een Mac moet daadwerkelijke rendering, muisinvoer en tekst nog bevestigen. |

De twaalf bestaande controles zijn body_round_trip, construction_round_trip, interface_language, lao_shaping, link, mesh_round_trip, plan_pan, png_library, text_atlas_paths, text_glyphs, ui_layout en wireframe_round_trip. Dit zijn afzonderlijk gebouwde testprogramma’s voor de eerdere Windows-versie.

## Bouwproblemen en reproduceerbaarheid

- De Windows-installer voor DynLex gaf fout 1603 bij administratief uitpakken. De bestanden zijn daarna rechtstreeks uit de gecontroleerde MSI gelezen. De lokale testcompiler gebruikt LLVM 23 van revisie 102332db in plaats van 5bd80996 en heeft geen WebAssembly-linker. De CI-configuratie gebruikt de officiële LLVM-pin.
- Windows blokkeerde aanvankelijk toegang tot de cache, Ninja en de linker. De proeven gebruiken geïsoleerde uitvoer en --no-incremental. De native compiler en de linkstap zijn daarna met toegang tot de lokale toolchain uitgevoerd.
- De lokale WSL-installatie ontbreekt. De GitHub-koppeling gaf 403 bij het aanmaken van de branch. Na hernieuwde aanmelding via Git kon de branch worden gepusht.
- De lokale WiX-installatie ontbreekt. De bestaande Windows-levering is een ongetekende portable ZIP. Een MSI, ondertekening en een test op een schone computer staan nog open.
- De oude uitvoerbare Windows-code gebruikt een externe tekenfunctie voor de dialoogachtergrond. De nieuwe versie tekent via de Vulkan-batch. Open Instellingen en de dialoog voor niet-opgeslagen wijzigingen in beide thema’s en controleer transparantie en interactie.
- De eerste start zonder aliassen las een inmiddels verwijderd bestand uit de Git-index. Na het vastleggen van de verwijdering kon de voorbereiding verder.
- GitHub kon de eerste macOS-taak bij gebrek aan capaciteit op Apple Silicon niet starten. De volgende configuratie gebruikt macos-15-intel. Deze test dekt geen native arm64-build.
- [Homebrew maakt geen nieuwe Intel-macOS-pakketten](https://docs.brew.sh/Support-Tiers). De gedeelde uitvoer toonde de stappen voor GLib en de compilatie van Z3 als afhankelijkheid van LLVM. De eerste Intel-taak is na ruim drie uur installatie gestopt omdat een vervangende configuratie al draaide. De twee afgeronde platformtaken bleven behouden. Commit 3139d35d vermijdt de extra Homebrew-installatie van LLVM en scheidt de installatiestappen. Het hernoemen van een symbool in een Mach-O-proefbestand werkte met llvm-objcopy op Windows.
- De handmatige windows-compiler.yml verwees naar drie verplaatste tests. De compilerupload en de drie tests zitten al in het Windows-releaseproces. De oude workflow is op de aparte branch verwijderd in 56dff975. Alle drie de resterende workflows slaagden voor actionlint 1.7.9 en de 30 Python-tests slaagden. Er is voor deze opruiming geen volledige herbouw gestart.
- Git Credential Manager wachtte bij de laatste push op een accountkeuze. Expliciete selectie van de al aangemelde gebruiker voor die ene push werkte. Er zijn geen opgeslagen accounts gewijzigd.
- De eerste Windows-controle van modulegrenzen vergeleek backslashes met schuine strepen. De controle gebruikt nu path.as_posix(). Git Bash had ook een expliciet pad naar Python 3 nodig.
- vcpkg vernieuwde bestanden in een door Git gevolgde cache. De preview heeft nu per buildmap een eigen installatiemap voor de tekstbibliotheken.

## Zelf opnieuw bouwen

Gebruik de stappen in [desktop-previews.yml](../../.github/workflows/desktop-previews.yml) met Studio en DynLex in naast elkaar gelegen mappen. Bouw de vastgelegde compiler in release-modus. De patch voor 2026.49.0 moet bij master achterwege blijven. Gebruik vervolgens in de Studio-map `python -B tools/portable_build.py ../dynlex/build/dynlex` met op Windows de extensie .exe en de toolchainvariabelen uit scripts/install.ps1 van DynLex. Voeg op Windows --windows-checks toe voor de dertien regressietests. De logboeken, objecten en het archief komen onder build/desktop-native-<platform>. De versie in het programma komt uit de Git-commit bij de start van het bouwen.

Pak het archief helemaal uit en start bin/open-bim-studio of bin/open-bim-studio.exe. Op Linux zijn de dynamische bibliotheken van de Ubuntu-build nodig, waaronder GLFW, FreeType, libpng, HarfBuzz, X11 en Vulkan. Op macOS zijn de Homebrew-bibliotheken en MoltenVK nodig. Test op een machine met een werkende Vulkan-driver. Controleer het openen, draaien, wijzigen, opslaan en opnieuw openen van een voorbeeldmodel. Controleer ook de fonts en de rendering van de dialoogvensters. Dit blijft een afzonderlijke handmatige test.

## Acceptatiematrix van open GitHub-issues

De [openstaande issues](https://github.com/OpenAEC-Foundation/open-bim-studio/issues) zijn op 17 december 2026 via de GitHub-API opgehaald. De 55 rijen geven per issue een voorgestelde controle. Een open productwens geldt pas als geaccepteerd na uitvoering op een passende build. Pull requests zijn apart behandeld.

| Issue | Acceptatietest | Resultaat |
|---|---|---|
| [#169](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/169) | Pak de ZIP uit op een schone Windows x64-machine, start zonder SDK, open een model en sla het opnieuw op. | Gemigreerde ZIP uitgepakt, gestart met beperkt PATH, paviljoen opgeslagen en heropend op de ontwikkelmachine. Schone pc nog open. |
| [#168](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/168) | Start de Linux-build op Ubuntu 24.04 en Mint 22 met systeem-GLFW. Controleer met ldd -r op ontbrekende symbolen en open het voorbeeld. | Ubuntu 24.04 --self-test en ldd -r geslaagd. Interactieve start en Mint 22 nog open. |
| [#167](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/167) | Exporteer via de CLI een ondersteund bronbestand naar IFC. Valideer geometrie en foutcode bij een ongeldig bestand. | Niet uitgevoerd |
| [#165](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/165) | Start op Linux ARM64 met beheerde werkmap. Controleer sessie-isolatie, opslag en herstart. | Niet uitgevoerd |
| [#164](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/164) | Wissel een BCF-onderwerp offline uit en controleer GUID, camera en opmerkingen in een tweede viewer. | Niet uitgevoerd |
| [#163](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/163) | Trek een afgeronde vorm af. Controleer gesloten volume en exacte gebogen vlakken in de B-rep-export. | Niet uitgevoerd |
| [#162](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/162) | Voer REUSE lint uit en controleer per meegeleverde bibliotheek de licentie en verplichte vermeldingen. | Niet uitgevoerd |
| [#161](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/161) | Schrijf hetzelfde model naar JSON en CBOR en lees beide terug. Vergelijk objecten en verwijzingen met het oorspronkelijke model. | Imports, schema’s en 314 data-items gelijk. Alleen header.id en timestamp verschillen door bestandsnaam en tijdstip. Beide bestanden heropend via de editor. De API gaf identieke elementenlijsten met onder meer 3 wanden, 11 vloeren, 3 openingen en 21 lineaire elementen. |
| [#160](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/160) | Reserveer een trapgat, wijzig de contour en genereer de trap. Controleer vrije hoogte en vloersnede. | Niet uitgevoerd |
| [#146](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/146) | Plaats twee bibliotheekobjecten met verschillende maten. Controleer maatvoering en heropen het model. | Niet uitgevoerd |
| [#145](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/145) | Plaats een losse trap en een meerlaags trappenhuis. Controleer bordessen, aansluitingen en IFC-entiteiten. | Niet uitgevoerd |
| [#144](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/144) | Exporteer een proefonderdeel per ondersteund fabricageformaat en controleer maat, eenheid en oriëntatie in de doelsoftware. | Niet uitgevoerd |
| [#135](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/135) | Maak één bladweergave met twee bladen. Controleer volgorde en afzonderlijke pagina’s na export en heropenen. | Niet uitgevoerd |
| [#134](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/134) | Gebruik een element in een groep en een samenstelling. Verwijder één relatie en controleer de andere. | Niet uitgevoerd |
| [#133](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/133) | Open een DWG met lagen en dynamische blokken, wijzig een blok en vergelijk afdruk en scherm. | Niet uitgevoerd |
| [#132](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/132) | Bewerk hetzelfde model in twee lokale sessies. Controleer conflicten en behoud van beide onafhankelijke wijzigingen. | Niet uitgevoerd |
| [#131](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/131) | Voer een voorbeeldopdracht via de chatbot uit en verifieer de modelwijziging en herstel na een fout. | Niet uitgevoerd |
| [#130](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/130) | Maak en lees een object via de gedocumenteerde API en MCP. Vergelijk identiteit en foutmeldingen. | Niet uitgevoerd |
| [#129](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/129) | Vergelijk de aantallen uit een SQL-staat met handmatig getelde elementen, ook na een modelwijziging. | Niet uitgevoerd |
| [#127](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/127) | Verander een tekenregel en controleer dat het voorbeeld direct verandert en annuleren het model intact laat. | Niet uitgevoerd |
| [#125](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/125) | Wissel een gevelsysteem tussen VO, DO en UO. Controleer de drie representaties en stabiele objectidentiteit. | Niet uitgevoerd |
| [#123](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/123) | Maak MEP-, constructieve en bouwkundige plannen en controleer de beschikbare fasen per type. | Niet uitgevoerd |
| [#120](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/120) | Open import en export vanuit Samenwerken. Controleer formaatkeuze, IFC Git en SuperCloud-acties. | Niet uitgevoerd |
| [#115](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/115) | Splits een vlak en trek het uit. Controleer selectie, volume, opslaan en ongedaan maken. | Niet uitgevoerd |
| [#111](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/111) | Verplaats een modeltab naar een tweede venster en controleer dat opslaan, undo en redo het actieve model volgen. | Niet uitgevoerd |
| [#108](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/108) | Bevestig een ligger aan een hellend werkvlak. Wijzig de helling en controleer beide eindpunten. | Niet uitgevoerd |
| [#104](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/104) | Kies Nederlands en controleer type-, rol- en componentnamen in schermen, dialoogvensters en na herstart. | Alleen bestaande taaltest geslaagd |
| [#100](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/100) | Splits een paneel, kies twee verschillende editors en herstel de indeling na opnieuw openen. | Niet uitgevoerd |
| [#97](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/97) | Plaats openingen in wand, vloer, dak en gevelsysteem en controleer laagranden in doorsnede. | Niet uitgevoerd |
| [#95](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/95) | Sla een eigen parametrisch profiel op en controleer maatwaarden in de geëxporteerde IFC-propertyset. | Niet uitgevoerd |
| [#93](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/93) | Kies twee classificatiesystemen voor verschillende typen en controleer de overeenkomstige IFC-referenties. | Niet uitgevoerd |
| [#87](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/87) | Koppel ieder reviewpunt uit de oorspronkelijke lijst aan een test, resultaat en verantwoordelijke. | Niet uitgevoerd |
| [#77](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/77) | Vergelijk bevestigingsdetails op de GPU met de referentie en controleer dat het model geen extra driehoeken krijgt. | Niet uitgevoerd |
| [#76](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/76) | Zoom bij een grote gevel in en uit en vergelijk detailniveau, responstijd en gelijkblijvende IFC-data. | Niet uitgevoerd |
| [#72](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/72) | Laat twee gevelsystemen in een open hoek aansluiten en controleer dat de hoekstijl ontbreekt. | Niet uitgevoerd |
| [#71](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/71) | Plaats ronde stijlen, regels en panelen. Controleer doorsnede en geëxporteerde vorm. | Niet uitgevoerd |
| [#70](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/70) | Wijzig de omtrek van een gevelsysteem en controleer dat de vakverdeling binnen de contour blijft. | Niet uitgevoerd |
| [#69](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/69) | Selecteer het hele gevelsysteem en versleep een greep. Controleer dat alle vakken meebewegen. | Niet uitgevoerd |
| [#68](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/68) | Exporteer een kozijn als IfcWindow en controleer de gekozen KW- of FB-code. | Niet uitgevoerd |
| [#67](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/67) | Volg objectidentiteiten van aanzicht, raster en niveau door opslaan, heropenen en IFC-export. | Niet uitgevoerd |
| [#66](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/66) | Controleer voor een representatief object per type de IFC-entiteit, GUID en standaardpropertysets. | Niet uitgevoerd |
| [#65](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/65) | Stel breedtegraad, lengtegraad en CRS in en controleer de positie van een bekend punt na IFC-export. | Niet uitgevoerd |
| [#63](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/63) | Wijzig één niveau in een niet-rechthoekige contour. Controleer dat het andere niveau gelijk blijft. | Niet uitgevoerd |
| [#62](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/62) | Exporteer een raster met hoogte en controleer IfcGrid, IfcGridAxis en de positie in 3D. | Niet uitgevoerd |
| [#61](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/61) | Verplaats een rasteruiteinde en controleer de afstand tot de bol en de onafhankelijke lengtegrepen. | Niet uitgevoerd |
| [#58](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/58) | Maak een constructieplattegrond en vergelijk zichtbare elementen, labels en lijnen met de ingestelde regels. | Niet uitgevoerd |
| [#57](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/57) | Overschrijf de labelgrootte op één aanzicht en controleer overerving en herstel van de standaard. | Niet uitgevoerd |
| [#56](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/56) | Gebruik hetzelfde aanzicht als plattegrond, doorsnede en detail. Controleer identiteit en tekenregels. | Niet uitgevoerd |
| [#40](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/40) | Wijzig een parameter van een familietype en controleer alle instanties en referenties. | Niet uitgevoerd |
| [#39](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/39) | Verifieer uitgever, certificaatketen en tijdstempel van iedere distributie en controleer afwijzing na wijziging. | ZIP is ongetekend |
| [#30](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/30) | Selecteer afzonderlijk hoek, rand en vlak in plattegrond en 3D. Controleer dat hetzelfde onderdeel oplicht. | Niet uitgevoerd |
| [#22](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/22) | Controleer voor een wijziging in gevelsystemen de eigenaar, modulegrenzen en Linux-validatie. | Niet uitgevoerd |
| [#13](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/13) | Controleer modulemanifesten en eigenaarschap en voer de laagcontrole uit op ongewenste afhankelijkheden. | scripts/check-layers.sh geslaagd met bestaande baseline. Voor 33/33 productmanifesten stemmen docs/OWNERS.md en .github/CODEOWNERS overeen. Twee testfixtures uitgesloten. |
| [#6](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/6) | Verbind twee liggers, verplaats een uiteinde en controleer dat de parametrische verbinding volgt. | Niet uitgevoerd |
| [#5](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/5) | Exporteer één modeltekening naar IFCCAD en vergelijk schaal, lijnen en tekst in een onafhankelijke lezer. | Niet uitgevoerd |

[English](README.md) · **Nederlands**

<div align="center">

# Open BIM Studio

**Native BIM-modellering, parametrische componenten en tekeningen uit het model, gebouwd op een eigen CAD-kernel in DynLex.**

[![Release](https://img.shields.io/github/v/release/majd652/open-bim-studio?include_prereleases&label=preview&color=D97706)](https://github.com/majd652/open-bim-studio/releases)
[![Windows release](https://github.com/majd652/open-bim-studio/actions/workflows/windows-release.yml/badge.svg)](https://github.com/majd652/open-bim-studio/actions/workflows/windows-release.yml)
[![Licentie: MPL-2.0](https://img.shields.io/badge/license-MPL--2.0-blue)](#licentie)

### [Download de app](#download) · [PowerShell](#windows-in-powershell) · [GitHub Actions](#handmatig-bouwen-op-github)

![Het voorbeeldgebouw in de 3D-weergave: twee verdiepingen gelaagde wanden met ramen op palen, het stramien en een kleine plattegrond in de hoek](docs/images/readme/hero.png)

</div>

Open BIM Studio is een applicatie van de [OpenAEC Foundation](https://github.com/OpenAEC-Foundation) om bouwmodellen te maken en te bewerken. Je modelleert wanden, vloeren, daken, kolommen, balken, palen, wapening en staalverbindingen, bekijkt ze in 2D en 3D, en maakt plattegronden, gevels, staten en bladen uit hetzelfde model.

Open BIM Studio draait op Windows en Linux met Vulkan en GLFW. De applicatie en haar CAD-kernel zijn geschreven in [DynLex](docs/notes/dynlex-guide.md).

> **Ontwikkelpreview.** `main` is de gedeelde ontwikkelbasis, geen productierelease. Functies en bestandsformaten veranderen nog. Dat de compiler een build maakt, betekent niet dat de app, de installer of elke modelleerwerkwijze getest is.

<!-- downloads -->
[Windows x64 (.zip)](https://github.com/majd652/open-bim-studio/releases/download/desktop-2026.51-673d6e25/Open-BIM-Studio-Windows-x64.zip) · [Linux x64 (.tar.gz)](https://github.com/majd652/open-bim-studio/releases/download/desktop-2026.51-673d6e25/Open-BIM-Studio-Linux-x64.tar.gz) · [macOS Intel (.tar.gz)](https://github.com/majd652/open-bim-studio/releases/download/desktop-2026.51-673d6e25/Open-BIM-Studio-macOS-Intel.tar.gz)
<!-- /downloads -->

## Windows in PowerShell

Open PowerShell in de map `open-bim-studio`. Sluit de app voordat je opnieuw bouwt.

| Wat wil je doen? | Opdracht |
|---|---|
| Bouwen en openen | `.\studio.ps1 build` |
| Opnieuw openen | `.\studio.ps1` |
| Alleen de .exe maken | `.\studio.ps1 build -NoStart` |
| Het voorbeeldgebouw openen | `.\studio.ps1 -Example` |

Je kunt ook dubbelklikken op **`build\windows-app\open-bim-studio.exe`**. Laat de DLL’s, shaders en lettertypen ernaast staan. Wil je de app op een andere pc gebruiken? Pak daar de hele `build\desktop-native-win32\Open-BIM-Studio.zip` uit en open `bin\open-bim-studio.exe`.

**Eerste build op een nieuwe pc** — Installeer Git voor Windows, Python 3.12 en PowerShell 7. De opdracht haalt zo nodig DynLex op en start de installatie van de bouwtools via WinGet. Dit kan om beheerdersrechten vragen en lang duren. Wil je alleen de app gebruiken? Kies de [Windows-download](#download).

## Handmatig bouwen op GitHub

1. Meld je aan en open [Desktop previews](https://github.com/majd652/open-bim-studio/actions/workflows/desktop-previews.yml). Je hebt schrijfrechten nodig om een build te starten.
2. Klik op **Run workflow**, kies `main` en selecteer **Windows**, **Linux**, **macOS** (Intel) of **All**. Klik opnieuw op **Run workflow**.
3. Open de geslaagde run. Kies onder **Artifacts** het pakket voor jouw systeem. Pak de download uit.
4. Pak op Windows ook de binnenste `Open-BIM-Studio.zip` uit. Open `bin\open-bim-studio.exe` en laat de andere bestanden ernaast staan.

Voor een MSI en portable ZIP kies je [Windows app](https://github.com/majd652/open-bim-studio/actions/workflows/windows-app.yml) en klik je op **Run workflow**. Pushes starten geen builds. Wil je alleen de app downloaden? Gebruik de links hieronder.

De eerste macOS-build vult de DynLex-cache. Bij een volgende build met dezelfde compiler en bouwomgeving kan **Compile DynLex** worden overgeslagen na een geslaagde controle. De installatie van bibliotheken en het bouwen van Studio blijven nodig.

### Een nieuwe Windows-versie uitbrengen

1. Kies bij **Desktop previews → Run workflow** de branch `main` en **Windows**. Vink **Prepare a draft prerelease** aan voor je de build start. Laat het vinkje uit als je alleen wilt testen.
2. Open na een geslaagde build het concept bij [Releases](https://github.com/majd652/open-bim-studio/releases). Pak de Windows-ZIP uit en test `bin\open-bim-studio.exe`.
3. Controleer de versie en klik op **Publish release**. [Refresh README downloads](https://github.com/majd652/open-bim-studio/actions/workflows/release-links.yml) werkt daarna beide README’s op `main` bij. Elk platform houdt zijn meest recente gepubliceerde pakket en de bijbehorende controlesom. Bij een correctie achteraf kun je deze workflow handmatig uitvoeren zonder een build te starten.

## Download

Kies je systeem. De download start zonder GitHub-account. Dit zijn ongetekende testversies. Gebruik een kopie van je project.

<!-- downloads -->
[Windows x64 (.zip)](https://github.com/majd652/open-bim-studio/releases/download/desktop-2026.51-673d6e25/Open-BIM-Studio-Windows-x64.zip) · [Linux x64 (.tar.gz)](https://github.com/majd652/open-bim-studio/releases/download/desktop-2026.51-673d6e25/Open-BIM-Studio-Linux-x64.tar.gz) · [macOS Intel (.tar.gz)](https://github.com/majd652/open-bim-studio/releases/download/desktop-2026.51-673d6e25/Open-BIM-Studio-macOS-Intel.tar.gz)
<!-- /downloads -->

<!-- checksums -->
[SHA256 Windows](https://github.com/majd652/open-bim-studio/releases/download/desktop-2026.51-673d6e25/SHA256SUMS.txt) · [SHA256 Linux](https://github.com/majd652/open-bim-studio/releases/download/desktop-2026.51-673d6e25/SHA256SUMS.txt) · [SHA256 macOS](https://github.com/majd652/open-bim-studio/releases/download/desktop-2026.51-673d6e25/SHA256SUMS.txt) · [Releases](https://github.com/majd652/open-bim-studio/releases)
<!-- /checksums -->

### Windows 10/11 x64

1. Download de **Windows x64**-ZIP hierboven. Klik er in Verkenner met rechts op en kies **Alles uitpakken**.
2. Open de uitgepakte map en daarna de map `bin`.
3. Dubbelklik op **`open-bim-studio.exe`**. Houd de DLL’s en gegevensmappen bij elkaar. Je hebt een Vulkan-stuurprogramma nodig.

### Linux x86-64 · Ubuntu 24.04

Download het Linux-archief hierboven. Open een terminal in je downloadmap. Gebruik X11 of XWayland met Vulkan. De eerste twee opdrachten installeren zo nodig de bibliotheken op Ubuntu.

~~~sh
sudo apt update
sudo apt install libglfw3 libvulkan1 libfreetype6 libpng16-16t64 libharfbuzz0b zlib1g libx11-6
mkdir Studio
tar -xzf Open-BIM-Studio-Linux-x64.tar.gz -C Studio
cd Studio
./bin/open-bim-studio --example
~~~

Start normaal met `./bin/open-bim-studio`. Controleer ontbrekende bibliotheken met `ldd -r ./bin/open-bim-studio`.

### macOS Intel

Experimentele Intel-versie zonder ondertekening of notarisatie. Download het macOS-archief en open Terminal in de downloadmap. De eerste opdracht installeert de vereiste bibliotheken via Homebrew.

~~~sh
brew install glfw freetype libpng vulkan-loader molten-vk
mkdir Studio
tar -xzf Open-BIM-Studio-macOS-Intel.tar.gz -C Studio
cd Studio
./bin/open-bim-studio --example
~~~

### Eerste controle

Wissel in het voorbeeld tussen plattegrond en 3D, teken een wand, sla een nieuw bestand op en open het opnieuw. Vervang `--example` door het pad naar een `.ifcxb`-bestand tussen aanhalingstekens om het direct te openen. Met `--self-test` controleer je de opstart zonder het grafische venster te testen.

Zie het [acceptatierapport](docs/notes/acceptatie-desktop-2026-12-17.md).

### Downloaden vanaf een GitHub Actions-job

Deze extra stappen gelden alleen voor downloads uit GitHub Actions. Voor de openbare downloads hierboven heb je geen account nodig.

1. **Meld je aan bij GitHub.** Voor downloaden is leestoegang genoeg. Je hoeft geen nieuwe build te starten.
2. Zie je de stappen van één taak, zoals in [deze Linux-job](https://github.com/majd652/open-bim-studio/actions/runs/50253629504/job/154994724315)? Klik links boven de lijst met jobs op **Summary**. Je kunt ook [het overzicht van deze run](https://github.com/majd652/open-bim-studio/actions/runs/50253629504) rechtstreeks openen.
3. Scrol omlaag naar **Artifacts**. Klik op de pakketnaam of het downloadpictogram ernaast. Kies voor deze Linux-job **Open-BIM-Studio-ubuntu-24.04-X64**. Kies voor Windows **Open-BIM-Studio-windows-2025-X64**.
4. Pak de gedownloade ZIP uit. Op Linux vind je daarin `Open-BIM-Studio.tar.gz`. Gebruik bij de Linux-stappen hierboven de bestandsnaam uit die ZIP. Op Windows pak je ook `Open-BIM-Studio.zip` uit en dubbelklik je op `bin\open-bim-studio.exe`.

Zie je geen download? Controleer of je bent aangemeld en de taak is geslaagd. Is het pakket verlopen, open dan een recentere geslaagde run bij [Desktop previews](https://github.com/majd652/open-bim-studio/actions/workflows/desktop-previews.yml).

## Waarom gebruiken?

- **Vrij en open.** Broncode onder MPL-2.0. Geen licentiekosten, geen account, geen lock-in.
- **Open formaten.** Projecten worden als IFCX opgeslagen; IFC gaat erin en eruit.
- **Eén model, alle uitvoer.** Plattegronden, doorsneden, gevels, 3D, staten en bladen komen uit het model en worden er niet naast getekend.
- **Parametrisch waar het telt.** Wand- en bouwsysteemtypes, gehoste ramen, trappen, wapeningskorven en staalverbindingen houden hun parameters en blijven bewerkbaar.
- **Constructieve details in hetzelfde model.** Wapening met posities en buigstaten, en staalverbindingen met platen, bouten en lassen.
- **Aan te sturen door programma's.** Een lokale API en een MCP-adapter laten andere programma's en AI-assistenten de editor bedienen.

## Schermafbeeldingen

| | |
|---|---|
| ![Constructieve plattegrond van het voorbeeldgebouw met stramien en gearceerde gelaagde wanden](docs/images/readme/plan.png) **Plattegrond met stramien en gelaagde wanden** | ![Noordgevel van het voorbeeldgebouw met verdiepingspeilen en stramienkoppen](docs/images/readme/elevation.png) **Gevel uit het model** |
| ![Staalhal in 3D: kolommen, spanten, gordingen en windverbanden](docs/images/readme/steel-3d.png) **Staalhal met parametrische verbindingen** | ![Plattegrond van korven, wand- en vloerwapening met posities](docs/images/readme/reinforcement.png) **Wapening met posities** |
| ![Hoeveelhedenstaat met wanden, ramen, deuren, vloeren, palen en ruimten](docs/images/readme/schedule.png) **Hoeveelhedenstaat** | |

De schermafbeeldingen tonen de Engelse interface. Ze worden gemaakt door `python3 tools/build_readme_images.py` uit de modellen in deze repository.

## Modelleren

| Onderdeel | Wat er nu is |
|---|---|
| Bouwmodel | Bouwlagen, stramien, gelaagde wanden, vloeren, daken, plafonds, sparingen, balken, kolommen, palen en blijvende ruimten |
| Parametrische systemen | Bouwsysteemtypes met frames en panelen, gehoste raamsystemen, trappen, leuningen en componentbibliotheken |
| Direct bewerken | Selectie, grips, numerieke eigenschappen, snappen, transformaties, contourbewerking met Tab, Push/Pull en vlakken splitsen |
| Wapening | Parametrische staven, korven, beugels, oppervlaktewapening en netten; posities, buigstaten en NL/internationale notatie |
| Verbindingen | Parametrische staalverbindingen, profielinkortingen, platen, bouten, lassen en herbruikbare verbindingstypes |
| Views en tekeningen | Plattegronden, doorsneden, 3D-views, section boxes, maatvoering, labels, tekenstandaarden, bladen en PDF/SVG-uitvoer |

Dit zijn onderdelen die gebouwd zijn, geen bewering dat elke combinatie af of gevalideerd is.

- **Wapening.** Staven worden standaard als hartlijnen met dieptetest getoond, zodat 3D snel blijft; het menu Graphics laat hun diameters zien. Zie [reinforcement scope](docs/notes/reinforcement-scope.md) en de [reinforcement library](docs/notes/reinforcement-library.md).
- **Staalverbindingen.** Recepten voor kopplaten, fin plates, hoeklijnen, stuiken, knoopplaten en voetplaten, en benoemde types die je hergebruikt. Zie de [steel connection guide](docs/notes/connections.md) en de [bewerkbare staalhal](tests/models/steel-connection-hall.bim).

## Uitwisseling

| Formaat | Openen | Opslaan / exporteren |
|--------|------|---------------|
| **IFCX binair** (`.ifcxb`) | Ja | Ja, het projectformaat van de editor |
| **IFCX** (`.ifcx`, JSON) | Ja | Ja |
| **IFC** (`.ifc`) | Ja | Ja |
| **BIM-tekst** (`.bim`) | Ja | Ja, voor fixtures en ontwikkeltools |
| **DXF** (`.dxf`) | Als referentiegeometrie | Ja, R2000: de actieve plattegrond (2D) en het model (3D, met ACIS-solids) |
| **DWG** (`.dwg`) | Als referentielijnen, via LibreDWG als dat geïnstalleerd is | Ja, R2000, native geschreven: dezelfde 2D-plattegrond en hetzelfde 3D-model |
| **PDF / SVG** | Hulpmiddelen voor tekeningimport | Ja, tekeningen en bladen |

Ondersteunde IFC-elementen worden bewerkbare native objecten; andere geïmporteerde geometrie blijft alleen-lezen. DXF ondersteunt nog niet alle entiteiten. De applicatie kan nog niet elke brontekening of elk geïmporteerd object als parametrische geometrie opbouwen; bewaar dus je bronbestanden als je heen-en-terug test. IFC/IFCX-ondersteuning is in ontwikkeling en geen certificering.

## MCP

De editor biedt een lokale automatiserings-API via een map (`--api MAP`, of **Collaborate > Automation > API / MCP**). Daarop draaien een stdio-MCP-adapter en een optionele HTTP-adapter op loopback. Een assistent kan het model lezen, wanden, vloeren, stramienlijnen en bouwsystemen maken, eigenschappen en types aanpassen, lintopdrachten geven, ongedaan maken en opnieuw doen, en schermafbeeldingen maken. Elke modelwijziging is één ongedaan-maakstap in de editor die je voor je hebt, en de API en adapters draaien alleen op je eigen computer. Zie [automation/README.md](automation/README.md).

## Testen en betrouwbaarheid

- **456 headless applicatietests.** Elke test is een DynLex-programma in de map `tests/` van een module, met een vastgelegde verwachte uitvoer (`*.expected.txt`); `build.sh test` compileert, draait en vergelijkt ze.
- **218 kerneltestprogramma's** in `kernel/tests/`. De laatste maatgevende run haalde 173 van de 212 fixtures; de 39 fouten zijn ouder dan de modulesplitsing en staan in [`kernel/tests/KNOWN-FAILURES.md`](kernel/tests/KNOWN-FAILURES.md).
- **44 Python-tests** voor de MCP- en HTTP-adapters in `automation/mcp/test_mcp.py`.

Bron van de getallen: bestanden `*/tests/*.expected.txt` buiten `kernel/`, `*.dl`-bestanden onder `kernel/tests/`, en `def test_` in `test_mcp.py`. Het [consolidatierapport](docs/CONSOLIDATIE.md) legt de geteste basis en bekende fouten vast; het is geen algemene groene buildbadge.

## Huidige beperkingen

- **Geen productierelease.** Bestandsformaten kunnen tussen previews nog veranderen.
- **Windows** — Gebruik voor de praktijktest de portable ZIP.
- **De Linux-app heeft X11 nodig.** Hij draait onder XWayland, niet als native Wayland-client.
- **Sparingen in platen hebben nog geen afgeronde werkwijze in de interface.** De geometrie is wel geïntegreerd.
- **Grote modellen zijn traag.** Prestaties bij grote modellen en volledige GUI-regressietests zijn in bewerking.
- **Import is niet volledig parametrisch.** Niet-ondersteunde IFC-elementen blijven alleen-lezen en DXF ondersteunt nog niet alle entiteiten.
- **Volledige builds zijn zwaar.** Een volledige compilatie kan 10 GB RAM benaderen of overschrijden.

Iets gevonden? [Maak een issue](https://github.com/OpenAEC-Foundation/open-bim-studio/issues).

## Onder de motorkap

De applicatie is geschreven in DynLex, een programmeertaal van Engelse zinnen die naar native code compileert. Ze heeft een eigen CAD-kernel (`kernel/`) voor vlakke, NURBS- en B-rep-geometrie, een semantisch BIM-model met transacties en ongedaan maken (`bim/`), en een Vulkan-renderer (`viewer/`). De code is verdeeld in modules in zes lagen, van kernel tot interface; elke module beschrijft zichzelf in een `MODULE`-manifest en `scripts/check-layers.sh` bewaakt de importrichting. Een kleine C-laag (`platform/`) verbindt met het besturingssysteem.

## Bijdragen

- **Probeer het op een echt project** en meld fouten of ontbrekende functies als [issue](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/new). Vermeld de commit of versie van de app, het besturingssysteem, GPU en driver als dat ertoe doet, de stappen om het te reproduceren, wat je verwachtte en wat er gebeurde, en een klein algemeen voorbeeldmodel.
- **Schrijf code.** Lees [CONTRIBUTING.md](CONTRIBUTING.md), de [afspraak voor twee computers](docs/TWEE-COMPUTERS.md) en het [werkbord](docs/WERKBORD.md). Begin een korte taakbranch vanaf `main`, houd productcode in DynLex, lever tests en resterende beperkingen mee in de PR, en stem wijzigingen aan gedeelde model-, editor-, renderer- en bestandsformaatcode af. Compilerwerk hoort in de DynLex-repository.

Houd privé-projecttekeningen, klantmodellen, inloggegevens en lokale toolchainpaden buiten deze openbare repository. Inhoud en commitberichten in de repository zijn Engelstalig.

## Snel beginnen (ontwikkelaars)

Git haalt alleen de broncode op. Werk een bestaande schone kopie van deze fork als volgt bij. Ga voor de kant-en-klare app naar [Download](#download).

~~~sh
git switch main
git pull --ff-only origin main
~~~

Op Windows volg je de [PowerShell-stappen](#windows-in-powershell).

### Linux · Ubuntu 24.04

Begin voor een nieuwe build in een lege bovenliggende map met Git en Python 3.12. Kloon beide repositories naast elkaar. De vastgezette compiler bevat de correctie voor geneste flex-aanroepen al. Laat de oude compilerpatches weg. Reserveer extra tijd en schijfruimte voor LLVM.

~~~sh
git clone https://github.com/majd652/open-bim-studio.git
git clone https://github.com/OpenAEC-Foundation/dynlex.git
cd dynlex
git checkout --detach 8df7b7292433046ad2126b4aabd5751ab9ce5204
git -c "url.https://github.com/.insteadOf=git@github.com:" submodule update --init --recursive
~~~

Begin in `dynlex` met Clang, Ninja en GNU binutils beschikbaar.

~~~sh
./scripts/install.sh
sudo apt-get install libglfw3-dev libharfbuzz-dev libfreetype-dev libvulkan-dev libpng-dev libx11-dev zlib1g-dev
./scripts/build.sh --release
cd ../open-bim-studio
python3 -B tools/portable_build.py ../dynlex/build/dynlex
./build/desktop-native-linux/package/bin/open-bim-studio --example
~~~

Test de buildhulpmiddelen vanuit de Studio-repository met `python -B -m unittest discover -s tools/tests` (op Linux met `python3`). Houd bij weinig geheugen één compiler per computer actief.

### Tests

Begin met een kleine headless bundel in plaats van de hele set:

```sh
bash ./build.sh bundle ui_layout text_glyphs plan_pan
```

Gebruik hoogstens **drie tests per bundel**: tests die de volledige editor- of viewlaag importeren, zijn duur, ook zonder venster. Een bundel compileert één keer, draait de controles en vergelijkt ze met de verwachte uitvoer; zoek elke compilermelding of runtimefout uit. Een release vraagt daarnaast een volledige app-build en interactieve en installatiecontroles op het doelplatform.

De README-beelden maak je met `python3 tools/build_readme_images.py` (Xvfb, Mesa's software-Vulkan en Pillow; geen GPU nodig); `--check` controleert ze.

### Indeling van de code

```text
kernel/        CAD-kernel: core/, planar/, nurbs/, space/, brep/, acis/, fast/, tests/, reference/, docs/
bim/           De BIM-kern: document, elementidentiteit, psets, instellingen, index, ongedaan maken
viewer/        Vulkan-laag, shaders, scène, instanties, doorsnedekappen, clashes, canvas
exchange/      ifcx (het native binaire formaat), dxf_dwg, step, import (tekeningen, afbeeldingen, caches)
ifc/           IFC-schema, STEP lezen en schrijven, psets, promote
views/         common, drawings, sheets, schedules, export (SVG, PDF)
materials/     Doorsnedematerialen, arceringen, bibliotheek
localisation/  Landinhoud als data (registry, nl); leeg tot fase 4
automation/    De request/response-API en de MCP- en HTTP-adapters
ui/            editor (het toolraamwerk), properties, panels, shell (main.dl, lettertypen, iconen)
elements/      linear, connection, planar, object: de vormklassen
pattern/       common, grids (Building System)
structural/    rebar, steel, results
architectural/ openings, stairs, spaces
mep/           common (netwerken)
platform/      obs_platform.c, de C-laag per besturingssysteem
generated/     Het modelrecord en de dispatchers, samengesteld uit de MODULE-manifests
tests/         Voorbeeld- en reviewmodellen (tests/models/)
tools/         Modulesamensteller, testbundelaar, probes, iconenmaker, README-beelden, GPU-voorbeeld
installer/     Linux-installer, Windows-pakketscripts en licenties
patches/       Compilerpatches tot ze upstream zijn
lib/           Vervangingen voor de bibliotheek van de compilercheckout (lib/README.md)
scripts/       Het Windows-buildscript en de lagencontrole
build.sh       Lokaal bouwen, starten, testen en installer maken
docs/          Architectuur, besluiten, onderzoek, notities, coördinatie en status
```

`bim/bim_model.dl` bevat de semantische objecten en transacties; `elements/planar/bim_evaluate.dl` leidt de geometrie af; de teken- en scènemodules maken de 2D- en 3D-weergaven. De `bim_editor*.dl`-bestanden in de element-, discipline- en `ui/properties/`-modules voeren bewerkingen uit, en `ui/panels/bim_ui*.dl` en `ui/shell/main.dl` verbinden ze met de interface. `docs/OWNERS.md` noemt de eigenaar per module, de [module guide](docs/notes/module-guide.md) geeft meer achtergrond en het [ontwerp van de modulesplitsing](docs/superpowers/specs/2026-10-28-module-split-design.md) legt de indeling uit.

De repository begon als onderzoeksprogramma. De [visie](docs/vision/vision.md), [architectuur](docs/architecture/overview.md), [ADR's](docs/architecture/decisions/) en het [onderzoek](docs/research/README.md) blijven beschikbaar; oudere plannen kunnen ouder zijn dan de huidige implementatie.

## Licentie

De broncode van de applicatie valt onder MPL-2.0 ([LICENSE](LICENSE)); elk bronbestand draagt een MPL-2.0-vermelding. Afhankelijkheden en meegeleverde bestanden hebben hun eigen voorwaarden; de DynLex-runtime gebruikt LGPL-3.0. Raadpleeg bij het verspreiden van builds de bronvermeldingen van elk onderdeel, de [licentiebundel van de installer](installer/licenses/README.txt), en de vermeldingen bij lettertypen en iconen.

## Handelsmerken

Deze README noemt producten en technieken van anderen, zoals Windows, macOS, Linux en Vulkan. Open BIM Studio is een onafhankelijk project en is niet verbonden aan, goedgekeurd door of gesponsord door hun eigenaars.

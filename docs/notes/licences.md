<!-- SPDX-FileCopyrightText: Open BIM Studio contributors -->
<!-- SPDX-License-Identifier: MPL-2.0 -->
# Desktop licence inventory

24 December 2026 · [Issue #162](https://github.com/OpenAEC-Foundation/open-bim-studio/issues/162) · [Risk R-11](../risks.md)

This first pass covers the source at `68e84c35`, the locked dependencies,
the available Windows dependency tree and the packaging instructions.
It records the notices found and the remaining work for release review.
It is not a legal clearance or a statement about every published archive.

## What the desktop package uses

The [portable packager](../../tools/portable_build.py) copies the root
licence, notices, fonts, icons, message catalogues, shaders and drawing
import helpers. The [Windows installer](../../installer/make-windows-package.ps1)
also collects package notices. The [Linux installer](../../installer/make-installer.sh)
has its own payload rules. Check actual files in each future release.

| Component and source | Licence recorded at source | Distribution and notice |
|---|---|---|
| Studio and its [kernel](../../kernel/LICENSE) | MPL-2.0 | Native executable. [Root LICENSE](../../LICENSE) and MPL-2.0.txt. |
| [DynLex at 8df7b729](https://github.com/OpenAEC-Foundation/dynlex/blob/8df7b7292433046ad2126b4aabd5751ab9ce5204/LICENSE.md) | LGPL version 3 | Compiler used at build time. The runtime archive is linked into the executable. LGPL-3.0.txt and GPL-3.0.txt are present. Verify matching source and relinking materials for each distributed binary. |
| GLFW 3.4 (vcpkg port 1) | Zlib, additional file-specific notices | Windows glfw3.dll and vcpkg notice. System library on Linux and macOS. GLFW.txt is a distribution notice. |
| [Vulkan headers](https://github.com/KhronosGroup/Vulkan-Headers) 1.4.341.0 | Apache-2.0 OR MIT according to the port | Build input. Windows also collects vulkan-headers.txt. |
| [Vulkan loader](https://github.com/KhronosGroup/Vulkan-Loader) 1.4.341.0 | Predominantly Apache-2.0, with file-specific terms. See the upstream notices. | Windows vulkan-1.dll and vcpkg notice. System loader elsewhere. Vulkan-Loader.txt includes the distribution file list. MoltenVK is a separate macOS prerequisite. |
| [zlib](https://zlib.net/) 1.3.2 and libpng 1.6.58 | Zlib and libpng-2.0 | Windows z.dll and libpng16.dll with zlib.txt and libpng.txt in the vcpkg folder. System libraries elsewhere. |
| FreeType 2.14.3 | FTL OR GPL-2.0-or-later | Windows freetype.dll and freetype.txt. System library elsewhere. |
| Brotli 1.2.0 and bzip2 1.0.8 (port 6) | MIT and bzip2-1.0.6 | The Windows dependency tree includes the Brotli DLLs and bz2.dll and their vcpkg notices. |
| HarfBuzz 14.2.0 | MIT-Modern-Variant according to the port | Windows text shaper and macOS library. Linux system package or bundled library depending on packaging path. HarfBuzz.txt, plus package-specific notices where copied. |
| LLVM-MinGW 20260616 UCRT toolchain | Multiple notices in the toolchain LICENSE.TXT | Build tools. The portable Windows package copies llvm-mingw.txt. |
| Inter-Regular.ttf, Inter-Medium.ttf, Inter-SemiBold.ttf and JetBrainsMono-Regular.ttf | OFL-1.1 | [Style Repo 0.4 source notes](../../ui/shell/fonts/README.md), Inter-OFL.txt and JetBrainsMono-OFL.txt in fonts. |
| NotoSansLao.ttf and LiberationMono-Regular.ttf | OFL-1.1 | Lao glyphs and fallback. See NotoSansLao-OFL.txt and LICENSE-LiberationFonts in fonts. |
| osifont.ttf 0.1.20221020 | LGPL version 3 with font exception according to the font metadata | Drawing lettering. The font README records the exception. Check that the exact exception text accompanies distribution. |
| [Application icon and interface glyphs](../../ui/shell/icons/README.md) | MPL-2.0 for the application mark. CC BY-SA 4.0 for the adapted Style Repo glyphs from bd8b453. | The icon folder includes the attribution, origin and adaptation information. Keep these separate. |

Native library versions above are the Windows vcpkg observations at
`56bb2411609227288b70117ead2c47585ba07713` and the separate text shaper.
Ubuntu and Homebrew resolve their own versions. Match the actual resolved
libraries before distribution. Review the optional external Revit reader
separately if its packaging changes.

## Optional Revit conversion

The [checked export helper](../../exchange/import/rvt_to_ifc.py) is
MPL-2.0. Only its Python source goes into the import folder.
[RvtIO CLI 0.10.0](https://github.com/IOExtend/RvtIO/releases/tag/v0.10.0)
records MIT in its README. [IfcOpenShell](https://github.com/IfcOpenShell/IfcOpenShell)
0.9.0.post1 records LGPL-3.0-or-later in its Python package metadata.
Users supply those tools, Python and the matching .NET runtime separately.
Revisit the notices before bundling any of them.

## IFCX save adapter

[Cargo.lock](../../exchange/ifcx/save/Cargo.lock) and
`cargo metadata --offline --locked --format-version 1` in
`exchange/ifcx/save` identify the following packages. The desktop ships a
native shared library. Cargo and procedural macro tools are build inputs.

| Packages | Declared licence |
|---|---|
| obs-ifcx-save 0.1.0 | MPL-2.0 |
| [ifcx-save 0.1.0](https://github.com/OpenAEC-Foundation/ifcx/blob/c7c8ce4fc96405b897003f0a31a3a7bf5fd5d09f/Cargo.toml) | MIT OR LGPL-3.0-or-later |
| serde 1.0.230, serde_core 1.0.230, serde_derive 1.0.230, serde_json 1.0.157 | MIT OR Apache-2.0 |
| itoa 1.0.19, proc-macro2 1.0.107, quote 1.0.47, syn 3.0.10, thiserror 2.0.23, thiserror-impl 2.0.23 | MIT OR Apache-2.0 |
| memchr 2.8.4 | Unlicense OR MIT |
| unicode-ident 1.0.27 | (MIT OR Apache-2.0) AND Unicode-3.0 |
| zmij 1.0.23 | MIT |

The [shared installer notices](../../installer/licenses/README.txt)
previously described a v0.1 source snapshot. They are separate from
the per-port Windows notices. Neither the old note nor a list of package
names supplies all Rust attribution texts. Verify the notices shipped for
the exact linked crates, including the source of the ifcx-save notice.

## Data

- [Profile sources](../../elements/linear/profiles/README.md) describe 30
  series compiled into the application. Open FEM Studio b97959d supplied
  dimensions from its LGPL-3.0-or-later steel-profiles crate and its
  AGPL-3.0-or-later app table. The project records a maintainer decision
  dated 28 November. Confirm the basis and scope of redistribution with
  the publisher. Keep that record with the series.
- [Dutch types](../../localisation/nl/types/README.md) come from INB
  Template 0.6 at [edbbf785](https://github.com/OpenAEC-Foundation/inb-template/blob/edbbf7855e661c0d0d3af980dbe9c6e6fe1f0c00/LICENSE.md)
  (repository licence LGPL version 3). The types are compiled in.
  Check attribution for the extracted catalogue.
- [Building system catalogue 0.2.0](../../localisation/nl/building-systems/README.md)
  describes authoring data and external references. The portable packaging
  step copies the en, nl and lo message catalogues. It does not copy the
  entire authoring directory. No common licence is inferred for referenced
  product literature.

## Repeat the audit

Run `python -m pip install 'reuse[charset-normalizer]==6.3.0'` in an
isolated Python environment, then `python -m reuse lint` at the root.
[REUSE](https://reuse.readthedocs.io/en/latest/man/reuse-lint.html)
is a check-only dependency. The [manual workflow](../../.github/workflows/reuse.yml)
uses the same command and propagates its exit code. It neither builds
Studio nor publishes anything.

The initial Windows scan found 4,727 files missing machine-readable
copyright information and 2,880 missing licensing information, out of
4,737. The MPL text was absent from the REUSE licence directory.
The new [annotations](../../REUSE.toml) cover generated unit files,
the project mark and six OFL fonts. The full-tree check still fails.
Review unannotated source, fixtures, documentation and third-party data
with their owners. Avoid applying the repository licence indiscriminately.

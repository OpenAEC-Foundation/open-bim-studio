# Company style for Studio sheets

This optional desktop adapter uses the shared OpenAEC style selection. The
ordinary Studio build works without the adapter and does not fetch Blueprint.
Building the adapter separately requires access to
[OpenAEC Blueprint](https://github.com/OpenAEC-Foundation/OpenAEC-Blueprint).
Keep the dependency and any user cache out of Studio source archives.

## Local build

Run these commands from the Studio repository root with Rust and Cargo installed.

```sh
cargo test --locked --manifest-path tools/huisstijl/Cargo.toml
cargo build --locked --release --manifest-path tools/huisstijl/Cargo.toml
```

With Studio closed, copy just the matching library from
`tools/huisstijl/target/release` into the folder containing the Studio executable.

| Target | Library |
|---|---|
| Windows | `obs_huisstijl.dll` |
| Linux | `libobs_huisstijl.so` |
| macOS | `libobs_huisstijl.dylib` |

Use a trusted local build for the same operating system and CPU as Studio.
The adapter is separate from the public desktop packages.

## Select a style

Choose a company in the OpenAEC desktop app, or run the helper from
`tools/huisstijl/target/release` to select a trusted folder with `brand.yaml`.
The folder option works offline.

```sh
./studio-style --folder "/path/to/company"
```

On Windows use `.\studio-style.exe --folder "C:\Company\Style"`.
The selection in `actief.json` is shared with other OpenAEC apps.
Running `studio-style --clear` removes the shared selection for all of them.
Restart Studio after changing the selection. To disable the adapter only for
Studio, close it and move the adapter library out of the executable folder.

## What to check

Set `OPENAEC_HUISSTIJL_DIR` to a new temporary directory for both the helper
and Studio to avoid changing your normal selection. Export the example sheets
with `open-bim-studio --pavilion --export-sheets` in an empty test directory.
Compare the same files after selecting a test folder and after clearing it.

- The frame and title block outlines use `colors.primary` in #RRGGBB format.
- A PNG logo from `logos.main` fits beside the default page number. Custom
  blocks retain their own logos. The project is never rewritten to carry a
  company logo.
- PDF text uses an embeddable static TrueType font from `fonts.body` and
  `font_files`. SVG keeps Studio's usual lettering. Missing or unsupported
  assets retain the applicable defaults.
- Without a selected style, exports should match the ordinary build exactly.
- In a managed session (`OPENAEC_BEHEERD=1`), Studio skips the local
  adapter even when a shared company folder is selected. Exports keep the
  default style until the workspace supplies a profile. Restart in a regular
  session to use the original selection again. The shared choice stays intact.

Run the session check from the repository root with a GCC-compatible C
compiler available as `cc` or selected by the `CC` environment variable.
The check uses a temporary adapter and does not require a company account.

```sh
python -m unittest discover -s tools/tests -p test_style_session.py
```

The adapter only reads a cached choice. Studio never contacts the customer
site. In-app account selection, custom company frame templates, stationery and
the managed SuperCloud host interface remain outside this first implementation.

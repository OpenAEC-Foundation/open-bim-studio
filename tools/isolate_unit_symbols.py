"""Localize duplicated code from other Studio library units."""

import argparse
import pathlib
import subprocess
import tempfile


def foreign_code_symbols(symbols, owner):
    # The compiler can emit link-once data with a global COMDAT signature.
    # Only ordinary code definitions need isolation between Studio units.
    return [name for name, kind, *_ in (line.split() for line in symbols.splitlines() if line.strip())
            if kind == "T" and owner not in name]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nm", default="nm")
    parser.add_argument("--objcopy", default="objcopy")
    parser.add_argument("owner")
    parser.add_argument("object", type=pathlib.Path)
    args = parser.parse_args()
    symbols = subprocess.check_output(
        [args.nm, "--format=posix", "--defined-only", "--extern-only", str(args.object)], text=True
    )
    foreign = foreign_code_symbols(symbols, args.owner)
    if foreign:
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "localize.txt"
            path.write_text("\n".join(foreign) + "\n", encoding="utf-8")
            subprocess.run([args.objcopy, f"--localize-symbols={path}", str(args.object)], check=True)


if __name__ == "__main__":
    main()

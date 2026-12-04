#!/usr/bin/env python3
"""Turns the variables of `ui/shell/main.dl` that outlive a frame into members of one record.

    python3 -B tools/frame_state.py PLAIN.dl OUT.dl [--types CACHE.json]

PLAIN.dl is the program as it was written before: top-level statements only,
a set-up of some 800 lines and `loop while window remains open`. OUT.dl is the
same program with

- the set-up as the body of `the bim shell state at start`, its lines as they
  were, which returns
- `a bim shell state record` holding every variable of the set-up that the
  frame loop or the lines after it use, and
- the frame loop and what follows it reading and writing those as
  `studio's NAME`.

Why: the compiler's type inference keeps a state entry for every variable in
scope and copies that state for each attempt at a statement, so the loop's
3,900 lines cost time in proportion to the variables around them
(docs/notes/top-level-variables-compile-cost.md). A record is one variable.

The member types come from the compiler: the set-up is compiled with a probe
function per variable and `--dump-purity` reports each probe's argument type
(as tools/unit_seam.py does for a unit's seam); the items of lists are probed
the same way. `--types` keeps the answers in a file, so a second run needs no
compiler. Run it from the repository root, with no other compiler running.

A word such as `editor`, `window` or `camera` is a variable in one place and a
literal word of a pattern in another (`prepare bim editor views in (the
address of editor)`). The patterns of the program's import closure decide: a
word is literal where a pattern has it between the same neighbours.

To merge a branch that changed the plain program: convert the common ancestor
and the branch's file with this tool and merge the two results into the
converted file (`git merge-file`); the conversion is line by line, so the
changes stay where they were. The last plain form in this repository is the
parent of the commit that added this tool. A variable a branch adds to the
set-up becomes a member when the loop uses it; a plain file that takes the
address of a set-up variable for something that outlives the set-up (a
thread, a callback) has to be changed first, as the import's start was.
"""
import argparse
import collections
import json
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import import_closure  # noqa: E402
import unit_seam  # noqa: E402  (the compiler's spelling of types)
from dynlex_source import declaration  # noqa: E402

LOOP_HEAD = "loop while window remains open:"
STATE = "studio"
RECORD = "bim shell state record"
START = "the bim shell state at start"
WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
TOKEN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*|'s|[0-9][0-9.]*|\S")
SET = re.compile(r"^\s*set ([A-Za-z_][A-Za-z0-9_]*) to ")
LOOP = re.compile(r"^\s*loop ([A-Za-z_][A-Za-z0-9_]*) from ")
STRING = re.compile(r'"(?:[^"\\]|\\.)*"')
VALUE_WORDS = {"the", "a", "an", "no", "not", "bim", "true", "false", "nothing"}


def is_comment(line):
    return line.lstrip().startswith("#")


def masked(line):
    """The line with its string literals blanked, the same length."""
    return STRING.sub(lambda m: '"' + " " * (len(m.group(0)) - 2) + '"', line)


def split_program(lines):
    """(header, set-up, loop and what follows): the header is the imports and comments before the first statement."""
    loop_at = lines.index(LOOP_HEAD)
    first = next(i for i, line in enumerate(lines)
                 if line.strip() and not is_comment(line) and not line.startswith("import "))
    # Comments directly above the first statement belong to it.
    while first > 0 and is_comment(lines[first - 1]):
        first -= 1
    return lines[:first], lines[first:loop_at], lines[loop_at:]


def names_set(lines):
    """Names a `set NAME to` or `loop NAME from` introduces, in order, and those that are loop counters."""
    names = collections.OrderedDict()
    counters = set()
    for line in lines:
        if is_comment(line):
            continue
        code = masked(line)
        match = SET.match(code) or LOOP.match(code)
        if match:
            names.setdefault(match.group(1), True)
            if LOOP.match(code):
                counters.add(match.group(1))
    return list(names), counters


# Which words are literal ---------------------------------------------------------------

def pattern_neighbours(repo, program):
    """word -> {(before, after)} over the function patterns of the program's closure; None is a parameter."""
    listed = subprocess.run([sys.executable, "-B", "tools/import_closure.py", "files", program],
                            cwd=repo, capture_output=True, text=True, check=True).stdout.split()
    neighbours = collections.defaultdict(set)
    for name in listed:
        path = repo / name
        if name.startswith("<") or not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            header = declaration(line) if not line[:1].isspace() else None
            if not header:
                continue
            words = []
            for token in re.finditer(r"\{[^}]*\}|\[[^\]]*\]|[A-Za-z_][A-Za-z0-9_]*|\S", header.pattern):
                text = token.group(0)
                if text.startswith("{"):
                    words.append(None)
                elif text.startswith("["):
                    if "|" not in text:
                        words.append(text[1:-1])
                else:
                    words.append(text)
            for at, word in enumerate(words):
                if word is None:
                    continue
                before = words[at - 1] if at > 0 else "^"
                after = words[at + 1] if at + 1 < len(words) else "$"
                neighbours[word].add((before, after))
    return neighbours


def starts_value(token, variables):
    return (token == "(" or token[0].isdigit() or token in VALUE_WORDS or token in variables
            or (WORD.fullmatch(token) is not None and not token.islower()))


def is_literal(word, before, after, neighbours, variables):
    for wanted_before, wanted_after in neighbours.get(word, ()):
        if wanted_before is None:
            continue
        if wanted_before == "^" and wanted_after in (None, "$"):
            continue
        if wanted_before != "^" and wanted_before != before:
            continue
        if wanted_after is None:
            if not starts_value(after, variables):
                continue
        elif wanted_after != "$" and wanted_after != after:
            continue
        return True
    return False


def variable_uses(line, names, neighbours, variables):
    """The (start, end, name) of every use of one of `names` as a variable in a line of code."""
    if is_comment(line):
        return []
    code = masked(line)
    tokens = [(m.group(0), m.start(), m.end()) for m in TOKEN.finditer(code)]
    uses = []
    for at, (text, start, end) in enumerate(tokens):
        if text not in names:
            continue
        before = tokens[at - 1][0] if at > 0 else "^"
        after = tokens[at + 1][0] if at + 1 < len(tokens) else "$"
        if before == "'s" or (before == "'" and at > 1):
            continue  # a member of another record
        if after != "'s" and is_literal(text, before, after, neighbours, variables):
            continue
        uses.append((start, end, text))
    return uses


# The member types ------------------------------------------------------------------------

PURITY = re.compile(r"^(?:pure|impure) \| obs state (?P<kind>item |inner |)probe (?P<word>x[0-9]+) \{?probeValue\}? \| args=\[(?P<types>.*)\]")
LISTS = ("a pointer to a list", "a cad topology list")


def probe_types(repo, compiler, header, setup, members):
    """NAME -> the member's type as a class spells it."""
    def run(calls):
        text = header + setup + [""]
        for kind, at, value in calls:
            text += [f"function obs state {kind}probe x{at} {{probeValue}}:", "    execute:", "        return 0",
                     f"set probed to obs state {kind}probe x{at} ({value})"]
        probe = repo / "build" / "frame-state-probe.dl"
        probe.parent.mkdir(parents=True, exist_ok=True)
        probe.write_text("\n".join(text) + "\n", encoding="utf-8")
        done = subprocess.run([str(compiler), str(probe.relative_to(repo)), "--dump-purity", "--emit-object", "-O0",
                               "-o", str(probe.with_suffix(".o").relative_to(repo))],
                              cwd=repo, capture_output=True, text=True, errors="replace")
        report = done.stdout + done.stderr
        errors = [line for line in report.splitlines() if "Error" in line or "error:" in line]
        if errors:
            raise SystemExit("frame_state: the type probe does not compile:\n" + "\n".join(errors[:8]))
        found = {}
        for line in report.splitlines():
            match = PURITY.match(line)
            if match:
                found[(match.group("kind"), int(match.group("word")[1:]))] = unit_seam.user_type(match.group("types"))
        return found

    def listed(name, kind):
        return name if kind == "a pointer to a list" else f"{name}'s values"

    first = run([("", at, name) for at, name in enumerate(members)])
    missing = [name for at, name in enumerate(members) if ("", at) not in first]
    if missing:
        raise SystemExit(f"frame_state: no type reported for {missing[:10]}")
    items = run([("item ", at, f"the item at 0 in ({listed(name, first[('', at)])})")
                 for at, name in enumerate(members) if first[("", at)] in LISTS])
    inner = run([("inner ", at, f"the item at 0 in (the item at 0 in ({listed(name, first[('', at)])}))")
                 for at, name in enumerate(members) if items.get(("item ", at)) == "a pointer to a list"])
    types = {}
    for at, name in enumerate(members):
        kind = first[("", at)]
        if kind in LISTS:
            element = unit_seam.bare(items[("item ", at)])
            if element == "a pointer to a list":
                element = f"the type of (an empty list of {unit_seam.bare(inner[('inner ', at)])})"
            maker = "an empty list of" if kind == "a pointer to a list" else "a cad topology list of"
            kind = f"the type of ({maker} {element})"
        array = re.fullmatch(r"a fixed array containing ([0-9]+) items whose type is (.*)", kind)
        if array:
            kind = f"{unit_seam.user_type(array.group(2))} array of {array.group(1)} items"
        # The compiler writes "an analytic camera record" for a class whose
        # pattern takes only "a": a class is named without its article.
        types[name] = unit_seam.bare(kind) if not array and not kind.startswith("the type of") else kind
    return types


# Writing the program -----------------------------------------------------------------------

def renamed(line, names, neighbours, variables):
    """The line with each use of a member as `(studio's NAME)`: in brackets,
    so that an expression keeps the operands it had (the compiler refuses
    more than eight ungrouped ones, and tries every grouping of those there
    are). The target of a `set` is written without them."""
    uses = variable_uses(line, names, neighbours, variables)
    target = re.match(r"^\s*set ", line)
    for start, end, name in reversed(uses):
        alone = (re.fullmatch(r"\s*(if|else if|loop while) ", line[:start]) and line[end:] == ":") or (
            re.fullmatch(r"\s*set [A-Za-z_][A-Za-z0-9_' ]* to ", line[:start]) and line[end:] == "")
        if (target and start == target.end()) or alone:
            replacement = f"{STATE}'s {name}"
        else:
            replacement = f"({STATE}'s {name})"
        line = line[:start] + replacement + line[end:]
    return line


def convert(repo, compiler, plain, cache):
    lines = plain.read_text(encoding="utf-8").split("\n")
    header, setup, rest = split_program(lines)
    before, _ = names_set(setup)
    within, counters = names_set(rest)
    variables = set(before) | set(within)
    neighbours = pattern_neighbours(repo, "ui/shell/main.dl")
    candidates = set(before) - counters
    used = set()
    for line in rest:
        for _, _, name in variable_uses(line, candidates, neighbours, variables):
            used.add(name)
    members = [name for name in before if name in used]
    types = {}
    if cache and cache.is_file():
        types = json.loads(cache.read_text(encoding="utf-8"))
    if any(name not in types for name in members):
        types = probe_types(repo, compiler, header, setup, members)
        if cache:
            cache.write_text(json.dumps(types, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    out = list(header)
    out += ["# What the editor keeps from one frame to the next: every variable of the",
            "# start that the frame loop reads or writes, as one record, so that the",
            "# loop has one variable around it instead of several hundred",
            "# (tools/frame_state.py, docs/notes/top-level-variables-compile-cost.md).",
            "class:", "    patterns:", f"        [a|] {RECORD}", "    members:"]
    out += [f"        {name} as {types[name]}" for name in members]
    out += ["", "# The start: the window, the fonts, the editor and the model named on the",
            "# command line, and everything the frame loop keeps, as it stands before the",
            "# first frame.",
            f"to get {START}:"]
    for line in setup:
        if not line.strip():
            out.append("")
            continue
        match = re.match(r"^(\s*)return ([0-9]+)\s*$", line)
        if match:
            # Top-level `return N` ended the program with that status.
            line = f'{match.group(1)}@intrinsic("call", "libc", "exit", nothing, {match.group(2)})'
        out.append("    " + line)
    out.append(f'    return @intrinsic("construct", a {RECORD}, ' + ", ".join(members) + ")")
    out += ["", f"set {STATE} to {START}"]
    member_set = set(members)
    out += [renamed(line, member_set, neighbours, variables) for line in rest]
    return out, members


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("plain")
    parser.add_argument("out")
    parser.add_argument("--root", default=".")
    parser.add_argument("--types", help="a JSON file that keeps the member types between runs")
    args = parser.parse_args(argv)
    repo = pathlib.Path(args.root).resolve()
    compiler = import_closure.compiler_root(repo) / "build" / "dynlex"
    out, members = convert(repo, compiler, pathlib.Path(args.plain), pathlib.Path(args.types) if args.types else None)
    pathlib.Path(args.out).write_text("\n".join(out), encoding="utf-8")
    print(f"{len(members)} members")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

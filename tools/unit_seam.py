"""Writes the seam of a library unit (docs/superpowers/specs/
2026-11-30-ui-compile-units-design.md): the unit's files are compiled as a
library, and every other program calls them through generated code instead
of importing them.

A unit is described by units/<name>/UNIT (plain text, `#` comments):

  library: obsmodel            the C library name (lib<library>.a)
  files: bim/bim_model.dl ...  the files compiled only in the library
  layer: 1                     the unit's place in scripts/check-layers.sh
  list: <pattern> | <name> | <element type>
                               the element type of a list parameter, which
                               the compiler does not report
  keep: <pattern>              a public pattern left out of the seam
  copy: <pattern>              a small generic function (one that takes a
                               list of any type) copied into the facade
                               rather than called across the seam
  also: <pattern>              a pattern the callers use that the text
                               search misses (a call spread over lines)
  below: <pattern>             a pattern of a lower unit that this unit's
                               files call and the text search misses
  program: ui/shell/main.dl    instead of `library:`: the files are a
                               program's own (it and what only it imports).
                               No library, seam or facade is written, only
                               below/, so the program too compiles the
                               calls it makes and no others

From it the tool writes, in units/<name>/:

  seam.txt     the patterns other files call, with their parameter and
               result types (`types` reads them from a probe compile)
  records.dl   the unit's record classes, copied from its files, so the
               callers compile the same layouts without the unit's code
  exposed.dl   the library's entry: one exposed function per pattern, every
               record, string and list as a plain pointer
  client.dl    (by tools/kernel_client.py) the C calls of those functions
  facade/      per file of the unit, the patterns as the callers wrote
               them, each calling the library's C symbol; constants
               (`replacement:` functions) are copied
  below/       per file of a lower unit that this unit's files import, the
               patterns of that file's facade that this unit's files call
               and no others: the unit's files import these, so the library
               compiles the calls it makes and not every call any program
               makes (a full facade is for the programs: the application
               and the tests)

Usage:
  unit_seam.py check NAME...  refresh and re-point imports when a unit's
                              files or their callers changed (build.sh)
  unit_seam.py refresh NAME   all of seam, the probe compiles, types and
                              generate (under the compiler lock)
  unit_seam.py seam NAME      find the patterns callers use; write the probe
                              program build/units/NAME-probe.dl
  unit_seam.py types NAME DIAG
                              read the probe's diagnostics into seam.txt
  unit_seam.py generate NAME  write records.dl, exposed.dl, facade.dl
  unit_seam.py imports        point every import of a unit's file at what
                              stands for it there: the file itself inside
                              its unit, units/<importer's unit>/below/ in
                              another unit, the facade in every other file
  unit_seam.py below NAME...  write units/NAME/below/ again
"""
import argparse
import collections
import contextlib
import hashlib
import io
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import import_closure  # noqa: E402
import kernel_client  # noqa: E402
from dynlex_source import declaration, executable_text, execute_definition  # noqa: E402

PARAMETER = re.compile(r"\{([^{}]*)\}")
SCALARS = {
    "integer": "an integer", "an integer": "an integer", "a 32 bit integer": "an integer",
    "a 64 bit integer": "a 64 bit integer", "a 64 bit floating-point number": "a 64 bit floating-point number",
    "a 32 bit floating-point number": "a 32 bit floating-point number",
    "a 64 bit unsigned integer": "a 64 bit unsigned integer", "a 32 bit unsigned integer": "a 32 bit unsigned integer",
    "a 16 bit integer": "a 16 bit integer", "an 8 bit integer": "an 8 bit integer",
    "a 16 bit unsigned integer": "a 16 bit unsigned integer", "an 8 bit unsigned integer": "an 8 bit unsigned integer",
    "a byte": "a byte",
}
# The compiler's user names of scalar types (type.cpp scalarTypeName) and ours.
USER_SCALARS = {
    "a 32-bit integer": "an integer", "a 64-bit integer": "a 64 bit integer",
    "a 16-bit integer": "a 16 bit integer", "an 8-bit integer": "an 8 bit integer",
    "a 32-bit unsigned integer": "a 32 bit unsigned integer", "a 64-bit unsigned integer": "a 64 bit unsigned integer",
    "a 16-bit unsigned integer": "a 16 bit unsigned integer", "an 8-bit unsigned integer": "an 8 bit unsigned integer",
    "a 64-bit floating-point number": "a 64 bit floating-point number",
    "a 32-bit floating-point number": "a 32 bit floating-point number",
}


class SeamError(Exception):
    pass


# Reading the tree --------------------------------------------------------------

class Definition:
    def __init__(self, path, line, header, lines):
        self.path = path
        self.line = line
        self.header = header
        self.pattern = header.pattern
        self.local = header.local
        self.lines = lines  # the whole definition, header included

    @property
    def replacement(self):
        return self.header.kind == "replacement" or any(
            line.strip().startswith("replacement:") for line in self.lines[1:3]
        )

    def parameters(self):
        """(type text or None, name) for each parameter."""
        out = []
        for inner in PARAMETER.findall(self.pattern):
            if ":" in inner:
                kind, name = inner.split(":", 1)
                out.append((" ".join(kind.split()), name.strip()))
            else:
                out.append((None, inner.strip()))
        return out


def top_level_blocks(lines):
    """(start, end) of each top-level block: a line at column 0 that is not a
    comment, through the indented, blank and comment lines after it."""
    starts = [i for i, l in enumerate(lines) if l and not l[0].isspace() and not l.startswith("#")]
    blocks = []
    for index, start in enumerate(starts):
        end = starts[index + 1] if index + 1 < len(starts) else len(lines)
        # Comment lines just above the next block belong to it.
        while end - 1 > start and (lines[end - 1].startswith("#") or not lines[end - 1].strip()):
            end -= 1
        blocks.append((start, end))
    return blocks


def definitions_of(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    out = []
    for start, end in top_level_blocks(lines):
        header = declaration(lines[start])
        if header:
            out.append(Definition(path, start + 1, header, lines[start:end]))
    return out


def classes_of(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    return ["\n".join(lines[start:end]) for start, end in top_level_blocks(lines) if lines[start].startswith("class:")]


class Unit:
    def __init__(self, repo, name):
        self.repo = repo
        self.name = name
        self.folder = repo / "units" / name
        self.library = "obs" + name
        self.files = []
        self.layer = 2
        self.lists = {}
        self.keep = set()
        self.also = set()
        self.copy = set()
        self.below = set()
        self.program = None
        spec = self.folder / "UNIT"
        for raw in spec.read_text(encoding="utf-8").splitlines():
            line = raw.split("#", 1)[0].strip() if not raw.strip().startswith("list:") else raw.strip()
            if not line:
                continue
            key, _, value = line.partition(":")
            value = value.strip()
            if key == "library":
                self.library = value
            elif key == "files":
                self.files += value.split()
            elif key == "layer":
                self.layer = int(value)
            elif key == "list":
                pattern, parameter, element = [part.strip() for part in value.split("|")]
                self.lists[(pattern, parameter)] = element
            elif key == "keep":
                self.keep.add(value)
            elif key == "also":
                self.also.add(value)
            elif key == "copy":
                self.copy.add(value)
            elif key == "below":
                self.below.add(value)
            elif key == "program":
                self.program = value
            else:
                raise SeamError(f"{spec}: unknown line {raw!r}")
        self.paths = [(repo / f).resolve() for f in self.files]
        # List element types are facts about a function, wherever it lives:
        # the other units' UNIT files serve too (a file may move between units).
        for other in sorted((repo / "units").glob("*/UNIT")):
            if other == spec:
                continue
            for raw in other.read_text(encoding="utf-8").splitlines():
                if raw.startswith("list:"):
                    pattern, parameter, element = [part.strip() for part in raw[len("list:"):].split("|")]
                    self.lists.setdefault((pattern, parameter), element)


# Finding the seam ----------------------------------------------------------------

SHARED_PARTS = ("kernel", "lib", "dynlex-lib", "localisation", "generated")


def is_library_test(tree, unit, path):
    """A test of the unit's own code: everything it compiles besides itself
    is the unit, shared source or a records file. It keeps importing the
    unit's sources."""
    relative = path.relative_to(tree.repo)
    if "tests" not in relative.parts:
        return False
    cut = set(unit.paths)
    for other in tree.closure([path]):
        if other == path or other in cut or other.name == "records.dl":
            continue
        if tree.part(other) not in SHARED_PARTS:
            return False
    return True


def caller_files(tree, unit):
    """Every .dl file outside the unit and its folder, except the library
    tests and kernel tests: the files whose imports of the unit become its
    facade."""
    cut = set(unit.paths)
    roots = []
    for path in sorted(tree.repo.rglob("*.dl")):
        path = path.resolve()
        relative = path.relative_to(tree.repo)
        if relative.parts[0] in ("build", "spikes", "reference", "docs", "tools", "kernel") or path in cut:
            continue
        if relative.parts[0] == "units" and relative.parts[1] == unit.name:
            continue
        if is_library_test(tree, unit, path):
            continue
        roots.append(path)
    return roots


def seam_patterns(tree, unit, sites=None):
    cut = set(unit.paths)
    roots = caller_files(tree, unit)
    own = (tree.repo / "units" / unit.name).resolve()
    # Not through the unit's own generated files: they define its patterns
    # again and may still import what the unit no longer holds.
    # Nor through any unit's below files, which define lower units' patterns
    # once more for that unit alone.
    roots = [path for path in roots if not is_below(tree, path)]
    owned = {f for f in tree.closure(roots) if own in f.parents or is_below(tree, f)}
    files = import_closure.closure_without(tree, roots, owned) | cut
    group = lambda p: "cut" if p in cut else "rest"
    used = collections.Counter()
    for defining, pattern, caller, path, number in import_closure.calls(tree, sorted(files), group):
        if defining == "cut" and caller == "rest":
            used[pattern] += 1
            if sites is not None:
                sites[pattern].append((path, number))
    return used


# Inferring list element types ------------------------------------------------------

LIST_DECLARATION = re.compile(r"^\s*set (\w+) to (an empty list of|a cad topology list of) (.+?)\s*$")


def member_lists(tree, files):
    """member name -> element types of `X as the type of (a cad topology list of T)`."""
    found = collections.defaultdict(set)
    for path in files:
        for block in classes_of(path):
            for line in block.splitlines():
                match = re.match(r"^\s+(\w+) as the type of \(a cad topology list of (.+)\)\s*$", line)
                if match:
                    found[match.group(1)].add(match.group(2).strip())
    return found


def argument_regex(definition):
    pieces = []
    for token in re.findall(r"\{[^{}]*\}|\[[^\]]*\]|[^\s{}\[\]]+", definition.pattern):
        if token.startswith("{"):
            pieces.append(r"(.+?)")
        elif token.startswith("["):
            inner = token[1:-1]
            pieces.append(r"(?:" + "|".join(re.escape(w) + r"\s+" for w in inner.split("|") if w) + r")?" if "|" in inner else re.escape(inner))
        else:
            pieces.append(re.escape(token))
    text = r"\s*".join(pieces)
    return re.compile(r"(?<![\w'])" + text + r"(?=\s*(?:$|\)|:| to | in | into | and | with |,))")


def element_of(expression, lines, number, members, known):
    """The element type of a list expression at line `number`, or None."""
    text = expression.strip()
    while text.startswith("(") and text.endswith(")") and text.count("(") == text.count(")"):
        text = text[1:-1].strip()
    match = re.fullmatch(r"(\w+)", text)
    if match:
        name = match.group(1)
        for line in reversed(lines[:number]):
            declared = LIST_DECLARATION.match(line)
            if declared and declared.group(1) == name:
                return None if declared.group(2).startswith("a cad") else declared.group(3)
            assigned = re.match(r"^\s*set " + re.escape(name) + r" to (.+)$", line)
            if assigned:
                return known(assigned.group(1))
            if not line[:1].isspace() and declaration(line):
                return None
        return None
    match = re.fullmatch(r"(\w+)'s values", text)
    if match:
        name = match.group(1)
        for line in reversed(lines[:number]):
            declared = LIST_DECLARATION.match(line)
            if declared and declared.group(1) == name and declared.group(2).startswith("a cad"):
                return declared.group(3)
            if not line[:1].isspace() and declaration(line):
                break
        return None
    match = re.fullmatch(r".*'s (\w+)'s values", text)
    if match and len(members.get(match.group(1), ())) == 1:
        return next(iter(members[match.group(1)]))
    return None


def command_lists(repo, args):
    """Suggests the `list:` lines of UNIT from the callers: the element type
    of each list argument, where a call site shows it."""
    tree = import_closure.Tree(repo)
    unit = Unit(repo, args.name)
    sites = collections.defaultdict(list)
    used = seam_patterns(tree, unit, sites)
    defined = definitions_by_pattern(unit)
    files = tree.closure(caller_files(tree, unit)) | set(unit.paths)
    members = member_lists(tree, files)
    results = {}
    seam = unit.folder / "seam.txt"
    if seam.exists():
        for line in seam.read_text(encoding="utf-8").splitlines():
            kind, result, element, pattern = line.split("\t", 3)
            if element != "-":
                results[pattern] = element
    probes = []
    for pattern, element in results.items():
        if pattern in defined:
            probes.append((argument_regex(defined[pattern]), element))

    def known(expression):
        for regex, element in probes:
            if regex.match(expression.strip()):
                return element
        return None

    for pattern in sorted(used):
        definition = defined.get(pattern)
        if definition is None:
            continue
        names = [(i, name) for i, (kind, name) in enumerate(definition.parameters())
                 if kind in ("a pointer to a list", "pointer to a list") and (pattern, name) not in unit.lists]
        if not names:
            continue
        regex = argument_regex(definition)
        votes = collections.defaultdict(collections.Counter)
        for path, number in sites[pattern]:
            lines = tree.read(path)
            for match in regex.finditer(lines[number - 1]):
                for index, name in names:
                    found = element_of(match.group(index + 1), lines, number - 1, members, known)
                    votes[name][found or "?"] += 1
        for index, name in names:
            tally = votes[name]
            known_types = [t for t in tally if t != "?"]
            line = f"list: {pattern} | {name} | {known_types[0] if len(known_types) == 1 else '?'}"
            print(("" if len(known_types) == 1 else "# ") + line + f"    # evidence {dict(tally)}")


def __unused():
    return None


# The probe -------------------------------------------------------------------------

def article(type_text):
    text = SCALARS.get(type_text, type_text)
    if text == "boolean":
        return "a boolean"
    if text == "pointer":
        return "a pointer"
    # A class named without its article: its pattern's article is optional
    # (`[a|] analytic camera record`), and it may be "a" before a vowel.
    return text


def probe_value(type_text, element=None):
    """An expression of the type, for type checking only (never run)."""
    if element is not None and type_text not in ("a pointer to a list", "pointer to a list"):
        # A generic parameter made concrete in UNIT.
        return f"(the value at (0 as a pointer to {element}))"
    if type_text is None:
        raise SeamError("untyped parameter")
    if type_text in ("pointer", "a pointer"):
        return "(0 as a pointer)"
    if type_text in ("a pointer to a list", "pointer to a list"):
        if element is None:
            raise SeamError("list parameter without an element type in UNIT")
        return f"(an empty list of {element})"
    return f"(the value at (0 as a pointer to {article(type_text)}))"


def call_text(definition, values):
    """The pattern with its parameters replaced by the values, optional words
    left out and forced words kept, spacing as written."""
    remaining = list(values)

    def parameter(match):
        return remaining.pop(0)

    def bracket(match):
        inner = match.group(1)
        return "" if "|" in inner else inner

    text = re.sub(r"\{[^{}]*\}", parameter, definition.pattern)
    text = re.sub(r"\[([^\]]*)\]\s*", lambda m: bracket(m) + (" " if "|" not in m.group(1) else ""), text)
    return " ".join(text.split())


def definitions_by_pattern(unit):
    found = {}
    for path in unit.paths:
        for definition in definitions_of(path):
            if not definition.local:
                found.setdefault(definition.pattern, definition)
    return found


def command_seam(repo, args):
    tree = import_closure.Tree(repo)
    unit = Unit(repo, args.name)
    if args.elements:
        # Every list result of the last seam.txt; an inner probe as well where
        # its items were lists.
        args.elements = {}
        seam_file = unit.folder / "seam.txt"
        for line in (seam_file.read_text(encoding="utf-8").splitlines() if seam_file.exists() else []):
            if line.count("\t") < 3:
                continue
            kind, result, element, pattern = line.split("\t", 3)
            if result in LIST_RESULTS:
                nested = element == "a pointer to a list" or element.startswith("the type of (an empty list")
                args.elements[pattern] = ("inner " if nested else "") + result
    used = seam_patterns(tree, unit)
    for pattern in unit.also:
        used[pattern] += 1
    defined = definitions_by_pattern(unit)
    probe = [f"# Written by tools/unit_seam.py: the type probe of unit {unit.name}. Each call",
             "# is passed to a probe function of its own, whose instantiation `--dump-purity`",
             "# reports with the call's result type. Compiled, never run.",
             "import lib/std.dl"] + [f"import {f}" for f in unit.files] + [""]
    rows = []
    for pattern in sorted(used):
        if pattern in unit.keep or pattern not in defined:
            continue
        definition = defined[pattern]
        if (definition.replacement and not definition.parameters()) or pattern in unit.copy:
            rows.append((pattern, "constant"))
            continue
        try:
            values = [probe_value(kind, unit.lists.get((pattern, name))) for kind, name in definition.parameters()]
        except SeamError as error:
            rows.append((pattern, f"unprobed: {error}"))
            continue
        call = call_text(definition, values)
        if not returns_value(definition):
            rows.append((pattern, "action"))
            probe += [f"# action: {pattern}", call]
            continue
        rows.append((pattern, "probe"))
        word = stable_word(pattern)
        probe += [f"function obs seam probe {word} {{probeValue}}:", "    execute:", "        return 0",
                  f"set probed to obs seam probe {word} ({call})"]
        if args.elements and pattern in args.elements:
            kind = args.elements[pattern]
            deeper = kind.startswith("inner ")
            kind = kind[len("inner "):] if deeper else kind
            listed = f"({call})" if kind == "a pointer to a list" else f"(({call})'s values)"
            probe += [f"function obs seam item probe {word} {{probeValue}}:", "    execute:", "        return 0",
                      f"set probed to obs seam item probe {word} (the item at 0 in {listed})"]
            if deeper:
                # A list of lists: the inner lists' items too.
                probe += [f"function obs seam inner probe {word} {{probeValue}}:", "    execute:", "        return 0",
                          f"set probed to obs seam inner probe {word} (the item at 0 in (the item at 0 in {listed}))"]
    out = repo / "build" / "units" / f"{unit.name}-probe.dl"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(probe) + "\n", encoding="utf-8")
    (unit.folder / "seam-patterns.txt").write_text(
        "".join(f"{kind}\t{pattern}\n" for pattern, kind in rows), encoding="utf-8")
    counts = collections.Counter(kind.split(":")[0] for _, kind in rows)
    print(f"{len(rows)} patterns: {dict(counts)}; probe {out}")


def returns_value(definition):
    """Whether the function gives a value: a `replacement:` does, and an
    `execute:` body does when it has a `return` with a value."""
    if definition.replacement:
        return True
    return definition.header.kind == "value" or any(
        re.match(r"^\s+return\s+(?!nothing\b)\S", line) for line in definition.lines[1:]
    )


# Reading the probe's diagnostics -------------------------------------------------

PURITY = re.compile(r"^(?:pure|impure) \| obs seam (?P<item>item |inner )?probe (?P<word>x[0-9a-f]+) \{?probeValue\}? \| args=\[(?P<types>.*)\]")


def user_type(text):
    """Our spelling of a type the compiler names for users."""
    text = text.strip()
    if text in USER_SCALARS:
        return USER_SCALARS[text]
    if text.startswith("a pointer to "):
        return "a pointer to " + user_type(text[len("a pointer to "):])
    return text


def command_types(repo, args):
    """seam-patterns.txt plus the probe's `--dump-purity` report: seam.txt,
    one line per pattern: kind, result type, list element type, pattern."""
    unit = Unit(repo, args.name)
    results = {}
    items = {}
    inner = {}
    for line in pathlib.Path(args.report).read_text(encoding="utf-8", errors="replace").splitlines():
        match = PURITY.match(line)
        if match:
            table = {None: results, "item ": items, "inner ": inner}[match.group("item")]
            table[match.group("word")] = user_type(match.group("types"))
    rows = []
    lists = []
    for raw in (unit.folder / "seam-patterns.txt").read_text(encoding="utf-8").splitlines():
        kind, pattern = raw.split("\t", 1)
        word = stable_word(pattern)
        if kind == "action":
            rows.append(f"call\tnothing\t-\t{pattern}")
        elif kind == "probe" and word in results:
            result = results[word]
            listy = result in LIST_RESULTS
            element = items.get(word, "-") if listy else "-"
            if element == "a pointer to a list" and word in inner:
                element = f"the type of (an empty list of {inner[word]})"
            if listy and element == "-":
                lists.append(f"{result}\t{pattern}")
            elif listy and element == "a pointer to a list":
                lists.append(f"inner {result}\t{pattern}")
            rows.append(f"call\t{result}\t{element}\t{pattern}")
        elif kind == "probe":
            rows.append(f"unresolved\t-\t-\t{pattern}")
        else:
            rows.append(f"{kind}\t-\t-\t{pattern}")
    (unit.folder / "seam.txt").write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(dict(collections.Counter(row.split("\t")[0] for row in rows)))
    if lists:
        (repo / "build" / "units" / f"{unit.name}-lists.txt").write_text("\n".join(lists) + "\n", encoding="utf-8")
        print(f"{len(lists)} list results need their element type: seam {unit.name} --elements")


# Generating the seam -----------------------------------------------------------------

LIST_RESULTS = ("a pointer to a list", "a cad topology list")


def stable_word(pattern):
    return "x" + hashlib.sha256(pattern.encode("utf-8")).hexdigest()[:10]


def scalar(type_text):
    return SCALARS.get(type_text) if type_text else None


def bare(type_text):
    """A type as a cast names it: a class without the article the compiler's
    report gives it (its pattern's article may not be that one)."""
    if type_text in USER_SCALARS.values() or type_text.startswith("the type of") or type_text in ("a boolean", "a string", "a byte"):
        return type_text
    if type_text.startswith("a pointer to "):
        return "a pointer to " + bare(type_text[len("a pointer to "):])
    for article_word in ("an ", "a "):
        if type_text.startswith(article_word):
            return type_text[len(article_word):]
    return type_text


def result_storage(result, element):
    """The type a managed result is written as."""
    if result == "a cad topology list":
        return f"the type of (a cad topology list of {bare(element)})"
    return bare(result)


def classify_result(result):
    if result == "nothing":
        return "nothing"
    if result == "a boolean":
        return "boolean"
    if result in USER_SCALARS.values() or result in ("a byte",):
        return "scalar"
    if result == "a pointer":
        return "pointer"
    if result == "a pointer to a list":
        return "list"
    if result.startswith("a pointer to "):
        return "typed pointer"
    return "managed"


def shim_and_facade(unit, definition, result, element):
    word = stable_word(definition.pattern)
    shim_words = [f"the {unit.library} {word}"]
    facade_body = []
    shim_body = []
    shim_arguments = []
    client_arguments = []
    for index, (kind, name) in enumerate(definition.parameters(), 1):
        value = f"seamValue{index}"
        local = f"seamLocal{index}"
        known = scalar(kind)
        if known:
            shim_words.append(f"p{index} {{{known}:{value}}}")
            client_arguments.append(name)
            shim_arguments.append(value)
        elif kind in ("boolean", "a boolean"):
            shim_words.append(f"p{index} {{integer:{value}}}")
            client_arguments.append(f"(the unit flag of {name})")
            shim_arguments.append(f"({value} = 1)")
        elif kind in ("pointer", "a pointer"):
            shim_words.append(f"p{index} {{pointer:{value}}}")
            client_arguments.append(name)
            shim_arguments.append(value)
        elif kind in ("a pointer to a list", "pointer to a list"):
            listed = unit.lists.get((definition.pattern, name))
            if listed is None:
                raise SeamError(f"no element type for {name} of {definition.pattern}")
            shim_words.append(f"p{index} {{pointer:{value}}}")
            client_arguments.append(f"({name} as a pointer)")
            shim_arguments.append(f"({value} as the type of (an empty list of {listed}))")
        elif kind.startswith("a pointer to "):
            shim_words.append(f"p{index} {{pointer:{value}}}")
            client_arguments.append(f"({name} as a pointer)")
            shim_arguments.append(f"({value} as {kind})")
        else:
            # By value: the library reads the caller's copy through its address.
            shim_words.append(f"p{index} {{pointer:{value}}}")
            client_arguments.append(f"((the address of {name}) as a pointer)")
            concrete = unit.lists.get((definition.pattern, name)) or article(kind)
            shim_arguments.append(f"(the value at ({value} as a pointer to {concrete}))")
    call = "(" + call_text(definition, shim_arguments) + ")"
    shape = classify_result(result)
    returns = None
    if shape == "managed":
        # The library allocates the result, the caller takes it over
        # (`the unit result at … as …`, units/seam.dl): one C runtime.
        storage = result_storage(result, element)
        returns = "pointer"
        shim_body += [f"set seamBlock to @intrinsic(\"call\", \"libc\", \"malloc\", a pointer, (the size of {storage}) as a word sized unsigned integer)",
                      f"@intrinsic(\"initialize at\", seamBlock as a pointer to {storage}, {call})",
                      "return seamBlock"]
    elif shape == "nothing":
        shim_body.append(call[1:-1])
    elif shape == "boolean":
        returns = "integer"
        shim_body += [f"if {call}:", "    return 1", "return 0"]
    elif shape == "scalar":
        returns = result
        shim_body.append(f"return {call}")
    else:
        returns = "pointer"
        shim_body.append(f"return ({call}) as a pointer")
    if shape in ("list", "typed pointer", "pointer", "managed") and result in LIST_RESULTS and element in (None, "-"):
        raise SeamError("list result without an element type")
    shim_pattern = " ".join(shim_words)
    # The facade calls the library's C symbol itself (no client layer).
    symbol = kernel_client.symbol_of(shim_pattern)
    # A literal word of the pattern that the body uses becomes a parameter:
    # where the pattern says `pointer` or `integer`, the type takes its article.
    literal = set(import_closure.literal_words(definition.pattern))
    returned = returns or "nothing"
    if returned in literal:
        returned = {"pointer": "a pointer", "integer": "an integer"}.get(returned, returned)
    client_call = "(" + ", ".join([f'@intrinsic("call"', f'"{unit.library}"', f'"{symbol}"', returned] + client_arguments) + "))"
    if shape == "managed":
        storage = result_storage(result, element)
        facade_body.append(f"return the unit result at {client_call} as {storage}")
    elif shape == "nothing":
        facade_body.append(client_call[1:-1])
    elif shape == "boolean":
        facade_body.append(f"return ({client_call}) = 1")
    elif shape == "typed pointer":
        facade_body.append(f"return ({client_call}) as {bare(result)}")
    elif shape == "list":
        facade_body.append(f"return ({client_call}) as the type of (an empty list of {bare(element)})")
    else:
        facade_body.append(f"return {client_call}")
    shim = ([f"# returns: {returns}"] if returns else []) + [f"exposed function {shim_pattern}:", "    execute:"] + [
        "        " + line for line in shim_body]
    # Preserve the source's shorthand across regeneration, including scalar calls.
    if definition.header.kind in {"value", "action"}:
        return shim, execute_definition(definition.pattern, facade_body, shape != "nothing")
    # One expression: the wrapper is a replacement (two lines a pattern).
    # Not when an argument is passed by its address: a replacement would take
    # the address of the caller's expression.
    if len(facade_body) == 1 and "the address of" not in facade_body[0]:
        expression = facade_body[0][len("return "):] if facade_body[0].startswith("return ") else facade_body[0]
        facade = [f"function {definition.pattern}:", f"    replacement: {expression}"]
    else:
        facade = [f"function {definition.pattern}:", "    execute:"] + ["        " + line for line in facade_body]
    return shim, facade


def call_text_of_shim(shim_pattern, values):
    out = []
    remaining = list(values)
    for token in re.findall(r"\{[^{}]*\}|[^\s{}]+", shim_pattern):
        out.append(remaining.pop(0) if token.startswith("{") else token)
    return " ".join(out)


def command_generate(repo, args):
    tree = import_closure.Tree(repo)
    unit = Unit(repo, args.name)
    defined = definitions_by_pattern(unit)
    cut = set(unit.paths)
    rows = [line.split("\t", 3) for line in (unit.folder / "seam.txt").read_text(encoding="utf-8").splitlines() if line]
    holders = file_units(repo)
    # The records: every class of the unit's files, copied; their imports
    # outside the unit become the records file's imports.
    # Another unit's facade stands for its records only: the classes need
    # the other units' classes, not their functions.
    imports = []
    for path in unit.paths:
        for target in (tree.read(path) and tree.imports[path]):
            name = tree.name(target)
            other = re.match(r"(units/[^/]+)/facade/", name)
            if other:
                name = other.group(1) + "/records.dl"
            lower = BELOW_PATH.match(name)
            if lower:
                name = f"units/{holders[lower.group(2)]}/records.dl"
            # Not the files build.sh writes anew (the version, which changes with
            # every commit): they hold no class, and every unit above compiles
            # these records.
            if target not in cut and name not in imports and not name.startswith(("<", "generated/")):
                imports.append(name)
    records = [f"# Written by tools/unit_seam.py from units/{unit.name}/UNIT; do not edit.",
               "# The record classes of the unit's files, copied, so that the programs that",
               f"# call {unit.library} compile the same layouts without the unit's code.",
               "import lib/std.dl", "import lib/string.dl"] + [f"import {name}" for name in sorted(imports)]
    for path in unit.paths:
        blocks = classes_of(path)
        if blocks:
            records += ["", f"# {tree.name(path)}"] + blocks
    exposed = [f"# Written by tools/unit_seam.py from units/{unit.name}/UNIT; do not edit.",
               f"# The entry of the library {unit.library}: one exposed function per pattern",
               "# that other programs call, every record, string and list as a plain pointer.",
               "import lib/std.dl", "import lib/string.dl"] + [f"import {f}" for f in unit.files] + [
        "", f"# returns: integer", f"exposed function the {unit.library} version:", "    execute:", "        return 1"]
    # One facade per file of the unit, at the file's path under
    # units/<name>/facade/: it holds the file's patterns that callers use and
    # imports what the file imported (the facades of the unit's files, the
    # shared source), so a caller compiles what it imported before, without
    # the bodies.
    facades = {}
    for path in unit.paths:
        name = tree.name(path)
        lines = [f"# Written by tools/unit_seam.py from units/{unit.name}/UNIT; do not edit.",
                 f"# The patterns of {name} that other programs call, each calling the library",
                 f"# {unit.library} by its C symbol; constants and small generic functions are copied.",
                 "import lib/std.dl", "import lib/string.dl", "import units/seam.dl", f"import units/{unit.name}/records.dl"]
        for raw in tree.read(path):
            match = import_closure.IMPORT.match(raw)
            if not match:
                continue
            target = tree.resolve(path, match.group(1))
            lower = BELOW_PATH.match(match.group(1))
            if target in cut:
                lines.append(f"import {facade_path(unit, tree.name(target))}")
            elif lower:
                # What the file calls of a lower unit: for the programs that
                # import this facade, that file's whole facade.
                lines.append(f"import units/{holders[lower.group(2)]}/facade/{lower.group(2)}")
            elif match.group(1) not in ("lib/std.dl", "lib/string.dl"):
                lines.append(f"import {match.group(1)}")
        facades[path] = lines
    skipped = []
    listed = set()
    for kind, result, element, pattern in rows:
        definition = defined.get(pattern)
        if definition is None:
            skipped.append(f"undefined: {pattern}")
            continue
        listed.add(pattern)
        if kind == "constant":
            facades[definition.path] += [""] + definition.lines
            continue
        if kind != "call":
            skipped.append(f"{kind}: {pattern}")
            continue
        try:
            shim, wrapper = shim_and_facade(unit, definition, result, element)
        except SeamError as error:
            skipped.append(f"{error}: {pattern}")
            continue
        exposed += [""] + shim
        facades[definition.path] += [""] + wrapper
    # Copies the seam does not list (local helpers of a copied function).
    for path in unit.paths:
        for definition in definitions_of(path):
            if definition.pattern in unit.copy and definition.pattern not in listed:
                facades[path] += [""] + definition.lines
                listed.add(definition.pattern)
    for name, lines in (("records.dl", records), ("exposed.dl", exposed)):
        (unit.folder / name).write_text("\n".join(lines) + "\n", encoding="utf-8")
    # Facades of files the unit no longer holds go.
    for stale in sorted((unit.folder / "facade").rglob("*.dl")) if (unit.folder / "facade").exists() else []:
        if stale.resolve() not in facades and (repo / tree.name(stale.resolve())[len(f"units/{unit.name}/facade/"):]).resolve() not in facades:
            stale.unlink()
    total = 0
    for path, lines in facades.items():
        out = repo / facade_path(unit, tree.name(path))
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("\n".join(lines) + "\n", encoding="utf-8")
        total += len(lines)
    print(f"wrote records.dl ({len(records)} lines), exposed.dl ({len(exposed)}), {len(facades)} facades ({total})")
    for line in skipped:
        print("skipped", line[:200])


def facade_path(unit, name):
    return f"units/{unit.name}/facade/{name}"


# Pointing the importers at what stands for a unit's file ------------------------------

FACADE_PATH = re.compile(r"units/([^/]+)/facade/(.+)$")
BELOW_PATH = re.compile(r"units/([^/]+)/below/(.+)$")
BELOW_HUB = re.compile(r"units/[^/]+/below\.dl$")
NOT_SOURCE = ("build", "spikes", "reference", "docs", "tools", "kernel")


def below_path(unit, name):
    return f"units/{unit.name}/below/{name}"


def is_below(tree, path):
    name = tree.name(path)
    return BELOW_PATH.match(name) is not None or BELOW_HUB.match(name) is not None


def unit_order(repo):
    """The names of the generated units, lowest first: the order in which
    build.sh builds them (`library_units`), then any it does not name yet."""
    match = re.search(r'^library_units="([^"]*)"', (repo / "build.sh").read_text(encoding="utf-8"), re.M)
    listed = [name for name in (match.group(1).split() if match else []) if (repo / "units" / name / "UNIT").exists()]
    return listed + sorted(spec.parent.name for spec in repo.glob("units/*/UNIT") if spec.parent.name not in listed)


def program_units(repo):
    """The names of the units that are a program's own files (`program:`)."""
    return [name for name in unit_order(repo) if Unit(repo, name).program]


def file_units(repo):
    """file name -> the name of the unit that holds it."""
    holders = {}
    for spec in sorted(repo.glob("units/*/UNIT")):
        for line in spec.read_text(encoding="utf-8").splitlines():
            if line.startswith("files:"):
                for name in line[len("files:"):].split():
                    holders[name] = spec.parent.name
    return holders


def command_imports(repo, args=None):
    """Every import of a file of a unit becomes an import of what stands for
    that file where it is written: the file itself inside its unit, the
    importing unit's below file (units/<importer's unit>/below/<file>) in
    another unit, the file's facade everywhere else. However the import was
    written before (the file, a facade, a below file), so a file that moves
    between units, or into or out of one, is put right by one run."""
    tree = import_closure.Tree(repo)
    units = {name: Unit(repo, name) for name in unit_order(repo)}
    holders = file_units(repo)
    homes = {path: unit for unit in units.values() for path in unit.paths}
    changed = 0
    for path in sorted(repo.rglob("*.dl")):
        path = path.resolve()
        parts = path.relative_to(repo).parts
        if parts[0] in NOT_SOURCE or parts[0] == "generated":
            continue
        # A unit's written files (facade, below, records, exposed).
        if parts[0] == "units" and len(parts) > 2 and parts[1] in units:
            continue
        home = homes.get(path)
        lines = path.read_text(encoding="utf-8").split("\n")
        out = []
        replaced = False
        for line in lines:
            match = import_closure.IMPORT.match(line)
            if match:
                written = match.group(1)
                stand_in = FACADE_PATH.match(written) or BELOW_PATH.match(written)
                if stand_in:
                    target_name = stand_in.group(2)
                else:
                    target = tree.resolve(path, written)
                    target_name = tree.name(target) if target in homes else None
                if target_name in holders:
                    holder = units[holders[target_name]]
                    if home is holder or (holder.program and not stand_in):
                        # Its own unit's file, or a program's file (which has no facade).
                        new = line if stand_in is None else f"import {target_name}"
                    elif home is not None:
                        new = f"import {below_path(home, target_name)}"
                    elif not stand_in and "tests" in parts and is_library_test(tree, holder, path):
                        # A test of the unit's own code compiles its sources.
                        new = line
                    else:
                        new = f"import {facade_path(holder, target_name)}"
                    if new != line:
                        line = new
                        replaced = True
                elif stand_in and (repo / target_name).is_file():
                    # A stand-in of a file that no unit holds any more.
                    line = f"import {target_name}"
                    replaced = True
            out.append(line)
        if replaced:
            path.write_text("\n".join(out), encoding="utf-8")
            changed += 1
    if changed:
        print(f"{changed} files import a unit's file by another path now")
    return changed


# A unit's own view of the units below -------------------------------------------------

class Scan:
    """One search of every call site in the tree, by file."""

    def __init__(self, tree, defined, callers):
        self.tree = tree
        self.defined = defined    # pattern -> files defining it
        self.callers = callers    # pattern -> files calling it


def tree_scan(repo):
    """One search of every call site in the tree, by file: what the
    fingerprints of all units are read from, so that checking fifteen units
    costs one search and not fifteen. The units' below files are left out:
    they define lower units' patterns once more."""
    tree = import_closure.Tree(repo)
    roots = []
    for path in sorted(tree.repo.rglob("*.dl")):
        if path.relative_to(tree.repo).parts[0] not in NOT_SOURCE and not is_below(tree, path.resolve()):
            roots.append(path.resolve())
    files = {path for path in tree.closure(roots) if not is_below(tree, path)}
    defined = collections.defaultdict(set)
    for _, path, _, pattern, local in import_closure.Definitions(tree, files).patterns:
        if not local:
            defined[pattern].add(path)
    callers = collections.defaultdict(set)
    for _, pattern, _, path, _ in import_closure.calls(tree, sorted(files), lambda path: path):
        callers[pattern].add(path)
    return Scan(tree, defined, callers)


def scanned_seam(scan, unit):
    """The patterns of `seam_patterns`, read from a scan of the whole tree."""
    tree, defined, callers = scan.tree, scan.defined, scan.callers
    cut = set(unit.paths)
    own = (tree.repo / "units" / unit.name).resolve()
    outside = lambda path: path not in cut and own not in path.parents
    library_tests = {}
    used = set()
    for pattern, where in defined.items():
        # Defined in the unit and nowhere else (its own facades aside).
        if not where & cut or any(outside(path) for path in where):
            continue
        for caller in callers.get(pattern, ()):
            if not outside(caller):
                continue
            if caller not in library_tests:
                library_tests[caller] = tree.repo in caller.parents and is_library_test(tree, unit, caller)
            if not library_tests[caller]:
                used.add(pattern)
                break
    return used


MATCHERS = {}   # pattern -> (its literal words that are names, its regex)


def matched_patterns(rows, patterns):
    """pattern -> the first file of `rows` (file, text) with a line the
    pattern matches. Every match counts, not only the most specific pattern
    at a place as in the seam search: a below file may hold a pattern too
    many, never one too few."""
    index = collections.defaultdict(list)
    for position, (_, text) in enumerate(rows):
        for word in set(re.findall(r"[A-Za-z][\w-]*", text)):
            index[word].append(position)
    found = {}
    for pattern in patterns:
        if pattern not in MATCHERS:
            words = import_closure.literal_words(pattern)
            MATCHERS[pattern] = ([w for w in words if w and re.fullmatch(r"[A-Za-z][\w-]*", w)],
                                 import_closure.pattern_regex(words) if [w for w in words if w] else None)
        named, regex = MATCHERS[pattern]
        if regex is None:
            continue
        positions = index.get(min(named, key=lambda w: len(index.get(w, ()))), ()) if named else range(len(rows))
        for position in positions:
            if regex.search(rows[position][1]):
                found[pattern] = rows[position][0]
                break
    return found


def code_rows(path, lines):
    return [(path, code) for line in lines
            if line.strip() and not line.lstrip().startswith("#") and not import_closure.IMPORT.match(line)
            if (code := executable_text(line))]


def write_below(repo, unit, lower):
    """Writes units/<unit>/below/: for each file of a lower unit that the
    unit's files import or call, the definitions of that file's facade that
    they call (a copied function with what it calls in turn), with the
    lower unit's records and the shared source the facade imports. A below
    file imports no facade. The patterns the unit's files call of lower
    files that none of them imports (reached through the facades' own
    imports before) are in below files as well, which units/<unit>/below.dl
    imports; every below file imports that one. Returns whether a file
    changed."""
    tree = import_closure.Tree(repo)
    holder = {path: other for other in lower for path in other.paths}
    # What the lower facades offer: pattern -> (lower file, its definition).
    offered = {}
    local_lines = collections.defaultdict(list)
    shared = {}
    for path, other in holder.items():
        facade = repo / facade_path(other, tree.name(path))
        if not facade.exists():
            continue
        shared[path] = [line for line in facade.read_text(encoding="utf-8").splitlines()
                        if import_closure.IMPORT.match(line) and not FACADE_PATH.search(line)
                        and line.split()[1] not in ("lib/std.dl", "lib/string.dl", "units/seam.dl")
                        and not re.fullmatch(r"import units/[^/]+/records\.dl", line)]
        for definition in definitions_of(facade):
            if definition.local:
                local_lines[path].append(definition)
            else:
                offered.setdefault(definition.pattern, (path, definition))
    # What the unit's files import and call.
    imported = set()
    rows = []
    for path in unit.paths:
        lines = path.read_text(encoding="utf-8").splitlines()
        rows += code_rows(path, lines)
        for line in lines:
            match = import_closure.IMPORT.match(line)
            if not match:
                continue
            stand_in = BELOW_PATH.match(match.group(1)) or FACADE_PATH.match(match.group(1))
            target = (repo / stand_in.group(2)).resolve() if stand_in else tree.resolve(path, match.group(1))
            if target in holder:
                imported.add(target)
    called = matched_patterns(rows, offered)
    unknown = sorted(pattern for pattern in unit.below if pattern not in offered)
    if unknown:
        raise SeamError(f"units/{unit.name}/UNIT: `below:` names a pattern no lower facade has: {unknown[0]}")
    wanted = collections.defaultdict(list)       # lower file -> definitions
    taken = set()
    queue = sorted(set(called) | unit.below)
    while queue:
        pattern = queue.pop()
        if pattern in taken:
            continue
        taken.add(pattern)
        path, definition = offered[pattern]
        wanted[path].append(definition)
        if f'@intrinsic("call", "{holder[path].library}"' in "\n".join(definition.lines):
            continue
        # A copy (a constant, a small generic function): what its body calls.
        mine = {p: v for p, v in offered.items() if holder[v[0]] is holder[path] and p != pattern}
        queue += [inner for inner in matched_patterns(code_rows(path, definition.lines), mine) if inner not in taken]
    changed = False
    written = set()
    def write(out, lines):
        nonlocal changed
        text = "\n".join(lines) + "\n"
        written.add(out.resolve())
        if not out.exists() or out.read_text(encoding="utf-8") != text:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(text, encoding="utf-8")
            changed = True

    for path in sorted(imported | set(wanted)):
        other = holder[path]
        name = tree.name(path)
        lines = [f"# Written by tools/unit_seam.py from units/{unit.name}/UNIT; do not edit.",
                 f"# The patterns of {name} that the files of unit {unit.name} call, as",
                 f"# {facade_path(other, name)} writes them. The unit's files import",
                 "# this file and not that facade, so that the library compiles the calls it",
                 "# makes and not every call any program makes.",
                 "import lib/std.dl", "import lib/string.dl", "import units/seam.dl", f"import units/{other.name}/records.dl"]
        lines += shared.get(path, []) + [f"import units/{unit.name}/below.dl"]
        definitions = sorted(wanted.get(path, ()), key=lambda definition: definition.line)
        if any(f'@intrinsic("call", "{other.library}"' not in "\n".join(d.lines) and d.parameters() for d in definitions):
            definitions = sorted(definitions + local_lines.get(path, []), key=lambda definition: definition.line)
        for definition in definitions:
            lines += [""] + definition.lines
        write(repo / below_path(unit, name), lines)
    hub = unit.folder / "below.dl"
    if imported or wanted:
        write(hub, [f"# Written by tools/unit_seam.py from units/{unit.name}/UNIT; do not edit.",
                    f"# What the files of unit {unit.name} call of lower files that none of them",
                    "# imports; every below file imports this one.", "import lib/std.dl"]
              + [f"import {below_path(unit, tree.name(path))}" for path in sorted(set(wanted) - imported)])
    elif hub.exists():
        hub.unlink()
        changed = True
    folder = unit.folder / "below"
    for stale in sorted(folder.rglob("*.dl")) if folder.exists() else []:
        if stale.resolve() not in written:
            stale.unlink()
            changed = True
    # A full facade in the library's closure would define a pattern twice.
    check = import_closure.Tree(repo)
    for path in check.closure(unit.paths):
        for target in check.imports[path]:
            if FACADE_PATH.match(check.name(target)):
                raise SeamError(f"{check.name(path)} imports {check.name(target)} and is compiled in unit {unit.name}: "
                                "a file every unit compiles imports records, not facades")
    return changed


def command_below(repo, args):
    names = unit_order(repo)
    for name in args.names:
        write_below(repo, Unit(repo, name), [Unit(repo, other) for other in names[:names.index(name)]])


def fingerprint(repo, unit, scan=None):
    """What the generated seam depends on: UNIT, the unit files' function
    headers and classes, and the patterns callers use."""
    # The bytes as the repository holds them: a Windows checkout may give
    # the file CRLF line ends, which must not read as a changed unit.
    digest = hashlib.sha256((unit.folder / "UNIT").read_bytes().replace(b"\r\n", b"\n"))
    # List element types are shared between the units: those of this unit's
    # own patterns count, wherever they are written. A new unit's UNIT does
    # not touch the seams of the others.
    own = {definition.pattern for path in unit.paths for definition in definitions_of(path)}
    for (pattern, parameter), element in sorted(unit.lists.items()):
        if pattern in own:
            digest.update(f"{pattern}|{parameter}|{element}\n".encode("utf-8"))
    for path in unit.paths:
        for definition in definitions_of(path):
            digest.update(definition.pattern.encode("utf-8") + (b"L" if definition.local else b"P"))
            if definition.replacement:
                digest.update("\n".join(definition.lines).encode("utf-8"))
        for block in classes_of(path):
            digest.update(block.encode("utf-8"))
    used = scanned_seam(scan, unit) if scan else seam_patterns(import_closure.Tree(repo), unit)
    for pattern in sorted(used):
        digest.update(pattern.encode("utf-8"))
    return digest.hexdigest()


def tree_digest(repo):
    """A quick digest of every source file: when it has not changed since the
    last check, neither has any seam's fingerprint."""
    digest = hashlib.sha256()
    for path in sorted(repo.rglob("*.dl")):
        relative = path.relative_to(repo)
        if relative.parts[0] in ("build", "spikes", "reference", "docs"):
            continue
        digest.update(str(relative).encode("utf-8") + b"\0" + path.read_bytes())
    for spec in sorted(repo.glob("units/*/UNIT")):
        digest.update(spec.read_bytes())
    return digest.hexdigest()


def command_check(repo, args):
    """Refresh each named unit when what its seam depends on changed since
    it was written (units/<name>/seam.fingerprint); build.sh runs this
    first, for all units in one call, lowest first. A quick digest of the
    tree, kept in build/, skips everything when no source changed; otherwise
    the imports of unit files are put right, each unit's below files are
    written from the facades of the units before it, and one search of the
    tree's call sites serves every unit's fingerprint."""
    quick = repo / "build" / "units" / "tree-digest"
    if quick.exists() and quick.read_text(encoding="utf-8").strip() == tree_digest(repo):
        return
    order = unit_order(repo)
    # A file that moved to a unit earlier in the order still has its facade in
    # the unit that held it until that unit is written again, later in the
    # pass: a second definition of each of its patterns, which hides every
    # caller from the new unit's seam. The facades of files a unit no longer
    # holds go first.
    for name in args.names:
        unit = Unit(repo, name)
        folder = unit.folder / "facade"
        for stale in sorted(folder.rglob("*.dl")) if folder.exists() else []:
            if stale.relative_to(folder).as_posix() not in unit.files:
                stale.unlink()
                print(f"units/{name}: {stale.relative_to(folder).as_posix()} moved to another unit; its facade here is gone")
    # A seam written late in a pass can change what an earlier unit's callers
    # reach (a facade that did not exist yet): passes until one writes nothing.
    for attempt in range(4):
        rewritten = command_imports(repo) > 0
        scan = None
        for name in args.names:
            unit = Unit(repo, name)
            if write_below(repo, unit, [Unit(repo, other) for other in order[:order.index(name)]]):
                print(f"units/{unit.name}: what it calls of the units below changed; commit units/{unit.name}/below")
            stored = unit.folder / "seam.fingerprint"
            scan = scan or tree_scan(repo)
            current = fingerprint(repo, unit, scan)
            if not (stored.exists() and stored.read_text(encoding="utf-8").strip() == current):
                print(f"units/{unit.name}: the unit's files or their callers changed; writing its seam again")
                one = argparse.Namespace(name=name)
                command_refresh(repo, one)
                command_imports(repo)
                # The tree changed: the units after this one are searched again.
                scan = tree_scan(repo)
                # The callers import the facade only now: what they call that
                # the seam, found before, does not list yet.
                listed = {line.split("\t", 1)[1] for line in
                          (unit.folder / "seam-patterns.txt").read_text(encoding="utf-8").splitlines() if "\t" in line}
                if scanned_seam(scan, unit) - listed - unit.keep:
                    command_refresh(repo, one)
                    scan = tree_scan(repo)
                stored.write_text(fingerprint(repo, unit, scan) + "\n", encoding="utf-8")
                print(f"units/{unit.name}: rewritten; commit units/{unit.name} with the change that caused it")
                rewritten = True
        if not rewritten:
            break
    # A unit whose seam did not change keeps its facades and records, which
    # import the facades and records of the units that held its files'
    # imports when they were written: when such a file moved to another unit,
    # they must follow. Writing them needs no probe compile (about 0.05 s a
    # unit), so every unit's are written again and reported when they changed.
    for name in args.names:
        unit = Unit(repo, name)
        if not (unit.folder / "seam.txt").exists():
            continue
        before = generated_files(unit)
        with contextlib.redirect_stdout(io.StringIO()):
            command_generate(repo, argparse.Namespace(name=name))
        if generated_files(unit) != before:
            print(f"units/{name}: a file its files import moved to another unit; commit units/{name}")
    # A program's own files: no seam, only what they call of the units.
    for name in program_units(repo):
        if name not in args.names and write_below(repo, Unit(repo, name), [Unit(repo, other) for other in order[:order.index(name)]]):
            print(f"units/{name}: what the program calls of the units changed; commit units/{name}/below")
    quick.parent.mkdir(parents=True, exist_ok=True)
    quick.write_text(tree_digest(repo) + "\n", encoding="utf-8")


def generated_files(unit):
    """The facades, records and entry of a unit as written: path -> text."""
    paths = list((unit.folder / "facade").rglob("*.dl")) + [unit.folder / "records.dl", unit.folder / "exposed.dl"]
    return {str(path): path.read_text(encoding="utf-8") for path in paths if path.exists()}


def command_refresh(repo, args):
    """The whole round: find the seam, probe its result types (three
    compiles: the results, the items of list results, the items of lists of
    lists), and write the unit. Run it under the compiler lock."""
    import subprocess
    root = import_closure.compiler_root(repo)
    compiler = root / "build" / "dynlex"
    probe = repo / "build" / "units" / f"{args.name}-probe.dl"
    report = repo / "build" / "units" / f"{args.name}-probe.report"
    for round_number in range(3):
        command_seam(repo, argparse.Namespace(name=args.name, elements=round_number > 0))
        with open(report, "w", encoding="utf-8") as out:
            subprocess.run([str(compiler), str(probe.relative_to(repo)), "--dump-purity", "--emit-object",
                            "-O0", "-o", str(probe.with_suffix(".o").relative_to(repo))],
                           cwd=repo, stdout=out, stderr=subprocess.STDOUT, check=False)
        errors = [line for line in report.read_text(encoding="utf-8", errors="replace").splitlines() if "Error" in line]
        if errors:
            raise SeamError("the probe does not compile:\n" + "\n".join(errors[:5]))
        command_types(repo, argparse.Namespace(name=args.name, report=str(report)))
    command_generate(repo, argparse.Namespace(name=args.name))


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=".")
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("seam")
    one.add_argument("name")
    one.add_argument("--elements", action="store_true", help="also probe the items of list results")
    one = sub.add_parser("types")
    one.add_argument("name")
    one.add_argument("report", help="the probe's --dump-purity output")
    one = sub.add_parser("generate")
    one.add_argument("name")
    one = sub.add_parser("imports")
    one.add_argument("name", nargs="?", help="ignored: the imports of all units are put right together")
    one = sub.add_parser("below")
    one.add_argument("names", nargs="+")
    one = sub.add_parser("refresh")
    one.add_argument("name")
    one = sub.add_parser("check")
    one.add_argument("names", nargs="+")
    one = sub.add_parser("lists")
    one.add_argument("name")
    args = parser.parse_args(argv)
    repo = pathlib.Path(args.root).resolve()
    try:
        {"seam": command_seam, "types": command_types, "generate": command_generate,
         "imports": command_imports, "refresh": command_refresh,
         "check": command_check, "lists": command_lists, "below": command_below}[args.command](repo, args)
    except SeamError as error:
        print(f"unit_seam: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

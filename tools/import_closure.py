"""Measures DynLex compile units: the import closure of a program or a set of
files in lines, and the coupling between the parts of the tree (which
public functions and records of one part another part uses, and at how many
call sites). The compiler compiles a program's whole import closure as one
unit and its time grows about with the cube of that size (R-18), so the
closure, not a directory's size, is what a compile unit costs.

An import resolves as the compiler resolves it (docs/notes/dynlex-guide.md
section 1): against the importing file's directory, then the repository root,
then the compiler checkout (its lib/). Run `build.sh generate` first so the
generated/ files exist.

  import_closure.py closure FILE...        closure of each program, by part
  import_closure.py unit FILE|DIR...       closure of the union, with the files
                                           it pulls in from outside the roots
  import_closure.py why PART|FILE ROOT...  the import edges through which the
                                           roots pull in that part or file
  import_closure.py files ROOT...          the closure's files
  import_closure.py digest ROOT...         one hash of the closure's contents
  import_closure.py cut FILE|DIR...        what cutting those files out of a
                                           program as a library gives and costs
  import_closure.py largest [N]            the N files with the largest closure
  import_closure.py coupling [--part P]    calls and record uses between parts
  import_closure.py calls FROM TO          the patterns of part TO that part
                                           FROM calls, with their call sites
                                           (`calls all -`: every call site as
                                           caller, callee, pattern, file:line)

A part is a module directory one or two levels deep (ui/editor, exchange,
kernel); the compiler's own library counts as `dynlex-lib`. Lines are all
lines of a file; `code` excludes blank and comment lines. Coupling is a text
match of each public pattern's literal words in order on one line, so it is
an estimate: a pattern made only of very common words is skipped, and a
call that spans lines is missed.
"""
import argparse
import collections
import hashlib
import os
import pathlib
import re
import sys

from dynlex_source import declaration, executable_text

PARTS_TWO_DEEP = {"ui"}
SKIPPED_DIRS = {".git", "build", "generated", "tests", "reference", "spikes", "docs", "tools", "node_modules", "__pycache__"}
IMPORT = re.compile(r"^import\s+(\S+)")
STOPWORDS = {"the", "a", "an", "of", "in", "to", "at", "by", "with", "for", "from", "and", "or", "on",
             "is", "as", "into", "bim", "its", "it", "be", "this", "that", "has", "are", "not", "set"}


def compiler_root(repo):
    configured = os.environ.get("DYNLEX_ROOT")
    if configured:
        return pathlib.Path(configured).expanduser().resolve()
    marker = repo / ".dynlex-root.local"
    if marker.exists():
        return pathlib.Path(marker.read_text().strip()).expanduser()
    return None


class Tree:
    def __init__(self, repo):
        self.repo = repo.resolve()
        self.compiler = compiler_root(self.repo)
        self.lines = {}
        self.imports = {}

    def resolve(self, importer, target):
        for base in (importer.parent, self.repo, self.compiler):
            if base is None:
                continue
            candidate = (base / target).resolve()
            if candidate.is_file():
                return candidate
        return None

    def read(self, path):
        if path not in self.lines:
            text = path.read_text(encoding="utf-8", errors="replace").splitlines()
            self.lines[path] = text
            found = []
            for line in text:
                match = IMPORT.match(line)
                if match:
                    resolved = self.resolve(path, match.group(1))
                    if resolved is not None:
                        found.append(resolved)
            self.imports[path] = found
        return self.lines[path]

    def closure(self, roots):
        seen = set()
        stack = [pathlib.Path(r).resolve() for r in roots]
        while stack:
            path = stack.pop()
            if path in seen:
                continue
            seen.add(path)
            self.read(path)
            stack.extend(self.imports[path])
        return seen

    def part(self, path):
        try:
            relative = path.relative_to(self.repo)
        except ValueError:
            return "dynlex-lib"
        pieces = relative.parts
        if pieces[0] in PARTS_TWO_DEEP and len(pieces) > 2:
            return "/".join(pieces[:2])
        return pieces[0] if len(pieces) > 1 else "."

    def name(self, path):
        try:
            return path.relative_to(self.repo).as_posix()
        except ValueError:
            return "<dynlex>/" + path.relative_to(self.compiler).as_posix() if self.compiler else path.as_posix()

    def counts(self, path):
        text = self.read(path)
        code = sum(1 for line in text if line.strip() and not line.lstrip().startswith("#"))
        return len(text), code

    def source_files(self):
        for path in sorted(self.repo.rglob("*.dl")):
            relative = path.relative_to(self.repo)
            if any(piece in SKIPPED_DIRS for piece in relative.parts[:-1]):
                continue
            yield path.resolve()


def by_part(tree, files):
    table = collections.Counter()
    code = collections.Counter()
    for path in files:
        lines, code_lines = tree.counts(path)
        table[tree.part(path)] += lines
        code[tree.part(path)] += code_lines
    return table, code


def print_closure(tree, roots, label):
    files = tree.closure(roots)
    table, code = by_part(tree, files)
    print(f"{label}: {len(files)} files, {sum(table.values())} lines ({sum(code.values())} code)")
    for part, lines in table.most_common():
        print(f"  {part:24} {lines:7} ({code[part]} code)")
    return files


def command_closure(tree, args):
    for root in args.files:
        print_closure(tree, [root], root)


def expand(tree, roots):
    files = []
    for root in roots:
        path = (tree.repo / root).resolve()
        if path.is_dir():
            files += [p for p in tree.source_files() if path in p.parents]
        else:
            files.append(path)
    return files


def command_unit(tree, args):
    roots = expand(tree, args.roots)
    files = print_closure(tree, roots, "unit of " + " ".join(args.roots))
    inside = set(roots)
    outside = sorted((p for p in files if p not in inside and tree.part(p) not in ("kernel", "dynlex-lib", "lib")),
                     key=lambda p: (tree.part(p), tree.name(p)))
    if outside:
        print("pulled in from outside the roots (kernel and libraries left out):")
        for path in outside:
            print(f"  {tree.counts(path)[0]:6}  {tree.name(path)}")


def command_why(tree, args):
    """The shortest import chain from the roots to each file of a part (or to
    one file): which edge pulls the part into the unit."""
    roots = expand(tree, args.roots)
    parent = {root: None for root in roots}
    queue = collections.deque(roots)
    while queue:
        path = queue.popleft()
        tree.read(path)
        for target in tree.imports[path]:
            if target not in parent:
                parent[target] = path
                queue.append(target)
    wanted = (tree.repo / args.target).resolve()
    entries = collections.Counter()
    for path in parent:
        if path == wanted or tree.part(path) == args.target:
            chain = []
            while path is not None:
                chain.append(tree.name(path))
                path = parent[path]
            chain.reverse()
            # The edge that first enters the target part is what matters.
            for first, second in zip(chain, chain[1:]):
                if tree.part((tree.repo / second).resolve()) == args.target or second == args.target:
                    entries[f"{first} -> {second}"] += 1
                    break
            if args.chains:
                print("  " + " -> ".join(chain))
    for edge, count in entries.most_common():
        print(f"{count:4}  {edge}")


def closure_without(tree, roots, cut):
    """The closure of the roots when no import enters a file of `cut`."""
    seen = set()
    stack = [pathlib.Path(r).resolve() for r in roots]
    while stack:
        path = stack.pop()
        if path in seen or path in cut:
            continue
        seen.add(path)
        tree.read(path)
        stack.extend(tree.imports[path])
    return seen


def command_cut(tree, args):
    """What cutting a set of files out of a program as a library unit gives
    and costs: the program's closure before and after (its imports of the
    cut files replaced by a client), the library's own closure, the import
    edges that must change, and the seam (the cut's public patterns the rest
    calls, and the rest's patterns the cut calls without importing them)."""
    program = [(tree.repo / p).resolve() for p in args.program]
    cut = set(expand(tree, args.roots))
    before = tree.closure(program)
    cut &= before
    after = closure_without(tree, program, cut)
    library = tree.closure(sorted(cut))
    lines = lambda files: sum(tree.counts(p)[0] for p in files)
    print(f"cut: {len(cut)} files, {lines(cut)} lines")
    print(f"program closure: {lines(before)} lines before, {lines(after)} after "
          f"({lines(before - after - cut)} lines besides the cut leave with it)")
    print(f"library closure: {lines(library)} lines")
    edges = sorted((tree.name(f), tree.name(t)) for f in after for t in tree.imports[f] if t in cut)
    print(f"imports of the cut from the rest: {len(edges)}")
    for source, target in edges:
        print(f"  {source} -> {target}")
    group = lambda p: "cut" if p in cut else "rest"
    into = collections.Counter()
    out = collections.Counter()
    for defining, pattern, caller, path, number in calls(tree, sorted(before | library), group):
        if defining == "cut" and caller == "rest" and path in after:
            into[pattern] += 1
        elif defining == "rest" and caller == "cut":
            out[pattern] += 1
    print(f"seam: {len(into)} patterns of the cut called from the rest at {sum(into.values())} sites")
    for pattern, count in into.most_common(args.top):
        print(f"  {count:5}  {pattern}")
    print(f"the cut calls {len(out)} patterns defined outside it at {sum(out.values())} sites")


def command_files(tree, args):
    """The closure's files, one per line."""
    for path in sorted(tree.closure(expand(tree, args.roots)), key=tree.name):
        print(tree.name(path))


def command_digest(tree, args):
    """One SHA-256 over the names and contents of the closure's files and the
    given extra words (the compiler's identity, the flags): build.sh rebuilds
    a library unit when it changes. Contents, not times, because build.sh
    rewrites generated/ on every run."""
    digest = hashlib.sha256()
    for word in args.extra or []:
        digest.update(word.encode("utf-8") + b"\0")
    for path in sorted(tree.closure(expand(tree, args.roots)), key=tree.name):
        digest.update(tree.name(path).encode("utf-8") + b"\0")
        digest.update(path.read_bytes() + b"\0")
    print(digest.hexdigest())


def command_largest(tree, args):
    rows = []
    for path in tree.source_files():
        files = tree.closure([path])
        rows.append((sum(tree.counts(p)[0] for p in files), tree.name(path)))
    rows.sort(reverse=True)
    for lines, name in rows[:args.count]:
        print(f"{lines:7}  {name}")


# Coupling ------------------------------------------------------------------

def literal_words(pattern):
    """The pattern's literal words in order; parameters and optional words
    are left out (`[word]` forces a literal)."""
    words = []
    for token in re.findall(r"\{[^{}]*\}|\[[^\]]*\]|[^\s{}\[\]]+", pattern):
        if token.startswith("{"):
            words.append(None)
        elif token.startswith("["):
            inner = token[1:-1]
            if "|" not in inner:
                words.append(inner)
        else:
            words.append(token)
    return words


def pattern_regex(words):
    pieces = []
    previous_parameter = True
    for word in words:
        if word is None:
            if pieces:
                pieces.append(r".+?")
            previous_parameter = True
            continue
        if pieces and not previous_parameter:
            pieces.append(r"\s*" if not word[0].isalnum() else r"\s+(?:an?\s+|the\s+)?")
        elif pieces and word[0].isalnum():
            pieces.append(r"\b")
        pieces.append(re.escape(word))
        previous_parameter = False
    return re.compile(r"(?<![\w'])" + "".join(pieces) + r"(?![\w])")


class Definitions:
    def __init__(self, tree, files):
        self.patterns = []          # (part, file, line number, pattern, local)
        self.records = []           # (part, file, name)
        for path in files:
            text = tree.read(path)
            in_patterns = False
            for number, line in enumerate(text, 1):
                header = declaration(line) if not line[:1].isspace() else None
                if header:
                    self.patterns.append((tree.part(path), path, number, header.pattern, header.local))
                stripped = line.strip()
                if stripped == "patterns:":
                    in_patterns = True
                    continue
                if in_patterns:
                    if stripped and line.startswith("        ") and not stripped.endswith(":"):
                        name = re.sub(r"^\[[^\]]*\]\s*", "", stripped)
                        self.records.append((tree.part(path), path, name))
                        continue
                    in_patterns = False


def code_lines(tree, files):
    """(part, file, line number, text) of every non-comment line that is not a
    function header or an import."""
    rows = []
    for path in files:
        part = tree.part(path)
        for number, line in enumerate(tree.read(path), 1):
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or IMPORT.match(line):
                continue
            code = executable_text(line)
            if code:
                rows.append((part, path, number, code))
    return rows


def calls(tree, files, group=None):
    """Yields (defining part, pattern, calling part, file, line) for every call
    site of a public pattern outside the defining part, each site attributed to
    the most specific matching pattern. `group` maps a file to its part
    (`tree.part` by default)."""
    group = group or tree.part
    definitions = Definitions(tree, files)
    rows = code_lines(tree, files)
    index = collections.defaultdict(list)
    for position, row in enumerate(rows):
        for word in set(re.findall(r"[A-Za-z][\w-]*", row[3])):
            index[word].append(position)
    best = {}
    by_text = collections.defaultdict(set)
    for part, path, number, pattern, local in definitions.patterns:
        if local:
            continue
        by_text[pattern].add(group(path))
    for pattern, defining in by_text.items():
        words = literal_words(pattern)
        literals = [w for w in words if w]
        distinctive = [w for w in literals if w.lower() not in STOPWORDS and len(w) > 2]
        # One literal word is enough when it is distinctive (`display {frame}`).
        if not distinctive or (len(literals) < 2 and len(distinctive[0]) < 4):
            continue
        rarest = min(distinctive, key=lambda w: len(index.get(w, ())))
        regex = pattern_regex(words)
        for position in index.get(rarest, ()):
            part, path, number, line = rows[position]
            # Every start, overlapping ones too: a call nested in another
            # call of a pattern with the same first words.
            start = 0
            while True:
                match = regex.search(line, start)
                if not match:
                    break
                start = match.start() + 1
                key = (position, match.start())
                score = len(literals)
                if key not in best or best[key][0] < score:
                    best[key] = (score, [(pattern, defining)])
                elif best[key][0] == score:
                    # Equally specific patterns at one place (`the bim view
                    # (the bim view … ruled by …) made manual`): count both.
                    best[key][1].append((pattern, defining))
    expanded = {}
    for key, (score, found) in best.items():
        for index, (pattern, defining) in enumerate(found):
            expanded[(key, index)] = (score, pattern, defining)
    for ((position, _), _), (_, pattern, defining) in expanded.items():
        _, path, number, _ = rows[position]
        part = group(path)
        if part in defining:
            continue
        yield sorted(defining)[0], pattern, part, path, number
    return definitions


def record_uses(tree, files):
    definitions = Definitions(tree, files)
    rows = code_lines(tree, files)
    for part, path, name in definitions.records:
        if len(name.split()) < 2:
            continue
        regex = re.compile(r"(?<![\w])" + re.escape(name) + r"(?![\w])")
        for row_part, row_path, number, line in rows:
            if row_part != part and regex.search(line):
                yield part, name, row_part, row_path, number


def command_coupling(tree, args):
    files = sorted(tree.closure(expand(tree, args.roots)))
    files = [f for f in files if tree.part(f) not in ("dynlex-lib",)]
    pairs = collections.Counter()
    distinct = collections.defaultdict(set)
    for defining, pattern, caller, _, _ in calls(tree, files):
        if args.part and args.part not in (defining, caller):
            continue
        pairs[(caller, defining)] += 1
        distinct[(caller, defining)].add(pattern)
    record_pairs = collections.Counter()
    record_names = collections.defaultdict(set)
    for defining, name, caller, _, _ in record_uses(tree, files):
        if args.part and args.part not in (defining, caller):
            continue
        record_pairs[(caller, defining)] += 1
        record_names[(caller, defining)].add(name)
    print("calls: caller part -> defining part: call sites (distinct patterns)")
    for (caller, defining), count in pairs.most_common():
        print(f"  {caller:22} -> {defining:22} {count:6} ({len(distinct[(caller, defining)])})")
    print("records: using part -> defining part: lines (distinct records)")
    for (caller, defining), count in record_pairs.most_common():
        print(f"  {caller:22} -> {defining:22} {count:6} ({len(record_names[(caller, defining)])})")


def command_calls(tree, args):
    files = sorted(tree.closure(expand(tree, args.roots)))
    sites = collections.defaultdict(list)
    for defining, pattern, caller, path, number in calls(tree, files):
        if args.caller == "all":
            # One tab-separated row per call site, for further sorting.
            print(f"{caller}\t{defining}\t{pattern}\t{tree.name(path)}:{number}")
            continue
        if caller == args.caller and defining == args.callee:
            sites[pattern].append(f"{tree.name(path)}:{number}")
    for pattern, where in sorted(sites.items(), key=lambda item: -len(item[1])):
        print(f"{len(where):5}  {pattern}")
        if args.sites:
            for site in where:
                print(f"         {site}")


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=".", help="the repository root")
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("closure")
    one.add_argument("files", nargs="+")
    one = sub.add_parser("unit")
    one.add_argument("roots", nargs="+")
    one = sub.add_parser("why")
    one.add_argument("target", help="a part (ui/editor) or a file")
    one.add_argument("roots", nargs="+")
    one.add_argument("--chains", action="store_true")
    one = sub.add_parser("files")
    one.add_argument("roots", nargs="+")
    one = sub.add_parser("digest")
    one.add_argument("roots", nargs="+")
    one.add_argument("--extra", nargs="*", help="words hashed with the files")
    one = sub.add_parser("cut")
    one.add_argument("roots", nargs="+", help="the files or directories cut out as a library")
    one.add_argument("--program", nargs="+", default=["ui/shell/main.dl"])
    one.add_argument("--top", type=int, default=40)
    one = sub.add_parser("largest")
    one.add_argument("count", nargs="?", type=int, default=25)
    one = sub.add_parser("coupling")
    one.add_argument("--part")
    one.add_argument("--roots", nargs="+", default=["ui/shell/main.dl"])
    one = sub.add_parser("calls")
    one.add_argument("caller")
    one.add_argument("callee")
    one.add_argument("--sites", action="store_true")
    one.add_argument("--roots", nargs="+", default=["ui/shell/main.dl"])
    args = parser.parse_args(argv)
    tree = Tree(pathlib.Path(args.root))
    if not (tree.repo / "generated" / "model.dl").exists():
        print("import_closure: generated/ is missing; run `bash build.sh generate` first", file=sys.stderr)
    {"closure": command_closure, "unit": command_unit, "largest": command_largest,
     "coupling": command_coupling, "calls": command_calls, "why": command_why, "cut": command_cut, "files": command_files, "digest": command_digest}[args.command](tree, args)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

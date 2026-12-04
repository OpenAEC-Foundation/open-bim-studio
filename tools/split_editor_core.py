"""Splits the editor core along its call graph into parts, lowest first
(docs/superpowers/specs/2026-11-30-ui-compile-units-design.md, section 8), so
that each part fits a compile unit of at most 30,000 lines.

  ui/editor/bim_editor_base.dl    the lowest part: the records, the constants
                                  and the functions that call nothing above
  ui/editor/bim_editor_middle.dl  with two sizes given: what calls only the
                                  lowest part
  ui/editor/bim_editor_core.dl    the upper part: everything else; it imports
                                  the lower parts, so its importers keep what
                                  they had

The helper files (those that import the core back, its import cycle, and
those the core imports that name its records) are not split: each goes to the
lowest part that holds everything it calls, and imports that part's file
instead of the core.

The boundary is computed, not written down: every top-level block of the core
(a function or a class with the comment above it) and every helper file is a
node; a node depends on the nodes whose patterns its lines call (a text match
of the literal words, as tools/import_closure.py does) and on the classes it
names. Nodes that depend on each other, and a `local` function with its
callers, are taken together. The nodes are then ordered by height (the longest
chain of dependencies below a node) and a part is filled height by height up
to its size in `--lower-lines`, a height that does not fit whole in file
order; the constants (functions without parameters whose body is a
`replacement:`) and the classes are always in the lowest part.

Run it again after a rebase: it reads the parts together as the core, so the
split follows the code as it is then.

  split_editor_core.py plan  [--lower-lines N[,M]]   report the split, write nothing
  split_editor_core.py write [--lower-lines N[,M]]   write the files and re-point
                                                     the helpers' imports
  --core FILE [--lower FILE[,FILE]]                  the same for another file
"""
import argparse
import collections
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import import_closure  # noqa: E402
from dynlex_source import declaration, executable_text  # noqa: E402

CORE = "ui/editor/bim_editor_core.dl"
BASE = "ui/editor/bim_editor_base.dl"
MIDDLE = "ui/editor/bim_editor_middle.dl"
LOWER_FILES = [BASE, MIDDLE]
ALL_FILES = [BASE, MIDDLE, CORE]
# The lower files' sizes in lines, helpers included: what leaves each part
# room for the facades and records of the parts below it under the ceiling.
LOWER_LINES = "6500,5200"
PART_HEADERS = {
    BASE: """# SPDX-License-Identifier: MPL-2.0
# The lowest part of the editor core: the editor's records, the tool and state
# codes, and the functions that call nothing of the parts above
# (ui/editor/bim_editor_core.dl: pointer and key handling, the tools). Cut by
# tools/split_editor_core.py along the call graph, so that each part fits a
# compile unit; a function belongs here when everything it calls does.
""",
    MIDDLE: """# SPDX-License-Identifier: MPL-2.0
# The middle part of the editor core: the functions that call the lowest part
# (ui/editor/bim_editor_base.dl) and nothing of the core above
# (ui/editor/bim_editor_core.dl). Cut by tools/split_editor_core.py along the
# call graph, so that each part fits a compile unit.
""",
}


def part_header(name):
    """The comment that opens a lower file."""
    return PART_HEADERS.get(name) or f"""# SPDX-License-Identifier: MPL-2.0
# A lower part of {CORE}: the records, the constants and the functions that
# call nothing of the parts above. Cut by tools/split_editor_core.py along the
# call graph, so that each part fits a compile unit.
"""


class Block:
    """A top-level block with the comment lines above it."""

    def __init__(self, lines, head):
        self.lines = lines          # comment and blank lines above, then the block
        self.head = head            # index in lines of the block's first line
        first = lines[head]
        self.header = declaration(first)
        self.pattern = self.header.pattern if self.header else None
        self.local = bool(self.header and self.header.local)
        self.is_class = first.startswith("class:")
        self.names = class_names(lines[head:]) if self.is_class else []

    @property
    def constant(self):
        body = [l.strip() for l in self.lines[self.head + 1:] if l.strip() and not l.strip().startswith("#")]
        return bool(self.pattern) and "{" not in self.pattern and (
            self.header.kind == "replacement" or bool(body) and body[0].startswith("replacement:")
        )

    def code(self):
        """The lines that can call something: the body, without comments."""
        return [code for line in self.lines[self.head:] if line.strip() and not line.lstrip().startswith("#")
                if (code := executable_text(line))]


def class_names(lines):
    names = []
    in_patterns = False
    for line in lines:
        stripped = line.strip()
        if stripped == "patterns:":
            in_patterns = True
        elif in_patterns and stripped and not stripped.endswith(":"):
            names.append(re.sub(r"^\[[^\]]*\]\s*", "", stripped))
        elif in_patterns:
            in_patterns = False
    return names


def read_blocks(path):
    """(header lines, import targets, blocks) of a definition file."""
    lines = path.read_text(encoding="utf-8").splitlines()
    starts = [i for i, l in enumerate(lines) if l and not l[0].isspace() and not l.startswith("#")]
    imports = [lines[i].split()[1] for i in starts if lines[i].startswith("import ")]
    starts = [i for i in starts if not lines[i].startswith("import ")]
    last_import = max([i for i, l in enumerate(lines) if l.startswith("import ")], default=-1)
    header = [l for l in lines[:last_import + 1] if not l.startswith("import ")]
    while header and not header[-1].strip():
        header.pop()
    blocks = []
    previous_end = last_import + 1
    for index, start in enumerate(starts):
        end = starts[index + 1] if index + 1 < len(starts) else len(lines)
        # Comment and blank lines just above the next block belong to it.
        while end - 1 > start and (lines[end - 1].startswith("#") or not lines[end - 1].strip()):
            end -= 1
        blocks.append(Block(lines[previous_end:end], start - previous_end))
        previous_end = end
    tail = lines[previous_end:]
    if blocks and any(l.strip() for l in tail):
        blocks[-1].lines += tail
    return header, imports, blocks


class Node:
    def __init__(self, name, lines, blocks, helper=None):
        self.name = name
        self.size = lines
        self.blocks = blocks
        self.helper = helper        # the helper file's path, for a file node
        self.below = set()


def helper_files(tree, core_paths, class_names_of_core):
    """The files that go with the core: those that import it and that it
    imports (its import cycle), and the files it imports that name one of its
    classes without importing it (patterns resolve per program, so such a
    file compiles only where the core does)."""
    reached = tree.closure(core_paths)
    cores = set(core_paths)
    found = {p for p in reached if p not in cores and tree.closure([p]) & cores}
    names = [re.compile(r"(?<![\w])" + re.escape(name) + r"(?![\w])") for name in class_names_of_core]
    for core in core_paths:
        tree.read(core)
        for target in tree.imports[core]:
            if target in cores or target in found or tree.name(target).startswith(("units/", "<")):
                continue
            text = "\n".join(tree.read(target))
            if any(regex.search(text) for regex in names):
                found.add(target)
    return sorted(found)


def graph(tree, repo):
    core_path = (repo / CORE).resolve()
    core_paths = [(repo / name).resolve() for name in ALL_FILES if (repo / name).exists()]
    header = None
    imports = []
    nodes = []
    # The core's own imports first, in its order: the lower files repeat them.
    for path in sorted(core_paths, key=lambda p: p != core_path):
        imports += [i for i in read_blocks(path)[1] if i not in imports and i not in ALL_FILES]
    for path in core_paths:
        head, found, blocks = read_blocks(path)
        if path == core_path:
            header = head
        for block in blocks:
            label = block.pattern or ("class " + ", ".join(block.names))
            nodes.append(Node(label, len(block.lines), [block]))
    core_classes = [name for node in nodes for name in node.blocks[0].names]
    for path in helper_files(tree, core_paths, core_classes):
        _, _, blocks = read_blocks(path)
        nodes.append(Node(tree.name(path), len(tree.read(path)), blocks, helper=path))
    # Who defines which pattern and which class name.
    owners = collections.defaultdict(set)
    classes = {}
    for index, node in enumerate(nodes):
        for block in node.blocks:
            if block.pattern:
                owners[block.pattern].add(index)
            for name in block.names:
                classes[name] = index
    rows = []
    for index, node in enumerate(nodes):
        for block in node.blocks:
            rows += [(index, line) for line in block.code()]
    words_index = collections.defaultdict(list)
    for position, (_, line) in enumerate(rows):
        for word in set(re.findall(r"[A-Za-z][\w-]*", line)):
            words_index[word].append(position)
    best = {}
    for pattern in owners:
        words = import_closure.literal_words(pattern)
        literals = [w for w in words if w]
        if not literals:
            continue
        rarest = min(literals, key=lambda w: len(words_index.get(w, ())))
        regex = import_closure.pattern_regex(words)
        for position in words_index.get(rarest, ()):
            line = rows[position][1]
            start = 0
            while True:
                match = regex.search(line, start)
                if not match:
                    break
                start = match.start() + 1
                key = (position, match.start())
                score = len(literals)
                if key not in best or best[key][0] < score:
                    best[key] = (score, [pattern])
                elif best[key][0] == score:
                    best[key][1].append(pattern)
    for (position, _), (_, patterns) in best.items():
        caller = rows[position][0]
        for pattern in patterns:
            nodes[caller].below |= owners[pattern] - {caller}
    # Classes: a node is above every class it names, in a header or a body.
    for name, owner in classes.items():
        regex = re.compile(r"(?<![\w])" + re.escape(name) + r"(?![\w])")
        for index, node in enumerate(nodes):
            if index != owner and any(regex.search(line) for block in node.blocks for line in block.lines[block.head:]):
                node.below.add(owner)
    # A local function stays in its callers' file.
    local = {index for index, node in enumerate(nodes) if not node.helper and node.blocks[0].local}
    for index, node in enumerate(nodes):
        for callee in node.below & local:
            nodes[callee].below.add(index)
    return header, imports, nodes


def components(nodes):
    """Strongly connected components, callees first (Tarjan, iterative)."""
    index_of, low, on_stack, stack, out = {}, {}, set(), [], []
    counter = 0
    for root in range(len(nodes)):
        if root in index_of:
            continue
        work = [(root, iter(sorted(nodes[root].below)))]
        index_of[root] = low[root] = counter
        counter += 1
        stack.append(root)
        on_stack.add(root)
        while work:
            vertex, children = work[-1]
            advanced = False
            for child in children:
                if child not in index_of:
                    index_of[child] = low[child] = counter
                    counter += 1
                    stack.append(child)
                    on_stack.add(child)
                    work.append((child, iter(sorted(nodes[child].below))))
                    advanced = True
                    break
                if child in on_stack:
                    low[vertex] = min(low[vertex], index_of[child])
            if advanced:
                continue
            work.pop()
            if work:
                low[work[-1][0]] = min(low[work[-1][0]], low[vertex])
            if low[vertex] == index_of[vertex]:
                component = []
                while True:
                    member = stack.pop()
                    on_stack.discard(member)
                    component.append(member)
                    if member == vertex:
                        break
                out.append(sorted(component))
    return out


def split(nodes, budgets):
    """The part of every node: 0 for the lowest file, len(budgets) for the
    core. `budgets` are the sizes in lines of the lower files, lowest first."""
    groups = components(nodes)
    group_of = {member: number for number, group in enumerate(groups) for member in group}
    height = []
    for number, group in enumerate(groups):
        below = {group_of[callee] for member in group for callee in nodes[member].below} - {number}
        height.append(1 + max((height[b] for b in below), default=-1))
    size = [sum(nodes[m].size for m in group) for group in groups]
    # Constants and classes first: they are the lowest part whatever the size.
    part = {n: 0 for n, group in enumerate(groups)
            if all(not nodes[m].helper and (nodes[m].blocks[0].constant or nodes[m].blocks[0].is_class) for m in group)}
    total = [0] * (len(budgets) + 1)
    total[0] = sum(size[n] for n in part)
    by_height = collections.defaultdict(list)
    for number in range(len(groups)):
        if number not in part:
            by_height[height[number]].append(number)
    current = 0
    for level in sorted(by_height):
        waiting = by_height[level]
        while waiting and current < len(budgets):
            # The groups of one height do not depend on each other: in file
            # order, as far as the size allows; what is left goes one part up.
            left = []
            for number in waiting:
                if total[current] + size[number] <= budgets[current]:
                    part[number] = current
                    total[current] += size[number]
                else:
                    left.append(number)
            waiting = left
            if waiting:
                current += 1
        for number in waiting:
            part[number] = len(budgets)
    placed = {m: part[n] for n, group in enumerate(groups) for m in group}
    for member, own in placed.items():
        for callee in nodes[member].below:
            if placed[callee] > own:
                raise SystemExit(f"split_editor_core: {nodes[member].name} of part {own} needs "
                                 f"{nodes[callee].name} of part {placed[callee]}")
    return placed


def report(nodes, placed, files):
    for number, name in enumerate(files):
        members = [i for i in placed if placed[i] == number]
        helpers = [nodes[i].name for i in sorted(members) if nodes[i].helper]
        seam = {callee for i in placed if placed[i] > number for callee in nodes[i].below
                if placed[callee] == number and not nodes[callee].helper
                and not nodes[callee].blocks[0].is_class and not nodes[callee].blocks[0].constant}
        print(f"{name}: {sum(nodes[i].size for i in members)} lines with its helpers "
              f"({' '.join(helpers) or 'none'}); {len(seam)} of its functions are called from the parts above")


def write(repo, tree, header, imports, nodes, placed, files):
    helper_part = {tree.name(nodes[i].helper): placed[i] for i in placed if nodes[i].helper}
    for number, name in enumerate(files):
        # A part imports the parts below it and what the core imported, without
        # the helpers of the parts above.
        own_imports = [i for i in imports if helper_part.get(i, 0) <= number]
        top = number == len(files) - 1
        out = (header if top else part_header(name).splitlines()) + [f"import {lower}" for lower in files[:number]]
        out += [f"import {i}" for i in own_imports]
        for index, node in enumerate(nodes):
            if placed[index] == number and not node.helper:
                out += node.blocks[0].lines
        (repo / name).write_text("\n".join(out) + "\n", encoding="utf-8")
    # A helper imports the file of its part instead of the core.
    for index, node in enumerate(nodes):
        if not node.helper:
            continue
        wanted = files[placed[index]]
        text = node.helper.read_text(encoding="utf-8").split("\n")
        changed = [f"import {wanted}" if line.strip() in [f"import {name}" for name in ALL_FILES] else line for line in text]
        if changed != text:
            node.helper.write_text("\n".join(changed), encoding="utf-8")
    for name in ALL_FILES:
        if name not in files and (repo / name).exists():
            (repo / name).unlink()


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=".")
    parser.add_argument("command", choices=("plan", "write"))
    parser.add_argument("--lower-lines", default=LOWER_LINES,
                        help="the sizes of the lower files in lines, lowest first, comma separated (one or two)")
    parser.add_argument("--core", help="another file to split than the editor core")
    parser.add_argument("--lower", help="with --core: its lower files, lowest first, comma separated")
    args = parser.parse_args(argv)
    if args.core:
        # The same split of another file (measured for ui/panels/bim_ui.dl and
        # bim_plan_panel.dl in the design document, section 7).
        global CORE, LOWER_FILES, ALL_FILES
        CORE = args.core
        LOWER_FILES = (args.lower or CORE[:-len(".dl")] + "_base.dl").split(",")
        ALL_FILES = LOWER_FILES + [CORE]
    budgets = [int(word) for word in str(args.lower_lines).split(",")]
    if len(budgets) > len(LOWER_FILES):
        raise SystemExit(f"split_editor_core: at most {len(LOWER_FILES)} lower files")
    files = LOWER_FILES[:len(budgets)] + [CORE]
    repo = pathlib.Path(args.root).resolve()
    tree = import_closure.Tree(repo)
    header, imports, nodes = graph(tree, repo)
    placed = split(nodes, budgets)
    report(nodes, placed, files)
    if args.command == "write":
        write(repo, tree, header, imports, nodes, placed, files)
        print("wrote " + ", ".join(files))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

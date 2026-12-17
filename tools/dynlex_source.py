"""Read the function declaration forms used by the source and build tools."""

from dataclasses import dataclass
import re


EXPLICIT = re.compile(r"((?:(?:local|public|exposed|flex)\s+)*)function\s+")
STRUCTURE = re.compile(r'"(?:\\.|[^"\\])*"|[\[\]{}():#]')


@dataclass(frozen=True)
class Declaration:
    pattern: str
    local: bool
    kind: str
    body: str


def declaration(line):
    """Return the pattern and any inline body, excluding the trailing comment."""
    line = line.strip()
    if not line or line.startswith("#"):
        return None
    opener = None
    comment = len(line)
    depth = 0
    for token in STRUCTURE.finditer(line):
        word = token[0]
        if word in "[{(":
            depth += 1
        elif word in "]})":
            depth -= 1
        elif word == ":" and depth == 0 and opener is None:
            opener = token.start()
        elif word == "#":
            comment = token.start()
            break
    if opener is None:
        return None
    header = line[:opener].rstrip()
    body = line[opener + 1:comment].strip()
    match = EXPLICIT.match(header)
    if match:
        return Declaration(header[match.end():], "local" in match[1].split(), "function", body)
    if header.startswith("to get ") and not body:
        return Declaration(header[len("to get "):], False, "value", body)
    if header.startswith("to ") and not header.startswith("to get "):
        return Declaration(header[len("to "):], False, "action", body)
    if header.endswith(" means") and body:
        return Declaration(header[:-len(" means")], False, "replacement", body)
    return None


def executable_text(line):
    """Do not count words in a pattern declaration as calls."""
    header = declaration(line)
    return header.body if header else line


def execute_definition(pattern, statements, returns):
    """Write an execute declaration in its shortest supported form."""
    if returns:
        return [f"to get {pattern}:"] + [f"    {line}" for line in statements]
    if pattern.startswith("get "):
        return [f"function {pattern}:", "    execute:"] + [f"        {line}" for line in statements]
    header = f"to {pattern}:"
    if len(statements) == 1 and len(header) + 1 + len(statements[0]) <= 120:
        return [f"{header} {statements[0]}"]
    return [header] + [f"    {line}" for line in statements]

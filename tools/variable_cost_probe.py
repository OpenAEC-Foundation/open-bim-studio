#!/usr/bin/env python3
"""Writes the reproducer of docs/notes/top-level-variables-compile-cost.md.

    python3 -B tools/variable_cost_probe.py vars|record VARIABLES STATEMENTS OUT.dl

`vars`: a program with VARIABLES top-level records and a loop of STATEMENTS
calls that each take the address of two of them. `record`: the same program
with the records as members of one record. Compile each with
`dynlex OUT.dl -O0 -o /dev/null` and compare the times.
"""
import sys


def program(kind, variables, statements):
    lines = ["import lib/std.dl", "class:", "    patterns:", "        [a|] probe box record", "    members:",
             "        value as an integer", "        next as a pointer to a byte",
             "function a probe box of {integer:amount}:", "    execute:",
             '        return @intrinsic("construct", a probe box record, amount, 0 as a pointer to a byte)',
             "function probe link {a pointer to a probe box record:first} to {a pointer to a probe box record:second}:",
             "    execute:", "        set first's next to (second as a pointer to a byte)", "        return first's value"]

    def calls(name):
        return [f"    set count to count + (probe link (the address of {name(at % variables)}) "
                f"to (the address of {name((at * 7 + 1) % variables)}))" for at in range(statements)]

    if kind == "vars":
        lines += [f"set box{at} to a probe box of {at}" for at in range(variables)]
        body = calls(lambda at: f"box{at}")
    else:
        lines += ["class:", "    patterns:", "        [a|] probe state record", "    members:"]
        lines += [f"        box{at} as a probe box record" for at in range(variables)]
        lines += ["function a new probe state:", "    execute:"]
        lines += [f"        set box{at} to a probe box of {at}" for at in range(variables)]
        lines += ['        return @intrinsic("construct", a probe state record, '
                  + ", ".join(f"box{at}" for at in range(variables)) + ")", "set state to a new probe state"]
        body = calls(lambda at: f"(state's box{at})")
    lines += ["set count to 0", "set rounds to 0", "loop while rounds < 2:"] + body
    lines += ["    set rounds to rounds + 1", "print count as a line"]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    if len(sys.argv) != 5 or sys.argv[1] not in ("vars", "record"):
        sys.exit(__doc__)
    with open(sys.argv[4], "w", encoding="utf-8") as out:
        out.write(program(sys.argv[1], int(sys.argv[2]), int(sys.argv[3])))

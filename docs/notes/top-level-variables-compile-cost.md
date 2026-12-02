# What a long body costs the compiler: the variables around it

**Decision question:** Why did `ui/shell/main.dl` take 170 s to compile when
its imports take 2 s and its closure is under 30,000 lines, and what is the
smallest change of the source that removes the cost?

**Status:** settled for `main.dl`; the compiler-side cause is described, not
changed
**Last updated:** 2026-12-02

Machine and compiler: those of `docs/notes/build-times.md` (Ryzen 7 9700X,
29 GB; the fork at `c2d32bea` with the patches of `patches/`). Every number
is **measured** on the tree at `4adc2d76` unless marked otherwise; one
compiler at a time, `-O0`, `/usr/bin/time`.

## Summary

The time is the compiler's type inference copying its per-variable state:
it keeps an entry for every variable in scope (what the variable may point
at), and makes a copy of all entries for each attempt at a statement. At
the end of the frame loop there were 1,000 variables holding 31,000
entries, copied several hundred times a second. With the 304 variables that
outlive a frame as members of one record, the same program compiles in
9.6 s instead of 170 s. No function had to be cut out of the loop.

## What was measured

**Where the compiler is.** Its stack was sampled every two seconds for the
whole compile of `main.dl` (84 samples, `gdb` on the unchanged compiler; the
machine does not allow `perf`). All 84 were in `inferTypes`, under
`inferSectionLineRange`; 57 in `inferPatternCall`. 26 were in the copy
constructor of `AddressInferenceStorage` (reached through
`CopyOnWrite<AddressInferenceStorage>::write()`), 20 in its destructor, 15
in `mergeSectionExecutionStates`, 12 in its comparison; 28 of the 84 were
allocating memory (`operator new`).

**What that storage is** (read in the compiler's source,
`src/cpp/compiler/addressProvenance.h` and
`type_inference/address_provenance_inference.inl`): a map from every
variable to the set of variables its value may point at, the set of
variables whose address was taken and the set that escaped. It is shared
copy-on-write; a statement is inferred in a trial with a snapshot, so the
first write of each trial copies the map, and every `if` merges the states
of its branches into a new map.

**How large it was.** The compiler was stopped in that copy constructor
60 s into the compile of the loop's first 440 statements, and the map read
from memory, four times, 5,000 copies apart:

| program | variables | sets' entries in all | largest set | time for 5,000 copies |
|---|---|---|---|---|
| `main.dl` as it was | 1,000 | 31,000 | 128 | 8.2 to 9.7 s |
| `main.dl` with the record | 676 | 2,148 | 29 | 1.3 to 1.5 s |

**Where in the loop the time went.** Copies of `main.dl` with the loop cut
after its first N first-level statements (of 479):

| statements kept | body lines | wall time |
|---|---|---|
| 0 (the set-up alone) | 0 | 2.5 s |
| 60 | 222 | 2.6 s |
| 120 | 532 | 3.0 s |
| 240 | 2,153 | 13.8 s |
| 360 | 3,104 | 30.2 s |
| 400 | 3,629 | 41.2 s |
| 440 | 3,738 | 102.6 s |
| 479 (all) | 3,900 | 169.9 s |

The last 80 statements, 270 lines, cost 129 s: they are the calls that draw
the interface, each with ten to twenty arguments, at the point where the
state is largest. One of them alone after the set-up costs nothing that can
be measured (2.50 s against 2.52 s), and brackets around their operands
changed nothing (103.0 s against 102.6 s): the cost of a statement is the
number of attempts it takes times the size of the state at that point, not
the statement.

**The remedy, measured.**

| | before | after |
|---|---|---|
| `dynlex ui/shell/main.dl -O0` | 169.9 s, 0.56 GB | 9.6 s, 0.56 GB |
| `build.sh dev` (`-O1 -g`) after a change of `main.dl` | 3:15 (the design's §8, not run again) | 33.6 s and 21.2 s (two runs), 1.10 GB |
| `build.sh dev` from an empty build directory | 362.6 s, 1.23 GB | 199.2 s, 1.10 GB |

## A reproducer

`tools/variable_cost_probe.py vars N M` writes a program with N top-level
records and a loop of M calls that each take the address of two of them;
`record` writes the same program with the records as members of one record.

| variables | statements | top-level variables | members of a record |
|---|---|---|---|
| 300 | 1,000 | 1.06 s | 0.49 s |
| 600 | 1,000 | 1.94 s | 0.66 s |
| 300 | 2,000 | 2.10 s | |
| 600 | 2,000 | 3.83 s | 1.02 s |

The time follows variables times statements; with the record it hardly
moves with the variables. The reproducer shows the direction, not the size:
in `main.dl` a variable's set held 31 entries on average, here one or two.

## What it means for the source

- A long body is cheap while few variables are in scope, and a body with
  many variables is cheap while it is short. `main.dl` had both.
- State that outlives a statement block belongs in a record; a record is
  one variable to the inference however many members it has. This is why
  the code in functions (`bim_app_parts.dl`) compiled fast: a function sees
  its parameters and its own locals, not because it is short.
- Uses of a member inside a longer expression are written in brackets,
  `(studio's camera)`: the compiler refuses an expression with more than
  eight ungrouped operands ("too many ambiguous operand groupings") and
  tries every grouping of those there are, and `x's y` is an operand more
  than `x` was.
- `tools/frame_state.py` made the change and makes it again for a branch
  that still has the program in its earlier form (its heading says how).

## Not done

- The compiler is unchanged. The fix there would be to share the unchanged
  part of the state between a trial and its parent instead of copying the
  whole map (a persistent map, or a journal of the trial's writes as it
  already keeps for expressions); **not measured**, and compiler work
  belongs in its own checkout.
- The loop's own temporaries, 676 variables at its end, are still top-level
  variables. Cutting the loop into functions would shorten the 9.6 s
  further; **estimated**, from the 5,000 copies in 1.4 s that remain, at
  some seconds, and not needed for the build.

## Verdict

The cause is in the compiler (a per-variable state copied per attempt), and
the source can avoid it without the compiler changing: keep what a long
body shares in a record. Applied to `main.dl`. Whether another program in
the tree has a body with as many variables was not looked for; a test that
compiles slowly for its closure would be the sign.

## Sources

- The compiler's source at `c2d32bea`: `src/cpp/compiler/addressProvenance.h`,
  `copyOnWrite.h`, `type_inference/address_provenance_inference.inl`,
  `type_inference/section_inference_helpers.inl`,
  `type_inference/operand_reordering_generation.inl`.
- `docs/superpowers/specs/2026-11-30-ui-compile-units-design.md` §7.

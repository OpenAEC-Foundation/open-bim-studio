# Prestressing strands

Decision question: where does a hollow-core floor's strand pattern live, so
that every plank carries it, and how do strands enter the model, the
schedules and IFC?

## The strand kind

Strands are reinforcement kind 6 (`structural/rebar/reinforcement_strands.dl`):
straight seven-wire strands along an element's axis, cut flush with its ends
as pretensioned strands are. A pattern is up to three rows of one diameter:
the lowest row (`bottomCount`, `cover` of concrete under it), a second row
(`extraBottomCount`, `crossSpacing` above the lowest) and a top row
(`topCount`, `cover` over it). A row's strands stand `spacing` apart,
centred on the axis, or with `spacing` 0 spread evenly, each in the middle
of an equal share of the width (as a hollow-core plank's webs hold them).
The new field `prestress` is the initial stress in MPa; the steel key names
the grade (`Y1860S7`, `Y1770S7`, EN 10138-3). Rows called lowest stay at the
bottom of a beam turned upside down (an inverted T), unlike a cage's.

Weights use the strand's nominal section (EN 10138-3: 52 mm² for 9.3 mm,
93 mm² for 12.5 mm, others in the file) at 7810 kg/m³, not the full circle.

## Where a hollow-core floor's pattern lives

A hollow-core floor is a building system given one of the library's
hollow-core types; the types are code recipes (`the bim system types`),
not records the model stores, so a pattern cannot be written onto the type
itself. Decision: the pattern is a kind-6 reinforcement hosted by the floor
(`hostId` the floor), generated on every plank of it, each plank's strands
along its own span in its own section (`the bim strand paths of`). Floors of
one hollow-core type share their pattern through `cageType` (`HC260` for the
260 mm type), the mechanism shared cage types already use: editing one
floor's pattern changes every floor of that type in one undo step, and
Fabrication > Precast > Strands on a floor adopts the pattern another floor
of its type has, else the library's for its depth
(`the bim hollow core strands for depth`: 7 x 9.3 mm at 150 mm, 7, 8, 10
x 12.5 mm at 200, 260, 320 mm, 11 + 2 top x 12.5 mm at 400 mm; 30 mm cover;
1300 MPa). Those defaults are a starting point, not a design. A shared type
name of `-` keeps a floor's pattern its own.

Rejected: a setting per floor holding the pattern as numbers (no
validation, no schedule or drawing path) and one reinforcement per plank
(planks are derived from the system's bays, so they come and go when the
floor changes; a hosted pattern follows them).

## Where strands show

- Element list: a beam's strands weigh with it (hosted); a plank carries its
  floor's pattern over its length (`the bim strand mass per metre of`), and
  the pattern is part of a plank's identity, so planks of other patterns get
  other marks.
- Element drawings and sections: strands are straight bars to the views, so
  a cut shows them as dots at their true diameter.
- Bending schedule: strand rows have the shape `STRAND`; the HTML lists them
  apart under "Prestressing strands" with their initial stress and the force
  per strand; the TSV lists them after the bars.
- IFC: an `IfcTendon` per strand (`STRAND`, NominalDiameter, CrossSectionArea,
  TensionForce and PreStress), typed by an `IfcTendonType` per mark,
  aggregated with the element's other reinforcement in its
  `IfcElementAssembly` (REINFORCEMENT_UNIT) assigned to the beam or to each
  plank (`IfcPlate` of the floor's `IfcSlab`). IfcX writes the pattern's node
  as `IfcTendon`.

## Verdict

Accepted for the precast work of December 2026. Open: strands of more than
one diameter in a pattern, debonded lengths at the ends, draped tendons, and
the transmission length in drawings.

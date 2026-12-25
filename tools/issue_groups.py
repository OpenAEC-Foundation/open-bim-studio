# SPDX-License-Identifier: MPL-2.0
"""Group a GitHub issue inventory and select related local checks. Never runs them."""
from dataclasses import dataclass
import argparse
import json
import sys


@dataclass(frozen=True)
class Group:
    issues: tuple[int, ...]
    paths: tuple[str, ...]
    checks: tuple[str, ...]


HELD = {68, 178}
GROUPS = {
    "IFCX en opslag": Group((161, 181, 132), ("exchange/ifcx/", "ui/editor/", "materials/"), (
        "exchange/ifcx/tests/file.dl", "exchange/ifcx/tests/ifcx_native.dl",
        "exchange/ifcx/tests/ifcx_binary.dl", "exchange/ifcx/tests/ifcx_lossless.dl",
        "exchange/ifcx/tests/ifcx_projects.dl",
        "exchange/ifcx/tests/ifcx_contributions.dl", "exchange/ifcx/tests/ifcx_validation.dl",
        "structural/steel/tests/steel_library.dl", "ui/shell/tests/save_targets.dl")),
    "Opdrachten en SuperCloud": Group((130, 131, 165, 182), ("automation/", "ui/shell/"), (
        "automation/tests/api_views_keys.dl", "automation/tests/api_save_refused.dl",
        "automation/tests/api_schedule.dl")),
    "Uitwisseling en classificatie": Group((5, 65, 66, 93, 120, 144, 187), ("ifc/", "exchange/", "views/export/"), (
        "ifc/tests/ifc_read.dl", "exchange/ifcx/tests/shared_schema.dl", "ui/properties/tests/psets.dl")),
    "Constructies en geometrie": Group((6, 77, 95, 108, 115, 163), ("kernel/", "elements/", "structural/"), (
        "elements/connection/tests/connections.dl", "elements/linear/tests/profile_outline.dl",
        "elements/planar/tests/wall_join_styles.dl")),
    "Gevelsystemen en openingen": Group((30, 71, 72, 76, 97, 125), ("pattern/", "elements/planar/"), (
        "pattern/common/tests/building_system.dl", "elements/planar/tests/masonry_module.dl")),
    "Verdiepingen en trappen": Group((63, 145, 160), ("architectural/",), (
        "architectural/stairs/tests/stairs.dl", "architectural/stairs/tests/spiral_stair.dl",
        "architectural/spaces/tests/space_object.dl")),
    "Tekeningen en bladen": Group((57, 58, 123, 127, 133, 135), ("views/", "ui/panels/"), (
        "views/common/tests/views.dl", "views/drawings/tests/drawing_types.dl",
        "views/sheets/tests/sheets.dl", "ui/shell/tests/view_dimension_strings.dl")),
    "Objecten en tabellen": Group((40, 129, 134, 146), ("materials/", "ui/properties/", "views/schedules/"), (
        "views/schedules/tests/schedule_query_engine.dl", "automation/tests/api_schedule.dl",
        "ui/properties/tests/psets.dl")),
    "Vensters en taal": Group((100, 104, 111), ("ui/", "localisation/", "viewer/"), (
        "ui/editor/tests/grid_handles.dl", "localisation/tests/nl_type_library.dl",
        "ui/panels/tests/area_plan_annotations.dl")),
    "Beheer en distributie": Group((13, 22, 39, 87), ("installer/", "platform/", "tools/", ".github/"), (
        "viewer/tests/graphics_startup.dl", "ui/shell/tests/save_targets.dl")),
}


def all_checks():
    return {test for group in GROUPS.values() for test in group.checks}


def checks_for(changed):
    checks = set()
    for path in changed:
        path = path.replace("\\", "/")
        # Changes to persistence, module boundaries and shared model types
        # can affect every group. Unknown paths also need the broad check.
        if path.startswith(("exchange/ifcx/", "units/", "bim/", "lib/", "kernel/",
                            "platform/", "ui/editor/", "ui/shell/")):
            return all_checks()
        affected = [group for group in GROUPS.values() if path.startswith(group.paths)]
        if not affected:
            return all_checks()
        checks.update(test for group in affected for test in group.checks)
    return checks


def report(open_issues, changed):
    remaining = set(open_issues)
    rows = []
    for label, numbers in [("Open laten", HELD)] + [
            (name, group.issues) for name, group in GROUPS.items()]:
        selected = remaining.intersection(numbers)
        if selected:
            rows.append(label + " - " + ", ".join(f"#{n}" for n in sorted(selected)))
            remaining.difference_update(selected)
    if remaining:
        rows.append("Nog indelen - " + ", ".join(f"#{n}" for n in sorted(remaining)))
    checks = checks_for(changed)
    if checks:
        rows += ["", "Aanvullende lokale controles", *sorted(checks)]
    return "\n".join(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", help="Changed repository-relative paths")
    args = parser.parse_args()
    inventory = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
    print(report({issue["number"] for issue in inventory}, args.paths))

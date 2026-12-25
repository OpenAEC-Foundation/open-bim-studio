# SPDX-License-Identifier: MPL-2.0
"""Check project_identity.dl exports independently with IfcOpenShell."""
import json
from pathlib import Path
import sys
import uuid

import ifcopenshell


def read_pair(stem, *, legacy=False):
    model = ifcopenshell.open(str(stem.with_suffix(".ifc")))
    ids = [r.GlobalId for r in model.by_type("IfcRoot")]
    assert len(set(ids)) == len(ids) and ids, stem
    document = json.loads(stem.with_suffix(".ifcx").read_bytes())
    nodes = document["data"]
    paths = {node["path"] for node in nodes}
    for node in nodes:
        for path in node.get("children", {}).values():
            assert path in paths, (stem, "unresolved child", path)
    shared_ids = set()
    for node in nodes:
        shared = node.get("attributes", {}).get("openaec::ifc4::element")
        if shared:
            guid = shared["globalId"]
            assert guid in ids, (stem, guid)
            if not legacy:
                assert str(uuid.UUID(hex=ifcopenshell.guid.expand(guid))) == node["path"], (stem, guid, node["path"])
            shared_ids.add(guid)
    for name in ("IfcProject", "IfcWall", "IfcOpeningElement", "IfcWindow"):
        assert model.by_type(name) and all(e.GlobalId in shared_ids for e in model.by_type(name)), name
    return set(ids), paths


def check(folder):
    first, second, reopened = (read_pair(folder / ("identity-" + suffix))
                               for suffix in ("0", "1", "reopened"))
    assert first == reopened
    assert first[0].isdisjoint(second[0])
    assert first[1].isdisjoint(second[1])
    imported_ids, _ = read_pair(folder / "identity-imported")
    assert "3vB1oP4FjAofpT0FRu8f_$" in imported_ids


if __name__ == "__main__":
    check(Path(sys.argv[1]))
    print("IFC and IFCX identity checks passed")

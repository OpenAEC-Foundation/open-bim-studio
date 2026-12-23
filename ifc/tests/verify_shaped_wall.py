# SPDX-License-Identifier: MPL-2.0
"""Verify the world coordinates from ifc_shaped_wall.dl with IfcOpenShell."""
import sys
import ifcopenshell
import ifcopenshell.geom


def check(path):
    model = ifcopenshell.open(path)
    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)
    wall, = model.by_type("IfcWall")
    assert len(wall.HasOpenings) == 2

    def vertices(entity):
        shape = ifcopenshell.geom.create_shape(settings, entity)
        return list(zip(*[iter(shape.geometry.verts)] * 3))

    def section(points, z, half_depth):
        ys = [y for _, y, height in points if abs(height - z) < 1e-6]
        assert ys, z
        t = (z - 2) / 3
        centre = 5 - (0.6 * t + 1.2 * t * (1 - t))
        assert abs(min(ys) - centre + half_depth) < 1e-5, (z, min(ys), centre)
        assert abs(max(ys) - centre - half_depth) < 1e-5, (z, max(ys), centre)

    body = vertices(wall)
    for z in (2, 2.9, 3.5, 4.15, 4.45, 5):
        section(body, z, 0.08)
    for relation in wall.HasOpenings:
        opening = relation.RelatedOpeningElement
        filling = opening.HasFillings[0].RelatedBuildingElement
        sill = 2 if filling.is_a("IfcDoor") else 2.9
        for entity, depth, height in ((opening, 0.09, filling.OverallHeight + 0.05),
                                      (filling, 0.08, filling.OverallHeight)):
            points = vertices(entity)
            for z in (sill, 3.5, sill + height):
                section(points, z, depth)


if __name__ == "__main__":
    check(sys.argv[1])
    print("Shaped wall, voids, window and door match in world coordinates")

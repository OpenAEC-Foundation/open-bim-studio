# SPDX-License-Identifier: MPL-2.0
"""Generate and trace one synthetic BCF 3.0 topic against bcf_identity.dl outputs.

Only reads the archive generated here. This is a research fixture, not a BCF reader.
"""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile

TOPIC = "c098ea0f-3199-4eff-ba61-25e5fd66a460"
COMMENT = "fc258071-c1b8-42f3-aea6-f8474dc79032"
VIEW = "920eb25b-4174-4702-b56c-2945e01939d4"
PROJECT = "0aaaaaaaaaaaaaaaaaaaaa"
WALL = "0ddddddddddddddddddddd"
MISSING = "1zzzzzzzzzzzzzzzzzzzzz"


def fixture(path):
    with ZipFile(path, "w") as archive:
        archive.writestr("bcf.version", '<Version VersionId="3.0"/>')
        archive.writestr("extensions.xml", """<Extensions>
  <TopicTypes><TopicType>Issue</TopicType></TopicTypes>
  <TopicStatuses><TopicStatus>Open</TopicStatus></TopicStatuses>
  <Users><User>review@example.org</User></Users>
</Extensions>""")
        archive.writestr(f"{TOPIC}/markup.bcf", f"""<Markup>
  <Header><Files><File IfcProject="{PROJECT}">
    <Filename>review.ifc</Filename>
  </File></Files></Header>
  <Topic Guid="{TOPIC}" TopicType="Issue" TopicStatus="Open">
    <Title>Check the facade alignment</Title>
    <CreationDate>2026-10-17T09:00:00Z</CreationDate>
    <CreationAuthor>review@example.org</CreationAuthor>
    <Comments><Comment Guid="{COMMENT}">
      <Date>2026-10-17T09:01:00Z</Date><Author>review@example.org</Author>
      <Comment>Is the centre line at Y = 2 m?</Comment>
      <Viewpoint Guid="{VIEW}"/>
    </Comment></Comments>
    <Viewpoints><ViewPoint Guid="{VIEW}">
      <Viewpoint>viewpoint.bcfv</Viewpoint>
    </ViewPoint></Viewpoints>
  </Topic>
</Markup>""")
        archive.writestr(f"{TOPIC}/viewpoint.bcfv", f"""<VisualizationInfo Guid="{VIEW}">
  <Components><Selection>
    <Component IfcGuid="{WALL}"/><Component IfcGuid="{MISSING}"/>
  </Selection></Components>
  <OrthogonalCamera>
    <CameraViewPoint><X>3.5</X><Y>-3</Y><Z>1.4</Z></CameraViewPoint>
    <CameraDirection><X>0</X><Y>1</Y><Z>0</Z></CameraDirection>
    <CameraUpVector><X>0</X><Y>0</Y><Z>1</Z></CameraUpVector>
    <ViewToWorldScale>4</ViewToWorldScale><AspectRatio>1.6</AspectRatio>
  </OrthogonalCamera>
</VisualizationInfo>""")


def trace(folder):
    source = (folder / "review.ifc").read_text()
    exported = (folder / "review-export.ifc").read_text()
    rows = (folder / "review-native.txt").read_text().splitlines()
    native = [row.split() for row in rows]
    path = folder / "review.bcf"
    fixture(path)
    with ZipFile(path) as archive:
        assert ET.fromstring(archive.read("bcf.version")).get("VersionId") == "3.0"
        markup = ET.fromstring(archive.read(f"{TOPIC}/markup.bcf"))
        project = markup.find("Header/Files/File").get("IfcProject")
        assert f"IFCPROJECT('{project}'" in source
        topic = markup.find("Topic")
        assert topic.get("Guid") == TOPIC and topic.get("TopicStatus") == "Open"
        comment = topic.find("Comments/Comment")
        assert comment.get("Guid") == COMMENT
        link = topic.find("Viewpoints/ViewPoint")
        view = ET.fromstring(archive.read(f"{TOPIC}/" + link.findtext("Viewpoint")))
        assert view.get("Guid") == link.get("Guid") == comment.find("Viewpoint").get("Guid")
        selected = [c.get("IfcGuid") for c in view.findall("Components/Selection/Component")]
        assert selected == [WALL, MISSING]
        for guid in selected:
            matches = [row for row in native if row[0] == guid]
            expected = int(guid == WALL)
            assert len(matches) == expected
            assert source.count(f"IFCWALL('{guid}'") == expected
            assert exported.count(f"IFCWALL('{guid}'") == expected
            print(guid, "native " + matches[0][1] if matches else "unresolved")

        assert ".LENGTHUNIT.,.MILLI.,.METRE." in source
        x1, y1, x2, y2 = map(float, native[0][2:])
        assert (x1, y1, x2, y2) == (1, 2, 6, 2)
        camera = view.find("OrthogonalCamera")

        def vector(name):
            return tuple(float(camera.findtext(f"{name}/{a}")) for a in "XYZ")

        eye = vector("CameraViewPoint")
        direction = vector("CameraDirection")
        assert vector("CameraUpVector") == (0, 0, 1)
        assert tuple(p + 5 * d for p, d in zip(eye, direction)) == ((x1+x2)/2, (y1+y2)/2, 1.4)
        height = float(camera.findtext("ViewToWorldScale"))
        assert (height, height * float(camera.findtext("AspectRatio"))) == (4, 6.4)
        print("Camera centre intersects wall axis at 5 m")
        print("Original project retained on export", f"IFCPROJECT('{project}'" in exported)


if __name__ == "__main__":
    trace(Path(sys.argv[1]))

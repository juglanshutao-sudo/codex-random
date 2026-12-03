"""Create synthetic BCF-XML 3.0 meeting handoffs using only the standard library."""
import argparse
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

A, B, C, COMMENT, VIEW, DETAIL = [f"44ced390-12ac-4203-a2f0-{n:012x}" for n in range(1, 7)]
DATE = "2026-10-28T09:00:00Z"
AUTHOR = "coordinator@example.org"


def xml(node):
    return ET.tostring(node, encoding="utf-8", xml_declaration=True)


def markup(guid, title, owner, status="待协调", *, revised=False):
    root = ET.Element("Markup")
    topic = ET.SubElement(root, "Topic", Guid=guid, TopicType="碰撞", TopicStatus=status,
                          ServerAssignedId="R-07" if revised else "R-04")
    for tag, value in (("Title", title), ("CreationDate", DATE), ("CreationAuthor", AUTHOR),
                       ("AssignedTo", owner)):
        ET.SubElement(topic, tag).text = value
    if guid == A:
        comments = ET.SubElement(topic, "Comments")
        comment = ET.SubElement(comments, "Comment", Guid=COMMENT)
        ET.SubElement(comment, "Date").text = DATE
        ET.SubElement(comment, "Author").text = AUTHOR
        ET.SubElement(comment, "Comment").text = "管底标高已复核，待结构确认。" if revised else "请核查管底标高。"
        ET.SubElement(comment, "Viewpoint", Guid=VIEW)
        if revised:
            ET.SubElement(comment, "ModifiedDate").text = "2026-11-04T10:00:00Z"
            ET.SubElement(comment, "ModifiedAuthor").text = "lin@example.org"
        views = ET.SubElement(topic, "Viewpoints")
        view = ET.SubElement(views, "ViewPoint", Guid=VIEW)
        ET.SubElement(view, "Viewpoint").text = "shaft.bcfv"
        if revised:
            other = ET.SubElement(views, "ViewPoint", Guid=DETAIL)
            ET.SubElement(other, "Viewpoint").text = "detail.bcfv"
    return xml(root)


def camera(height):
    root = ET.Element("VisualizationInfo", Guid=VIEW)
    camera_node = ET.SubElement(root, "OrthogonalCamera")
    for tag, xyz in (("CameraViewPoint", (0, 0, height)), ("CameraDirection", (0, 0, -1)),
                     ("CameraUpVector", (0, 1, 0))):
        vector = ET.SubElement(camera_node, tag)
        for axis, coordinate in zip("XYZ", xyz):
            ET.SubElement(vector, axis).text = str(coordinate)
    ET.SubElement(camera_node, "ViewToWorldScale").text = "4"
    ET.SubElement(camera_node, "AspectRatio").text = "1.5"
    return xml(root)


def fixture(revised):
    extensions = ET.Element("Extensions")
    for group, tag, values in (("TopicTypes", "TopicType", ["碰撞"]),
                               ("TopicStatuses", "TopicStatus", ["待协调", "待复核"]),
                               ("Users", "User", [AUTHOR, "lin@example.org", "xu@example.org"])):
        parent = ET.SubElement(extensions, group)
        for value in values:
            ET.SubElement(parent, tag).text = value
    entries = {"bcf.version": xml(ET.Element("Version", VersionId="3.0")),
               "extensions.xml": xml(extensions)}
    if revised:
        entries[f"{C}/markup.bcf"] = markup(C, "竖井碰撞", "xu@example.org")
        entries[f"{A}/markup.bcf"] = markup(A, "三层竖井管底净高", "xu@example.org", "待复核", revised=True)
    else:
        entries[f"{A}/markup.bcf"] = markup(A, "竖井碰撞", "lin@example.org")
        entries[f"{B}/markup.bcf"] = markup(B, "竖井碰撞", "lin@example.org")
    entries[f"{A}/shaft.bcfv"] = camera(8 if revised else 5)
    return entries


def write_zip(path, entries):
    # Fixed timestamps make reruns byte-reproducible with the same Python/zlib.
    with ZipFile(path, "w") as archive:
        for name, data in entries.items():
            archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)


def main():
    parser = argparse.ArgumentParser(description="生成两轮合成示例，含一个刻意省略的视点文件")
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    for revised, name in ((False, "round-1.bcf"), (True, "round-2.bcf")):
        path = args.directory / name
        if path.exists():
            parser.error(f"fixture already exists: {path}")
    for revised, name in ((False, "round-1.bcf"), (True, "round-2.bcf")):
        write_zip(args.directory / name, fixture(revised))


if __name__ == "__main__":
    main()

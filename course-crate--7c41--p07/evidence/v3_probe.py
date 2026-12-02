"""Compare dependency diagnosis on shared and branching graphs across CLI revisions."""
import io
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from course_crate import inspect
from samples.make_demo import SAMPLES, pack


def branching():
    """Two activities reach one missing resource via a long branch and a direct edge."""
    manifest = """<manifest identifier="batch"><organizations default="org"><organization identifier="org">
      <item identifier="one" identifierref="A"/><item identifier="two" identifierref="A"/>
      </organization></organizations><resources><resource identifier="A" href="start.html">
      <dependency identifierref="B"/><dependency identifierref="M"/></resource>
      <resource identifier="B"><dependency identifierref="C"/></resource>
      <resource identifier="C"><dependency identifierref="M"/></resource>
      <resource identifier="M"><file href="missing.css"/></resource></resources></manifest>"""
    b = io.BytesIO()
    pack(b, {"imsmanifest.xml": manifest, "start.html": "Start"})
    b.seek(0)
    return b


def describe(name, report):
    blocked = [a for a in report["activities"] if a["status"] == "blocked"]
    with_path = [a for a in blocked if a.get("blocked_by")]
    print(f"{name}: {len(blocked)} blocked activities, {len(with_path)} with explicit error paths")
    for a in with_path:
        why = a["blocked_by"]
        diagnostic = report["diagnostics"][why["diagnostic_index"]]
        print(f"  {a['organization']}/{a['item']}: {' -> '.join(why['resource_path'])} | {diagnostic['where']} | {diagnostic['message']}")


def deep_chain():
    nodes, activities = 1200, 80
    members = [f'<item identifier="a{i}" identifierref="r0"/>' for i in range(activities)]
    orgs = '<organization identifier="org{}">{}</organization>'
    organizations = orgs.format(1, "".join(members[:40])) + orgs.format(2, "".join(members[40:]))
    resources = []
    for i in range(nodes):
        launch = ' href="start.html"' if i == 0 else ""
        child = f'<dependency identifierref="r{i + 1}"/>' if i < nodes - 1 else '<file href="lost.css"/>'
        resources.append(f'<resource identifier="r{i}"{launch}>{child}</resource>')
    manifest = (f'<manifest identifier="deep"><organizations default="org1">{organizations}</organizations>'
                f'<resources>{"".join(resources)}</resources></manifest>')
    with io.BytesIO() as stream:
        pack(stream, {"imsmanifest.xml": manifest, "start.html": "start"})
        stream.seek(0)
        report = inspect(stream)
    expected = [f"r{i}" for i in range(nodes)]
    assert len(report["activities"]) == activities
    for activity in report["activities"]:
        assert activity["blocked_by"]["resource_path"] == expected
    assert len(report["resources"]["r1199"]["referrers"]) == activities
    assert [d["code"] for d in report["diagnostics"]] == ["missing_file"]
    print(f"deep-chain: {nodes} resources, {activities} activities, {nodes * activities} references, "
          f"{activities} verified {nodes - 1}-edge shortest error paths, 1 distinct diagnostic")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--deep", action="store_true", help="also exercise 1,200 resources and 80 activities")
    args = parser.parse_args()
    describe("museum-missing", inspect(SAMPLES / "museum-missing.zip"))
    describe("branching", inspect(branching()))
    if args.deep:
        deep_chain()

"""Remove machine-specific JVM properties and logs from a Surefire test report."""
from pathlib import Path
import sys
from xml.etree import ElementTree as ET


def archive(src, dest):
    report = ET.parse(src)
    root = report.getroot()
    cases = root.findall("testcase")
    if {c.get("name") for c in cases} != {"recovers", "exhausts", "stable"}:
        raise ValueError("expected all three ContractTest cases in the generated XML")
    for parent in root.iter():
        for child in list(parent):
            if child.tag in {"properties", "system-out", "system-err"}:
                parent.remove(child)
    report.write(dest, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    archive(Path(sys.argv[1]), Path(sys.argv[2]))

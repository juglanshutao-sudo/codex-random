"""Verify the vendored upstream bytes and exercise P14's empty-segment case."""
import hashlib
import io
import sys
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from course_crate import inspect
from samples.make_demo import SAMPLES, pack


def git_blob(data):
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()


def run():
    xml = (SAMPLES / "adapt-1.2-imsmanifest.xml").read_bytes()
    expected = "a8f90695c353c0f5a6a2a24a33975055f98190d8"
    with ZipFile(SAMPLES / "adapt-control.zip") as archive:
        assert archive.read("imsmanifest.xml") == xml
        html = archive.read("index_lms.html")
    assert git_blob(xml) == expected
    activity, = inspect(SAMPLES / "adapt-control.zip")["activities"]
    assert (activity["launch"], activity["status"]) == ("index_lms.html", "ready")
    print(f"Adapt template {expected} | {activity['launch']} | {activity['status']}")

    for name, expected, code in (
        ("validscorm", "5d00afb071036948acdb2d61dbcceeb37b203eb9", "invalid_xml"),
        ("badscorm", "b2c52b60439d1d134365017a0b8f62d01e8fa0c4", "misplaced_manifest"),
        ("invalid", "f7fc62c0819e73255d855615da6e0c98ede91aa2", "missing_manifest"),
    ):
        path = SAMPLES / f"moodle-{name}.zip"
        assert git_blob(path.read_bytes()) == expected
        assert [d["code"] for d in inspect(path)["diagnostics"]] == [code]
        print(f"{path.name} {expected} | {code}")

    for href, status in ((b"course/index_lms.html", "ready"), (b"course//index_lms.html", "blocked")):
        with io.BytesIO() as stream:
            pack(stream, {"imsmanifest.xml": xml.replace(b"index_lms.html", href),
                          "course/index_lms.html": html})
            stream.seek(0)
            report = inspect(stream)
        activity, = report["activities"]
        assert activity["status"] == status
        codes = {d["code"] for d in report["diagnostics"]}
        assert codes == ({"invalid_path"} if status == "blocked" else set())
        print(f"Adapt href {href.decode()} | {status} | {', '.join(sorted(codes)) or 'no errors'}")


if __name__ == "__main__":
    run()

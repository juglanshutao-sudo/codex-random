"""Check a locally supplied original BWF MetaEdit issue 107 attachment."""
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import zipfile

CLI = Path(__file__).resolve().parents[1] / "runfold.py"
INPUTS = {
    "AdobeMac": "38ee0fa478f34b2d42a2f65c280dc5752909249e6f8c8686ed0b9ac015c798f2",
    "DSPQuattroMarkerLoopRegion": "c3870d56abb1f736a9fc0c4335d7bd2f8bc64c484d53ff52c3f7ee2e6eb2a48c",
    "FissionCues": "be9b01abf6b16968b3209e248d200175e9e2acfb501e36321077ebab1ca9ada8",
    "SoundtrackProMarkers": "5d993109acba280d3962de6cb65a3eec38720fd160746ddfae32807911024aee",
}


def run(*args):
    return json.loads(subprocess.check_output([sys.executable, CLI, *args]))


def top_chunk(data, wanted):
    offset = 12
    while offset + 8 <= len(data):
        tag, size = struct.unpack_from("<4sI", data, offset)
        end = offset + 8 + size + size % 2
        if tag == wanted:
            return data[offset:end]
        offset = end
    raise ValueError(f"missing {wanted!r}")


def check(archive):
    report = []
    with zipfile.ZipFile(archive) as z, tempfile.TemporaryDirectory() as d:
        root = Path(d)
        for item in z.infolist():
            name = Path(item.filename)
            if not item.filename.startswith("FADGIMarkerFiles/") or name.suffix != ".wav":
                continue
            key = name.parent.name
            if key not in INPUTS or item.file_size > (1 << 20):
                raise ValueError(f"unexpected corpus member {name}")
            data = z.read(item)
            source_sha = hashlib.sha256(data).hexdigest()
            if source_sha != INPUTS[key]:
                raise ValueError(f"unexpected source hash for {key}")
            src, sheet = root / (key + ".wav"), root / (key + ".json")
            same, edited = root / (key + "-same.wav"), root / (key + "-edit.wav")
            src.write_bytes(data)
            run("export", src, "-o", sheet)
            rows = json.loads(sheet.read_bytes())
            run("apply", src, sheet, same)
            if same.read_bytes() != data:
                raise ValueError(f"round trip changed {key}")
            entry = {"producer": key, "source_sha256": source_sha, "no_op_byte_identical": True,
                     "standard_cues": len(rows["cues"])}
            if rows["cues"]:
                rows["cues"][0]["label"] = "Archive review"
                if key == "DSPQuattroMarkerLoopRegion":
                    sampler = top_chunk(data, b"smpl")
                    loop_count = struct.unpack_from("<I", sampler, 8 + 28)[0]
                    if loop_count:
                        raise ValueError("unexpected nonzero loop count")
                    entry["declared_sampler_loops"] = loop_count
                    rows["cues"][0]["frame"] += 1
                sheet.write_text(json.dumps(rows), encoding="utf-8")
                entry["edit_receipt"] = run("apply", src, sheet, edited)
                receipt = root / (key + "-receipt.json")
                receipt.write_text(json.dumps(entry["edit_receipt"]), encoding="utf-8")
                entry["handoff"] = run("verify", edited, receipt, "--source", src)
                del entry["edit_receipt"]["output"]
                if key == "DSPQuattroMarkerLoopRegion":
                    if top_chunk(edited.read_bytes(), b"smpl") != sampler:
                        raise ValueError("sampler bytes changed")
                    entry["sampler_chunk_byte_identical"] = True
                if run("export", edited)["cues"] != rows["cues"]:
                    raise ValueError(f"saved labels differed for {key}")
                chapter = json.loads(subprocess.check_output([
                    "ffprobe", "-v", "error", "-show_entries", "chapter=id,start:chapter_tags=title",
                    "-of", "json", edited]))["chapters"][0]
                if (chapter.get("tags", {}).get("title") != "Archive review"
                        or chapter["start"] != rows["cues"][0]["frame"]):
                    raise ValueError(f"FFmpeg did not see label for {key}")
                entry["ffprobe_first_chapter"] = chapter
            report.append(entry)
    if {r["producer"] for r in report} != set(INPUTS):
        raise ValueError("incomplete sample corpus")
    return report


if __name__ == "__main__":
    print(json.dumps(check(sys.argv[1]), indent=2))

"""Exercise the public CLI against checked-in independently encoded SMF files."""
import csv
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from timebase import RATES, ClockError


def cli(*args, bad=None):
    p = subprocess.run([sys.executable, "-B", str(ROOT / "conductor.py"), *map(str, args)],
                       capture_output=True, text=True)
    if bad is None:
        assert p.returncode == 0, (args, p.stderr)
    else:
        assert p.returncode != 0 and bad in p.stderr and "Traceback" not in p.stderr, (args, p.stderr)
    return p.stdout


def smf(tracks, division=480, kind=1):
    return (b"MThd" + struct.pack(">IHHH", 6, kind, len(tracks), division)
            + b"".join(b"MTrk" + struct.pack(">I", len(t)) + t for t in tracks))


def test_samples(tmp):
    for stem, base, origin in [("shutter-alley", "shutter", "00:59:58;18"),
                               ("hapax-demo", "hapax", "00:00:00;00")]:
        path = ROOT / "examples" / (stem + ".mid")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        output = tmp / (base + ".json")
        args = ["export", path, "--start", origin]
        cli(*args, "--format", "json", "--out", output)
        assert json.loads(output.read_text()) == json.loads((ROOT/"evidence"/(base+"-sheet.json")).read_text())
        cli("audit", path, output)
        cli(*args, "--out", path, bad="File exists")
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
        data = json.loads(output.read_text())
        rows = data["rows"]
        outcsv = tmp / (base + ".csv")
        cli(*args, "--out", outcsv)
        with outcsv.open(newline="") as f:
            copied = list(csv.DictReader(f))
        assert len(copied) == len(rows)
        for row, csvrow in zip(rows, copied):
            assert all(str(value) == csvrow[k] for k, value in row.items())
        reference = (ROOT / "evidence" / (base+"-midicsv.txt")).read_text().splitlines()
        coded = {"Marker_t": "marker", "Cue_point_t": "cue"}
        ref_rows = [(int(t), int(k), coded[typ], label)
                    for t, k, typ, *rest in csv.reader(reference, skipinitialspace=True)
                    if typ in coded for label in rest]
        assert [(r["track"],r["tick"],r["kind"],r["text"]) for r in rows] == sorted(ref_rows, key=lambda r:(r[1],r[0]))
        for row in rows:
            tick = row["tick"]
            expected_sec = (Fraction(tick * 545455, 480000000) if base == "hapax" else
                            (Fraction(min(tick,960),960) + Fraction(max(0,min(tick,2880)-960)*5,3840)
                             + Fraction(max(tick-2880,0),1200)))
            assert Fraction(row["seconds"]) == expected_sec
            located = json.loads(cli("locate", path, row["timecode"], "--start", origin))
            a, b = located["file_ticks_in_frame"]
            assert a <= tick <= b
            assert any(c["track"] == row["track"] and c["event"] == row["event"] for c in located["cues"])
        rows[0]["tick"] += 1
        output.write_text(json.dumps(data))
        cli("audit", path, output, bad="differs")
        print(f"{stem}: {len(rows)} MIDICSV markers, exact durations, CSV reopen, JSON audit/tamper and reverse lookup OK")


def test_binary(tmp):
    path = tmp / "edge.mid"
    end = bytes.fromhex("00 ff2f00")
    mark = bytes.fromhex("ff060158")
    tempo = bytes.fromhex("00 ff5103 0f4240")
    invalid = [
        (smf([end],kind=2), "Type 0"),
        (smf([end],division=0), "zero PPQN"),
        (smf([end],division=0xe100), "SMPTE division"),
        (smf([bytes.fromhex("00 ff5405 0000000000")+end]), "Offset"),
        (smf([end,tempo+end]), "outside conductor"),
        (smf([bytes.fromhex("00 ff5103 000000")+end]), "positive"),
        (smf([bytes.fromhex("00 903c50 00 ff0100 00 3c00")+end]), "running status"),
        (smf([bytes.fromhex("00 903c50 00 f701f7 00 3c00")+end]), "running status"),
        (smf([bytes.fromhex("8181818100")+end]), "VLQ"),
        (smf([bytes.fromhex("00 903c80")+end]), "channel data"),
        (smf([bytes.fromhex("00 f000")]), "missing End"),
        (smf([end+b"a"]), "empty and final"),
        (smf([end])[:-1], "truncated"),
        (smf([bytes.fromhex("00 f704 2324")]), "truncated"),
    ]
    for content, reason in invalid:
        path.write_bytes(content)
        cli("export", path, bad=reason)
    # Unknown chunks + unknown long meta and F0/F7 bodies can contain arbitrary status-looking bytes.
    body = b"\x00\xff\x70\x81\x01" + b"\xff"*129 + b"\x00\xf0\x03\x7d\x01\x02"
    body += b"\x03\xf7\x02\x03\xf7" + bytes.fromhex("00 c0 01 00 02 00 d0 01 00 04")
    body += bytes.fromhex("00 903c50 00 3e50 00 e00040 00 0140")
    path.write_bytes(smf([body+b"\x00"+mark+end],kind=0)+b"Xtra\x00\x00\x00\x03abc")
    data=json.loads(cli("export",path,"--format","json"))
    assert data["rows"][0]["tick"] == 3 and data["rows"][0]["seconds"] == "1/320"
    for code, fps in [(-24,24),(-25,25),(-29,Fraction(30000,1001)),(-30,30)]:
        path.write_bytes(smf([tempo+b"\x64"+mark+end], division=(code%256)*256+10))
        data=json.loads(cli("export",path,"--format","json"))
        assert Fraction(data["rows"][0]["seconds"]) == Fraction(10)/fps
    path.write_bytes(smf([bytes.fromhex("00 ff0601e9")+end],kind=0))
    cli("export",path,bad="encoding")
    data=json.loads(cli("export",path,"--encoding","latin-1","--format","json"))
    assert data["rows"][0]["text"] == "é" and data["rows"][0]["text_hex"] == "e9"
    path.write_bytes(smf([b"\x01"+mark+end],kind=0,division=1))
    cli("export",path,"--start","23:59:59;29",bad="24-hour")
    cli("export",path,"--start","00:01:00;01",bad="nonexistent")
    cli("export",path,"--start","00:10:00:00",bad="expected")
    assert json.loads(cli("locate",path,"00:00:00;01"))["file_ticks_in_frame"] == []
    assert json.loads(cli("locate",path,"01:00:00;00"))["file_ticks_in_frame"] == []
    empty=json.loads(cli("locate",path,"00:00:00;00"))
    assert empty["file_ticks_in_frame"] == [0,0]
    for key, rate in RATES.items():
        for n in [0,1,rate.nominal,rate.day//2,rate.day-1]:
            assert rate.frame(rate.address(n)) == n
        try:
            rate.address(rate.day)
        except ClockError:
            pass
        else:
            raise AssertionError(key)
    print(f"{len(invalid)} malformed-file cases rejected; 4 SMPTE input divisions and {len(RATES)} target rates checked")
    print("empty tick windows, frame overflow, legacy text, duration VLQ, long meta, running status and SysEx OK")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        test_samples(Path(d))
        test_binary(Path(d))

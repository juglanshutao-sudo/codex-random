"""Independent reopen of reel chapters, collision audit and edit selection boundaries."""
import json
from fractions import Fraction
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from verify import ROOT, cli, smf


def probe(args):
    command = ["ffprobe", "-v", "error", "-show_chapters", "-of", "json", *args]
    return json.loads(subprocess.check_output(command))["chapters"]


def times(chapters):
    return [(Fraction(ch["start"]) * Fraction(ch["time_base"]),
             Fraction(ch["end"]) * Fraction(ch["time_base"]), ch["tags"]["title"]) for ch in chapters]


def main(tmp):
    midi = ROOT / "examples/shutter-alley.mid"
    fixture = ROOT / "evidence/shutter-sheet.json"
    original = fixture.read_text()
    copies = [("schema", '"conductor-clock/1"'), ("tick","960"),
                                   ("sha256",json.dumps(json.loads(original)["source"]["sha256"])),
                                   ("text",'"Latch opens"')]
    duplicate = tmp/"duplicate.json"
    for key, val in copies:
        field = f'"{key}": {val}'
        assert field in original
        duplicate.write_text(original.replace(field, f'"{key}": 9999999, '+field, 1))
        cli("audit", midi, duplicate, bad="duplicate JSON field")
    duplicate.write_text(original.replace('"tick": 960','"tick": NaN',1))
    cli("audit", midi, duplicate, bad="invalid JSON numeric constant")
    print("JSON audit rejects contradictory top-level, source, tempo, row fields and non-JSON constants")
    origin = ["--start", "00:59:58;18"]
    selection = json.loads(cli("locate", midi, "00:59:59;17", *origin, "--until", "01:00:02;03"))
    assert selection["file_ticks_in_range"] == [929, 2884] and selection["frame_count"] == 76
    assert [r["tick"] for r in selection["cues"]] == [960,1268,1269,2880,2880,2880]
    same = json.loads(cli("locate", midi, "00:59:59;29", *origin, "--until", "01:00:00;00"))
    assert [row["text"] for row in same["cues"]] == ["Key turns"]
    cli("locate",midi,"01:00:00;00",*origin,"--until","00:59:59;29",bad="OUT address")
    print("IN/OUT spans two tempo changes and the hour; exclusive OUT removes the adjacent latch cue")
    text = cli("export",midi,*origin,"--format","ffmetadata")
    assert text == (ROOT/"examples/shutter-cues.ffmeta").read_text()
    if not shutil.which("ffprobe") or not shutil.which("ffmpeg"):
        print("FFmpeg/ffprobe unavailable; skipped Matroska re-open")
        return
    out = tmp/"rebuilt.mkv"
    meta = tmp/"chapters.ffmeta"
    meta.write_text(text)
    # Remux existing H.264 video with newly exported chapters, without transcoding.
    subprocess.run(["ffmpeg","-v","error","-i",ROOT/"examples/shutter-reel.mkv",
                    "-f","ffmetadata","-i",meta,"-map","0:v","-map_chapters","1","-c","copy",out],check=True)
    chapters = times(probe([out]))
    expected = [(0,"Picture in [T1] | Gate closes [T2]"),(29,"Boots, close [T2]"),(41,"Key turns [T2]"),
                (42,"Latch opens [T2]"),(104,"Hand off [T1] | Breath [T2] | Tail starts [T3]"),(224,"Door shuts [T2]")]
    assert len(chapters) == len(expected)
    for (start,end,title),(frame,want) in zip(chapters,expected):
        assert abs(start-Fraction(frame*1001,30000)) <= Fraction(1,10**9)
        assert abs(end-Fraction((frame+1)*1001,30000)) <= Fraction(1,10**9)
        assert title == want
    assert chapters == times(probe([ROOT/"examples/shutter-reel.mkv"]))
    # Probe the metadata demuxer directly for delimiters and multi-line cue names.
    label = "Back \\ = #;\n二号灯\\"
    binary = label.encode()
    sample = tmp/"reserved.mid"
    sample.write_bytes(smf([b"\x00\xff\x06"+bytes([len(binary)])+binary+b"\x00\xff\x2f\x00"],kind=0))
    meta.write_text(cli("export",sample,"--format","ffmetadata"))
    assert times(probe(["-f","ffmetadata",meta]))[0][2] == label+" [T1]"
    print("Matroska remux/reopen: 9 MIDI cues → 6 single-frame chapters, titles and positions within 1 ns")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        main(Path(d))

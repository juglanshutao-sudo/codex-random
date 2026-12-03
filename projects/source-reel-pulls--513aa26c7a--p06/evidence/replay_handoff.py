"""Cross-desk replay using two synthetic 16×16 gray8 picture reels."""
import csv
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
FRAME_SIZE = 16 * 16
# Authored independently of the exported CSV. Use absolute 25-fps source
# and record frame indices as an editor would mark them on the source slate.
CUTS = [(90000, "CAM_A", 10, 20), (90010, "CAM_B", 10, 20),
        (90020, "CAM_A", 17, 25), (90028, "CAM_A", 40, 44),
        (108750, "CAM_A", 10, 20)]


def picture(reel, frame):
    roll = 37 if reel == "CAM_A" else 101
    return bytes((roll + frame + i * 13) % 256 for i in range(FRAME_SIZE))


def records(file):
    with file.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def cli(script, *args, expected):
    result = subprocess.run([sys.executable, "-B", str(ROOT/script), *args], capture_output=True, text=True)
    print(script, "exit", result.returncode, (result.stdout or result.stderr).strip())
    assert result.returncode == expected


def time_index(label):
    h, m, s, f = [int(x) for x in label.split(":")]
    return ((h*60+m)*60+s)*25+f


def main():
    with TemporaryDirectory() as temp:
        source = Path(temp) / "edit_assistant"
        source.mkdir()
        report = source / "report"
        cli("pull.py", ROOT/"samples/cut.edl", ROOT/"samples/reels.csv", "--rate", "25",
            "--before", "5", "--after", "4", "--out", report, expected=0)
        bounds = {"CAM_A": (8, 45), "CAM_B": (0, 40)}
        for reel, (start, end) in bounds.items():
            (source/reel).write_bytes(b"".join(picture(reel, f) for f in range(start, end)))
        media = source / "extracted"
        media.mkdir()
        for row in records(report / "pulls.csv"):
            reel = row["reel"]
            origin = bounds[reel][0]
            with (source / reel).open("rb") as stream:
                stream.seek((int(row["in_frame"]) - origin) * FRAME_SIZE)
                frames = stream.read(int(row["frames"]) * FRAME_SIZE)
            (media / row["pull_id"]).write_bytes(frames)

        receiver = Path(temp) / "online_assistant"
        shutil.copytree(report, receiver / "report")
        shutil.copytree(media, receiver / "media")
        shutil.rmtree(source)
        cli("handoff.py", receiver/"report", expected=0)
        expected = {record+i: picture(reel, a+i)
                    for record, reel, a, b in CUTS for i in range(b-a)}
        timeline = {}
        for row in records(receiver / "report/recut.csv"):
            record = time_index(row["covered_rec_in_tc"])
            data = (receiver/"media"/row["pull_id"]).read_bytes()
            for i, f in enumerate(range(int(row["offset_in"]), int(row["offset_out"]))):
                assert record+i not in timeline
                timeline[record+i] = data[f*FRAME_SIZE:(f+1)*FRAME_SIZE]
        assert timeline == expected
        picture_hash = hashlib.sha256(b"".join(timeline[n] for n in sorted(timeline))).hexdigest()
        print(f"reconstructed {len(timeline)} placed frames; 5 cuts; sha256={picture_hash}")
        with (receiver/"report/recut.csv").open("ab") as stream:
            stream.write(b"\n")
        cli("handoff.py", receiver/"report", expected=2)


if __name__ == "__main__":
    main()

"""Probe the precision FFmpeg actually preserves when muxing Matroska."""
import json
import subprocess
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    meta, media = (Path(tmp) / name for name in ("test.ffmeta", "probe.mka"))
    meta.write_text(";FFMETADATA1\n[CHAPTER]\nTIMEBASE=1/24000\nSTART=0\nEND=83171\ntitle=Dock \\#1\\; x\\=y\\\\z\n")
    subprocess.run(["ffmpeg","-v","error","-i",root/"examples/four-cues.wav","-f","ffmetadata","-i",meta,"-map","0:a","-map_chapters","1","-c:a","copy",media],check=True)
    doc = json.loads(subprocess.check_output(["ffprobe","-v","error","-show_chapters","-of","json",media]))
    print(json.dumps(doc, ensure_ascii=False, indent=2))
    row = doc["chapters"][0]
    assert row["tags"]["title"] == r"Dock #1; x=y\z"
    assert row["time_base"] == "1/1000000000" and row["end"] == 3465458333

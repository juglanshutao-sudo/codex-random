"""Audit a wholly renamed take, reload it after moving, detect altered contents."""
from pathlib import Path
import tempfile
import wave
import json
from demo import run

with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    library = base / "Library"
    library.mkdir()
    target = "01. Night rehearsal.wav"
    with wave.open(str(library / target), "wb") as media:
        media.setparams((1, 2, 8000, 0, "NONE", ""))
        media.writeframes(b"\x01\x00" * 8000)
    old = base / "old.m3u"
    old.write_text("#EXTM3U\nD:/old/tape-a.wav\nhttps://example.org/live\nD:/old/tape-a.wav\n", encoding="utf8")
    scan, first, final = [base / (name + ".json") for name in ("scan", "first", "final")]
    run("scan", old, library, scan)
    run("map", scan, 2, library, "../old.m3u", first, "--note", "escape", failure=True)
    assert not first.exists()
    run("map", scan, 2, library, target, first, "--note", "已核对换名清单 A1")
    run("export", first, library, library / "mix.m3u8", failure=True)
    run("map", first, 4, library, target, final, "--note", "同一录音再次出现")
    assert "mappings" not in json.loads(scan.read_text())
    run("show", final)
    moved = library.rename(base / "Moved")
    playlist = moved / "mix.m3u8"
    run("export", final, moved, playlist)
    assert playlist.read_text().splitlines() == ["#EXTM3U", "./" + target, "https://example.org/live", "./" + target]
    run("verify", playlist, moved)
    with wave.open(str(moved / target)) as media:
        assert len(media.readframes(8000)) == 16000
    run("export", final, moved, playlist, failure=True)
    (moved / target).write_bytes(b"another recording")
    run("export", final, moved, moved / "altered.m3u8", failure=True)
    assert not (moved / "altered.m3u8").exists()
    http = base / "radio.m3u8"
    http.write_text("https://example.org/radio\n")
    run("scan", http, moved, base / "radio.json")
    run("verify", http, moved)
    print("PASS: explicit rename decisions, unchanged earlier plan, relocation, digest and order")

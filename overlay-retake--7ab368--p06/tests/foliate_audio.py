"""Waveform oracle for the pinned Harbour fixtures; captures must be native sink recordings."""

import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import posixpath
import subprocess
import tempfile
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import numpy as np
from scipy.signal import correlate

ROOT = Path(__file__).resolve().parents[1]
RATE = 16000
LOCK = {
    "examples/narrated.epub": "8da4b8daaf299c5acd17cc60ceed0ccaca2659616cd281b24110fadd16061e8a",
    "examples/revised.epub": "1d842e0ee0eec4a45336d121b1e20ba2373047260d21c4b210cbe6ff8f67d6ec",
    "examples/editor/decisions.json": "ff4b92c1e67bdc65da16688b7ae5d03a544cb448b7fa40dbeee8ba5fccd8e287",
    "examples/editor/pickups.mp3": "08521f9295112d7597d8f6cc7bbbaafe4d553bd7a06cdf9e0c923e84d322490f",
    "evidence/v1-demo/draft.epub": "3257c045d59915fafd67734667e8450ddd3d81a12faa161aa0fb6722328172dc",
    "evidence/v3-demo/draft.epub": "d152917a75cf13074bb905857f23ecca717b1b99b4d3cfa926ca153b1e330764",
}
# Milliseconds in the three independently stored fixture masters.
PARTIAL = [
    ("heading", 1, 0, 905),
    ("retake-segment-2", 1, 905, 2445),
    ("bell2", 1, 4825, 5980),
    ("fog", 1, 8120, 9785),
    ("end", 1, 11625, 12675),
    ("heading", 2, 0, 1125),
    ("signal", 2, 1125, 2225),
    ("done", 2, 2225, 3230),
]
FULL = PARTIAL[:2] + [
    ("scale", 3, 0, 1990),
    PARTIAL[2],
    ("repeat-b", 1, 7050, 8120),
    ("repeat-a", 1, 5980, 7050),
    PARTIAL[3],
    ("turn1", 3, 1990, 2975),
    ("turn2", 3, 2975, 4220),
    *PARTIAL[4:7],
    ("new", 3, 4220, 5465),
    PARTIAL[7],
]
GAPS = [(2445, 4825), (5980, 8120), (9785, 11625)]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def decode(path):
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-i",
            str(path),
            "-map",
            "0:a:0",
            "-ar",
            str(RATE),
            "-ac",
            "1",
            "-f",
            "s16le",
            "-",
        ]
    )
    return np.frombuffer(raw, dtype="<i2").astype(float)


def best(hay, needle, earliest=None):
    if len(hay) < len(needle):
        return 0.0, None
    n = len(needle)
    ref = needle - needle.mean()
    sums = np.r_[0.0, np.cumsum(hay)]
    squares = np.r_[0.0, np.cumsum(hay * hay)]
    energy = np.maximum(0.0, squares[n:] - squares[:-n] - (sums[n:] - sums[:-n]) ** 2 / n)
    dots = correlate(hay, ref, mode="valid", method="fft")
    norm = np.sqrt(energy * np.dot(ref, ref))
    scores = np.divide(dots, norm, out=np.zeros_like(dots), where=norm > 1.0)
    where = int(np.argmax(scores))
    if earliest is not None:
        matches = np.flatnonzero(scores >= earliest)
        if len(matches):
            first = int(matches[0])
            where = first + int(np.argmax(scores[first : first + RATE // 10]))
    return round(float(scores[where]), 5), where


def seconds(s):
    if ":" in s:
        h, m, z = map(Decimal, s.split(":"))
        return h * 3600 + m * 60 + z
    return Decimal(s.removesuffix("s"))


def verify(path, edition, capture=None, red=False):
    for name, value in LOCK.items():
        assert sha((ROOT / name).read_bytes()) == value, name
    baseline_path = ROOT / (
        "evidence/v1-demo/draft.epub" if edition == "partial" else "evidence/v3-demo/draft.epub"
    )
    expected = PARTIAL if edition == "partial" else FULL
    with tempfile.TemporaryDirectory() as tmp, ZipFile(ROOT / "examples/narrated.epub") as orig, ZipFile(
        path
    ) as z, ZipFile(baseline_path) as base:
        tmp = Path(tmp)

        def unpack_pcm(data):
            f = tmp / "in.mp3"
            f.write_bytes(data)
            return decode(f)

        sources = {i: unpack_pcm(orig.read(f"EPUB/track{i}.mp3")) for i in (1, 2)}
        sources[3] = decode(ROOT / "examples/editor/pickups.mp3")
        container = "EPUB/book.opf"
        root = ET.fromstring(z.read(container))
        ids = {}
        for item in root.findall(".//{*}manifest/{*}item"):
            key = item.get("id")
            assert key not in ids
            p = posixpath.join("EPUB", item.get("href"))
            assert p == posixpath.normpath(p) and p.startswith("EPUB/")
            assert p in z.namelist()
            ids[key] = (item, p)
        assert z.testzip() is None and len(z.namelist()) == len(set(z.namelist()))
        assert z.infolist()[0].filename == "mimetype" and z.infolist()[0].compress_type == 0
        assert z.read("mimetype") == b"application/epub+zip"
        assert {p for _, p in ids.values()} | {container, "META-INF/container.xml", "mimetype"} == set(
            z.namelist()
        )
        assert len(ids) == len({p for _, p in ids.values()})
        nav_paths = [p for el, p in ids.values() if "nav" in el.get("properties", "").split()]
        assert nav_paths == ["EPUB/toc.xhtml"]
        links = ET.fromstring(z.read(nav_paths[0])).findall(".//{*}nav//{*}a")
        navigation = [(a.text, posixpath.join(posixpath.dirname(nav_paths[0]), a.get("href"))) for a in links]
        assert [label for label, _ in navigation] == ["Pier", "Cabin"]
        assert [p for _, p in navigation] == [
            ids[ref.get("idref")][1] for ref in root.findall(".//{*}spine/{*}itemref")
        ]
        assert [e.get("idref") for e in root.findall(".//{*}spine/{*}itemref")] == [
            e.get("idref") for e in ET.fromstring(base.read(container)).findall(".//{*}spine/{*}itemref")
        ]
        for p in base.namelist():
            if p.endswith(".xhtml"):
                assert z.read(p) == base.read(p), p
        if edition == "partial":
            for p in ["EPUB/retake-overlay1.smil", "EPUB/retake-audio1.mp3"]:
                assert z.read(p) == base.read(p), p
        durations = {
            m.get("refines", ""): seconds(m.text)
            for m in root.findall('.//{*}meta[@property="media:duration"]')
        }
        used, wave, checks, refs, timeline = set(), {}, [], [], []
        for ref in root.findall(".//{*}spine/{*}itemref"):
            item, chapter = ids[ref.get("idref")]
            oid = item.get("media-overlay")
            smil_item, smil = ids[oid]
            assert smil_item.get("media-type") == "application/smil+xml"
            total = Decimal(0)
            for par in ET.fromstring(z.read(smil)).findall(".//{*}par"):
                text = par.find("{*}text").get("src")
                audio = par.find("{*}audio")
                doc, anchor = text.split("#")
                assert posixpath.join("EPUB", doc) == chapter
                name = posixpath.join("EPUB", audio.get("src"))
                assert any(p == name and el.get("media-type") == "audio/mpeg" for el, p in ids.values())
                if name not in wave:
                    wave[name] = unpack_pcm(z.read(name))
                if name.startswith("EPUB/retake-clip"):
                    assert name not in used and audio.get("clipEnd") is None, "physical clips must play once to EOF"
                used.add(name)
                begin = seconds(audio.get("clipBegin", "0s"))
                if audio.get("clipEnd") is None:
                    assert name.startswith("EPUB/retake-clip") and begin == 0
                    end = Decimal(len(wave[name])) / RATE
                else:
                    end = seconds(audio.get("clipEnd"))
                assert 0 <= begin < end and end * RATE <= len(wave[name])
                total += end - begin
                key, i, a, b = expected[len(refs)]
                assert anchor == key
                ref_pcm = sources[i][a * 16 : b * 16]
                refs.append((key, ref_pcm))
                view = wave[name][int(begin * RATE) : int(end * RATE)]
                assert len(view) == len(ref_pcm)
                timeline.append(view)
                score = best(view, ref_pcm)[0]
                checks.append([key, score])
                assert score >= 0.985, (key, score)
            assert total == durations["#" + oid]
        assert len(checks) == len(expected) and sum(v for k, v in durations.items() if k) == durations[""]
        assert used == {p for el, p in ids.values() if el.get("media-type", "").startswith("audio/")}
        original_in_zip = any(sha(z.read(n)) == sha(orig.read("EPUB/track1.mp3")) for n in z.namelist())
        omit = GAPS if edition == "partial" else [GAPS[0], GAPS[2]]
        scan = [*wave.values(), np.concatenate(timeline)]
        gap_scores = [max(best(pcm, sources[1][a * 16 : b * 16])[0] for pcm in scan) for a, b in omit]
        result = dict(
            epub=sha(Path(path).read_bytes()),
            kind="decoded archive and native sink" if capture else "decoded archive",
            edition=edition,
            bytes=Path(path).stat().st_size,
            anchors=checks,
            durations={k: str(v) for k, v in durations.items()},
            original_ch1_asset_present=original_in_zip,
            withdrawn_ms=omit,
            withdrawn_peak_ncc=gap_scores,
            audio_members=sorted(used),
            navigation=navigation,
        )
        if capture:
            recorded = decode(capture)
            result["capture_sha256"] = sha(Path(capture).read_bytes())
            cursor = 0
            playback = []
            for key, clip in refs:
                # Core of each cue tolerates a reader clipping a short edge at a seek.
                margin = len(clip) // 5
                core = clip[margin : len(clip) - margin]
                score, offset = best(recorded[cursor:], core, earliest=0.75)
                playback.append(
                    [key, score, None if offset is None else round((cursor + offset) / RATE, 3)]
                )
                if offset is not None and score >= 0.75:
                    cursor += offset + len(core)
            result["native_sink_order"] = playback
            result["native_sink_gap_ncc"] = [
                best(recorded, sources[1][a * 16 : b * 16])[0] for a, b in omit
            ]
        print(json.dumps(result, indent=2), flush=True)
        if red:
            assert edition == "partial" and result["epub"] == LOCK["evidence/v1-demo/draft.epub"]
            assert original_in_zip and min(gap_scores) > 0.98
            if capture:
                assert all(r[1] >= 0.75 for r in playback) and min(result["native_sink_gap_ncc"]) > 0.75
            return
        assert not original_in_zip and max(gap_scores) < 0.70, "withdrawn old speech remains in archive"
        if capture:
            assert (
                all(r[1] >= 0.75 for r in playback) and max(result["native_sink_gap_ncc"]) < 0.70
            ), "native playback mismatch"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("edition", choices=("partial", "full"))
    parser.add_argument("epub", type=Path)
    parser.add_argument(
        "--capture", type=Path, help="actual native playback sink audio or multimedia capture"
    )
    parser.add_argument(
        "--expect-baseline-gaps",
        action="store_true",
        help="require all three old spans in the pinned red control",
    )
    args = parser.parse_args()
    verify(args.epub, args.edition, args.capture, args.expect_baseline_gaps)

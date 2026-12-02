"""Exercise editable archives and A/B rendering through the public CLI."""
import hashlib
import json
import math
from pathlib import Path
import shutil
import tempfile
from unittest.mock import patch

from scale_press import unpack_sources
from verify import EVIDENCE, EX, decode, run, strongest_peaks


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_edit(directory):
    archive = directory / "received.spress"
    shutil.copyfile(EVIDENCE / "river.spress", archive)
    original_hash = digest(archive)
    work = directory / "edition"
    run("unpack", archive, work)
    scale, score = work / "scale.scl", work / "piece.score"
    assert scale.read_bytes() == (EX / "river.scl").read_bytes()
    assert score.read_bytes() == (EX / "river.score").read_bytes()
    new = directory / "new.spress"
    run("pack", scale, score, new)
    assert digest(new) == original_hash
    old_wav = directory / "original.wav"
    run("render", new, old_wav)
    assert digest(old_wav) == digest(EVIDENCE / "river.wav")

    # Change only the opening note. An independent spectral scan and sample-by-sample
    # comparison check the sound of the edit as well as the unchanged remainder.
    score.write_bytes(score.read_bytes().replace(b"1 -1 0.56", b"1 1 0.56"))
    protected_score = score.read_bytes()
    run("unpack", archive, work, fail=True)
    assert score.read_bytes() == protected_score
    assert scale.read_bytes() == (EX / "river.scl").read_bytes()
    run("pack", scale, score, new)
    edited_hash = digest(new)
    assert edited_hash != original_hash
    score.write_bytes(b"invalid")
    run("pack", scale, score, new, fail=True)
    assert digest(new) == edited_hash and score.read_bytes() == b"invalid"
    shutil.rmtree(work)
    new_wav = directory / "edited.wav"
    assert "0\t1\t1\t200.0000" in run("inspect", new)
    run("render", new, new_wav)
    original, edited = decode(old_wav), decode(new_wav)
    end = round(32000 * 60 / 108)
    assert len(edited) == len(original) == 195556 and original[end:] == edited[end:]
    opening_hz = [strongest_peaks(data[900:end - 1600], 1)[0] for data in (original, edited)]
    assert all(abs(hz - expected) < 0.05 for hz, expected in zip(opening_hz, [120, 200]))
    assert digest(archive) == original_hash

    # Legacy SCL was stored as decoded text. Both source strings must keep CRLFs,
    # inline annotations and absence of final newline through an extraction cycle.
    latin_scale = directory / "source.scl"
    latin_scale.write_bytes(b"! r\r\nCaf\xe9\r\n2\r\n3/2  fifth\r\n2/1")
    latin_score = directory / "source.score"
    latin_score.write_bytes(b"# comment\r\n1/3 -1")
    custom = directory / "custom.spress"
    run("pack", latin_scale, latin_score, custom)
    run("unpack", custom, work)
    assert (work / "scale.scl").read_bytes() == latin_scale.read_bytes().decode('latin-1').encode('utf-8')
    assert (work / "piece.score").read_bytes() == latin_score.read_bytes()
    run("pack", work / "scale.scl", work / "piece.score", new)
    assert custom.read_bytes() == new.read_bytes()
    bad = directory / "bad.spress"
    bad.write_text(json.dumps({"format": "scale-press/1", "scl": "", "score": ""}))
    failed_work = directory / "invalid-edition"
    run("unpack", bad, failed_work, fail=True)
    assert not failed_work.exists()
    # Fail opening the second file after the first has reached the filesystem.
    original_open = Path.open
    def stop_at_score(path, *args, **kwargs):
        if path.name == "piece.score":
            assert (path.parent / "scale.scl").is_file()
            raise OSError("simulated second-file write failure")
        return original_open(path, *args, **kwargs)

    with patch.object(Path, "open", stop_at_score):
        try:
            unpack_sources("a", "b", failed_work)
        except OSError as error:
            assert "second-file" in str(error)
        else:
            raise AssertionError("expected injected write failure")
    assert not failed_work.exists()
    run("unpack", archive, archive, fail=True)
    assert digest(archive) == original_hash
    return dict(original_wav_sha256=digest(old_wav), edited_wav_sha256=digest(new_wav),
                opening_hz=[round(f, 6) for f in opening_hz], identical_suffix_frames=len(edited) - end,
                unedited_repack_byte_identical=True, latin1_crlf_text_roundtrip=True,
                existing_edition_preserved=True, invalid_edit_preserved_repacked_archive=True,
                injected_second_file_failure_rolled_back=True)


def verify_compare(directory):
    archive, tuning = directory / "comparison.spress", directory / "variant.scl"
    shutil.copyfile(EVIDENCE / "river.spress", archive)
    shutil.copyfile(EX / "river-variant.scl", tuning)
    source_hashes = digest(archive), digest(tuning)
    out = directory / "river-ab.wav"
    assert "3\t3/2\t1/2\t1\t200.0000" in run("inspect", archive, "--numbered")
    receipt = run("compare", archive, tuning, out, "--events", "3", "6")
    samples = decode(out)
    original = decode(EVIDENCE / "river.wav")
    first, end = 26667, 106667  # hand-calculated from score beats 3/2 and 6, 108 BPM
    frames = end - first
    second = frames + 16000
    assert len(samples) == frames * 2 + 16000
    assert samples[:frames] == original[first:end]
    assert not any(samples[frames:second])
    rests = (53333 - first, 71111 - first)
    for offset in (0, second):
        assert not any(samples[offset + rests[0]:offset + rests[1]])
    for line in ("200.0000\t202.5000", "270.0000\t252.0000", "120.0000\t120.0000"):
        assert line in receipt, receipt
    measured = []
    for offset, expected in [(0, [200, 270]), (second, [202.5, 252])]:
        for (lo, hi), target in zip([(0, 35556 - first), (35556 - first, 53333 - first)], expected):
            hz = strongest_peaks(samples[offset + lo + 500:offset + hi - 1500], 1)[0]
            assert abs(1200 * math.log2(hz / target)) < 0.1, (target, hz)
            measured.append(round(hz, 6))
    chord = strongest_peaks(samples[second + rests[1] + 800:-1600], 3)
    assert all(abs(1200 * math.log2(hz / target)) < 0.1
               for hz, target in zip(chord, [120, 202.5, 360], strict=True))
    identical = directory / "unison.wav"
    run("compare", archive, EX / "river.scl", identical)
    full = decode(identical)
    assert len(full) == 2 * len(original) + 16000
    assert full[:len(original)] == full[-len(original):] == original
    # A different number of steps may move unselected notes out of range. The excerpt
    # still compiles, with -1 mapped into the preceding period of the alternate SCL.
    other = directory / "one-step.scl"
    other.write_text("one-step\n1\n3/1\n")
    old_hash = digest(out)
    excerpt = directory / "one-note.wav"
    summary = run("compare", archive, other, excerpt, "--events", "1", "1")
    assert "120.0000\t60.0000\t-1200.000" in summary
    for args in [(archive, tuning, out, "--events", "6", "3"),
                 (archive, tuning, out, "--events", "1", "12"),
                 (archive, other, out), (archive, tuning, archive), (archive, tuning, tuning)]:
        run("compare", *args, fail=True)
    assert digest(out) == old_hash and (digest(archive), digest(tuning)) == source_hashes
    return dict(wav_sha256=old_hash, frames=len(samples), take_frames=frames,
                gap_silent_frames=16000, original_take_byte_identical=True,
                measured_original_hz=measured[:2], measured_alternate_hz=measured[2:],
                measured_alternate_chord_hz=[round(hz, 6) for hz in chord],
                identical_tuning_full_piece_matched=True, one_step_negative_degree_octave_shift=True,
                rejected_ranges_and_aliases=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        print(json.dumps({"V2": verify_edit(tmp), "V3": verify_compare(tmp)}, indent=2))

"""Rebuild the release, then falsify one onset to test the independent audit."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from compose import render
from verify import audit


def check():
    baseline = audit(Path("audio"))
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        folder = Path(directory)
        render(Path("score.json"), folder)
        assert audit(folder) == baseline
        score = folder / "events.csv"
        original = score.read_text()
        shifted = original.replace("20286,", "20366,", 1)
        assert shifted != original
        score.write_text(shifted)
        try:
            audit(folder)
        except AssertionError as caught:
            assert abs(caught.args[0] - 80) <= 4, caught
            return {"rerender_pcm_sha256":baseline["pcm_sha256"], "shifted_first_scored_frame":80,
                    "audit_rejected":True,"measured_error_frames":int(caught.args[0])}
        raise AssertionError("Shifted score accepted")


if __name__ == "__main__":
    result = check()
    print(json.dumps(result, indent=2))

"""Run against the SAA example cited in README; no network or parser dependencies."""
import hashlib
import io
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from findingaid import FindingAid, make_slip


def check(raw):
    sha = hashlib.sha256(raw).hexdigest()
    print("SHA-256", sha)
    assert sha == "da6812a04b07c60c851ed2a5ef765e229dd7bd3b69b98f6b194dcca0803255f4"
    aid = FindingAid(io.BytesIO(raw))
    strict = make_slip(aid, ["@0"])
    opted = make_slip(aid, ["@0"], trust_labels=True)
    print("Components (including archdesc):", len(aid.units), "| container declarations:", len(aid.containers))
    assert len(strict["issues"]) == 12 and all(i["code"] == "AMBIGUOUS_LABEL" for i in strict["issues"])
    print("Strict mode:", len(strict["issues"]), "ambiguous labels;", len(strict["pulls"]), "confirmed pulls")
    counts = [(p["indicator"], len(p["locations"])) for p in opted["pulls"]]
    assert opted["ready"] and counts == [("1", 4), ("2", 5), ("3", 3)]
    print("With confirmed series-scoped labels, box and provenance counts:", counts)


if __name__ == "__main__":
    check(Path(sys.argv[1]).read_bytes() if len(sys.argv) > 1 else sys.stdin.buffer.read())

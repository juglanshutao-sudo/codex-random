"""Measure a 25-line review budget on the chapter-held-out book passages."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from reed import Decoder, boundaries, read_model
from review import review_queue

model = Decoder(read_model(ROOT / "evidence/alice.model.json"))
gold = [line.split() for line in (ROOT / "data/heldout.txt").read_text().splitlines()]
with TemporaryDirectory() as d:
    inputs = Path(d) / "unspaced.txt"
    inputs.write_text("\n".join("".join(row) for row in gold) + "\n")
    result = review_queue(model, inputs, len(gold))
for label, rows in (("entropy first 25", result["queue"][:25]),
                    ("file first 25", sorted(result["queue"], key=lambda r:r["line"])[:25]),
                    ("all", result["queue"])):
    errors = focus_errors = focus_count = 0
    for row in rows:
        reference = gold[row["line"] - 1]
        errors += row["tokens"] != reference
        cut = row["focus"]
        if cut:
            focus_count += 1
            pos = cut["offset"]
            focus_errors += (pos in boundaries(reference)) != (pos in boundaries(row["tokens"]))
    print(f"{label}: {errors}/{len(rows)} lines need edits; {focus_errors}/{focus_count} highlighted cuts disagree with gold.")

"""Recreate and reload the initial model; print fixed document-held-out results."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from core import dump, evaluate, fit, read_documents

ROOT = Path(__file__).resolve().parent
if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        model_file = Path(folder) / "model.json"
        model_file.write_text(dump(fit(read_documents(ROOT / "data/train.jsonl"), profile="punctuation")), encoding="utf-8")
        model = json.loads(model_file.read_text(encoding="utf-8"))
        print(dump(evaluate(model, read_documents(ROOT / "data/holdout.jsonl"))), end="")

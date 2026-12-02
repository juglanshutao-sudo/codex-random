"""Evaluate by held-out phrase; every reference and every miss remains visible."""
import csv
import io
from pathlib import Path
from core import corpus, train
from decoder import decode


def evaluation(root):
    model = train(root / "data/train.tsv")
    out = io.StringIO()
    out_tsv = csv.writer(out, delimiter="\t", lineterminator="\n")
    out_tsv.writerow(["piece", "segment", "gold", "local", "sequence", "path_p", "review_flags"])
    for name, frames in corpus(root / "data/heldout.tsv"):
        if name in model["training_pieces"]:
            raise ValueError(f"训练与留出曲重合：{name}")
        predictions = decode(model, [v for _, v in frames])
        for idx, ((gold, _), r) in enumerate(zip(frames, predictions), 1):
            out_tsv.writerow([name, idx, gold, r["local_label"], r["model_label"],
                              f'{r["posterior"][r["model_label"]]:.4f}', ",".join(r["flags"])])
    return out.getvalue()


if __name__ == "__main__":
    print(evaluation(Path(__file__).resolve().parent), end="")

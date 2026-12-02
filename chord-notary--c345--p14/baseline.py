"""V0 independent classifier: same learned emissions and corpus as V1."""
from pathlib import Path
from core import corpus, local, train

if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    model = train(root / "data/train.tsv")
    print("piece\tsegment\tgold\tindependent")
    for piece, rows in corpus(root / "data/heldout.tsv"):
        for number, (gold, weights) in enumerate(rows, 1):
            print(piece, number, gold, local(model, weights), sep="\t")

"""V0 feasibility experiment. Predefined train prefix, dev only."""
from pathlib import Path
import json
from engine import train, read_corpus, evaluate

def run():
    root = Path(__file__).parent / "data"
    train_set = read_corpus(root / "en_atis-ud-train.conllu.gz")[:200]
    dev = read_corpus(root / "en_atis-ud-dev.conllu.gz")
    model = train(train_set, epochs=2, seed=17)
    return {"training": model["training"], "dev": evaluate(model, dev)}

if __name__ == "__main__":
    print(json.dumps(run(), indent=2))

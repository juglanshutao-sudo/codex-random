"""Core test: a judged example brings an unseen item with new vocabulary into play."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model import feedback, fit, rank, vector

docs = {"a": "bank creek water", "b": "bank payments", "c": "creek water",
        "d": "payments bank"}
idf = fit(docs.values())
vectors = {key: vector(value, idf) for key, value in docs.items()}
query = vector("bank", idf)
learned = feedback(query, vectors, {"a": "relevant", "b": "nonrelevant"})
for name, q in (("original", query), ("feedback", learned)):
    print(name, [(d, round(s, 5)) for d, s in rank(vectors, q, docs)])
assert "water" not in query and learned["water"] > 0
assert dict(rank(vectors, learned, docs))["c"] > 0

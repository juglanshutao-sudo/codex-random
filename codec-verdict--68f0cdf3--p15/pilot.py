"""V0: compare equally valid decodes on Russian UI messages from another source."""
from collections import Counter
from model import Profile, rows, train

records = [r for r in rows() if r["lang"] == "ru"]
raw = train(records)
profiles = [Profile(k, v) for k, v in raw["counts"].items() if not k.endswith("utf-8")]
score = Counter()
for r in records:
    if r["split"] != "dev":
        continue
    for enc in ("cp1251", "koi8-r"):
        try:
            b = r["text"].encode(enc)
            for p in profiles:
                b.decode(p.enc)
        except UnicodeError:
            continue
        best = min(profiles, key=lambda p: sum(p.bits(b)))
        score["双候选严格可读"] += 1
        score["预测正确"] += best.enc == enc
print(dict(score))

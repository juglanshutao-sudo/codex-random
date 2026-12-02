"""Standalone pagination feasibility spike; no production imports."""
import json


def snapshots(word):
    lanes = list("ABCDE")
    yield "".join(lanes)
    for symbol in word:
        i = abs(symbol) - 1
        lanes[i:i + 2] = lanes[i:i + 2][::-1]
        yield "".join(lanes)


if __name__ == "__main__":
    score = [-4, 3, 1, -2] * 47 + [1]
    states = list(snapshots(score))
    pages = [dict(first=i + 1, last=min(i + 14, len(score)),
                  incoming=states[i], outgoing=states[min(i + 14, len(score))])
             for i in range(0, len(score), 14)]
    assert all(p["outgoing"] == q["incoming"] for p, q in zip(pages, pages[1:]))
    broken = sum(p["incoming"] != "ABCDE" for p in pages[1:])
    assert broken > 0
    print(json.dumps({"crossings": len(score), "page_size": 14, "pages": pages,
                      "restart_at_ABCDE_would_break_seams": broken}, indent=2))

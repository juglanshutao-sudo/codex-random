"""V0 direct pointer walks, before indexing. No production code imports."""
import json


def probe(word, ignored="+-"):
    stack, mate = [], {}
    for i, ch in enumerate(word):
        if ch == "[":
            stack.append(i)
        elif ch == "]":
            start = stack.pop()
            mate[i] = start
            mate[start] = i
    modules = [i for i, c in enumerate(word) if c not in "[]" + ignored]
    rows = []
    for n, i in enumerate(modules):
        j, k = i - 1, i + 1
        while j >= 0 and word[j] in "[]" + ignored:
            j = mate[j] - 1 if word[j] == "]" else j - 1
        while k < len(word) and word[k] in "[" + ignored:
            k = mate[k] + 1 if word[k] == "[" else k + 1
        rows.append(dict(i=i, char=word[i],
                         flat=[modules[n-1] if n else None, next(iter(modules[n+1:]), None)],
                         axial=[j if j >= 0 else None, k if k < len(word) and word[k] != "]" else None]))
    return rows


if __name__ == "__main__":
    words = ["A[B]C", "A[+B[C]D][-E]F"]
    signal = ["XAAA"]
    for _ in range(3):
        old = signal[-1]
        signal.append("".join("X" if row["axial"][0] is not None and old[row["axial"][0]] == "X"
                              else row["char"] for row in probe(old)))
    print(json.dumps({"samples": {w: probe(w) for w in words}, "signal": signal}, indent=2))

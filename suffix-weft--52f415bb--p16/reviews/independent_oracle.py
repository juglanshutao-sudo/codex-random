"""Check solver verdicts with a character-by-character finite prefix-count machine."""
from collections import Counter, deque
import itertools
import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
from checker import verify
from solver import solve


def shortest_collision(words):
    if "" in words:
        return 0
    multiplicity = Counter(words)
    alphabet = sorted(set("".join(words)))
    prefixes = {word[:n] for word in words for n in range(1, len(word))}
    states = [""] + sorted(prefixes)
    index = {prefix: n for n, prefix in enumerate(states)}
    initial = (1,) + (0,) * (len(states) - 1)
    seen = {initial}
    queue = deque([(initial, 0)])
    while queue:
        counts, length = queue.popleft()
        for letter in alphabet:
            following = [0] * len(states)
            for prefix, count in zip(states, counts):
                if not count:
                    continue
                extended = prefix + letter
                following[0] = min(2, following[0] + multiplicity[extended] * count)
                if extended in index:
                    slot = index[extended]
                    following[slot] = min(2, following[slot] + count)
            if following[0] == 2:
                return length + 1
            signature = tuple(following)
            if signature not in seen:
                seen.add(signature)
                queue.append((signature, length + 1))
    return None


def check_replay():
    def run(*args, expected=0):
        output = subprocess.run([sys.executable, "-B", str(PROJECT / "weft.py"), *map(str, args)],
                                capture_output=True, text=True)
        if output.returncode != expected:
            raise AssertionError((args, output.returncode, output.stderr))
        return output
    with tempfile.TemporaryDirectory(prefix="suffix-weft-review-") as directory:
        root = Path(directory)
        table, cert = root / "table.json", root / "cert.json"
        for case, words in (("cycle", ("a", "axy", "xyy", "yxy")),
                            ("collision", ("100", "000", "1001", "0100"))):
            mapping = dict(zip("ABCD", words))
            table.write_text(json.dumps([{"id": k, "word": v} for k, v in mapping.items()]),
                             encoding="utf-8")
            run("analyze", table, cert)
            live = run("replay", table, cert).stdout
            proof = json.loads(cert.read_text(encoding="utf-8"))
            if case == "cycle":
                assert set(proof["closed_residuals"]) == {"xy", "y"}
                assert "循环终点互核" in live
                proof["closed_residuals"].remove("y")
                diagnostics = ("'xy'", "'y'", "'C'='xyy'")
            else:
                assert shortest_collision(words) == len(proof["stream"]) == 10
                assert proof["parses"][0] != proof["parses"][1]
                for parse in proof["parses"]:
                    assert "".join(mapping[k] for k in parse) == "1001000100"
                    parse.append("A")
                assert "累计 10" in live
                proof["stream"] += mapping["A"]
                diagnostics = ("13", "10", "'D'='0100'")
            cert.write_text(json.dumps(proof), encoding="utf-8")
            for command in ("verify", "replay"):
                error = run(command, table, cert, expected=2)
                assert all(fragment in error.stderr for fragment in diagnostics), error.stderr
    print("private cycle, private shortest collision and both damaged proofs verified")


def main():
    words = ["".join(letters) for n in range(1, 5)
             for letters in itertools.product("01", repeat=n)]
    cases = list(itertools.combinations(words[:6], 4))
    rng = random.Random(162151)
    for _ in range(500):
        count = rng.choice([1, 2, 3, 4, 5])
        cases.append(tuple(rng.choices(words, k=count)))
    cases.extend([(), ("",), ("", ""), ("☂", "☂❄", "❄❄"),
                  ("é", "é", "éé"), ("a", "a", "aaa"), ("0", "01", "11")])
    unique = 0
    for case in cases:
        table = {str(i): word for i, word in enumerate(case)}
        proof, _ = solve(table)
        verdict = verify(table, proof)
        expected = shortest_collision(case)
        actual = len(proof["stream"]) if verdict == "ambiguous" else None
        if expected != actual:
            raise AssertionError((case, actual, expected))
        unique += expected is None
    print(f"{len(cases)} tables: {unique} unique, {len(cases) - unique} ambiguous")
    if (len(cases), unique) != (522, 365):
        raise AssertionError("unexpected fixture counts")
    check_replay()


if __name__ == "__main__":
    main()

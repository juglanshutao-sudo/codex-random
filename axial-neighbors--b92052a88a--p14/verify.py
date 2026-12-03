"""Run finite semantic checks and exercise the public CLI offline."""
import csv
import gzip
import io
import json
import subprocess
import sys
import tempfile
from itertools import product
from pathlib import Path

sys.dont_write_bytecode = True
from engine import Grammar, InputError, rewrite, run
from experiments.tree_reference import neighbors, apply

ROOT = Path(__file__).resolve().parent


def require(ok, label):
    if not ok:
        raise AssertionError(label)


def cli(*args, ok=True):
    p = subprocess.run([sys.executable, "-B", "axial.py", *map(str, args)], cwd=ROOT,
                       capture_output=True, text=True)
    require(p.returncode == (0 if ok else 2), (args, p.stdout, p.stderr))
    return p.stdout if ok else p.stderr


def valid(word):
    depth = 0
    for ch in word:
        depth += (ch == "[") - (ch == "]")
        if depth < 0 or depth > 2:
            return False
    return depth == 0


def exhaustive():
    raw = io.StringIO(newline="")
    writer = csv.writer(raw, lineterminator="\n")
    writer.writerow(["old", "visible_and_ignored_modules", "flat_differences", "tree_next", "indexed_next"])
    rules = [
        {"id":"both", "left":"A", "from":"B", "right":"B", "to":""},
        {"id":"attach", "left":"A", "from":"B", "to":"B[X]"},
        {"id":"tip", "right":"B", "from":"A", "to":"X"},
        {"id":"turn", "left":"A", "from":"+", "to":"-"}]
    grammar = Grammar({"axiom":"", "rules": rules})
    words = checks = flat_disagreements = 0
    for length in range(8):
        for chars in product("AB+[]", repeat=length):
            word = "".join(chars)
            if not valid(word):
                continue
            words += 1
            adj = neighbors(word, "+-")
            step = rewrite(grammar, word)
            index = step.index
            previous_differences = flat_disagreements
            for i, expected in adj.items():
                require((index.prev[i], index.follow[i+1]) == expected, (word, i, expected))
                flat_disagreements += (index.flat_prev[i], index.flat_follow[i+1]) != expected
                checks += 1
            expected_word = apply(word, adj, rules)
            writer.writerow([word, len(adj), flat_disagreements - previous_differences, expected_word, step.new])
            require(step.new == expected_word, (word, step.new))
    body = raw.getvalue().encode("ascii")
    if sys.argv[1:2] == ["--export-corpus"] and len(sys.argv) == 3:
        Path(sys.argv[2]).write_bytes(gzip.compress(body, mtime=0))
    else:
        require(gzip.decompress((ROOT/"evidence/short-words.csv.gz").read_bytes()) == body, "archived corpus")
    return dict(balanced_words=words, module_pairs=checks, rewrites=words,
                flat_vs_tree_differing_pairs=flat_disagreements, index_vs_tree_differing_pairs=0)


def main():
    print(json.dumps(exhaustive(), sort_keys=True))
    def inspect(name, at, *args):
        return json.loads(cli("inspect", f"examples/{name}.json", "--at", at, "--json", *args))
    c = inspect("crossing", 4)
    require((c["axial"], c["flat"], c["new"], c["winner"]) == ([0,None],[2,None],"X[B]Y","read-old-A"), c)
    require(c["left_path"][0] == ["skip branch",1,4] and
            [t["outcome"] for t in c["tests"]] == ["failed","winner","shadowed"], c)
    b = inspect("crossing", 2)
    require(b["right_path"] == [["axis tip",3,4]] and b["winner"] is None, b)
    edit = inspect("crossing", 3, "--axiom", "A[BC]")
    require(edit["new"] == "A[!Z]" and edit["axial"] == [2,None], edit)
    sib = inspect("siblings", 5)
    require(sib["left_path"] == [["ascend",4,5],["skip branch",1,4],["neighbor",0,1]], sib)
    d = inspect("nested", 7)
    require(d["output_span"] == [10,10] and d["new"] == "A[G][-K[C]][-E]F", d)
    require("G3  'XXXX'" in cli("run","examples/signal.json","--steps",3), "signal")
    require(inspect("signal", 2, "--generation", 1)["winner"] == "advance", "later generation")
    require("structural bracket" in cli("inspect","examples/crossing.json","--at",1,ok=False), "bracket")
    require("outside" in cli("inspect","examples/crossing.json","--at",20,ok=False), "offset")
    for word in ("A[B", "A]B", "A B"):
        cli("run","examples/crossing.json","--axiom",word,ok=False)
    cli("run","examples/signal.json","--steps",33,ok=False)
    require(run(Grammar({"axiom":"","rules":[]}), 2) == ["","",""], "empty word")
    sample = Grammar({"axiom":"A"*4096,"rules":[{"id":"grow","from":"A","to":"AA"}]})
    try:
        run(sample, 1)
    except InputError as err:
        require("exceeds 4096" in str(err), str(err))
    else:
        raise AssertionError("growth cap")
    with tempfile.TemporaryDirectory() as tmp:
        record = Path(tmp)/"snapshot.json"
        cli("run","examples/crossing.json","--steps",2,"--save",record)
        require("Replay matches 3 generations" in cli("replay",record), "replay")
        payload = json.loads(record.read_text())
        payload["words"][1] = "altered"
        record.write_text(json.dumps(payload))
        require("mismatch at generation 1" in cli("replay",record,ok=False), "tamper")
        record.write_text('{"axiom":"A","axiom":"B","rules":[]}')
        require("duplicate" in cli("run",record,ok=False), "duplicate keys")
    probe = subprocess.check_output([sys.executable, "-B", "experiments/probe.py"], cwd=ROOT)
    require(json.loads(probe) == json.loads((ROOT/"evidence/v0.json").read_text()), "V0 raw capture")
    print("PASS  crossing, axis tip, same-generation reads, rule priority, edited bracket,")
    print("      published siblings, shifted and erased spans, signal, replay and malformed input")


if __name__ == "__main__":
    main()

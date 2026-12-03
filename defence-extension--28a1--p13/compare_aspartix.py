"""Optional reference run: reproduce published ASPARTIX encodings with clingo 5.8.0."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

import clingo

from defence import Graph, solve

ENCODINGS = {
    "grounded": ("condLit_ground.lp", "89319dd198bf88e02a09ff7adcbb0ec9e81e8e39f96b2dffbb542eb27dccc940"),
    "preferred": ("prefex_gringo.lp", "311b77dd4d9bd4adfb3a3002c43f2c8f5655a04ad2e938fe0383920dc3394b67"),
    "stable": ("stable.dl", "53909b694b08e0da8b7b074bff49516a25b0436c87b51ec2a73872e797ce99fe"),
}
BASE = "https://dbai.tuwien.ac.at/proj/argumentation/systempage/dung/"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cache", type=Path, help="缓存原始编码，首次使用需要网络")
    options = p.parse_args()
    options.cache.mkdir(exist_ok=True, parents=True)
    print(json.dumps({"solver": "clingo", "version": clingo.__version__, "source": BASE}))
    checks = 0
    for semantics, (filename, digest) in ENCODINGS.items():
        file = options.cache / filename
        if not file.is_file():
            with urlopen(BASE + filename, timeout=20) as response:
                source = response.read()
            if hashlib.sha256(source).hexdigest() != digest:
                raise ValueError("来源内容已变，请重新核查 " + filename)
            file.write_bytes(source)
        if hashlib.sha256(file.read_bytes()).hexdigest() != digest:
            raise ValueError("缓存校验失败：" + filename)
        for sample in ("aspartix", "mutual", "cycle", "unequal", "empty", "hearing", "punctuation"):
            graph = Graph.load(Path(__file__).parent / "samples" / (sample + ".json"))
            cases = [("source", graph)]
            if sample == "hearing":
                cases.append(("added", graph.edit(("有顶棚", "雨天质疑"), True)))
            for stage, case in cases:
                ids = case.index
                facts = [f"arg({ids[n]})." for n in case.nodes]
                facts.extend(f"att({ids[a]},{ids[b]})." for a, b in sorted(case.edges))
                solver = clingo.Control(["0", "--warn=none"])
                solver.load(str(file))
                solver.add("base", [], "\n".join(facts) + "\n#show in/1.")
                solver.ground([("base", [])])
                groups = []
                with solver.solve(yield_=True) as models:
                    for model in models:
                        members = [case.nodes[t.arguments[0].number] for t in model.symbols(shown=True)
                                   if t.name == "in" and len(t.arguments) == 1]
                        groups.append(sorted(members))
                result = sorted(groups)
                expected = solve(case)[0][semantics]
                equal = expected == result
                print(json.dumps({"encoding": filename, "sha256": digest, "graph": sample,
                                  "stage": stage, "aspartix": result, "local": expected,
                                  "match": equal}, ensure_ascii=False))
                if not equal:
                    raise RuntimeError("外部编码和本地程序存在差异")
                checks += 1
    print(json.dumps({"checks_passed": checks}))


if __name__ == "__main__":
    main()

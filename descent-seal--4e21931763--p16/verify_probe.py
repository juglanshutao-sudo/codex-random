"""Compare symbolic path queries with direct execution of small concrete inputs."""
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from closure import analyze, path
from language import program
from verify import BASE, cli
from witness import diagnose


def step(source, name, values):
    fn = source["functions"][name]
    env = dict(zip(fn["params"], values))
    term = fn["body"]
    site = name
    while "if0" in term:
        positive = env[term["if0"]] > 0
        site += ".p" if positive else ".z"
        term = term["positive" if positive else "zero"]
    if "call" not in term:
        return None, None, None
    def val(a):
        if type(a) is int: return a
        if isinstance(a, str): return env[a]
        return env[a["pred"]] - 1
    return site, term["call"], [val(a) for a in term["args"]]


def execute(source, sites, start):
    name = sites[0].split(".")[0]
    values = start
    for expected in sites:
        site, name, values = step(source, name, values)
        if site != expected:
            return None
    return values


def compare(source, sites, inputs):
    report = diagnose(source, sites)
    for count,key in [(1,"one_lap"),(2,"two_laps")]:
        selected = sites * count
        possible = any(execute(source, selected, v) is not None for v in inputs)
        assert possible == report[key]["feasible"], (sites,report)
        if possible:
            assert execute(source, selected, report[key]["example"]) is not None
    fixed = report["fixed_point"]
    found = any(execute(source, sites, v) == v for v in inputs)
    assert found == (fixed is not None), (sites,report)
    if found: assert execute(source, sites, fixed) == fixed


def main():
    starts = [list(v) for v in product(range(9), repeat=2)]
    cases = 0
    for guard in ("zero","positive"):
        terms = [0, 1, 3, "x", "y"]
        if guard == "positive": terms.append({"pred":"x"})
        for args in product(terms, repeat=2):
            body = {"if0":"x","zero":{"return":0},"positive":{"return":0}}
            body[guard] = {"call":"f","args":args}
            source = {"functions":{"f":{"params":["x","y"],"body":body}}}
            site = "f.p" if guard == "positive" else "f.z"
            for n in (1,2):
                compare(source, [site]*n, starts)
                cases += 1
    print(f"{cases} one- and two-edge paths checked on 81 concrete starts each; finite traversal and fixed-point results agree")
    for example in ["relay","arity","zero-arity","lost","repeat","reset","stuck"]:
        s = program(BASE/f"examples/{example}.json")
        c = analyze(s,100)
        for loop in c["loops"]:
            segment = [n["site"] for _, n in path(c,loop["node"])]
            entry = segment[0].split(".")[0]
            inputs = [list(i) for i in product(range(11),repeat=len(s["functions"][entry]["params"]))]
            compare(s,segment,inputs)
    with TemporaryDirectory(dir=BASE) as tmp:
        cert = Path(tmp)/"cert.json"
        for example in ["reset","lost","repeat"]:
            src = "examples/"+example+".json"
            cli("seal.py","check",src,"--save",cert,code=0 if example=="reset" else 1)
            cli("replay.py",src,cert)
            args = ["--node","0"] if example=="reset" else []
            value = json.loads(cli("seal.py","probe",src,cert,"--json",*args))
            assert value["two_laps"]["feasible"] == (example=="repeat")
            if example=="repeat": assert value["fixed_point"] == [1,1]
        cli("seal.py","probe","examples/relay.json","evidence/relay.cert.json","--node","0",code=2)
        cli("seal.py","probe","examples/relay.json","evidence/relay.cert.json",code=2)
        c=json.loads(cert.read_text())
        c["nodes"].pop()
        cert.write_text(json.dumps(c))
        cli("seal.py","probe","examples/repeat.json",cert,code=2)
        cli("seal.py","check","examples/relay.json","--save",cert,"--budget","1",code=3)
        cli("seal.py","probe","examples/relay.json",cert,code=2)
    print("7 source fixtures including mutual, mixed arities, empty parameter tuple and guard conflicts")
    print("CLI reopened current and legacy archives; rejected non-loops, corrupt and incomplete archives")


if __name__=="__main__":
    main()

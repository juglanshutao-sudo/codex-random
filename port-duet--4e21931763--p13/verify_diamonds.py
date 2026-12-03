"""Check local certificates across seeded user-format rulebooks without arithmetic assumptions."""
import json
from pathlib import Path
import random
import tempfile

from diamond import diamond, verify_diamond
from duet import read
from verify_files import ROOT, cli


def matching(ports, rng):
    rng.shuffle(ports)
    return [ports[i:i+2] for i in range(0, len(ports), 2)]


def generated(seed):
    rng = random.Random(seed)
    sy = dict(L=rng.randrange(4), R=rng.randrange(4), Bud=0, Stem=1)
    rhs = {f"m{i}":rng.choice(("Bud","Stem","L","R")) for i in range(rng.randrange(5))}
    ports = [f"@{side}{j+1}" for side in ("L","R") for j in range(sy[side])]
    ports += [f"{n}.{j}" for n,k in rhs.items() for j in range(sy[k]+1)]
    if len(ports) % 2:
        rhs["spare"] = "Bud"
        ports.append("spare.0")
    book = dict(symbols=sy, rules=[dict(lhs=["L","R"], nodes=rhs, wires=matching(ports, rng),
                                       loops=rng.randrange(3))])
    nodes = {"a":"R", "b":"L", "c":"R", "d":"L", "_r1_m0":"Bud", "_r2_m0":"Bud"}
    free = [f"out{i}" for i in range(2*rng.randrange(4))]
    ports = ["@"+name for name in free] + ["_r1_m0.0","_r2_m0.0"]
    ports += [f"{n}.{j}" for n in "abcd" for j in range(1, sy[nodes[n]]+1)]
    net = dict(nodes=nodes, free=free, loops=rng.randrange(4),
               wires=[["a.0","b.0"],["c.0","d.0"]]+matching(ports, rng))
    return book, net


def independent_check(report):
    # Verify image of each endpoint directly against the right leg's incidence dictionary.
    left, right = (g["states"][-1] for g in report["branches"])
    rename = report["bijection"]
    assert set(rename) == set(left["nodes"]) and set(rename.values()) == set(right["nodes"])
    assert len(set(rename.values())) == len(rename)
    assert left["loops"] == right["loops"] and sorted(left["free"]) == sorted(right["free"])
    incidence = {}
    for x,y in right["wires"]:
        incidence[x],incidence[y] = y,x
    def image(p):
        if p[0] == "@":
            return p
        name, idx = p.split(".")
        assert left["nodes"][name] == right["nodes"][rename[name]]
        return f"{rename[name]}.{idx}"
    assert all(incidence[image(a)] == image(b) for a,b in left["wires"])


def main():
    for seed in range(256):
        book, net = generated(seed)
        report = diamond(book, net, [["b","a"],["d","c"]])
        assert report["status"] == "certified"
        independent_check(report)
        verify_diamond(report)
    print("256 seeded custom rulebooks/nets: arities 0..3, random linear RHS, free ports, "
          "loops and generated-id collisions; all explicit bijections verify")
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        book, net = ROOT/"examples/arithmetic.rules.json", ROOT/"examples/join.net.json"
        cert = root/"square.json"
        out = cli("diamond",book,net,"--pair","left","a","--pair","right","c",
                  "--certificate",cert,code=0)
        assert "10 node matches, 10 checked wires" in out
        assert "certified" in cli("check-diamond",cert,code=0)
        good = cert.read_bytes()
        for p,q in [(("left","a"),("left","a")), (("left","b"),("right","c"))]:
            assert "inapplicable" in cli("diamond",book,net,"--pair",*p,"--pair",*q,
                                         "--certificate",cert,code=3)
            assert cert.read_bytes() == good
        for part in ("branches","bijection","loops"):
            bad = json.loads(good)
            if part == "branches":
                bad["branches"][1]["states"][0]["free"] = []
            elif part == "bijection":
                bad["bijection"]["join"] = "wrong"
            else:
                bad["branches"][0]["states"][1]["loops"] += 1
            cert.write_text(json.dumps(bad))
            cli("check-diamond",cert,code=2)
        splice = ROOT/"examples/splice.rules.json"
        crossed = ROOT/"examples/crossed.net.json"
        cli("diamond",splice,crossed,"--certificate",cert,code=0)
        witness = read(cert)
        for branch in witness["branches"]:
            mid, end = branch["states"]
            assert mid["loops"] == 2 and end["loops"] == 3
            assert end["nodes"] == {} and end["wires"] == [["@left","@right"]]
        cli("check-diamond",cert,code=0)
        assert "inapplicable" in cli("diamond",splice,ROOT/"examples/closed.net.json",code=3)
    print("CLI save/reopen: 10-node witness; shared auxiliary wiring becomes third closed wire; "
          "boundary-to-boundary wire fixed")
    print("unavailable, repeated and lone pairs rejected as inapplicable; "
          "altered intermediate graph, witness and loop count rejected")
    print("PASS")


if __name__ == "__main__":
    main()

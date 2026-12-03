"""Independent black-box final review. Run from any directory with Python 3.9+."""
from fractions import Fraction as F
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory
import json

from probe_p15 import CLI, PEOPLE, cli, independent_values, profile


def tray_value(profile, allocation, observer, owner, phase):
    boundary = [F(x) for x in profile["bounds"]]
    pieces = [tuple(map(F, piece["span"])) for piece in allocation[owner] if piece["id"].startswith(phase)]
    points = sorted({*boundary, *(x for span in pieces for x in span)})
    value = F(0)
    for left, right in zip(points, points[1:]):
        middle = (left + right) / 2
        if any(a <= middle < b for a, b in pieces):
            i = next(i for i in range(len(boundary) - 1) if middle < boundary[i+1])
            value += (right-left) * F(profile["density"][observer][i])
    return value


def run():
    with TemporaryDirectory() as td:
        src, cert = Path(td)/"profile.json", Path(td)/"audit.json"
        source = json.loads((CLI.parent / "examples/cutter-advantage.json").read_text())
        source["density"]["A"] = [str(F(v)*F(7,5)) for v in source["density"]["A"]]
        profiles = [profile([5,5,0],[0,3,1]), profile([9,3,3],[0,7,0]),
                    profile([7,0,0],[0,0,0]), source]
        reasons = set()
        n = 0
        for i,p in enumerate(profiles):
            src.write_text(json.dumps(p))
            cli("divide",src,"-o",cert)
            obj=json.loads(cert.read_text())
            independent_values(p,obj)
            second = cli("replay",src,cert,"--step","2").strip()
            if i < 2:
                print(second)
                expected = [["M1=5/3","M2=5/3","M3=0","M1, M2","No trim"],
                            ["M1=3","M2=1","M3=1","M2, M3 at value 1","at 1/9"]][i]
                assert all(field in second for field in expected)
            for a,b in permutations(PEOPLE,2):
                why = json.loads(cli("why",src,cert,a,b,"--json"))
                margins = []
                for key,prefix in [("main","M"),("tail","T")]:
                    own, other = [tray_value(p,obj["allocation"],a,k,prefix) for k in (a,b)]
                    assert F(why["parts"][key]["own"]["value"]) == own
                    assert F(why["parts"][key]["other"]["value"]) == other
                    margins.append(own-other)
                    assert F(why["parts"][key]["margin"]) == own-other
                assert F(why["margin"]) == sum(margins) >= 0
                assert F(why["own_total"]) - F(why["rival_total"]) == sum(margins)
                assert all(1 <= step <= len(obj["events"]) for step in why["steps"])
                reasons.add(why["reason"])
                if i == 3 and (a,b) == ("A","C"):
                    assert [*margins,F(why["margin"])] == [F(7,30), F(-7,90), F(7,45)]
                    r=why["reconstruction"]
                    assert F(r["restored_main_value"]) == F(7,15)
                    print("scaled A-to-C comparison:", *margins, why["margin"], "restored",r["restored_main_value"])
                n += 1
        assert n == 24 and len(reasons) == 5
        obj["events"][-1]["actor"]="other"
        cert.write_text(json.dumps(obj))
        assert "selection" in cli("why",src,cert,"A","C","--json",code=2)
        print(n, "ordered pairs, 5 proof reasons, 96 component scores checked, tamper rejected")


if __name__ == "__main__":
    run()
